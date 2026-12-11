"""Lowering: turning the checked tree of a project into the intermediate representation.

The names used here are fixed by `docs/output.md`:

- a function `name` in `src/<path>.bcon` becomes `<namespace>:<path>/<name>`
- an `on load` block becomes `<namespace>:_beacon/<path>/load-<n>`, and an
  `on tick` block `<namespace>:_beacon/<path>/tick-<n>`, where `<n>` counts
  the blocks of that kind in the file from 0
- a block inside one of those becomes
  `<namespace>:_beacon/<path>/<function or entry block>/<kind>-<n>`
- the load and tick tags run the entry blocks top to bottom within a file,
  then file by file in alphabetical order of path

**Values.** Every variable has a fixed score. An expression is worked out
straight into the place its value is wanted, and only gets a temporary score
when that would read a value that was already overwritten, or when a function
call could change it in between.

**Conditions.** A condition becomes the `if` and `unless` parts of one
`execute`, which needs all of them to hold. That is `&&`. Anything else
(`||`, or a right-hand side that calls a function and so must not run when
the left side already decided the answer) is worked out into a score first.

**Leaving.** `return`, `break` and `continue` leave the Minecraft function
they are in with Minecraft's `return` command. When that function is the
whole of what has to be left, nothing more is needed. Otherwise the statement
first sets a flag score, and every function on the way out tests the flag
after its call and leaves too. The last one sets the flag back to 0.
"""

from __future__ import annotations

import operator
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from beaconmc import checked
from beaconmc.callgraph import has_call
from beaconmc.ir import (
    GENERATED_FOLDER,
    INT_MAX,
    INT_MIN,
    Add,
    AddObjective,
    Call,
    Condition,
    Constant,
    DefineConstant,
    EntityScore,
    Execute,
    Function,
    FunctionId,
    Instruction,
    JsonFile,
    Location,
    MacroCall,
    MacroCommand,
    Modifiers,
    Operand,
    Operation,
    Origin,
    Program,
    RawCommand,
    Return,
    ScoreCompare,
    ScoreMatches,
    Set,
    Slot,
    StoreCondition,
    StoreMacroArgument,
    Template,
    Test,
    operands,
    texts,
    variables_objective,
    walk,
)
from beaconmc.syntax import EntryKind

RESULT = Slot("return")
"""Where a function leaves its result."""

SETUP_COMMENT = "Setup: runs first on load. It creates the objectives and the starting values."


def lower(namespace: str, program: checked.Program) -> Program:
    """Lower a whole project."""
    functions: list[Function] = []
    entries: dict[EntryKind, list[FunctionId]] = {kind: [] for kind in EntryKind}
    for body in program.bodies:
        made = _UnitLowerer(namespace, body.unit).lower(body.block)
        functions += made
        if body.unit.entry is not None:
            entries[body.unit.entry].append(made[0].id)

    setup = _setup(namespace, program, functions)
    if setup is not None:
        functions.insert(0, setup)
    return Program(
        namespace=namespace,
        functions=tuple(functions),
        load=tuple(entries[EntryKind.LOAD]),
        tick=tuple(entries[EntryKind.TICK]),
        setup=None if setup is None else setup.id,
        json_files=tuple(
            JsonFile(
                file.folder,
                f"{file.module.slashed}/{file.name}",
                file.text,
                file.span,
                file.folder_span,
            )
            for file in program.json_files
        ),
    )


def unit_id(namespace: str, unit: checked.Unit) -> FunctionId:
    """The Minecraft function a Beacon function or entry block becomes."""
    if unit.entry is None:
        return FunctionId(namespace, f"{unit.module.slashed}/{unit.name}")
    return FunctionId(namespace, f"{GENERATED_FOLDER}/{unit.module.slashed}/{unit.name}")


def variable_slot(variable: checked.Variable) -> Slot:
    """The score that holds a variable."""
    if variable.owner is None:
        return Slot(f"{variable.module.dotted}:{variable.name}")
    return Slot(f"{variable.module.dotted}:{variable.owner}.{variable.name}")


def entity_objective(namespace: str, value: checked.EntityValue) -> str:
    """The objective that holds a per-entity value."""
    return f"{namespace}.{value.module.dotted}.{value.name}"


def _setup(
    namespace: str, program: checked.Program, functions: Sequence[Function]
) -> Function | None:
    """The function that creates what the rest needs, or `None` when nothing is needed."""
    used = [
        operand
        for function in functions
        for top in function.body
        for instruction in walk(top)
        for operand in operands(instruction)
    ]
    body: list[Instruction] = []
    if program.variables or any(not isinstance(operand, EntityScore) for operand in used):
        body.append(AddObjective(variables_objective(namespace), "dummy"))
    body += [
        AddObjective(entity_objective(namespace, value), value.criterion or "dummy")
        for value in program.entity_values
    ]
    constants = {operand.value for operand in used if isinstance(operand, Constant)}
    body += [DefineConstant(value) for value in sorted(constants)]
    body += [
        Set(variable_slot(variable), variable.start)
        for variable in program.variables
        if variable.start is not None
    ]
    # Adding 0 creates the score the first time and leaves it alone afterwards.
    body += [
        Add(variable_slot(variable), 0) for variable in program.variables if variable.start is None
    ]
    if not body:
        return None
    setup_id = FunctionId(namespace, f"{GENERATED_FOLDER}/setup")
    return Function(setup_id, SETUP_COMMENT, tuple(body))


