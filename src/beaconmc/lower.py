"""Lowering: turning the checked tree of a project into the intermediate representation.

The names used here are fixed by `docs/output.md`:

- a function `name` in `src/<path>.bcon` becomes `<namespace>:<path>/<name>`
- an `on load` block becomes `<namespace>:_beacon/<path>/load-<n>`, and an
  `on tick` block `<namespace>:_beacon/<path>/tick-<n>`, where `<n>` counts
  the blocks of that kind in the file from 0
- an `on` block of a power `smoke` becomes
  `<namespace>:_beacon/<path>/smoke/on-<sub-power>`, as in `.../smoke/on-tick`
- a block inside one of those becomes
  `<namespace>:_beacon/<path>/<function or entry block>/<kind>-<n>`
- the load and tick tags run the entry blocks top to bottom within a file,
  then file by file in alphabetical order of path

**Values.** Every variable has a fixed score. An expression is worked out
straight into the place its value is wanted, and only gets a temporary score
when that would read a value that was already overwritten, or when a function
call could change it in between.

**Decimal numbers.** A `float` is the score of its number of thousandths
(`floats.py`). Adding, subtracting, comparing and the remainder are the same
commands as for an `int`. Multiplying and dividing are not: the plain product
of two such scores is a thousand times too big, and would not fit in a score
long before the answer stops fitting. `_scale` writes them so that the answer
is right whenever it fits.

**Vectors.** A `vec3` is three `float`s, each in a score of its own, named
after the vector with `.x`, `.y` or `.z` added. Nothing in the pack holds a
vector as one thing. `_split` takes a vector expression apart into three
expressions for numbers, and from there on each part is worked out, stored
and inserted the way a number is.

**Conditions.** A condition becomes the `if` and `unless` parts of one
`execute`, which needs all of them to hold. That is `&&`. Anything else
(`||`, or a right-hand side that calls a function and so must not run when
the left side already decided the answer) is worked out into a score first.

**Leaving.** `return`, `break` and `continue` leave the Minecraft function
they are in with Minecraft's `return` command. When that function is the
whole of what has to be left, nothing more is needed. Otherwise the statement
first sets a flag score, and every function on the way out tests the flag
after its call and leaves too. The last one sets the flag back to 0.

**Older versions.** Leaving and doing one more thing on the same line is
`return run`, which came with Minecraft 1.20.3. For a target without it,
lowering writes the two apart: the block, then `return` under the same test,
with the test stored first when the block could change what it reads; and
the flag that is set back is copied first, so that the copy can be tested.
A target without macro functions, which came with 1.20.2, cannot insert a
value from the game into a command. When the value stands in the words of
text that `tellraw`, `title` or `bossbar` shows, the text shows the score
that holds it instead (`scoretext.py`), and any other place stays a macro
line, which the target check reports. `lower` is given the target for
those, and reads the capability table.
"""

from __future__ import annotations

import json
import operator
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from beaconmc import checked, floats, maths, scoretext
from beaconmc.callgraph import has_call
from beaconmc.commandcheck import UNKNOWN, CommandChecker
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
    Random,
    RawCommand,
    ReadData,
    Return,
    ScoreCommand,
    ScoreCompare,
    ScoreMatches,
    ScoreText,
    Set,
    Slot,
    StoreCondition,
    StoreMacroArgument,
    StoreResult,
    Template,
    Test,
    operands,
    texts,
    variables_objective,
    walk,
)
from beaconmc.naming import VECTOR_PARTS
from beaconmc.origins import OriginsBuild
from beaconmc.originsfiles import has_command, resource_command, resource_operation
from beaconmc.syntax import EntryKind, Span, Type
from beaconmc.target import Target, feature

RESULT = Slot("return")
"""Where a function leaves its result."""
RESULT_PARTS = (Slot("return.x"), Slot("return.y"), Slot("return.z"))
"""Where a function leaves a result that is a `vec3`."""

DATA_PATHS = {
    "x": "Pos[0]",
    "y": "Pos[1]",
    "z": "Pos[2]",
    "yaw": "Rotation[0]",
    "pitch": "Rotation[1]",
    **{
        f"{name}.{part}": f"transformation.{name}[{index}]"
        for name in ("scale", "translation")
        for index, part in enumerate(VECTOR_PARTS)
    },
}
"""Where in the data of an entity Minecraft keeps each number of where it is,
how it is turned, and how a display entity is drawn."""

type _Three = tuple[checked.Expression, checked.Expression, checked.Expression]
"""The three numbers of a vector, each an expression for a `float`."""

SETUP_COMMENT = "Setup: runs first on load. It creates the objectives and the starting values."
TRACK_COMMENT = "Tracking: runs first every tick. It reads the per-entity values that track data."
RESTART_COMMENT = (
    "Restart: runs on load, after setup. It runs `on stop`, then `on start`, for each "
    "entity whose powers have started."
)
DIMENSION_COMMENT = (
    "Changed dimension: an advancement runs it as a player who changed dimension. It runs "
    "`on stop`, then `on start`, for each of the player's powers that has started."
)


def lower(
    namespace: str,
    program: checked.Program,
    origins: OriginsBuild | None = None,
    target: Target | None = None,
) -> Program:
    """Lower a whole project. `origins` is the build of Origins, with the module on.

    `target` is the version the pack is for, when it matters: without one,
    the pack is written for a version that has everything in the capability
    table that lowering can do without.
    """
    return_run = target is None or target.has(feature("return_run"))
    # Without a list of commands, nothing can be found in one: each value stays
    # a macro line, which the target check reports.
    text_reader = (
        CommandChecker(target)
        if target is not None and target.commands is not None and not target.has(feature("macros"))
        else None
    )
    functions: list[Function] = []
    entries: dict[EntryKind, list[FunctionId]] = {kind: [] for kind in EntryKind}
    built_ins: set[str] = set()
    for body in program.bodies:
        lowerer = _UnitLowerer(namespace, body.unit, origins, return_run, text_reader)
        made = lowerer.lower(body.block)
        functions += made
        built_ins |= lowerer.built_ins
        if body.unit.entry is not None:
            entries[body.unit.entry].append(made[0].id)
    # A maths function that takes a function of its own is in the pack once,
    # and only when something calls it.
    functions += [
        maths.function(namespace, name)
        if return_run
        else _without_return_run(maths.function(namespace, name))
        for name in maths.FUNCTIONS
        if name in built_ins
    ]

    json_files = [_json_file(file) for file in program.json_files]
    lives = _lives(program)
    if lives:
        # `on start` and `on stop` run again after `/reload`, and when a
        # player changes dimension, which no callback of Apoli says.
        restart = FunctionId(namespace, f"{GENERATED_FOLDER}/restart")
        dimension = FunctionId(namespace, f"{GENERATED_FOLDER}/changed_dimension")
        restarts = [_restart(namespace, power) for power in lives]
        functions += restarts
        functions.append(
            Function(
                restart,
                RESTART_COMMENT,
                tuple(
                    Execute(
                        (
                            Modifiers(
                                f"as @e[scores={{{life_objective(namespace, power)}=1}}] at @s"
                            ),
                        ),
                        Call(function.id),
                    )
                    for power, function in zip(lives, restarts, strict=True)
                ),
            )
        )
        functions.append(
            Function(
                dimension,
                DIMENSION_COMMENT,
                (
                    RawCommand(f"advancement revoke @s only {dimension}"),
                    *(
                        Execute(
                            (
                                _is(EntityScore("@s", life_objective(namespace, power)), 1),
                                Modifiers("at @s"),
                            ),
                            Call(function.id),
                        )
                        for power, function in zip(lives, restarts, strict=True)
                    ),
                ),
            )
        )
        entries[EntryKind.LOAD].insert(0, restart)
        json_files.append(
            JsonFile(
                "advancement",
                dimension.path,
                json.dumps(
                    {
                        "criteria": {"moved": {"trigger": "minecraft:changed_dimension"}},
                        "rewards": {"function": str(dimension)},
                    },
                    indent=2,
                ),
            )
        )

    track = _track(namespace, program)
    if track is not None:
        functions.insert(0, track)
    setup = _setup(namespace, program, functions)
    if setup is not None:
        functions.insert(0, setup)
    return Program(
        namespace=namespace,
        functions=tuple(functions),
        load=tuple(entries[EntryKind.LOAD]),
        tick=tuple(entries[EntryKind.TICK]),
        setup=None if setup is None else setup.id,
        track=None if track is None else track.id,
        json_files=tuple(json_files),
    )


