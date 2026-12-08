"""Working out what every name means and whether the types fit.

This stage turns the syntax trees of a project into the checked tree of
`checked.py`. The rules are sections 5 and 6 of `docs/language.md`.

A part of the program that has a mistake is reported and left out of the
result. The result is only used when nothing was reported.
"""

from __future__ import annotations

import difflib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from beaconmc import checked, syntax
from beaconmc.declarations import (
    Declarations,
    EntitySymbol,
    FunctionSymbol,
    Symbol,
    VariableSymbol,
    kind_of,
)
from beaconmc.diagnostics import Diagnostics
from beaconmc.naming import READ_ONLY_CRITERIA
from beaconmc.project import SOURCE_FOLDER, SOURCE_SUFFIX, Module
from beaconmc.source import Span
from beaconmc.syntax import EntryKind, Type, type_name

_PATH_HINT = (
    "A path names the folders, then the file, then the name: "
    "`game.round.number` is `number` in `src/game/round.bcon`."
)
_BOOL_HINT = "To turn a number into a yes or no, compare it, as in `x != 0`."
_CONTEXT_HINT = (
    "A block such as `as @a { ... }` is not a loop, even when it runs once for each entity. "
    "To skip the rest for one entity, move the body into a function and use `return` there."
)


def analyse(
    files: Sequence[tuple[Module, syntax.File]],
    declarations: Declarations,
    diagnostics: Diagnostics,
) -> checked.Program:
    """Check a whole project. `files` must be in alphabetical order of path."""
    return _Analyser(files, declarations, diagnostics).run()


def _a(type_: Type | None) -> str:
    """A type with its article, for messages: "an `int`", "a `bool`"."""
    return "an `int`" if type_ is Type.INT else f"a `{type_name(type_)}`"


def is_single_selector(selector: str) -> bool:
    """Whether a selector can match only one entity.

    `@s` always does. `@p`, `@r` and `@n` do unless they ask for more with
    `limit`. `@a` and `@e` only do with `limit=1`.
    """
    letter = selector[1:2]
    limit = _limit(selector[3:-1]) if selector[2:3] == "[" and selector.endswith("]") else None
    if letter == "s":
        return True
    if letter in ("p", "r", "n"):
        return limit is None or limit == 1
    return limit == 1


def _limit(arguments: str) -> int | None:
    """The value of `limit` in the arguments of a selector, or `None` when it is not given."""
    depth = 0
    quote = ""
    start = 0
    pieces: list[str] = []
    for index, char in enumerate(arguments):
        if quote:
            if char == quote and arguments[index - 1] != "\\":
                quote = ""
        elif char in "\"'":
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
        elif char == "," and depth == 0:
            pieces.append(arguments[start:index])
            start = index + 1
    pieces.append(arguments[start:])
    for piece in pieces:
        key, _, value = piece.partition("=")
        if key.strip() == "limit":
            return int(value) if value.strip().isdigit() else -1
    return None


def _close_to(name: str, candidates: Iterable[str]) -> str | None:
    """The name that was most likely meant, when one of the candidates is nearly the same."""
    found = difflib.get_close_matches(name, sorted(set(candidates) - {name}), n=1, cutoff=0.75)
    return found[0] if found else None


def _written(statement: Span, body: Span) -> str:
    """The header of a statement with a block, as it was written: up to the `{`."""
    return statement.file.text[statement.start : body.start].strip()


def _source_name(path: tuple[str, ...]) -> str:
    return f"{SOURCE_FOLDER}/{'/'.join(path)}{SOURCE_SUFFIX}"


def _always_leaves(statement: syntax.Statement) -> bool:
    """Whether nothing after this statement in its block can run."""
    match statement:
        case syntax.Return() | syntax.Break() | syntax.Continue():
            return True
        case syntax.If(then=then, otherwise=otherwise):
            if otherwise is None or not any(_always_leaves(item) for item in then.statements):
                return False
            if isinstance(otherwise, syntax.If):
                return _always_leaves(otherwise)
            return any(_always_leaves(item) for item in otherwise.statements)
        case _:
            return False


def _always_returns(block: syntax.Block) -> bool:
    """Whether every path through a block ends in `return`."""
    return any(_statement_returns(statement) for statement in block.statements)