# --- which statements leave --------------------------------------------------


class _Leave(Enum):
    """The three ways to leave a block before its end."""

    RETURN = "return"
    BREAK = "break"
    CONTINUE = "continue"


_NOTHING: frozenset[_Leave] = frozenset()
_ONLY_RETURN = frozenset({_Leave.RETURN})


@dataclass(frozen=True)
class _Flow:
    """How control gets out of a statement or block."""

    falls: bool
    """Whether it can reach its end and carry on with what comes next."""
    leaves: frozenset[_Leave]
    """The ways it can leave the block around it instead."""


def _flow_of(statement: checked.Statement) -> _Flow:
    match statement:
        case checked.Return():
            return _Flow(False, _ONLY_RETURN)
        case checked.Break():
            return _Flow(False, frozenset({_Leave.BREAK}))
        case checked.Continue():
            return _Flow(False, frozenset({_Leave.CONTINUE}))
        case checked.If(then=then, otherwise=otherwise):
            first = _flow_of_block(then)
            second = _Flow(True, _NOTHING) if otherwise is None else _flow_of_block(otherwise)
            return _Flow(first.falls or second.falls, first.leaves | second.leaves)
        case checked.Loop(body=body):
            # `break` and `continue` belong to this loop. A `return` goes on outwards.
            return _Flow(True, _flow_of_block(body).leaves & _ONLY_RETURN)
        case checked.Context(body=body):
            # The selector may find nothing, so what follows can always be reached.
            return _Flow(True, _flow_of_block(body).leaves)
        case checked.Inline(block=block):
            return _flow_of_block(block)
        case checked.Assign() | checked.CallStatement() | checked.Command():
            return _Flow(True, _NOTHING)


def _flow_of_block(block: checked.Block) -> _Flow:
    leaves: frozenset[_Leave] = _NOTHING
    for statement in block.statements:
        flow = _flow_of(statement)
        leaves |= flow.leaves
        if not flow.falls:
            return _Flow(False, leaves)
    return _Flow(True, leaves)


# --- small helpers -----------------------------------------------------------

_OPPOSITE = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
"""The comparison that holds exactly when this one does not."""

_SWAPPED = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}
"""The same comparison with its two sides the other way round."""

_COMPARE = {
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "==": operator.eq,
    "!=": operator.ne,
}


def _execute(parts: Sequence[Condition | Modifiers], run: Instruction) -> Instruction:
    """Run an instruction under `parts`. Without parts that is the instruction itself."""
    if isinstance(run, Execute):
        parts = (*parts, *run.parts)
        run = run.run
    return Execute(tuple(parts), run) if parts else run


def _is(place: Location, number: int) -> Condition:
    return Condition(False, ScoreMatches(place, number, number))


def _store(place: Location, value: Operand) -> Instruction:
    """Copy a value into a place."""
    if isinstance(value, Constant):
        return Set(place, value.value)
    return Operation(place, "=", value)


def _can_stay_inline(instruction: Instruction) -> bool:
    """Whether a block of this one instruction can be written after `run` in its parent.

    Minecraft's `return` leaves the function it is written in, so an
    instruction with one inside has to stay in a function of its own.
    """
    return not any(isinstance(inner, Return) for inner in walk(instruction))


def _fits_macro_line(instruction: Instruction) -> bool:
    """Whether an instruction can be written on a macro line.

    Minecraft fills in every `$(` on such a line, so text the user wrote
    must not hold one.
    """
    return not any(
        isinstance(text, str) and "$(" in text
        for inner in walk(instruction)
        for text in texts(inner)
    )


def _moves(moves: Sequence[checked.MinecraftText]) -> checked.MinecraftText | None:
    """The moves of a loop header as one piece of text, or `None` when there are none."""
    if not moves:
        return None
    parts: list[str | checked.Expression] = []
    for index, move in enumerate(moves):
        if index:
            parts.append(" ")
        parts += [move] if isinstance(move, str) else move.parts
    if all(isinstance(part, str) for part in parts):
        return "".join(part for part in parts if isinstance(part, str))
    return checked.Template(tuple(parts))


def _same_place(first: Operand, second: Operand) -> bool:
    """Whether two places can be the same score."""
    if isinstance(first, EntityScore) and isinstance(second, EntityScore):
        return first.objective == second.objective  # two selectors can find the same entity
    return first == second


def _passing(comparison: str, number: int) -> tuple[int, int] | None:
    """The scores for which `score <comparison> number` holds, or `None` when there are none."""
    match comparison:
        case "<":
            return None if number == INT_MIN else (INT_MIN, number - 1)
        case "<=":
            return (INT_MIN, number)
        case ">":
            return None if number == INT_MAX else (number + 1, INT_MAX)
        case ">=":
            return (number, INT_MAX)
        case _:
            return (number, number)