def _without_return_run(function: Function) -> Function:
    """A built-in maths function for a version without `return run`.

    Each `execute if ... run return run <command>` in them becomes the
    command, then `return`, under the same test. That is the same only
    because none of those commands changes the score the test reads.
    """
    body: list[Instruction] = []
    for instruction in function.body:
        match instruction:
            case Execute(parts=parts, run=Return(run=Set() | Add() | Operation() as run)):
                tested = list(operands(Execute(parts, run)))
                assert all(isinstance(part, Condition) for part in parts)
                assert not any(_same_place(read, run.target) for read in tested)
                body += [Execute(parts, run), Execute(parts, Return(None))]
            case _:
                assert not any(
                    isinstance(inner, Return) and inner.run is not None
                    for inner in walk(instruction)
                )
                body.append(instruction)
    return Function(function.id, function.comment, tuple(body), function.span)


def _lives(program: checked.Program) -> list[checked.Power]:
    """The powers with `on start` or `on stop`."""
    return [
        power
        for power in program.powers
        if any(isinstance(item, checked.PowerEvent) and item.unit.life for item in power.items)
    ]


def life_objective(namespace: str, power: checked.Power) -> str:
    """The objective that is 1 for an entity whose power has started, and 0 once it stops."""
    return f"{namespace}.{power.module.dotted}.{power.name}-started"


def _restart(namespace: str, power: checked.Power) -> Function:
    """The function that runs a power's `on stop`, then its `on start`."""
    halves = {
        item.unit.life: item.unit
        for item in power.items
        if isinstance(item, checked.PowerEvent) and item.unit.life
    }
    return Function(
        FunctionId(namespace, f"{GENERATED_FOLDER}/{power.module.slashed}/{power.name}/restart"),
        str(
            Origin(
                power.module.source.name, power.span.line, f"the restart of `power {power.name}`"
            )
        ),
        (Call(unit_id(namespace, halves["stop"])), Call(unit_id(namespace, halves["start"]))),
    )


def _json_file(file: checked.JsonFile) -> JsonFile:
    if file.full is None:
        return JsonFile(
            file.folder,
            f"{file.module.slashed}/{file.name}",
            file.text,
            file.span,
            file.folder_span,
        )
    namespace, path = file.full.split(":", 1)
    return JsonFile(file.folder, path, file.text, file.span, file.folder_span, namespace)


def unit_id(namespace: str, unit: checked.Unit) -> FunctionId:
    """The Minecraft function a Beacon function, entry block or `on` block of a power becomes."""
    if not unit.made:
        return FunctionId(namespace, f"{unit.module.slashed}/{unit.name}")
    return FunctionId(namespace, f"{GENERATED_FOLDER}/{unit.module.slashed}/{unit.name}")


def piece_id(namespace: str, unit: checked.Unit, number: int) -> FunctionId:
    """The function of a run of code of an `on` block of a power, numbered as
    `checked.code_runs` numbers it: the unit's own for the first, and the same
    name with `-2`, `-3` and so on for the runs after it."""
    function = unit_id(namespace, unit)
    return function if number == 0 else FunctionId(namespace, f"{function.path}-{number + 1}")


def variable_slot(variable: checked.Variable) -> Slot:
    """The score that holds a variable."""
    if variable.owner is None:
        return Slot(f"{variable.module.dotted}:{variable.name}")
    return Slot(f"{variable.module.dotted}:{variable.owner}.{variable.name}")


def _joined_text(*parts: checked.MinecraftText) -> checked.MinecraftText:
    """Pieces of text for Minecraft, one after the other."""
    joined: list[str | checked.Expression] = []
    for part in parts:
        for piece in (part,) if isinstance(part, str) else part.parts:
            if isinstance(piece, str) and joined and isinstance(joined[-1], str):
                joined[-1] += piece
            elif piece != "":
                joined.append(piece)
    if all(isinstance(piece, str) for piece in joined):
        return "".join(piece for piece in joined if isinstance(piece, str))
    return checked.Template(tuple(joined))


def entity_objective(namespace: str, value: checked.EntityValue) -> str:
    """The objective that holds a per-entity value."""
    return value.objective(namespace)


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
    # A `vec3` is three numbers, each with an objective or a score of its own.
    body += [
        AddObjective(entity_objective(namespace, part), value.criterion or "dummy")
        for value in program.entity_values
        if value.resource is None  # a resource is kept by the mod, not in a score
        for part in (checked.value_parts(value) if value.type is Type.VEC3 else (value,))
    ]
    body += [AddObjective(life_objective(namespace, power), "dummy") for power in _lives(program)]
    constants = {operand.value for operand in used if isinstance(operand, Constant)}
    body += [DefineConstant(value) for value in sorted(constants)]
    scores = [
        part
        for variable in program.variables
        for part in (
            checked.variable_parts(variable) if variable.type is Type.VEC3 else (variable,)
        )
    ]
    body += [
        Set(variable_slot(variable), variable.start)
        for variable in scores
        if isinstance(variable.start, int)
    ]
    # Adding 0 creates the score the first time and leaves it alone afterwards.
    body += [Add(variable_slot(variable), 0) for variable in scores if variable.start is None]
    if not body:
        return None
    setup_id = FunctionId(namespace, f"{GENERATED_FOLDER}/setup")
    return Function(setup_id, SETUP_COMMENT, tuple(body))


def _track(namespace: str, program: checked.Program) -> Function | None:
    """The function that reads every per-entity value that tracks data, or `None`.

    Each value, and each part of a `vec3`, is one line: every entity the
    selector finds stores the number at the path into its own score. A
    `float` is read times 1000, rounded down. An `int` or a `bool` is read
    with no scale, so Minecraft rounds a number down and gives the length of
    a list or of text.
    """
    body: list[Instruction] = []
    for value in program.entity_values:
        if value.data is None:
            continue
        for part in checked.value_parts(value) if value.type is Type.VEC3 else (value,):
            data = part.data
            assert data is not None
            scale = floats.SCALE if part.type is Type.FLOAT else None
            score = EntityScore("@s", entity_objective(namespace, part))
            read = ReadData(score, "@s", data.path, scale)
            body.append(Execute((Modifiers(f"as {data.selector}"),), read))
    if not body:
        return None
    track_id = FunctionId(namespace, f"{GENERATED_FOLDER}/track")
    return Function(track_id, TRACK_COMMENT, tuple(body))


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
        case checked.Assign() | checked.CallStatement() | checked.Command() | checked.ActionLine():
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


def _line(span: Span) -> str:
    """The first line of what the source has at `span`, for a comment in the pack."""
    return span.file.text[span.start : span.end].splitlines()[0].strip()


def _text_parts(text: checked.MinecraftText) -> tuple[str | checked.Expression, ...]:
    """Text for Minecraft as the parts of a command: plain text, or text and values."""
    return (text,) if isinstance(text, str) else text.parts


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


def _takes_steps(operation: str, value: checked.Expression) -> bool:
    """Whether `<operation> value` is more than one scoreboard operation.

    That is multiplying or dividing a `float` by a `float` that is not known
    to be a whole number, or one of the few fixed numbers that come to a
    single sum.
    """
    return (
        operation in ("*=", "/=")
        and checked.type_of(value) is Type.FLOAT
        and checked.one_step(operation[0], value) is None
    )


def _in_one_step(operation: str, value: checked.Expression) -> tuple[str, checked.Expression]:
    """`<operation> value` as the one scoreboard operation that does it.

    Multiplying or dividing a `float` becomes the sum on whole numbers that
    gives the same answer. Everything else is one operation as it stands.
    """
    if operation in ("*=", "/=") and checked.type_of(value) is Type.FLOAT:
        step = checked.one_step(operation[0], value)
        assert step is not None, "this takes more than one operation"
        return step[0] + "=", step[1]
    return operation, value


def _is_short_factor(value: checked.Expression) -> bool:
    """Whether multiplying a `float` by this value has a form shorter than the general one."""
    return isinstance(value, checked.Literal) or checked.whole(value) is not None