def _statement_returns(statement: syntax.Statement) -> bool:
    match statement:
        case syntax.Return():
            return True
        case syntax.If(then=then, otherwise=otherwise):
            if otherwise is None or not _always_returns(then):
                return False
            if isinstance(otherwise, syntax.If):
                return _statement_returns(otherwise)
            return _always_returns(otherwise)
        case _:
            return False


@dataclass(frozen=True)
class _Declared:
    """A parameter or local variable that a name in a function stands for."""

    variable: checked.Variable
    span: Span
    parameter: bool


class _Analyser:
    def __init__(
        self,
        files: Sequence[tuple[Module, syntax.File]],
        declarations: Declarations,
        diagnostics: Diagnostics,
    ) -> None:
        self.files = files
        self.declarations = declarations
        self.diagnostics = diagnostics
        self.variables: dict[tuple[str, ...], checked.Variable] = {}
        self.entity_values: dict[tuple[str, ...], checked.EntityValue] = {}
        self.units: dict[tuple[str, ...], checked.Unit] = {}

    def run(self) -> checked.Program:
        # First everything that can be named, so that a file can use what a
        # later file declares.
        work: list[tuple[checked.Unit, syntax.FunctionDecl | syntax.EntryBlock]] = []
        for module, file in self.files:
            counts = dict.fromkeys(EntryKind, 0)
            for item in file.items:
                path = (*module.path, item.name) if not isinstance(item, syntax.EntryBlock) else ()
                first = self.declarations.symbols.get(path)
                match item:
                    case syntax.VariableDecl():
                        if isinstance(first, VariableSymbol) and first.decl is item:
                            self.variables[path] = self._variable(module, item)
                    case syntax.EntityDecl():
                        if isinstance(first, EntitySymbol) and first.decl is item:
                            self.entity_values[path] = checked.EntityValue(
                                item.name, item.type, module, item.criterion
                            )
                    case syntax.FunctionDecl():
                        unit = self._function(module, item)
                        if isinstance(first, FunctionSymbol) and first.decl is item:
                            self.units[path] = unit
                        work.append((unit, item))
                    case syntax.EntryBlock(kind=kind):
                        name = f"{kind.value}-{counts[kind]}"
                        counts[kind] += 1
                        unit = checked.Unit(
                            module, name, kind, (), None, item.header, item.span, item.span
                        )
                        work.append((unit, item))

        bodies = [checked.Body(unit, _BodyChecker(self, unit, item).check()) for unit, item in work]
        return checked.Program(
            tuple(bodies), tuple(self.variables.values()), tuple(self.entity_values.values())
        )

    def _variable(self, module: Module, item: syntax.VariableDecl) -> checked.Variable:
        start: int | None = None
        match item.value:
            case syntax.IntLiteral(value=number, span=span):
                start = number
                found = Type.INT
            case syntax.BoolLiteral(value=truth, span=span):
                start = int(truth)
                found = Type.BOOL
            case None:
                return checked.Variable(item.name, item.type, module, None)
        if found is not item.type:
            self.diagnostics.error(
                f"`{item.name}` is {_a(item.type)}, but its starting value is {_a(found)}",
                span,
                "An `int` is a whole number, such as `0`."
                if item.type is Type.INT
                else "A `bool` is `true` or `false`.",
            )
        return checked.Variable(item.name, item.type, module, None, start)

    def _function(self, module: Module, item: syntax.FunctionDecl) -> checked.Unit:
        parameters: list[checked.Variable] = []
        seen: set[str] = set()
        for parameter in item.parameters:
            if parameter.name in seen:
                self.diagnostics.error(
                    f"`{item.name}` already has a parameter called `{parameter.name}`",
                    parameter.name_span,
                    "Give one of them another name.",
                )
                continue
            seen.add(parameter.name)
            parameters.append(checked.Variable(parameter.name, parameter.type, module, item.name))
        return checked.Unit(
            module,
            item.name,
            None,
            tuple(parameters),
            item.return_type,
            item.header,
            item.span,
            item.name_span,
        )