@dataclass
class _Frame:
    """One Minecraft function while it is being written."""

    out: list[Instruction]
    flagged: frozenset[_Leave]
    """The ways of leaving for which leaving this function is not enough: the
    statement has to set the flag, so that the functions further out leave too."""


# --- one function or entry block ---------------------------------------------


class _UnitLowerer:
    """Lowers one function or entry block, with the blocks inside it."""

    def __init__(self, namespace: str, unit: checked.Unit) -> None:
        self._namespace = namespace
        self._unit = unit
        self._file = unit.module.source.name
        self._holder = f"{unit.module.dotted}:{unit.name}"
        self._folder = f"{GENERATED_FOLDER}/{unit.module.slashed}/{unit.name}"
        self._counts: dict[str, int] = {}
        self._made: list[Function] = []
        self._line = unit.span.line  # the line of the statement being lowered

    def lower(self, block: checked.Block) -> list[Function]:
        """The function for the unit itself, then every function made for its blocks."""
        frame = _Frame([], _NOTHING)
        self._block(block, frame)
        unit = self._unit
        function = Function(
            unit_id(self._namespace, unit),
            str(Origin(self._file, unit.span.line, unit.header)),
            tuple(self._trimmed(frame.out)),
            unit.span,
        )
        return [function, *self._made]

    # --- names ---------------------------------------------------------------

    def _number(self, kind: str) -> int:
        """The next number for a kind of generated name, counted from 0."""
        number = self._counts.get(kind, 0)
        self._counts[kind] = number + 1
        return number

    def _slot(self, name: str) -> Slot:
        return Slot(f"{self._holder}.{name}")

    def _temp(self) -> Slot:
        return self._slot(f"tmp-{self._number('tmp')}")

    def _flag(self, leave: _Leave) -> Slot:
        return self._slot(leave.value)

    def _objective(self, value: checked.EntityValue) -> str:
        return entity_objective(self._namespace, value)

    def _id(self, name: str) -> FunctionId:
        return FunctionId(self._namespace, f"{self._folder}/{name}")

    def _add(self, name: str, text: str, line: int, body: Sequence[Instruction]) -> FunctionId:
        """Make a function for a block of this unit."""
        function_id = self._id(name)
        comment = str(Origin(self._file, line, text))
        self._made.append(Function(function_id, comment, tuple(body)))
        return function_id

    def _site(
        self, body: Sequence[Instruction], name: str, text: str, line: int
    ) -> Instruction | None:
        """What the parent runs for a block: nothing, its one command, or a call."""
        if not body:
            return None
        if len(body) == 1 and _can_stay_inline(body[0]):
            return body[0]
        return Call(self._add(name, text, line, body))

    def _is_private(self, place: Location) -> bool:
        """Whether only this unit can read or change a place.

        Functions cannot call themselves, so a call never changes the
        variables, flags and temporary values of the function that makes it.
        """
        return isinstance(place, Slot) and place.name.startswith(self._holder + ".")

    # --- statements ----------------------------------------------------------

    def _block(self, block: checked.Block, frame: _Frame) -> None:
        for statement in block.statements:
            self._statement(statement, frame)
            if not _flow_of(statement).falls:
                break  # the rest can never run; the checker has said so

    def _statement(self, statement: checked.Statement, frame: _Frame) -> None:
        out = frame.out
        match statement:
            case checked.Assign(span=span):
                self._line = span.line
                self._assign(statement, out)
            case checked.CallStatement(unit=unit, arguments=arguments, span=span):
                self._line = span.line
                self._call(unit, arguments, out)
            case checked.Command(span=span):
                self._line = span.line
                self._command(statement, out)
            case checked.If():
                self._if(statement, frame)
            case checked.Loop():
                self._loop(statement, frame)
            case checked.Context():
                self._context(statement, frame)
            case checked.Inline(block=block):
                # The copies of a `const for`, or the chosen block of a `const if`.
                self._block(block, frame)
            case checked.Return(value=value, span=span):
                self._line = span.line
                if value is not None:
                    self._into(value, RESULT, out)
                self._leave(_Leave.RETURN, frame)
            case checked.Break():
                self._leave(_Leave.BREAK, frame)
            case checked.Continue():
                self._leave(_Leave.CONTINUE, frame)

    def _leave(self, leave: _Leave, frame: _Frame) -> None:
        if leave in frame.flagged:
            frame.out.append(Set(self._flag(leave), 1))
        frame.out.append(Return(None))

    def _check(self, leave: _Leave, frame: _Frame) -> None:
        """After a call that may have set a flag: leave too when it did.

        The function where leaving is enough is where the flag goes back to 0.
        """
        flag = self._flag(leave)
        after = None if leave in frame.flagged else Set(flag, 0)
        frame.out.append(Execute((_is(flag, 1),), Return(after)))

    def _checks(self, leaves: frozenset[_Leave], frame: _Frame) -> None:
        for leave in _Leave:
            if leave in leaves:
                self._check(leave, frame)

    def _trimmed(self, body: Sequence[Instruction]) -> list[Instruction]:
        """A finished function without what does nothing at its end.

        Leaving at the end is what happens anyway. A test of a flag that only
        leaves goes, and one that also sets the flag back becomes just that.
        """
        flags = {self._flag(leave) for leave in _Leave}
        kept = list(body)
        resets: list[Instruction] = []
        while kept:
            match kept[-1]:
                case Return(run=None):
                    pass
                case Execute(parts=parts, run=Return(run=None)) if all(
                    isinstance(part, Condition) for part in parts
                ):
                    pass
                case Execute(
                    parts=(
                        Condition(negated=False, check=ScoreMatches(score=tested, low=1, high=1)),
                    ),
                    run=Return(run=Set(target=flag, value=0) as reset),
                ) if tested == flag and flag in flags:
                    resets.insert(0, reset)
                case _:
                    break
            kept.pop()
        return kept + resets

    def _assign(self, statement: checked.Assign, out: list[Instruction]) -> None:
        value = statement.value
        match statement.target:
            case checked.VariableTarget(variable=variable):
                place: Location = variable_slot(variable)
                single = True
            case checked.EntityTarget(selector=selector, value=entity_value, single=single):
                if isinstance(selector, checked.Template):
                    self._assign_through_macro(statement, statement.target, selector, out)
                    return
                place = EntityScore(selector, self._objective(entity_value))

        if not single:
            # Every entity gets the same value, so it is worked out once.
            if statement.operator == "=":
                out.append(_store(place, self._operand(value, out)))
            elif isinstance(value, checked.EntityRead) and self._reads(value, place):
                # The entity that is read may be one of those written, and
                # then the ones after it would get its new value.
                source = self._entity(value, out)
                if isinstance(source, EntityScore):
                    source = self._copy(source, out)
                out.append(Operation(place, statement.operator, source))
            else:
                self._apply(place, statement.operator, value, out)
        elif statement.operator == "=":
            self._into(value, place, out)
        elif has_call(value) and not self._is_private(place):
            # The old value is read before the call, as the source says.
            temp = self._copy(place, out)
            self._apply(temp, statement.operator, value, out)
            out.append(Operation(place, "=", temp))
        else:
            self._apply(place, statement.operator, value, out)

    def _assign_through_macro(
        self,
        statement: checked.Assign,
        target: checked.EntityTarget,
        template: checked.Template,
        out: list[Instruction],
    ) -> None:
        """Store into the scores of a selector that has values from the game in it.

        The selector can only stand on a macro line, and each such line is a
        function call. So the value is worked out first, and one line stores it.
        """
        value = statement.value
        operator = statement.operator
        selector, ready = self._prepare(template, out, stable=has_call(value))
        place = EntityScore(selector, self._objective(target.value))
        last: Instruction | None
        if operator != "=" and target.single and has_call(value):
            # The old value is read before the call, as the source says.
            temp = self._temp()
            out.append(Set(temp, 0))
            self._run_macro("selector", ready, Operation(temp, "=", place), out)
            self._apply(temp, operator, value, out)
            last = Operation(place, "=", temp)
        elif operator != "=" and isinstance(value, checked.Literal):
            last = self._applied(place, operator, value, out)
        else:
            source = self._operand(value, out)
            if isinstance(source, EntityScore) and (
                # Minecraft would try to fill in a `$(` in the other selector.
                (isinstance(source.selector, str) and "$(" in source.selector)
                # The entity that is read may be one of those written, and
                # then the ones after it would get its new value.
                or (operator != "=" and not target.single and _same_place(source, place))
            ):
                source = self._copy(source, out)
            last = _store(place, source) if operator == "=" else Operation(place, operator, source)
        if last is not None:
            self._run_macro("selector", ready, last, out)

    # --- values from the game in text for Minecraft ---------------------------

    def _ready(
        self,
        values: Sequence[checked.Expression],
        out: list[Instruction],
        *,
        stable: bool = False,
    ) -> list[Operand]:
        """Where each value that a macro line inserts can be read, worked out in order.

        A value is kept where a function call in a later value cannot change
        it. With `stable`, that holds for every one of them.
        """
        return [
            self._operand(
                value, out, stable=stable or any(has_call(later) for later in values[index + 1 :])
            )
            for index, value in enumerate(values)
        ]

    def _prepare(
        self, template: checked.Template, out: list[Instruction], *, stable: bool = False
    ) -> tuple[Template, list[Operand]]:
        """Work out the values that text for Minecraft inserts.

        The result is the text with the number of a macro argument where
        each value goes, and where each of those values can be read.
        """
        pieces: list[str | int] = []
        values: list[checked.Expression] = []
        for part in template.parts:
            if not isinstance(part, str):
                pieces.append(len(values))
                values.append(part)
            elif pieces and isinstance(pieces[-1], str):
                pieces[-1] += part
            else:
                pieces.append(part)
        return Template(tuple(pieces)), self._ready(values, out, stable=stable)

    def _run_macro(
        self, what: str, ready: Sequence[Operand], instruction: Instruction, out: list[Instruction]
    ) -> None:
        """Run an instruction that has values inserted into its text.

        Minecraft only fills in values on a line of a function that is called
        with them. So the values are stored, and the instruction becomes the
        one line of a function of its own.
        """
        out += [StoreMacroArgument(index, operand) for index, operand in enumerate(ready)]
        name = f"macro-{self._number('macro')}"
        text = f"{what} with inserted values"
        out.append(MacroCall(self._add(name, text, self._line, [instruction])))

    def _entity(self, read: checked.EntityRead, out: list[Instruction]) -> Location:
        """Where a per-entity value can be read.

        A selector with values from the game in it can only stand on a macro
        line. That line copies the score into a temporary one, which starts
        at 0, the value an entity without a score reads as.
        """
        objective = self._objective(read.value)
        if isinstance(read.selector, str):
            return EntityScore(read.selector, objective)
        selector, ready = self._prepare(read.selector, out)
        temp = self._temp()
        out.append(Set(temp, 0))
        self._run_macro(
            "selector", ready, Operation(temp, "=", EntityScore(selector, objective)), out
        )
        return temp

    def _text_reads(self, text: checked.MinecraftText, place: Location) -> bool:
        """Whether working out the values that text for Minecraft inserts reads a place."""
        return isinstance(text, checked.Template) and any(
            not isinstance(part, str) and self._reads(part, place) for part in text.parts
        )

    def _command(self, statement: checked.Command, out: list[Instruction]) -> None:
        pieces: list[str | int] = []
        values: list[checked.Expression] = []
        for part in statement.parts:
            if isinstance(part, str):
                pieces.append(part)
            elif isinstance(part, checked.Literal):
                pieces.append(str(part.value))
            else:
                pieces.append(len(values))
                values.append(part)

        merged: list[str | int] = []
        for piece in pieces:
            if isinstance(piece, str) and merged and isinstance(merged[-1], str):
                merged[-1] += piece
            else:
                merged.append(piece)
        if not values:
            out.append(RawCommand("".join(str(piece) for piece in merged)))
            return

        ready = self._ready(values, out)
        self._run_macro("command", ready, MacroCommand(tuple(merged)), out)

    def _if(self, statement: checked.If, frame: _Frame) -> None:
        number = self._number("if")
        line = self._line = statement.span.line
        if statement.otherwise is None:
            conditions = self._conditions(statement.condition, frame.out)
            if conditions is not None:
                self._branch(
                    statement.then, conditions, f"if-{number}", statement.header, line, frame
                )
            return

        # The condition is stored once, so that the `else` block cannot run
        # after the `if` block changed what the condition reads.
        flag = self._slot(f"if-{number}")
        self._condition_into(statement.condition, flag, frame.out)
        self._branch(statement.then, [_is(flag, 1)], f"if-{number}", statement.header, line, frame)
        else_line = line if statement.else_span is None else statement.else_span.line
        self._branch(
            statement.otherwise, [_is(flag, 0)], f"else-{number}", "else", else_line, frame
        )

    def _branch(
        self,
        block: checked.Block,
        conditions: Sequence[Condition],
        name: str,
        text: str,
        line: int,
        frame: _Frame,
    ) -> None:
        """One block of an `if` statement, run when `conditions` hold."""
        flow = _flow_of_block(block)
        if not flow.falls:
            # The block always leaves, so the parent leaves straight after it.
            inner = _Frame([], frame.flagged)
            self._block(block, inner)
            site = self._site(self._trimmed(inner.out), name, text, line)
            frame.out.append(_execute(conditions, Return(site)))
            return

        inner = _Frame([], frame.flagged | flow.leaves)
        self._block(block, inner)
        site = self._site(self._trimmed(inner.out), name, text, line)
        if site is not None:
            frame.out.append(_execute(conditions, site))
        self._checks(flow.leaves, frame)

    def _loop(self, statement: checked.Loop, frame: _Frame) -> None:
        line = self._line = statement.span.line
        if statement.start is not None:
            self._assign(statement.start, frame.out)
        loop = self._id(f"{statement.keyword}-{self._number(statement.keyword)}")
        flow = _flow_of_block(statement.body)
        first_made = len(self._made)

        # One repeat of the loop. It calls itself again from its last line, so
        # leaving it leaves the loop. A `return` has more to leave than that.
        inner = _Frame([], _ONLY_RETURN)
        repeats = True
        if _Leave.CONTINUE in flow.leaves:
            # `continue` skips the rest of the body but not the change, so the
            # body gets a function of its own to leave.
            body_name = f"body-{self._number('body')}"
            body = _Frame([], frozenset({_Leave.RETURN, _Leave.BREAK}))
            self._block(statement.body, body)
            trimmed = self._trimmed(body.out)
            if trimmed:
                text = f"the body of {statement.header}"
                inner.out.append(Call(self._add(body_name, text, line, trimmed)))
            self._checks(flow.leaves - {_Leave.CONTINUE}, inner)
        else:
            self._block(statement.body, inner)
            repeats = flow.falls

        if repeats:
            self._line = line
            for change in statement.changes:
                self._assign(change, inner.out)
            self._repeat(statement, loop, inner.out)
        made = inner.out if repeats else self._trimmed(inner.out)
        self._made.append(
            Function(loop, str(Origin(self._file, line, statement.header)), tuple(made))
        )

        after_made = len(self._made)

        self._line = line
        conditions = self._conditions(statement.condition, frame.out)
        if conditions is None:
            # The loop never starts, so nothing would call what was made for it.
            del self._made[first_made:after_made]
        else:
            frame.out.append(_execute(conditions, Call(loop)))
            self._checks(flow.leaves & _ONLY_RETURN, frame)

    def _repeat(self, statement: checked.Loop, loop: FunctionId, out: list[Instruction]) -> None:
        """The last line of a loop: test the condition and go round again."""
        before: list[Instruction] = []
        conditions = self._conditions(statement.condition, before)
        if conditions is None:
            return
        again = _execute(conditions, Call(loop))
        moves = _moves(statement.moves)
        if moves is None:
            out += before
            out.append(again)
            return
        # What the condition needs has to be worked out after the move too.
        # And on a macro line, text the user wrote in the condition must not
        # hold a `$(`.
        inserts = isinstance(moves, checked.Template)
        if before or (inserts and not _fits_macro_line(again)):
            before.append(again)
            name = f"repeat-{self._number('repeat')}"
            text = f"the test that repeats {statement.header}"
            again = Call(self._add(name, text, self._line, before))
        if isinstance(moves, checked.Template):
            filled, ready = self._prepare(moves, out)
            self._run_macro("move", ready, _execute((Modifiers(filled),), again), out)
        else:
            out.append(_execute((Modifiers(moves),), again))

    def _context(self, statement: checked.Context, frame: _Frame) -> None:
        name = f"execute-{self._number('execute')}"
        line = self._line = statement.span.line
        flow = _flow_of_block(statement.body)
        # The body runs once for each entity. When one of them leaves, the
        # others must not run, so the body starts by testing the flags.
        inner = _Frame([], frame.flagged | flow.leaves)
        self._checks(flow.leaves, inner)
        self._block(statement.body, inner)
        site = self._site(self._trimmed(inner.out), name, statement.header, line)
        modifiers = statement.modifiers
        if site is None:
            pass
        elif isinstance(modifiers, str):
            frame.out.append(_execute((Modifiers(modifiers),), site))
        else:
            if not _fits_macro_line(site):
                site = Call(self._add(name, statement.header, line, [site]))
            self._line = line  # the body moved it on
            filled, ready = self._prepare(modifiers, frame.out)
            self._run_macro("header", ready, _execute((Modifiers(filled),), site), frame.out)
        self._checks(flow.leaves, frame)

    # --- values --------------------------------------------------------------

    def _copy(self, place: Location, out: list[Instruction]) -> Slot:
        """Copy a value into a new temporary score. A score that is not set copies as 0."""
        temp = self._temp()
        out.append(Operation(temp, "=", place))
        return temp

    def _reads(self, expression: checked.Expression, place: Location) -> bool:
        """Whether working out an expression reads a place."""
        match expression:
            case checked.VariableRead(variable=variable):
                return variable_slot(variable) == place
            case checked.EntityRead(selector=selector, value=value):
                same = isinstance(place, EntityScore) and place.objective == self._objective(value)
                return same or self._text_reads(selector, place)
            case checked.CallValue(arguments=arguments):
                return any(self._reads(argument, place) for argument in arguments)
            case checked.Negate(operand=operand) | checked.Not(operand=operand):
                return self._reads(operand, place)
            case (
                checked.Arithmetic(left=left, right=right)
                | checked.Comparison(left=left, right=right)
                | checked.Logic(left=left, right=right)
            ):
                return self._reads(left, place) or self._reads(right, place)
            case checked.MinecraftTest(text=text):
                return self._text_reads(text, place)
            case checked.Literal():
                return False

    def _needs_temp(self, expression: checked.Expression, place: Location) -> bool:
        """Whether an expression must not be worked out while `place` is half written."""
        return self._reads(expression, place) or (
            has_call(expression) and not self._is_private(place)
        )

    def _operand(
        self, expression: checked.Expression, out: list[Instruction], *, stable: bool = False
    ) -> Operand:
        """Where the value of an expression can be read, working it out first when needed.

        With `stable`, the place is one that a later function call cannot change.
        """
        match expression:
            case checked.Literal(value=value):
                return Constant(value)
            case checked.VariableRead(variable=variable):
                place: Location = variable_slot(variable)
            case checked.EntityRead():
                place = self._entity(expression, out)
            case checked.CallValue(unit=unit, arguments=arguments):
                self._call(unit, arguments, out)
                place = RESULT
            case _:
                place = self._temp()
                self._into(expression, place, out)
                return place
        if stable and not self._is_private(place):
            return self._copy(place, out)
        return place

    def _into(
        self, expression: checked.Expression, place: Location, out: list[Instruction]
    ) -> None:
        """Work out an expression and leave its value in `place`."""
        match expression:
            case checked.Literal(value=value):
                out.append(Set(place, value))
            case checked.VariableRead() | checked.EntityRead():
                source = self._operand(expression, out)
                if source != place:
                    out.append(Operation(place, "=", source))
            case checked.CallValue(unit=unit, arguments=arguments):
                self._call(unit, arguments, out)
                if place != RESULT:
                    out.append(Operation(place, "=", RESULT))
            case checked.Negate(operand=operand):
                self._negate(operand, place, out)
            case checked.Arithmetic():
                self._arithmetic(expression, place, out)
            case checked.Not() | checked.Comparison() | checked.Logic() | checked.MinecraftTest():
                self._condition_into(expression, place, out)

    def _negate(self, operand: checked.Expression, place: Location, out: list[Instruction]) -> None:
        match operand:
            case checked.Literal(value=value) if value != INT_MIN:
                out.append(Set(place, -value))
            case checked.VariableRead() | checked.EntityRead() if not self._reads(operand, place):
                source = self._operand(operand, out)
                out.append(Set(place, 0))
                out.append(Operation(place, "-=", source))
            case _:
                self._into(operand, place, out)
                out.append(Operation(place, "*=", Constant(-1)))

    def _arithmetic(
        self, expression: checked.Arithmetic, place: Location, out: list[Instruction]
    ) -> None:
        if self._needs_temp(expression.right, place):
            temp = self._temp()
            self._arithmetic(expression, temp, out)
            out.append(Operation(place, "=", temp))
            return
        self._into(expression.left, place, out)
        self._apply(place, expression.operator + "=", expression.right, out)

    def _apply(
        self, place: Location, operation: str, value: checked.Expression, out: list[Instruction]
    ) -> None:
        """`place <operation> value`, for `+=`, `-=`, `*=`, `/=` or `%=`."""
        instruction = self._applied(place, operation, value, out)
        if instruction is not None:
            out.append(instruction)

    def _applied(
        self, place: Location, operation: str, value: checked.Expression, out: list[Instruction]
    ) -> Instruction | None:
        """The one instruction that does `place <operation> value`.

        `None` means it would change nothing. What the value needs worked
        out first goes to `out`.
        """
        if isinstance(value, checked.Literal):
            amount = value.value if operation == "+=" else -value.value
            if operation in ("+=", "-=") and -INT_MAX <= amount <= INT_MAX:
                return Add(place, amount) if amount != 0 else None
            return Operation(place, operation, Constant(value.value))
        return Operation(place, operation, self._operand(value, out))

    def _call(
        self,
        unit: checked.Unit,
        arguments: Sequence[checked.Expression],
        out: list[Instruction],
    ) -> None:
        """Copy the arguments into the parameters of a function, then call it.

        An argument that calls a function may use the same parameters. So
        every argument up to the last such one is worked out first, and they
        are copied in together. The arguments after it go straight in.
        """
        parameters = [variable_slot(parameter) for parameter in unit.parameters]
        calling = [index for index, argument in enumerate(arguments) if has_call(argument)]
        first_direct = calling[-1] + 1 if calling else 0
        ready = [
            self._operand(argument, out, stable=index < first_direct - 1)
            for index, argument in enumerate(arguments[:first_direct])
        ]
        for parameter, operand in zip(parameters, ready, strict=False):
            out.append(_store(parameter, operand))
        for parameter, argument in zip(
            parameters[first_direct:], arguments[first_direct:], strict=True
        ):
            self._into(argument, parameter, out)
        out.append(Call(unit_id(self._namespace, unit)))

    # --- conditions ----------------------------------------------------------

    def _conditions(
        self, expression: checked.Expression, out: list[Instruction], *, negate: bool = False
    ) -> list[Condition] | None:
        """The tests that all hold exactly when a `bool` expression is true.

        With `negate`: exactly when it is false. An empty list means always,
        and `None` means never. What the tests need worked out first goes to `out`.
        """
        match expression:
            case checked.Literal(value=value):
                return [] if bool(value) != negate else None
            case checked.Not(operand=operand):
                return self._conditions(operand, out, negate=not negate)
            case checked.MinecraftTest(text=text):
                if isinstance(text, str):
                    return [Condition(negate, Test(text))]
                # The test can only stand on a macro line, so that line keeps
                # its answer and the answer is tested here.
                filled, ready = self._prepare(text, out)
                answer = self._temp()
                self._run_macro(
                    "test", ready, StoreCondition(answer, Condition(False, Test(filled))), out
                )
                return [_is(answer, 0 if negate else 1)]
            case checked.Comparison():
                return self._comparison(expression, out, negate)
            case checked.Logic(operator=word, left=left, right=right) if (
                word == "&&"
            ) != negate and not has_call(right):
                # `a && b`, and `!(a || b)`, which is `!a && !b`.
                first = self._conditions(left, out, negate=negate)
                second = self._conditions(right, out, negate=negate)
                return None if first is None or second is None else first + second
            case checked.EntityRead():
                # An entity that has no score counts as false.
                score = self._entity(expression, out)
                return [Condition(negate, ScoreMatches(score, 1, 1))]
            case _:
                place = self._operand(expression, out)
                assert not isinstance(place, Constant)
                return [_is(place, 0 if negate else 1)]

    def _comparison(
        self, expression: checked.Comparison, out: list[Instruction], negate: bool
    ) -> list[Condition] | None:
        comparison = _OPPOSITE[expression.operator] if negate else expression.operator
        left, right = expression.left, expression.right
        if isinstance(left, checked.Literal) and not isinstance(right, checked.Literal):
            left, right, comparison = right, left, _SWAPPED[comparison]

        if isinstance(right, checked.Literal):
            if isinstance(left, checked.Literal):
                return [] if _COMPARE[comparison](left.value, right.value) else None
            place = self._operand(left, out)
            assert not isinstance(place, Constant)
            return self._against_number(place, comparison, right.value, out)

        first = self._settled(self._operand(left, out, stable=has_call(right)), out)
        second = self._settled(self._operand(right, out), out)
        if comparison == "!=":
            return [Condition(True, ScoreCompare(first, "=", second))]
        return [Condition(False, ScoreCompare(first, comparison.replace("==", "="), second))]

    def _settled(self, operand: Operand, out: list[Instruction]) -> Operand:
        """A place that `if score` can compare: an entity that has no score must count as 0."""
        return self._copy(operand, out) if isinstance(operand, EntityScore) else operand

    def _against_number(
        self, place: Location, comparison: str, number: int, out: list[Instruction]
    ) -> list[Condition] | None:
        """Compare a score with a number. `if score` fails for an entity that
        has no score, where Beacon reads 0, so the form is chosen to give the
        answer that 0 gives."""
        missing_is_zero = isinstance(place, EntityScore)
        if comparison == "!=":
            if missing_is_zero and number == 0:
                place = self._copy(place, out)
            return [Condition(True, ScoreMatches(place, number, number))]

        passing = _passing(comparison, number)
        if passing is None:
            return None
        low, high = passing
        if not (missing_is_zero and low <= 0 <= high):
            if (low, high) == (INT_MIN, INT_MAX):
                return []
            return [Condition(False, ScoreMatches(place, low, high))]
        # 0 passes, so rule out the scores that do not.
        conditions: list[Condition] = []
        if low > INT_MIN:
            conditions.append(Condition(True, ScoreMatches(place, INT_MIN, low - 1)))
        if high < INT_MAX:
            conditions.append(Condition(True, ScoreMatches(place, high + 1, INT_MAX)))
        return conditions

    def _condition_into(
        self, expression: checked.Expression, place: Location, out: list[Instruction]
    ) -> None:
        """Leave 1 in `place` when a `bool` expression is true, and 0 when it is false."""
        match expression:
            case (
                checked.Literal()
                | checked.VariableRead()
                | checked.EntityRead()
                | checked.CallValue()
            ):
                self._into(expression, place, out)
                return
            case checked.Logic(operator=word, right=right) if word == "||" or has_call(right):
                self._in_two_steps(expression, place, out)
                return
            case _:
                pass

        conditions = self._conditions(expression, out)
        if conditions is None:
            out.append(Set(place, 0))
        elif not conditions:
            out.append(Set(place, 1))
        elif len(conditions) == 1:
            out.append(StoreCondition(place, conditions[0]))
        else:
            # `execute store success` does not store 0 when an `if` before the
            # last one fails, so the 0 is stored first.
            target = place
            tests = Execute(tuple(conditions), Set(place, 1))
            if any(_same_place(read, place) for read in operands(tests)):
                target = self._temp()
            out.append(Set(target, 0))
            out.append(Execute(tuple(conditions), Set(target, 1)))
            if target != place:
                out.append(Operation(place, "=", target))

    def _in_two_steps(
        self, expression: checked.Logic, place: Location, out: list[Instruction]
    ) -> None:
        """`a || b`, and `a && b` where `b` calls a function: `a` first, then `b` when needed."""
        left, right = expression.left, expression.right
        if self._needs_temp(right, place):
            temp = self._temp()
            self._in_two_steps(expression, temp, out)
            out.append(Operation(place, "=", temp))
            return

        self._condition_into(left, place, out)
        if not has_call(right):
            # `||` with nothing to skip: testing `b` as well does no harm.
            conditions = self._conditions(right, out)
            if conditions is not None:
                out.append(_execute(conditions, Set(place, 1)))
            return

        # `b` must only run when `a` has not decided the answer. Calling a
        # function and keeping its answer is more than one command, so `b`
        # gets a function of its own.
        rest: list[Instruction] = []
        self._condition_into(right, place, rest)
        kind, undecided = ("and", 1) if expression.operator == "&&" else ("or", 0)
        text = f"the right-hand side of `{expression.operator}`"
        helper = self._add(f"{kind}-{self._number(kind)}", text, self._line, rest)
        out.append(_execute((_is(place, undecided),), Call(helper)))