@dataclass(frozen=True)
class _Argument:
    """A value that a macro line inserts, ready to be stored for the call."""

    source: Operand
    decimal: bool
    """Whether it is a `float`, which is inserted as a decimal number."""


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

    def __init__(
        self,
        namespace: str,
        unit: checked.Unit,
        origins: OriginsBuild | None = None,
        return_run: bool = True,
        text_reader: CommandChecker | None = None,
    ) -> None:
        self._namespace = namespace
        self._unit = unit
        self._origins = origins
        self._return_run = return_run
        """Whether the target has `return run`."""
        self._text_reader = text_reader
        """For a target without macro functions: what finds the text in a command."""
        self._file = unit.module.source.name
        self._holder = f"{unit.module.dotted}:{unit.name}"
        self._folder = f"{GENERATED_FOLDER}/{unit.module.slashed}/{unit.name}"
        self._counts: dict[str, int] = {}
        self._made: list[Function] = []
        self._line = unit.span.line  # the line of the statement being lowered
        self.built_ins: set[str] = set()
        """The maths functions with a function of their own that this unit calls."""

    def lower(self, block: checked.Block) -> list[Function]:
        """The function for the unit itself, then every function made for its blocks.

        An `on` block of a power with action lines is a function for each run of
        code between them, which the power's file runs with the actions.
        """
        unit = self._unit
        functions: list[Function] = []
        after: checked.ActionLine | None = None
        for run in checked.code_runs(block):
            if isinstance(run, checked.ActionLine):
                after = run
                continue
            number, statements = run
            frame = _Frame([], _NOTHING)
            if unit.life is not None:
                frame.out += self._life_test(unit.life)
            self._block(statements, frame)
            comment = (
                Origin(self._file, unit.span.line, unit.header)
                if after is None
                else Origin(self._file, after.span.line, f"the code after `origins {after.name}`")
            )
            functions.append(
                Function(
                    piece_id(self._namespace, unit, number),
                    str(comment),
                    tuple(self._trimmed(frame.out)),
                    unit.span,
                )
            )
        return [*functions, *self._made]

    def _life_test(self, half: str) -> list[Instruction]:
        """The lines that start `on start` or `on stop`: leave when the power has
        already started or stopped, and mark that it now has."""
        power = self._unit.name.rpartition("/")[0]
        score = EntityScore("@s", f"{self._namespace}.{self._unit.module.dotted}.{power}-started")
        started = half == "start"
        return [
            Execute((Condition(not started, ScoreMatches(score, 1, 1)),), Return(None)),
            Set(score, 1 if started else 0),
        ]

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

    @staticmethod
    def _copy_of(flag: Slot) -> Slot:
        """Where a flag is copied while it is set back, for a version without `return run`."""
        return Slot(f"{flag.name}-was")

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
                if value is not None and self._unit.answers:
                    # The test of a `when`: 1 to the command that runs it when
                    # the test holds, and 0, from leaving, when it does not.
                    tests = self._conditions(value, out)
                    if tests is not None:
                        out.append(_execute(tests, Return(None, 1)))
                elif value is not None and checked.type_of(value) is Type.VEC3:
                    self._return_vector(value, out)
                elif value is not None:
                    self._into(value, RESULT, out)
                self._leave(_Leave.RETURN, frame)
            case checked.ActionLine():
                # Left to the power's file, which runs it between the code above
                # it and the code below it. `lower` cut the block there.
                raise AssertionError("an action line inside a run of code")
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
        if leave in frame.flagged:
            frame.out.append(Execute((_is(flag, 1),), Return(None)))
        elif self._return_run:
            frame.out.append(Execute((_is(flag, 1),), Return(Set(flag, 0))))
        else:
            # Without `return run` the flag is set back first, so the test
            # reads a copy of it.
            copy = self._copy_of(flag)
            frame.out += [
                Operation(copy, "=", flag),
                Set(flag, 0),
                Execute((_is(copy, 1),), Return(None)),
            ]

    def _checks(self, leaves: frozenset[_Leave], frame: _Frame) -> None:
        for leave in _Leave:
            if leave in leaves:
                self._check(leave, frame)

    def _trimmed(self, body: Sequence[Instruction]) -> list[Instruction]:
        """A finished function without what does nothing at its end.

        Leaving at the end is what happens anyway. A test of a flag that only
        leaves goes, and one that also sets the flag back becomes just that,
        also when it is written without `return run`.
        The test of a `when` keeps its last `return 0`, which the command that
        runs it is given.
        """
        if self._unit.answers:
            return list(body)
        flags = {self._flag(leave) for leave in _Leave}
        kept = list(body)
        resets: list[Instruction] = []
        while kept:
            match kept[-1]:
                case Return(run=None, value=0):
                    pass
                case Execute(parts=parts, run=Return(run=None, value=0)) if all(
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
                case Set(target=Slot() as flag, value=0) as reset if (
                    flag in flags
                    and len(kept) > 1
                    and kept[-2] == Operation(self._copy_of(flag), "=", flag)
                ):
                    # The copy is only read by the test that went before.
                    resets.insert(0, reset)
                    kept.pop()
                case _:
                    break
            kept.pop()
        return kept + resets

    def _assign(self, statement: checked.Assign, out: list[Instruction]) -> None:
        value = statement.value
        target = statement.target
        match target:
            case checked.PoseTarget():
                self._assign_pose(statement, target, out)
                return
            case checked.VariableTarget(variable=variable):
                if variable.type is Type.VEC3:
                    self._assign_vector(statement, out)
                    return
                place: Location = variable_slot(variable)
                single = True
            case checked.EntityTarget(selector=selector, value=entity_value, single=single):
                if entity_value.resource is not None:
                    self._assign_resource(statement, target, out)
                    return
                if entity_value.type is Type.VEC3:
                    self._assign_vector(statement, out)
                    return
                if isinstance(selector, checked.Template):
                    self._assign_through_macro(statement, target, selector, out)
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
        if operator != "=" and target.single and (has_call(value) or _takes_steps(operator, value)):
            # The old value is read before the call, as the source says. A sum
            # of more than one operation is done on a copy as well, because
            # only one line can use the selector.
            temp = self._temp()
            out.append(Set(temp, 0))
            self._run_macro("selector", ready, Operation(temp, "=", place), out)
            self._apply(temp, operator, value, out)
            last = Operation(place, "=", temp)
        elif operator != "=" and isinstance(_in_one_step(operator, value)[1], checked.Literal):
            last = self._applied(place, operator, value, out)
        else:
            if operator != "=":
                operator, value = _in_one_step(operator, value)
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

    def _assign_resource(
        self, statement: checked.Assign, target: checked.EntityTarget, out: list[Instruction]
    ) -> None:
        """Store into a resource of the Origins module.

        `/resource` changes one entity, so a selector that can find more runs
        it `as` each, with the value worked out once before. A whole number is
        written into the command, and anything else is put in with
        `resource operation` from a score.
        """
        assert self._origins is not None, "the module is on when a resource is built"
        operator = statement.operator
        value = statement.value
        entity = "@s" if not target.single else target.selector
        command: checked.MinecraftText
        after = ""
        source: Operand | None = None
        if (
            isinstance(value, checked.Literal)
            and operator in ("=", "+=", "-=")
            and not (operator == "-=" and value.value == INT_MIN)
        ):
            number = -value.value if operator == "-=" else value.value
            verb = "set" if operator == "=" else "change"
            command = resource_command(
                self._origins, self._namespace, verb, target.value, entity, number
            )
        else:
            source = self._operand(value, out, stable=not target.single)
            command, after = resource_operation(
                self._origins, self._namespace, target.value, entity, operator
            )
        if not target.single:
            command = _joined_text("execute as ", target.selector, " run ", command)
        if isinstance(command, checked.Template):
            if (
                isinstance(source, EntityScore)
                and isinstance(source.selector, str)
                and "$(" in source.selector
            ):
                # Minecraft would try to fill in a `$(` in the other selector.
                source = self._copy(source, out)
            filled, ready = self._prepare(command, out)
            line: Instruction = (
                MacroCommand(filled.parts)
                if source is None
                else ScoreCommand(filled, source, after)
            )
            self._run_macro("selector", ready, line, out)
        elif source is None:
            out.append(RawCommand(command))
        else:
            out.append(ScoreCommand(command, source, after))

    # --- vectors -------------------------------------------------------------

    def _held(self, type_: Type = Type.FLOAT) -> checked.Variable:
        """A new temporary value of this unit, as a variable that expressions can read."""
        return checked.Variable(
            f"tmp-{self._number('tmp')}", type_, self._unit.module, self._unit.name
        )

    def _kept(self, expression: checked.Expression, out: list[Instruction]) -> checked.Expression:
        """An expression that is worked out now and read later, whatever is stored in between."""
        if isinstance(expression, checked.Literal):
            return expression
        held = self._held(checked.type_of(expression))
        self._into(expression, variable_slot(held), out)
        return checked.VariableRead(held)

    def _stable(self, parts: _Three, out: list[Instruction]) -> _Three:
        """The three numbers of a vector, worked out now when a function call could change them."""
        x, y, z = (self._twice(part, out, changes=True) for part in parts)
        return x, y, z

    def _factor(
        self, number: checked.Expression, out: list[Instruction], *, changes: bool
    ) -> checked.Expression:
        """A number that each part of a vector is multiplied or divided by, worked out once.

        A whole number stays one, because multiplying by it is one command.
        """
        inner = checked.whole(number)
        if inner is not None and not isinstance(number, checked.Literal):
            return checked.ToFloat(self._twice(inner, out, changes=changes))
        return self._twice(number, out, changes=changes)

    def _split(self, expression: checked.Expression, out: list[Instruction]) -> _Three:
        """The three numbers of a vector, as expressions that are worked out where they are used.

        Whoever asks uses them in order, `x` then `y` then `z`, each once,
        and works nothing else out in between. What that cannot keep right
        is written to `out` here: a function that is called gives all three
        at once, a value that several parts use is worked out once, and one
        side of a sum is worked out before the other when either calls a
        function, as the source has them.
        """
        match expression:
            case checked.Vector(
                x=checked.Pose(selector=checked.Template() as selector, what=first_part),
                y=checked.Pose(selector=second, what=second_part),
                z=checked.Pose(selector=third, what=third_part),
            ) if selector is second and selector is third:
                # `@e[...].position` with values from the game in the selector.
                fixed = self._fixed_text(selector, out)
                return (
                    checked.Pose(fixed, first_part),
                    checked.Pose(fixed, second_part),
                    checked.Pose(fixed, third_part),
                )
            case checked.Vector(x=x, y=y, z=z):
                return x, y, z
            case checked.VariableRead(variable=variable):
                x, y, z = (checked.VariableRead(part) for part in checked.variable_parts(variable))
                return x, y, z
            case checked.EntityRead(selector=selector, value=value):
                if isinstance(selector, checked.Template):
                    selector = self._fixed_text(selector, out)
                x, y, z = (
                    checked.EntityRead(selector, part) for part in checked.value_parts(value)
                )
                return x, y, z
            case checked.CallValue() | checked.Maths(name="normalize"):
                results = self._direct(expression, out)
                assert results is not None
                return self._taken(results, out)
            case checked.Negate(operand=operand):
                x, y, z = self._split(operand, out)
                return checked.Negate(x), checked.Negate(y), checked.Negate(z)
            case checked.Arithmetic(operator=operator, left=left, right=right):
                first = self._split(left, out)
                if has_call(left) or has_call(right):
                    first = self._stable(first, out)
                second = self._split(right, out)
                x, y, z = (
                    checked.Arithmetic(operator, one, other)
                    for one, other in zip(first, second, strict=True)
                )
                return x, y, z
            case checked.Scaled(
                operator=operator, vector=vector, number=number, number_first=number_first
            ):
                if number_first:
                    factor = self._factor(number, out, changes=has_call(vector))
                    parts = self._split(vector, out)
                else:
                    parts = self._split(vector, out)
                    if has_call(vector) or has_call(number):
                        parts = self._stable(parts, out)
                    factor = self._factor(number, out, changes=False)
                x, y, z = (checked.Arithmetic(operator, part, factor) for part in parts)
                return x, y, z
            case checked.Maths(name="cross", arguments=(left, right)):
                # Each part of both vectors is in the answer twice.
                calls = has_call(left) or has_call(right)
                a = [self._twice(part, out, changes=calls) for part in self._split(left, out)]
                b = [self._twice(part, out, changes=False) for part in self._split(right, out)]

                def part(first: int, second: int) -> checked.Expression:
                    return checked.Arithmetic(
                        "-",
                        checked.Arithmetic("*", a[first], b[second]),
                        checked.Arithmetic("*", a[second], b[first]),
                    )

                return part(1, 2), part(2, 0), part(0, 1)
            case checked.Maths(name="lerp", arguments=(start, end, share)):
                calls = has_call(start) or has_call(end) or has_call(share)
                first = self._split(start, out)
                if calls:
                    first = self._stable(first, out)
                second = self._split(end, out)
                if calls:
                    second = self._stable(second, out)
                factor = self._factor(share, out, changes=False)
                x, y, z = (
                    checked.Maths("lerp", (one, other, factor), Type.FLOAT)
                    for one, other in zip(first, second, strict=True)
                )
                return x, y, z
            case checked.Direction(selector=selector):
                return self._direction(selector, (0, 1, 2), out)
            case _:
                raise AssertionError(f"{expression} is not a vector")

    def _taken(self, results: tuple[Slot, Slot, Slot], out: list[Instruction]) -> _Three:
        """Copy an answer out of scores that are shared, so that it can be read later."""
        held = [self._held() for _ in results]
        out += [
            Operation(variable_slot(variable), "=", result)
            for variable, result in zip(held, results, strict=True)
        ]
        x, y, z = (checked.VariableRead(variable) for variable in held)
        return x, y, z

    def _direction(
        self, selector: checked.MinecraftText, wanted: Sequence[int], out: list[Instruction]
    ) -> _Three:
        """The direction an entity looks in, as a vector of length 1.

        Minecraft keeps two angles. `yaw` is 0 towards the south and grows
        towards the west, and `pitch` is 0 level and grows downwards. So

            x = -sin(yaw) * cos(pitch)
            y = -sin(pitch)
            z = cos(yaw) * cos(pitch)

        A sine or cosine is a score from -1000 to 1000, so the product of
        two fits in a score. It is divided by 1000 after 500 is added, which
        rounds to the nearest thousandth.

        `wanted` says which of the three parts are needed: 0, 1 and 2 are
        `x`, `y` and `z`. The others are not worked out and come back as 0.
        """
        if isinstance(selector, checked.Template):
            selector = self._fixed_text(selector, out)
        level = 0 in wanted or 2 in wanted
        angles: dict[str, Slot] = {}
        for angle, needed in (("yaw", level), ("pitch", True)):
            if needed:
                angles[angle] = self._temp()
                self._pose(selector, angle, angles[angle], out)

        def wave(name: str, angle: str) -> checked.Variable:
            built_in = maths.FUNCTIONS[name]
            held = self._held()
            out.append(Operation(built_in.parameters[0], "=", angles[angle]))
            out.append(Call(maths.function_id(self._namespace, name)))
            out.append(Operation(variable_slot(held), "=", built_in.result))
            self.built_ins.add(name)
            return held

        zero = checked.Literal(0, Type.FLOAT)
        parts: list[checked.Expression] = [zero, zero, zero]
        along = variable_slot(wave("cos", "pitch")) if level else None
        for index, name, sign in ((0, "sin", -1), (2, "cos", 1)):
            if index in wanted and along is not None:
                held = wave(name, "yaw")
                place = variable_slot(held)
                out.append(Operation(place, "*=", along))
                out.append(Add(place, sign * (floats.SCALE // 2)))
                out.append(Operation(place, "/=", Constant(sign * floats.SCALE)))
                parts[index] = checked.VariableRead(held)
        if 1 in wanted:
            held = wave("sin", "pitch")
            out.append(Operation(variable_slot(held), "*=", Constant(-1)))
            parts[1] = checked.VariableRead(held)
        x, y, z = parts
        return x, y, z

    def _pose(
        self, selector: checked.MinecraftText, what: str, place: Location, out: list[Instruction]
    ) -> None:
        """Read one number of where an entity is or how it is turned into `place`.

        Minecraft keeps these as decimal numbers in the data of the entity.
        `data get` gives one of them times 1000, rounded down, which is the
        score of a `float`.
        """
        path = DATA_PATHS[what]
        if isinstance(selector, str):
            out.append(ReadData(place, selector, path, floats.SCALE))
            return
        # A selector with values from the game in it can only stand on a
        # macro line. That line must not have another selector on it, in
        # which Minecraft would try to fill in a `$(`.
        filled, ready = self._prepare(selector, out)
        target = place if isinstance(place, Slot) else self._temp()
        self._run_macro("selector", ready, ReadData(target, filled, path, floats.SCALE), out)
        if target != place:
            out.append(Operation(place, "=", target))

    def _helper(
        self, name: str, arguments: Sequence[checked.Expression], out: list[Instruction]
    ) -> maths.BuiltIn:
        """Call a maths function that has a function of its own in the pack.

        The function has scores of its own for its arguments. Each argument
        is worked out before any of them is filled in, so an argument can
        use the same function. The result says where the answer is.
        """
        built_in = maths.FUNCTIONS[name]
        ready = [
            self._operand(
                argument,
                out,
                stable=any(has_call(later) for later in arguments[index + 1 :]),
            )
            for index, argument in enumerate(arguments)
        ]
        out += [
            _store(parameter, operand)
            for parameter, operand in zip(built_in.parameters, ready, strict=True)
        ]
        out.append(Call(maths.function_id(self._namespace, name)))
        self.built_ins.add(name)
        return built_in

    def _direct(
        self, expression: checked.Expression, out: list[Instruction]
    ) -> tuple[Slot, Slot, Slot] | None:
        """Run what gives a vector all at once, and say where its three numbers are.

        That is a function of the program, or `normalize`. The scores are
        shared: they hold the answer only until the next call. `None` means
        the expression is not one of these.
        """
        match expression:
            case checked.CallValue(unit=unit, arguments=arguments):
                self._call(unit, arguments, out)
                return RESULT_PARTS
            case checked.Maths(name="normalize", arguments=(vector,)):
                x, y, z = self._helper("normalize", self._split(vector, out), out).results
                return x, y, z
            case _:
                return None

    def _return_vector(self, value: checked.Expression, out: list[Instruction]) -> None:
        """Leave a `vec3` in the three scores of the result."""
        results = self._direct(value, out)
        if results is not None:
            out += [
                Operation(place, "=", result)
                for place, result in zip(RESULT_PARTS, results, strict=True)
                if place != result
            ]
            return
        parts = self._split(value, out)
        if not any(has_call(part) for part in parts):
            for place, part in zip(RESULT_PARTS, parts, strict=True):
                self._into(part, place, out)
            return
        # A function that is called leaves its own result in these scores,
        # so all three numbers are worked out before the first is stored.
        ready = [
            self._operand(part, out, stable=any(has_call(later) for later in parts[index + 1 :]))
            for index, part in enumerate(parts)
        ]
        out += [_store(place, operand) for place, operand in zip(RESULT_PARTS, ready, strict=True)]

    def _assign_vector(self, statement: checked.Assign, out: list[Instruction]) -> None:
        """Store into a `vec3`: each of its three scores is stored into as a number is.

        The parts are stored one after the other. So when a later part of
        the value reads a part that was stored before it, as in
        `v = vec3(v.y, v.x, 0.0)`, or calls a function that could, all three
        are worked out first.
        """
        operator, value = statement.operator, statement.value
        targets: list[checked.VariableTarget | checked.EntityTarget]
        places: list[Location]
        on_macro_line = False
        match statement.target:
            case checked.VariableTarget(variable=variable):
                variables = checked.variable_parts(variable)
                targets = [checked.VariableTarget(part) for part in variables]
                places = [variable_slot(part) for part in variables]
            case checked.EntityTarget(selector=selector, value=entity_value, single=single):
                if isinstance(selector, checked.Template):
                    on_macro_line = True
                    selector = self._fixed_text(selector, out)
                values = checked.value_parts(entity_value)
                targets = [checked.EntityTarget(selector, part, single) for part in values]
                # With values from the game in the selector, which entities
                # it finds is not known here. For what follows only the
                # objective matters.
                name = selector if isinstance(selector, str) else "@s"
                places = [EntityScore(name, self._objective(part)) for part in values]
            case checked.PoseTarget():
                raise AssertionError("where an entity is, is stored with `tp`")

        numbers: _Three
        if operator in ("*=", "/="):
            # Every part is multiplied or divided by the same number, which
            # is worked out once, and before the first part changes.
            if any(self._reads(value, place) for place in places):
                factor = self._kept(value, out)
            else:
                factor = self._factor(value, out, changes=False)
            numbers = (factor, factor, factor)
        else:
            results = self._direct(value, out) if operator == "=" else None
            if results is not None and not on_macro_line:
                out += [
                    Operation(place, "=", result)
                    for place, result in zip(places, results, strict=True)
                ]
                return
            numbers = self._split(value, out) if results is None else self._taken(results, out)
            calls = any(has_call(part) for part in numbers)
            if (calls and not all(self._is_private(place) for place in places)) or any(
                self._reads(numbers[later], places[earlier])
                for earlier in range(3)
                for later in range(earlier + 1, 3)
            ):
                x, y, z = (self._kept(part, out) for part in numbers)
                numbers = (x, y, z)
        for target, number in zip(targets, numbers, strict=True):
            self._assign(checked.Assign(target, operator, number, statement.span), out)

    def _assign_pose(
        self, statement: checked.Assign, target: checked.PoseTarget, out: list[Instruction]
    ) -> None:
        """Move or turn the entities a selector picks, which Minecraft does with `tp`.

        Every number is written after a `~`, which makes it a distance from
        where the command runs. For `+=` the command runs at the entity. For
        `=` it runs where the part that is stored is 0, so the distance is
        the place itself. A number without a `~` would do for `=`, but
        Minecraft reads a whole `x` or `z` written that way as the middle of
        the block, half a block off, and writes a number from the game as a
        whole number whenever it is one.

        The two angles are not places, and Minecraft takes them as they are
        written. A `~` before one makes it a turn from the way the entity
        is turned now.

        A direction is a place to look at, `facing`, written after a `~`
        too, so that it is a distance from the entity's feet, which is
        where Minecraft looks from.

        Each entity is moved from where it is, in its own dimension: `at @s`.
        """
        selector, what = target.selector, target.what
        if what.startswith(("scale", "translation")):
            self._assign_shape(statement, target, out)
            return
        relative = statement.operator == "+="
        value = statement.value
        origin = ""
        numbers: list[str | checked.Expression]
        if what == "direction":
            x, y, z = self._split(value, out)
            numbers = ["~ ~ ~ facing ~", x, " ~", y, " ~", z]
        elif what == "position":
            x, y, z = self._split(value, out)
            numbers = ["~", x, " ~", y, " ~", z]
            origin = "0.0 0.0 0.0"
        elif what in VECTOR_PARTS:
            index = VECTOR_PARTS.index(what)
            numbers = []
            zeros: list[str] = []
            for position in range(3):
                numbers.append(" ~" if position else "~")
                zeros.append("~")
                if position == index:
                    numbers.append(value)
                    zeros[-1] = "0.0"
            origin = " ".join(zeros)
        elif what == "yaw":
            numbers = ["~ ~ ~ ", "~" if relative else "", value, " ~"]
        else:
            numbers = ["~ ~ ~ ~ ", "~" if relative else "", value]

        parts: list[str | checked.Expression] = ["execute "]
        if selector != "@s":
            parts += ["as ", *_text_parts(selector), " "]
        parts.append("at @s ")
        if origin and not relative:
            parts.append(f"positioned {origin} ")
        parts += ["run tp @s ", *numbers]
        span = statement.span
        self._command(checked.Command(tuple(parts), span), out, f"the `tp` for `{_line(span)}`")

    def _assign_shape(
        self, statement: checked.Assign, target: checked.PoseTarget, out: list[Instruction]
    ) -> None:
        """Change the size or the offset of the display entities a selector picks.

        Minecraft keeps both in the entity's `transformation`, each as a list
        of three decimal numbers with an `f` after each. `data merge` changes
        the list and keeps the rest. `start_interpolation:0` makes the
        entity glide to its new shape from this tick on, over its
        `interpolation_duration`: without it, a change made after the last
        glide has ended shows at once. One part of the list is stored with
        `data modify`, which cannot set `start_interpolation` on the same
        line, so that takes a second line.
        """
        selector, (name, _, part) = target.selector, target.what.partition(".")
        span = statement.span
        if isinstance(selector, checked.Template) and part:
            # Both lines find the entities.
            selector = self._fixed_text(selector, out)
        start = ["execute as ", *_text_parts(selector), " run "] if selector != "@s" else []
        lines: list[list[str | checked.Expression]] = []
        if part:
            index = VECTOR_PARTS.index(part)
            path = f"transformation.{name}[{index}]"
            lines.append([f"data modify entity @s {path} set value ", statement.value, "f"])
            lines.append(["data modify entity @s start_interpolation set value 0"])
        else:
            x, y, z = self._split(statement.value, out)
            lines.append(
                [
                    f"data merge entity @s {{transformation:{{{name}:[",
                    *(x, "f,", y, "f,", z, "f"),
                    "]},start_interpolation:0}",
                ]
            )
        for line in lines:
            command = checked.Command((*start, *line), span)
            self._command(command, out, f"the `data` command for `{_line(span)}`")

    # --- values from the game in text for Minecraft ---------------------------

    def _fill(
        self,
        parts: Sequence[str | checked.Expression],
        out: list[Instruction],
        *,
        stable: bool = False,
    ) -> tuple[tuple[str | int, ...], list[_Argument]]:
        """Work out the values that text for Minecraft inserts, in order.

        The result is the text with the number of a macro argument where
        each value from the game goes, and where each of those values can
        be read. A number that is known is written into the text. A vector
        becomes its three numbers with a space between them.

        A value is kept where a function call in a later value cannot change
        it. With `stable`, that holds for every one of them.
        """
        pieces: list[str | int] = []
        ready: list[_Argument] = []

        def write(text: str) -> None:
            if pieces and isinstance(pieces[-1], str):
                pieces[-1] += text
            else:
                pieces.append(text)

        def insert(value: checked.Expression, keep: bool) -> None:
            if isinstance(value, checked.Literal):
                write(checked.pasted(value))
                return
            pieces.append(len(ready))
            decimal = checked.type_of(value) is Type.FLOAT
            ready.append(_Argument(self._operand(value, out, stable=keep), decimal))

        for index, part in enumerate(parts):
            if isinstance(part, str):
                write(part)
                continue
            keep = stable or any(
                not isinstance(later, str) and has_call(later) for later in parts[index + 1 :]
            )
            if checked.type_of(part) is not Type.VEC3:
                insert(part, keep)
                continue
            numbers = self._split(part, out)
            for position, number in enumerate(numbers):
                if position:
                    write(" ")
                insert(number, keep or any(has_call(later) for later in numbers[position + 1 :]))
        return tuple(pieces), ready

    def _prepare(
        self, template: checked.Template, out: list[Instruction], *, stable: bool = False
    ) -> tuple[Template, list[_Argument]]:
        """Work out the values that text for Minecraft inserts.

        The result is the text with the number of a macro argument where
        each value goes, and where each of those values can be read.
        """
        pieces, ready = self._fill(template.parts, out, stable=stable)
        return Template(pieces), ready

    def _fixed_text(self, template: checked.Template, out: list[Instruction]) -> checked.Template:
        """The same text, with the values it inserts worked out now.

        This is for text that several lines use, such as the selector of a
        vector that is read as three scores. Each line would work the
        values out again, which runs a function they call once for each.
        """
        parts: list[str | checked.Expression] = []
        for part in template.parts:
            if isinstance(part, str):
                parts.append(part)
            elif checked.type_of(part) is Type.VEC3:
                x, y, z = self._stable(self._split(part, out), out)
                parts.append(checked.Vector(x, y, z))
            else:
                parts.append(self._twice(part, out, changes=True))
        return checked.Template(tuple(parts))

    def _run_macro(
        self,
        what: str,
        ready: Sequence[_Argument],
        instruction: Instruction,
        out: list[Instruction],
    ) -> None:
        """Run an instruction that has values inserted into its text.

        Minecraft only fills in values on a line of a function that is called
        with them. So the values are stored, and the instruction becomes the
        one line of a function of its own. `what` says in the function's
        first line what was written with values in it. A line that Beacon
        made up, such as a `tp`, is described in full with "the" in front.
        """
        out += [
            StoreMacroArgument(index, argument.source, argument.decimal)
            for index, argument in enumerate(ready)
        ]
        name = f"macro-{self._number('macro')}"
        text = what if what.startswith("the ") else f"{what} with inserted values"
        out.append(MacroCall(self._add(name, text, self._line, [instruction])))

    def _entity(self, read: checked.EntityRead, out: list[Instruction]) -> Location:
        """Where a per-entity value can be read.

        A selector with values from the game in it can only stand on a macro
        line. That line copies the score into a temporary one, which starts
        at 0, the value an entity without a score reads as.
        """
        if read.value.resource is not None:
            answer = self._temp()
            self._read_resource(read, answer, out)
            return answer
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

    def _read_resource(
        self, read: checked.EntityRead, place: Location, out: list[Instruction]
    ) -> None:
        """Store a resource in a place. The Origins mod keeps it, and gives it back to
        a command."""
        assert self._origins is not None, "the module is on when a resource is built"
        command = resource_command(self._origins, self._namespace, "get", read.value, read.selector)
        if isinstance(command, str):
            out.append(StoreResult(place, command))
        else:
            filled, ready = self._prepare(command, out)
            self._run_macro("selector", ready, StoreResult(place, filled), out)

    def _text_reads(self, text: checked.MinecraftText, place: Location) -> bool:
        """Whether working out the values that text for Minecraft inserts reads a place."""
        return isinstance(text, checked.Template) and any(
            not isinstance(part, str) and self._reads(part, place) for part in text.parts
        )

    def _command(
        self, statement: checked.Command, out: list[Instruction], what: str = "command"
    ) -> None:
        pieces, ready = self._fill(statement.parts, out)
        if not ready:
            out.append(RawCommand("".join(str(piece) for piece in pieces)))
            return
        if self._text_reader is not None:
            text = "".join(UNKNOWN if isinstance(piece, int) else piece for piece in pieces)
            shown = scoretext.shown(self._text_reader, text)
            if not isinstance(shown, scoretext.Refused) and not any(
                argument.decimal for argument in ready
            ):
                slots = [self._slot_of(argument.source, out) for argument in ready]
                parts = (part if isinstance(part, str) else slots[part] for part in shown)
                out.append(ScoreText(tuple(parts)))
                return
        self._run_macro(what, ready, MacroCommand(pieces), out)

    def _slot_of(self, operand: Operand, out: list[Instruction]) -> Slot:
        """A fixed score that holds what an operand does, which text can show.

        The score of an entity is copied, so that one that has none, or an
        entity that is not there, shows 0, as a macro line would.
        """
        match operand:
            case Slot():
                return operand
            case EntityScore():
                temp = self._temp()
                out += [Set(temp, 0), Operation(temp, "=", operand)]
                return temp
            case Constant(value):
                temp = self._temp()
                out.append(Set(temp, value))
                return temp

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
        then = statement.then
        self._branch(then, [_is(flag, 1)], f"if-{number}", statement.header, line, frame, True)
        else_line = line if statement.else_span is None else statement.else_span.line
        self._branch(
            statement.otherwise, [_is(flag, 0)], f"else-{number}", "else", else_line, frame, True
        )

    def _branch(
        self,
        block: checked.Block,
        conditions: Sequence[Condition],
        name: str,
        text: str,
        line: int,
        frame: _Frame,
        stable: bool = False,
    ) -> None:
        """One block of an `if` statement, run when `conditions` hold.

        `stable` says that nothing the block does can change what the
        conditions test: they read the flag of the `if`.
        """
        flow = _flow_of_block(block)
        if not flow.falls:
            # The block always leaves, so the parent leaves straight after it.
            inner = _Frame([], frame.flagged)
            self._block(block, inner)
            site = self._site(self._trimmed(inner.out), name, text, line)
            if site is None or self._return_run:
                frame.out.append(_execute(conditions, Return(site)))
            else:
                self._run_then_leave(conditions, site, stable, frame.out)
            return

        inner = _Frame([], frame.flagged | flow.leaves)
        self._block(block, inner)
        site = self._site(self._trimmed(inner.out), name, text, line)
        if site is not None:
            frame.out.append(_execute(conditions, site))
        self._checks(flow.leaves, frame)

    def _run_then_leave(
        self,
        conditions: Sequence[Condition],
        site: Instruction,
        stable: bool,
        out: list[Instruction],
    ) -> None:
        """`execute <conditions> run return run <site>`, for a version without `return run`.

        The block runs when the conditions hold, and then the parent leaves
        when they hold. When the block could change what they test, they are
        stored in a temporary score first, and the score is tested twice.
        """
        tests = list(conditions)
        if tests and not stable and not self._unchanged_by(tests, site):
            temp = self._temp()
            if len(tests) == 1:
                out.append(StoreCondition(temp, tests[0]))
            else:
                out.append(Set(temp, 0))
                out.append(Execute(tuple(tests), Set(temp, 1)))
            tests = [_is(temp, 1)]
        out.append(_execute(tests, site))
        out.append(_execute(tests, Return(None)))

    def _unchanged_by(self, conditions: Sequence[Condition], site: Instruction) -> bool:
        """Whether running `site` leaves what `conditions` test as it was.

        Only a change to one score is looked into. A test written in
        Minecraft's words can read any score, but not the flags that leaving
        sets, whose names nobody writes.
        """
        if not isinstance(site, Set | Add | Operation):
            return False  # a call or a command can change anything
        written: list[Location] = [site.target]
        if (
            isinstance(site, Operation)
            and site.operator == "><"
            and isinstance(site.source, Slot | EntityScore)
        ):
            written.append(site.source)  # a swap changes both
        flags = {self._flag(leave) for leave in _Leave}
        if any(isinstance(condition.check, Test) for condition in conditions) and any(
            place not in flags for place in written
        ):
            return False
        return not any(
            _same_place(read, place)
            for read in operands(Execute(tuple(conditions), site))
            for place in written
        )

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
                if variable.type is Type.VEC3:
                    return any(
                        variable_slot(part) == place for part in checked.variable_parts(variable)
                    )
                return variable_slot(variable) == place
            case checked.EntityRead(selector=selector, value=value):
                values = checked.value_parts(value) if value.type is Type.VEC3 else (value,)
                same = isinstance(place, EntityScore) and any(
                    place.objective == self._objective(part) for part in values
                )
                return same or self._text_reads(selector, place)
            case checked.CallValue(arguments=arguments) | checked.Maths(arguments=arguments):
                return any(self._reads(argument, place) for argument in arguments)
            case checked.Vector(x=x, y=y, z=z):
                return any(self._reads(part, place) for part in (x, y, z))
            case checked.Scaled(vector=vector, number=number):
                return self._reads(vector, place) or self._reads(number, place)
            case checked.Part(vector=vector):
                return self._reads(vector, place)
            case checked.Pose(selector=selector) | checked.Direction(selector=selector):
                # Where an entity is, is not a score. Only the selector can read one.
                return self._text_reads(selector, place)
            case (
                checked.Negate(operand=operand)
                | checked.Not(operand=operand)
                | checked.ToFloat(operand=operand)
                | checked.Round(operand=operand)
            ):
                return self._reads(operand, place)
            case (
                checked.Arithmetic(left=left, right=right)
                | checked.Comparison(left=left, right=right)
                | checked.Logic(left=left, right=right)
            ):
                return self._reads(left, place) or self._reads(right, place)
            case checked.MinecraftTest(text=text) | checked.HasTest(selector=text):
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
            case checked.EntityRead(value=checked.EntityValue(resource=tuple())):
                self._read_resource(expression, place, out)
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
            case checked.ToFloat(operand=operand):
                self._into(operand, place, out)
                out.append(Operation(place, "*=", Constant(floats.SCALE)))
            case checked.Round():
                self._round(expression, place, out)
            case checked.Maths():
                self._maths(expression, place, out)
            case checked.Pose(selector=selector, what=what):
                self._pose(selector, what, place, out)
            case checked.Part(vector=checked.Direction(selector=selector), index=index):
                self._into(self._direction(selector, (index,), out)[index], place, out)
            case checked.Part(vector=vector, index=index):
                self._into(self._split(vector, out)[index], place, out)
            case checked.Vector() | checked.Scaled() | checked.Direction():
                raise AssertionError("a vector is three scores: `_split` takes it apart")
            case (
                checked.Not()
                | checked.Comparison()
                | checked.Logic()
                | checked.MinecraftTest()
                | checked.HasTest()
            ):
                self._condition_into(expression, place, out)

    def _round(self, expression: checked.Round, place: Location, out: list[Instruction]) -> None:
        """Leave in `place` the whole number that a `float` is rounded to.

        Dividing a score rounds down, which is `floor`. For the other two,
        what the division drops says whether the answer is one more. Adding
        500 or 999 before dividing would be shorter, and wrong for the
        largest numbers a `float` holds.
        """
        thousand = Constant(floats.SCALE)
        if expression.mode == "floor":
            self._into(expression.operand, place, out)
            out.append(Operation(place, "/=", thousand))
            return
        if isinstance(place, EntityScore):
            # Each line would look for the entity again.
            temp = self._temp()
            self._round(expression, temp, out)
            out.append(Operation(place, "=", temp))
            return
        self._into(expression.operand, place, out)
        dropped = self._copy(place, out)
        out.append(Operation(dropped, "%=", thousand))
        out.append(Operation(place, "/=", thousand))
        least = 1 if expression.mode == "ceil" else floats.SCALE // 2
        out.append(
            Execute((Condition(False, ScoreMatches(dropped, least, INT_MAX)),), Add(place, 1))
        )

    def _maths(self, expression: checked.Maths, place: Location, out: list[Instruction]) -> None:
        """Leave in `place` what a maths function that is part of Beacon gives."""
        name, arguments = expression.name, expression.arguments
        match name:
            case "abs":
                if isinstance(place, EntityScore):
                    # The second line would look for the entity again.
                    temp = self._temp()
                    self._maths(expression, temp, out)
                    out.append(Operation(place, "=", temp))
                    return
                self._into(arguments[0], place, out)
                below_zero = Condition(False, ScoreMatches(place, INT_MIN, -1))
                out.append(Execute((below_zero,), Operation(place, "*=", Constant(-1))))
            case "min" | "max":
                # Minecraft has an operation for each: `<` keeps the smaller
                # of two scores and `>` the larger.
                left, right = arguments
                keep = "<" if name == "min" else ">"
                if self._is_read_of(right, place):
                    # `x = max(0, x)`: either order gives the same, and this
                    # one changes the score where it is.
                    out.append(Operation(place, keep, self._operand(left, out)))
                    return
                if self._needs_temp(right, place):
                    temp = self._temp()
                    self._maths(expression, temp, out)
                    out.append(Operation(place, "=", temp))
                    return
                self._into(left, place, out)
                out.append(Operation(place, keep, self._operand(right, out)))
            case "lerp":
                self._lerp(arguments[0], arguments[1], arguments[2], place, out)
            case "random":
                # The game draws the number. The range was worked out while
                # building, and for a `float` it is in thousandths already.
                low, high = arguments
                assert isinstance(low, checked.Literal) and isinstance(high, checked.Literal)
                out.append(Random(place, low.value, high.value))
            case "dot":
                if isinstance(place, EntityScore):
                    # Worked out apart and stored once, which looks for the entity once.
                    temp = self._temp()
                    self._maths(expression, temp, out)
                    out.append(Operation(place, "=", temp))
                    return
                left, right = arguments
                first = self._split(left, out)
                if has_call(left) or has_call(right):
                    first = self._stable(first, out)
                x, y, z = (
                    checked.Arithmetic("*", one, other)
                    for one, other in zip(first, self._split(right, out), strict=True)
                )
                total = checked.Arithmetic("+", checked.Arithmetic("+", x, y), z)
                self._arithmetic(total, place, out)
            case "length":
                built_in = self._helper(name, self._split(arguments[0], out), out)
                out.append(Operation(place, "=", built_in.result))
            case "cross" | "normalize":
                raise AssertionError("a vector is three scores: `_split` takes it apart")
            case _:
                built_in = self._helper(name, arguments, out)
                out.append(Operation(place, "=", built_in.result))

    def _lerp(
        self,
        start: checked.Expression,
        end: checked.Expression,
        share: checked.Expression,
        place: Location,
        out: list[Instruction],
    ) -> None:
        """`lerp(start, end, share)`, which is `(end - start) * share + start`.

        The start is in the sum twice and is worked out once.
        """
        calls = has_call(end) or has_call(share)
        first = self._twice(start, out, changes=calls)
        way = checked.Arithmetic("*", checked.Arithmetic("-", end, first), share)
        if not calls and self._is_read_of(start, place):
            # `x = lerp(x, target, 0.1)`: the way to go is added to what is there.
            out.append(Operation(place, "+=", self._operand(way, out)))
        elif isinstance(place, EntityScore):
            # Worked out apart and stored once, which looks for the entity once.
            temp = self._temp()
            self._arithmetic(checked.Arithmetic("+", way, first), temp, out)
            out.append(Operation(place, "=", temp))
        else:
            self._arithmetic(checked.Arithmetic("+", way, first), place, out)

    def _twice(
        self, expression: checked.Expression, out: list[Instruction], *, changes: bool
    ) -> checked.Expression:
        """An expression that can be read twice and is worked out once.

        A fixed number is one already. So is a variable, unless something
        that is worked out between the two reads calls a function that could
        change it, which `changes` says. Anything else is worked out into a
        temporary value, and the result reads that.
        """
        match expression:
            case checked.Literal():
                return expression
            case checked.VariableRead(variable=variable) if not changes or self._is_private(
                variable_slot(variable)
            ):
                return expression
            case _:
                held = self._held(checked.type_of(expression))
                self._into(expression, variable_slot(held), out)
                return checked.VariableRead(held)

    def _is_read_of(self, expression: checked.Expression, place: Location) -> bool:
        """Whether an expression is nothing but the value that is in `place`."""
        match expression:
            case checked.VariableRead(variable=variable):
                return variable_slot(variable) == place
            case checked.EntityRead(selector=str() as selector, value=value):
                return EntityScore(selector, self._objective(value)) == place
            case _:
                return False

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
        left, right = expression.left, expression.right
        if (
            expression.operator == "*"
            and checked.type_of(left) is Type.FLOAT
            and _is_short_factor(left)
            and not _is_short_factor(right)
            and (isinstance(left, checked.Literal) or not (has_call(left) or has_call(right)))
        ):
            # `2.5 * x` and `count * x`: multiplying by a fixed number or by
            # a whole number is the short form, and the product is the same
            # either way round. Two sides that call functions stay in order.
            left, right = right, left
        if self._needs_temp(right, place) or (
            # A sum of several commands would be done on a copy of the
            # entity's score in any case. Working it out apart and storing
            # it once is two commands less, and looks for the entity once.
            isinstance(place, EntityScore) and _takes_steps(expression.operator + "=", right)
        ):
            temp = self._temp()
            self._arithmetic(checked.Arithmetic(expression.operator, left, right), temp, out)
            out.append(Operation(place, "=", temp))
            return
        self._into(left, place, out)
        self._apply(place, expression.operator + "=", right, out)

    def _apply(
        self, place: Location, operation: str, value: checked.Expression, out: list[Instruction]
    ) -> None:
        """`place <operation> value`, for `+=`, `-=`, `*=`, `/=` or `%=`."""
        if _takes_steps(operation, value):
            self._scale(place, operation[0], value, out)
            return
        instruction = self._applied(place, operation, value, out)
        if instruction is not None:
            out.append(instruction)

    # --- multiplying and dividing decimal numbers ------------------------------

    def _scale(
        self, place: Location, symbol: str, value: checked.Expression, out: list[Instruction]
    ) -> None:
        """Multiply (`*`) or divide (`/`) the `float` in `place` by a `float`.

        A `float` is a score of thousandths, so the answer is `a * b / 1000`
        or `a * 1000 / b`, rounded down. Neither `a * b` nor `a * 1000` fits
        in a score for any but small numbers. So the sums are split up in a
        way that keeps every step in range, and the answer is exact whenever
        it fits.
        """
        fixed = floats.fraction(symbol, value.value) if isinstance(value, checked.Literal) else None
        source = None if fixed is not None else self._operand(value, out)
        # The steps use the score several times. For an entity each line
        # would look for it again, so the work is done on a copy.
        work = self._copy(place, out) if isinstance(place, EntityScore) else place
        if fixed is not None:
            self._times_fraction(work, fixed[0], fixed[1], out)
        else:
            assert source is not None
            if not isinstance(source, Constant) and (
                isinstance(source, EntityScore) or source == work
            ):
                # An entity would be looked for on every line that reads it,
                # and `x * x` must not read the half of `x` that is left.
                source = self._copy(source, out)
            if symbol == "*":
                self._multiply(work, source, out)
            else:
                self._divide(work, source, out)
        if work != place:
            out.append(Operation(place, "=", work))

    def _times_fraction(self, place: Slot, above: int, below: int, out: list[Instruction]) -> None:
        """`place = place * above / below`, rounded down, for two fixed numbers.

        The score is split into a multiple of `below` and what is left over.
        The multiple divides with nothing lost. What is left over is below
        `below`, and `floats.fraction` only gives numbers for which that
        times `above` fits in a score.
        """
        rest = self._copy(place, out)
        out.append(Operation(rest, "%=", Constant(below)))
        out.append(Operation(rest, "*=", Constant(above)))
        out.append(Operation(rest, "/=", Constant(below)))
        out.append(Operation(place, "/=", Constant(below)))
        out.append(Operation(place, "*=", Constant(above)))
        out.append(Operation(place, "+=", rest))

    def _multiply(self, place: Slot, source: Operand, out: list[Instruction]) -> None:
        """`place = place * source / 1000`, rounded down, for two scores of thousandths.

        Each number is split into its thousands and what is below a thousand:
        `a = 1000*ah + al` and `b = 1000*bh + bl`. Then

            a * b / 1000 = ah*b + al*bh + al*bl / 1000

        Only the last part is divided, and `al*bl` is below a million. The
        other parts add up to the answer, and adding and multiplying scores
        wrap round in a way that still gives the right sum when it fits.
        """
        thousand = Constant(floats.SCALE)
        high = self._copy(place, out)
        out.append(Operation(high, "/=", thousand))
        out.append(Operation(place, "%=", thousand))
        other_high = self._temp()
        other_low = self._temp()
        if isinstance(source, Constant):
            # A fixed number is split up here. `//` and `%` round as the game does.
            out.append(Set(other_high, source.value // floats.SCALE))
            out.append(Set(other_low, source.value % floats.SCALE))
        else:
            out.append(Operation(other_high, "=", source))
            out.append(Operation(other_high, "/=", thousand))
            out.append(Operation(other_low, "=", source))
            out.append(Operation(other_low, "%=", thousand))
        out.append(Operation(high, "*=", source))
        out.append(Operation(other_high, "*=", place))
        out.append(Operation(place, "*=", other_low))
        out.append(Operation(place, "/=", thousand))
        out.append(Operation(place, "+=", high))
        out.append(Operation(place, "+=", other_high))

    def _divide(self, place: Slot, source: Operand, out: list[Instruction]) -> None:
        """`place = place * 1000 / source`, rounded down, for two scores of thousandths.

        This is long division. The whole part comes first, and then three
        times: what is left over is multiplied by 10 and divided again, which
        gives the next decimal place. What is left over is always smaller
        than the divisor, so times 10 it fits in a score as long as the
        divisor is not above `floats.DIVISOR_LIMIT`.
        """
        ten = Constant(10)
        rest = self._copy(place, out)
        out.append(Operation(rest, "%=", source))
        out.append(Operation(place, "/=", source))
        digit = self._temp()
        for last in (False, False, True):
            out.append(Operation(rest, "*=", ten))
            if last:
                out.append(Operation(rest, "/=", source))
                digit = rest
            else:
                out.append(Operation(digit, "=", rest))
                out.append(Operation(digit, "/=", source))
                out.append(Operation(rest, "%=", source))
            out.append(Operation(place, "*=", ten))
            out.append(Operation(place, "+=", digit))

    def _applied(
        self, place: Location, operation: str, value: checked.Expression, out: list[Instruction]
    ) -> Instruction | None:
        """The one instruction that does `place <operation> value`.

        `None` means it would change nothing. What the value needs worked
        out first goes to `out`.
        """
        operation, value = _in_one_step(operation, value)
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
        calling = [index for index, argument in enumerate(arguments) if has_call(argument)]
        first_direct = calling[-1] + 1 if calling else 0
        ready: list[tuple[Slot, Operand]] = []
        for index, (parameter, argument) in enumerate(zip(unit.parameters, arguments, strict=True)):
            # A `vec3` is three numbers, which go into three scores.
            if parameter.type is Type.VEC3:
                slots = [variable_slot(part) for part in checked.variable_parts(parameter)]
                numbers: Sequence[checked.Expression] = self._split(argument, out)
            else:
                slots = [variable_slot(parameter)]
                numbers = [argument]
            for position, (slot, number) in enumerate(zip(slots, numbers, strict=True)):
                if index >= first_direct:
                    self._into(number, slot, out)
                    continue
                later = index < first_direct - 1 or any(
                    has_call(other) for other in numbers[position + 1 :]
                )
                ready.append((slot, self._operand(number, out, stable=later)))
            if index == first_direct - 1:
                out += [_store(slot, operand) for slot, operand in ready]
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
            case checked.HasTest():
                # The command gives back how many of the entities pass, so
                # the test is that one does. A command that fails gives 0.
                assert self._origins is not None, "the module is on when its tests are built"
                command = has_command(self._origins, self._namespace, expression)
                answer = self._temp()
                if isinstance(command, str):
                    out.append(StoreResult(answer, command))
                else:
                    filled, ready = self._prepare(command, out)
                    self._run_macro("test", ready, StoreResult(answer, filled), out)
                return [Condition(negate, ScoreMatches(answer, 1, INT_MAX))]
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