class _BodyChecker:
    """Checks the body of one function or entry block."""

    def __init__(
        self,
        analyser: _Analyser,
        unit: checked.Unit,
        item: syntax.FunctionDecl | syntax.EntryBlock,
    ) -> None:
        self._analyser = analyser
        self._declarations = analyser.declarations
        self._diagnostics = analyser.diagnostics
        self._unit = unit
        self._module = unit.module
        self._item = item
        self._loops = 0  # how many loops are around the statement being checked
        self._contexts = 0  # how many context blocks are around it
        self._scopes: list[dict[str, _Declared]] = [{}]
        if isinstance(item, syntax.FunctionDecl):
            spans = {parameter.name: parameter.name_span for parameter in item.parameters}
            for variable in unit.parameters:
                self._scopes[0][variable.name] = _Declared(variable, spans[variable.name], True)

    def _error(self, message: str, span: Span, hint: str | None = None) -> None:
        self._diagnostics.error(message, span, hint)

    def check(self) -> checked.Block:
        block = self._block(self._item.body)
        if self._unit.return_type is not None and not _always_returns(self._item.body):
            self._error(
                f"not every path through `{self._unit.name}` ends in a `return`",
                self._unit.name_span,
                f"`{self._unit.name}` returns {_a(self._unit.return_type)}, "
                "so it needs a `return` with a value at the end.",
            )
        return block

    # --- statements ----------------------------------------------------------

    def _block(self, block: syntax.Block) -> checked.Block:
        self._scopes.append({})
        statements: list[checked.Statement] = []
        left = False
        warned = False
        for statement in block.statements:
            if left and not warned:
                warned = True
                self._diagnostics.warning(
                    "this line can never run",
                    statement.span,
                    "The statement before it always leaves this block.",
                )
            done = self._statement(statement)
            if done is not None:
                statements.append(done)
            left = left or _always_leaves(statement)
        self._scopes.pop()
        return checked.Block(tuple(statements))

    def _statement(self, statement: syntax.Statement) -> checked.Statement | None:
        match statement:
            case syntax.Command():
                return self._command(statement)
            case syntax.Local():
                return self._local(statement)
            case syntax.Assign():
                return self._assign(statement)
            case syntax.CallStatement(call=call):
                found = self._call(call)
                if found is None:
                    return None
                return checked.CallStatement(found[0], found[1], call.name_span)
            case syntax.If():
                return self._if(statement)
            case syntax.While() | syntax.For():
                return self._loop(statement)
            case syntax.Break(span=span):
                return checked.Break() if self._in_loop("break", span) else None
            case syntax.Continue(span=span):
                return checked.Continue() if self._in_loop("continue", span) else None
            case syntax.Return():
                return self._return(statement)
            case syntax.Context(header=header, body=body, span=span):
                self._contexts += 1
                block = self._block(body)
                self._contexts -= 1
                return checked.Context(header, block, span)

    def _in_loop(self, word: str, span: Span) -> bool:
        if self._loops == 0:
            place = "a function" if self._unit.entry is None else "the block"
            instead = f"leave {place} early" if word == "break" else f"skip the rest of {place}"
            self._error(
                f"`{word}` can only be used inside a `while` or `for` loop",
                span,
                _CONTEXT_HINT if self._contexts else f"To {instead}, use `return`.",
            )
        return self._loops > 0

    def _command(self, statement: syntax.Command) -> checked.Command | None:
        parts: list[str | checked.Expression] = []
        failed = False
        for part in statement.parts:
            if isinstance(part, str):
                parts.append(part)
                continue
            value = self._expression(part.value)
            if value is None:
                failed = True
            else:
                parts.append(value)
        return None if failed else checked.Command(tuple(parts), statement.span)

    def _declare(self, name: str, type_: Type, span: Span) -> checked.Variable:
        for scope in self._scopes:
            first = scope.get(name)
            if first is None:
                continue
            what = "a parameter" if first.parameter else "a variable"
            self._error(
                f"there is already {what} called `{name}` here",
                span,
                (
                    f"It is a parameter of `{self._unit.name}`. "
                    if first.parameter
                    else f"It is declared on line {first.span.line} and still exists here. "
                )
                + "Choose another name.",
            )
            break
        variable = checked.Variable(name, type_, self._module, self._unit.name)
        # When a name is declared twice in one block, the first one stays.
        self._scopes[-1].setdefault(name, _Declared(variable, span, False))
        return variable

    def _local(self, statement: syntax.Local) -> checked.Assign | None:
        # The value is worked out before the name exists, so `int x = x + 1`
        # reads a top-level `x`.
        value = self._expression(statement.value)
        variable = self._declare(statement.name, statement.type, statement.name_span)
        if value is None:
            return None
        found = checked.type_of(value)
        if found is not statement.type:
            self._error(
                f"`{statement.name}` is {_a(statement.type)}, but this value is {_a(found)}",
                statement.value.span,
                _BOOL_HINT if statement.type is Type.BOOL else None,
            )
            return None
        return checked.Assign(checked.VariableTarget(variable), "=", value, statement.span)

    def _assign(self, statement: syntax.Assign) -> checked.Assign | None:
        target: checked.VariableTarget | checked.EntityTarget | None = None
        expected = Type.INT
        written: str
        match statement.target:
            case syntax.Name() as name:
                written = name.dotted
                variable = self._variable(name)
                if variable is not None:
                    target = checked.VariableTarget(variable)
                    expected = variable.type
            case syntax.EntityRef() as ref:
                written = f"{ref.selector}.{ref.dotted}"
                entity_value = self._entity_value(ref)
                if entity_value is not None:
                    expected = entity_value.type
                    if entity_value.criterion in READ_ONLY_CRITERIA:
                        self._error(
                            f"`{entity_value.name}` tracks `{entity_value.criterion}`, "
                            "which only Minecraft can change",
                            ref.span,
                            "It can be read, but nothing can be stored in it.",
                        )
                    else:
                        target = checked.EntityTarget(
                            ref.selector, entity_value, is_single_selector(ref.selector)
                        )
        value = self._expression(statement.value)
        if target is None or value is None:
            return None

        found = checked.type_of(value)
        operator = statement.operator
        if operator != "=":
            if expected is not Type.INT:
                self._error(
                    f"`{operator}` needs an `int`, but `{written}` is {_a(expected)}",
                    statement.target.span,
                )
                return None
            if found is not Type.INT:
                self._error(
                    f"`{operator}` needs an `int`, but this value is {_a(found)}",
                    statement.value.span,
                )
                return None
        elif found is not expected:
            self._error(
                f"`{written}` is {_a(expected)}, but this value is {_a(found)}",
                statement.value.span,
                _BOOL_HINT if expected is Type.BOOL else None,
            )
            return None
        return checked.Assign(target, operator, value, statement.span)

    def _condition(self, condition: syntax.Expression, word: str) -> checked.Expression | None:
        value = self._expression(condition)
        if value is not None and checked.type_of(value) is not Type.BOOL:
            self._error(
                f"the condition of {word} must be a `bool`, but this is an `int`",
                condition.span,
                _BOOL_HINT,
            )
            return None
        return value

    def _if(self, statement: syntax.If) -> checked.If | None:
        condition = self._condition(statement.condition, "an `if`")
        then = self._block(statement.then)
        otherwise: checked.Block | None = None
        match statement.otherwise:
            case syntax.Block() as block:
                otherwise = self._block(block)
            case syntax.If() as nested:
                inner = self._if(nested)
                otherwise = checked.Block(() if inner is None else (inner,))
            case None:
                pass
        if condition is None:
            return None
        header = _written(statement.span, statement.then.span)
        return checked.If(condition, then, otherwise, header, statement.span, statement.else_span)

    def _loop(self, statement: syntax.While | syntax.For) -> checked.Loop | None:
        self._scopes.append({})  # the variable of a `for` header belongs to the loop
        failed = False
        start: checked.Assign | None = None
        keyword = "while"
        if isinstance(statement, syntax.For):
            keyword = "for"
            match statement.start:
                case syntax.Local() as local:
                    start = self._local(local)
                case syntax.Assign() as assign:
                    start = self._assign(assign)
            failed = start is None

        condition = self._condition(statement.condition, f"a `{keyword}` loop")
        changes: list[checked.Assign] = []
        moves: list[str] = []
        for item in statement.change:
            match item:
                case syntax.Move(text=text):
                    moves.append(text)
                case syntax.Assign():
                    change = self._assign(item)
                    if change is None:
                        failed = True
                    else:
                        changes.append(change)

        self._loops += 1
        body = self._block(statement.body)
        self._loops -= 1
        self._scopes.pop()
        if failed or condition is None:
            return None
        header = _written(statement.span, statement.body.span)
        return checked.Loop(
            keyword, start, condition, tuple(changes), tuple(moves), body, header, statement.span
        )

    def _return(self, statement: syntax.Return) -> checked.Return | None:
        expected = self._unit.return_type
        if statement.value is None:
            if expected is not None:
                self._error(
                    f"this `return` needs a value, because `{self._unit.name}` "
                    f"returns {_a(expected)}",
                    statement.span,
                    f"For example: `return {'0' if expected is Type.INT else 'false'}`.",
                )
                return None
            return checked.Return(None, statement.span)

        value = self._expression(statement.value)
        if expected is None:
            if self._unit.entry is not None:
                self._error(
                    f"an `on {self._unit.entry.value}` block has nothing to give a value to",
                    statement.value.span,
                    "Write `return` on its own to leave the block early.",
                )
            else:
                self._error(
                    f"`{self._unit.name}` is a `void` function, so `return` cannot give a value",
                    statement.value.span,
                    "Write `return` on its own, or give the function a return type, "
                    f"as in `int {self._unit.name}(...)`.",
                )
            return None
        if value is None:
            return None
        found = checked.type_of(value)
        if found is not expected:
            self._error(
                f"`{self._unit.name}` returns {_a(expected)}, but this value is {_a(found)}",
                statement.value.span,
                _BOOL_HINT if expected is Type.BOOL else None,
            )
            return None
        return checked.Return(value, statement.span)

    # --- names ---------------------------------------------------------------

    def _resolve(
        self, parts: tuple[str, ...], span: Span, before: str = "", after: str = ""
    ) -> tuple[str, ...] | None:
        """The full path a name or path stands for, or `None` when its file does not exist.

        `before` and `after` are what is written around the path, a selector
        or the parentheses of a call, for a hint that shows the whole thing.
        """
        if len(parts) == 1:
            return (*self._module.path, parts[0])
        if parts[:-1] not in self._declarations.modules:
            self._error(
                f"there is no file `{_source_name(parts[:-1])}`",
                span,
                self._other_file(parts, before, after) or _PATH_HINT,
            )
            return None
        return parts

    def _other_file(self, parts: tuple[str, ...], before: str, after: str) -> str | None:
        """A hint that names the file a path most likely meant."""
        folders = parts[:-1]
        modules = sorted(self._declarations.modules)
        # `round.number` for `game.round.number`: the folders were left out.
        inside = [path for path in modules if path[-len(folders) :] == folders]
        if len(inside) == 1:
            dotted = ".".join((*inside[0], parts[-1]))
            written = f"{before}{dotted}{after}"
            return f"A path starts at `{SOURCE_FOLDER}/`, so this is written `{written}`."
        close = _close_to(".".join(folders), (".".join(path) for path in modules))
        if close is not None:
            return f"Did you mean `{before}{close}.{parts[-1]}{after}`?"
        return None

    def _nearly(
        self,
        parts: tuple[str, ...],
        path: tuple[str, ...],
        declared: Iterable[tuple[str, ...]],
        before: str = "",
        after: str = "",
    ) -> str | None:
        """A hint that names something declared in the same file under nearly the same name.

        `parts` is the name as written and `path` is its full path. For a
        single name the variables of the function count too.
        """
        names = [found[-1] for found in declared if found[:-1] == path[:-1]]
        if len(parts) == 1 and not before and not after:
            names += [name for scope in self._scopes for name in scope]
        close = _close_to(parts[-1], names)
        if close is None:
            return None
        return f"Did you mean `{before}{'.'.join((*parts[:-1], close))}{after}`?"

    def _elsewhere(self, name: str, kind: type[Symbol], after: str = "") -> str | None:
        """A hint that names another file that declares what was not found here."""
        for symbol in self._declarations.named(name):
            if isinstance(symbol, kind):
                dotted = ".".join(symbol.path)
                return (
                    f"`{name}` is declared in `{symbol.module.source.name}`. "
                    f"From this file it is written `{dotted}{after}`."
                )
        return None

    def _spelling(self, parts: tuple[str, ...]) -> str:
        """The hint for a path whose file exists and does not have the name."""
        return f"Check the spelling, or declare it in `{_source_name(parts[:-1])}`."

    def _missing(self, parts: tuple[str, ...], what: str) -> str:
        if len(parts) == 1:
            return f"there is no {what} called `{parts[0]}` here"
        return f"`{_source_name(parts[:-1])}` has no {what} called `{parts[-1]}`"

    def _variable(self, name: syntax.Name) -> checked.Variable | None:
        if len(name.parts) == 1:
            for scope in reversed(self._scopes):
                declared = scope.get(name.parts[0])
                if declared is not None:
                    return declared.variable
        path = self._resolve(name.parts, name.span)
        if path is None:
            return None
        variable = self._analyser.variables.get(path)
        if variable is not None:
            return variable

        match self._declarations.symbols.get(path):
            case FunctionSymbol():
                self._error(
                    f"`{name.dotted}` is a function, not a variable",
                    name.span,
                    f"To call it, write `{name.dotted}()`.",
                )
            case EntitySymbol():
                self._error(
                    f"`{name.dotted}` is a per-entity value, so it needs a selector",
                    name.span,
                    f"For example: `@s.{name.dotted}`.",
                )
            case _:
                hint = self._nearly(name.parts, path, self._analyser.variables)
                if len(name.parts) == 1:
                    hint = (
                        self._elsewhere(name.parts[0], VariableSymbol)
                        or hint
                        or (
                            "Check the spelling, or declare it first, "
                            f"as in `int {name.parts[0]} = 0`."
                        )
                    )
                self._error(
                    self._missing(name.parts, "variable"),
                    name.span,
                    hint or self._spelling(name.parts),
                )
        return None

    def _entity_value(self, ref: syntax.EntityRef) -> checked.EntityValue | None:
        path = self._resolve(ref.parts, ref.span, before=f"{ref.selector}.")
        if path is None:
            return None
        value = self._analyser.entity_values.get(path)
        if value is not None:
            return value

        symbol = self._declarations.symbols.get(path)
        if symbol is not None:
            self._error(
                f"`{ref.dotted}` is {kind_of(symbol)}, not a per-entity value",
                ref.span,
                f"Only a value declared with `entity`, as in `entity int {ref.parts[-1]}`, "
                "can follow a selector.",
            )
        else:
            hint = self._nearly(
                ref.parts, path, self._analyser.entity_values, before=f"{ref.selector}."
            )
            if len(ref.parts) == 1:
                hint = (
                    self._elsewhere(ref.parts[0], EntitySymbol)
                    or hint
                    or (
                        "Declare it at the top level of the file, "
                        f"as in `entity int {ref.parts[0]}`."
                    )
                )
            self._error(
                self._missing(ref.parts, "per-entity value"),
                ref.span,
                hint or self._spelling(ref.parts),
            )
        return None

    def _call(
        self, call: syntax.Call
    ) -> tuple[checked.Unit, tuple[checked.Expression, ...]] | None:
        # The arguments are checked whether or not the function is found.
        arguments = [self._expression(argument) for argument in call.arguments]
        path = self._resolve(call.parts, call.name_span, after="()")
        if path is None:
            return None
        unit = self._analyser.units.get(path)
        if unit is None:
            symbol = self._declarations.symbols.get(path)
            if symbol is not None and not isinstance(symbol, FunctionSymbol):
                self._error(
                    f"`{call.dotted}` is {kind_of(symbol)}, not a function",
                    call.name_span,
                    "Only a function can be called. Remove the parentheses to use its value."
                    if isinstance(symbol, VariableSymbol)
                    else f"It is read through a selector, as in `@s.{call.dotted}`.",
                )
            else:
                hint = self._nearly(call.parts, path, self._analyser.units, after="()")
                if len(call.parts) == 1:
                    hint = (
                        self._elsewhere(call.parts[0], FunctionSymbol, "()")
                        or hint
                        or (
                            "Check the spelling, or declare it, "
                            f"as in `void {call.parts[0]}() {{ ... }}`."
                        )
                    )
                self._error(
                    self._missing(call.parts, "function"),
                    call.name_span,
                    hint or self._spelling(call.parts),
                )
            return None

        if len(arguments) != len(unit.parameters):
            takes = len(unit.parameters)
            self._error(
                f"`{call.dotted}` takes {takes} argument{'' if takes == 1 else 's'}, "
                f"but this call gives {len(arguments)}",
                call.span,
                f"It is declared as `{unit.header}`.",
            )
            return None
        values: list[checked.Expression] = []
        for parameter, written, value in zip(
            unit.parameters, call.arguments, arguments, strict=True
        ):
            if value is None:
                continue
            found = checked.type_of(value)
            if found is not parameter.type:
                self._error(
                    f"the argument for `{parameter.name}` must be {_a(parameter.type)}, "
                    f"but this is {_a(found)}",
                    written.span,
                    f"`{call.dotted}` is declared as `{unit.header}`.",
                )
            else:
                values.append(value)
        if len(values) != len(arguments):
            return None
        return unit, tuple(values)

    # --- expressions ---------------------------------------------------------

    def _expression(self, expression: syntax.Expression) -> checked.Expression | None:
        """Check an expression. `None` means a mistake in it was reported."""
        match expression:
            case syntax.IntLiteral(value=number):
                return checked.Literal(number, Type.INT)
            case syntax.BoolLiteral(value=truth):
                return checked.Literal(int(truth), Type.BOOL)
            case syntax.Name():
                variable = self._variable(expression)
                return None if variable is None else checked.VariableRead(variable)
            case syntax.EntityRef():
                return self._entity_read(expression)
            case syntax.Call():
                found = self._call(expression)
                if found is None:
                    return None
                unit, arguments = found
                if unit.return_type is None:
                    self._error(
                        f"`{expression.dotted}` is a `void` function, so it has no value to use",
                        expression.span,
                        "Call it on a line of its own.",
                    )
                    return None
                return checked.CallValue(unit, arguments, expression.name_span)
            case syntax.Unary(operator=operator, operand=operand):
                value = self._operand(operand, operator, Type.BOOL if operator == "!" else Type.INT)
                if value is None:
                    return None
                return checked.Not(value) if operator == "!" else checked.Negate(value)
            case syntax.Binary():
                return self._binary(expression)
            case syntax.Test(text=text):
                return checked.MinecraftTest(text)

    def _entity_read(self, ref: syntax.EntityRef) -> checked.EntityRead | None:
        value = self._entity_value(ref)
        if value is None:
            return None
        if not is_single_selector(ref.selector):
            self._error(
                f"`{ref.selector}` can match several entities, so this cannot be read",
                ref.span,
                "Add `limit=1` to the selector, or use an `as` block and read "
                f"`@s.{ref.dotted}` inside it.",
            )
            return None
        return checked.EntityRead(ref.selector, value)

    def _operand(
        self, operand: syntax.Expression, operator: str, expected: Type, side: str = ""
    ) -> checked.Expression | None:
        """Check one side of an operator that needs a given type."""
        value = self._expression(operand)
        if value is None:
            return None
        found = checked.type_of(value)
        if found is not expected:
            where = f"the {side} side" if side else "this"
            both = " on both sides" if side else ""
            self._error(
                f"`{operator}` needs {_a(expected)}{both}, but {where} is {_a(found)}",
                operand.span,
                _BOOL_HINT if expected is Type.BOOL else None,
            )
            return None
        return value

    def _binary(self, expression: syntax.Binary) -> checked.Expression | None:
        operator = expression.operator
        if operator in ("==", "!="):
            left = self._expression(expression.left)
            right = self._expression(expression.right)
            if left is None or right is None:
                return None
            left_type, right_type = checked.type_of(left), checked.type_of(right)
            if left_type is not right_type:
                self._error(
                    f"`{operator}` compares two values of the same type, but the left side is "
                    f"{_a(left_type)} and the right side is {_a(right_type)}",
                    expression.operator_span,
                )
                return None
            return checked.Comparison(operator, left, right)

        needs = Type.BOOL if operator in ("&&", "||") else Type.INT
        left = self._operand(expression.left, operator, needs, "left")
        right = self._operand(expression.right, operator, needs, "right")
        if left is None or right is None:
            return None
        if operator in ("&&", "||"):
            return checked.Logic(operator, left, right)
        if operator in ("<", "<=", ">", ">="):
            return checked.Comparison(operator, left, right)
        return checked.Arithmetic(operator, left, right)
