"""Working out what every name means and whether the types fit.

This stage turns the syntax trees of a project into the checked tree of
`checked.py`. The rules are sections 5 and 6 of `docs/language.md`.

A part of the program that has a mistake is reported and left out of the
result. The result is only used when nothing was reported.

Everything that is worked out while building is worked out here, so that
nothing of it is left in the checked tree: the value of a constant, a
calculation that uses nothing from the game, the copies of a `const for`
and the choice of a `const if`.
"""

from __future__ import annotations

import difflib
import operator
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from beaconmc import checked, syntax
from beaconmc.commandcheck import UNKNOWN, CommandChecker, shown
from beaconmc.declarations import (
    ConstantSymbol,
    Declarations,
    EntitySymbol,
    FunctionSymbol,
    Symbol,
    VariableSymbol,
    kind_of,
)
from beaconmc.diagnostics import Diagnostics
from beaconmc.jsontext import check_json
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
_CONST_FOR_LEAVE_HINT = (
    "A `const for` is not a loop in the game: its body is copied out while building. "
    "`break` and `continue` only act on a `while` or `for` loop."
)
_RANGE_HINT = "An `int` holds whole numbers from -2147483648 to 2147483647."
_TEXT_BOOL_HINT = 'To get a yes or no from text, compare it, as in `MODE == "hard"`.'
_HOLD_TEXT_HINT = (
    "Text exists only while the pack is built, so only a constant can hold it, "
    'as in `const string TAG = "tail"`.'
)
_JOIN_HINT = 'To join pieces of text, put `${...}` inside the quotes, as in `"${TAG}_${i}"`.'
_TYPE_HINTS = {
    Type.INT: "An `int` is a whole number, such as `0`.",
    Type.BOOL: "A `bool` is `true` or `false`.",
    Type.STRING: 'A `string` is text in quotes, such as `"tail"`.',
}

type _Constant = checked.Literal | checked.Text
"""What is worked out while building: a number, a truth value or text."""

type _Value = checked.Expression | checked.Text
"""What an expression comes to in the checker. Text exists only here: it is
written into the commands that use it before the checked tree is done."""

_INT_MIN = -2147483648
_INT_MAX = 2147483647

COPY_LIMIT = 10000
"""How many times the body of one `const for` may be copied in one function
or entry block. It is what keeps a build from never ending."""

_COMPARE = {
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
    "==": operator.eq,
    "!=": operator.ne,
}


@dataclass(frozen=True)
class _BuildTime:
    """A place whose value is worked out while building, for the messages about it."""

    where: str
    hint: str


_CONSTANT_VALUE = _BuildTime(
    "the value of a constant",
    "A constant is worked out while building, before the game runs. It can use numbers, "
    "`true`, `false`, text in quotes, other constants and the operators.",
)
_TEXT_INSERT = _BuildTime(
    "text in quotes",
    "Text is put together while building, so a `${...}` inside the quotes can only hold "
    "numbers, constants and calculations on them. To put a value from the game into a "
    "command, write the `${...}` in the command itself.",
)
_JSON_FILE = _BuildTime(
    "a JSON file",
    "A JSON file is written while the pack is built, so a `${...}` in it can only hold "
    "numbers, constants, text and calculations on them.",
)
_START_VALUE = _BuildTime(
    "the starting value of a top-level variable",
    "The starting value is worked out while building. To start from something that is "
    "read in the game, set the variable in an `on load` block.",
)
_CONST_FOR_HEADER = _BuildTime(
    "the header of a `const for`",
    "A `const for` is copied out while building, so its header can only use numbers, "
    "constants and the constant it counts with. For a loop that runs in the game, write "
    "`for` without `const`.",
)
_CONST_IF_CONDITION = _BuildTime(
    "the condition of a `const if`",
    "A `const if` is decided while building, so its condition can only use numbers, `true`, "
    "`false` and constants. For a test that runs in the game, write `if` without `const`.",
)


@dataclass(frozen=True)
class Use:
    """A place where a name is written, and what it stands for there.

    An editor reads these to jump from a name to where it is declared, and
    to say what a name is.
    """

    span: Span
    """The name as it is written: `steps`, or the whole of `game.round.number`."""
    declared: Span
    """The name at the place that declares it."""
    kind: str
    """What it is, with its article: "a function", "a parameter" and so on."""
    shown: str
    """Its declaration in short, as Beacon code: `int clamp(int x, int low, int high)`."""


def analyse(
    files: Sequence[tuple[Module, syntax.File]],
    declarations: Declarations,
    diagnostics: Diagnostics,
    commands: CommandChecker | None = None,
    uses: list[Use] | None = None,
) -> checked.Program:
    """Check a whole project. `files` must be in alphabetical order of path.

    With `commands`, every raw command is read against Minecraft's list of
    commands for the target version. Without it, raw commands are not checked.
    With `uses`, every name that is found is added to that list, with what it
    stands for.
    """
    return _Analyser(files, declarations, diagnostics, commands, uses).run()


def _a(type_: Type | None) -> str:
    """A type with its article, for messages: "an `int`", "a `bool`"."""
    return "an `int`" if type_ is Type.INT else f"a `{type_name(type_)}`"


def _type_of(value: _Value) -> Type:
    return Type.STRING if isinstance(value, checked.Text) else checked.type_of(value)


def _not_bool_hint(found: Type) -> str:
    """What to do with a value that should have been a `bool`."""
    return _TEXT_BOOL_HINT if found is Type.STRING else _BOOL_HINT


def _stored_hint(expected: Type, found: Type) -> str | None:
    """What to say when a value of the wrong type is stored in a variable."""
    if found is Type.STRING:
        return _HOLD_TEXT_HINT
    return _BOOL_HINT if expected is Type.BOOL and found is Type.INT else None


_UNKNOWN = "${...}"
"""What stands for a value from the game when a selector is looked at while building."""


def _selector_text(selector: checked.MinecraftText) -> str:
    """A selector as far as it is known while building."""
    if isinstance(selector, str):
        return selector
    return "".join(part if isinstance(part, str) else _UNKNOWN for part in selector.parts)


def is_single_selector(selector: str) -> bool:
    """Whether a selector can match only one entity.

    `@s` always does. `@p`, `@r` and `@n` do unless they ask for more with
    `limit`. `@a` and `@e` only do with `limit=1`. A `limit` that is read in
    the game is not known to be 1.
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
    """Whether nothing after this statement in its block can run.

    A `const if` counts as leaving only when both its blocks do, whichever
    one is chosen, so that changing a constant never makes a line unreachable.
    """
    match statement:
        case syntax.Return() | syntax.Break() | syntax.Continue():
            return True
        case (
            syntax.If(then=then, otherwise=otherwise)
            | syntax.ConstIf(then=then, otherwise=otherwise)
        ):
            if otherwise is None or not any(_always_leaves(item) for item in then.statements):
                return False
            if isinstance(otherwise, syntax.If | syntax.ConstIf):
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
        case (
            syntax.If(then=then, otherwise=otherwise)
            | syntax.ConstIf(then=then, otherwise=otherwise)
        ):
            if otherwise is None or not _always_returns(then):
                return False
            if isinstance(otherwise, syntax.If | syntax.ConstIf):
                return _statement_returns(otherwise)
            return _always_returns(otherwise)
        case _:
            return False


def _shown(value: checked.Literal) -> str:
    """The value of a constant as Beacon code writes it."""
    if value.type is Type.BOOL:
        return "true" if value.value else "false"
    return str(value.value)


def constant_shown(type_: Type | None, name: str, value: _Constant | None) -> str:
    """A constant as its declaration reads, with the value it was worked out to."""
    if type_ is None and value is not None:
        type_ = Type.STRING if isinstance(value, checked.Text) else value.type
    start = f"const {type_.value} {name}" if type_ is not None else f"const {name}"
    if value is None:
        return start
    if isinstance(value, checked.Text):
        return f'{start} = "{value.value}"'
    return f"{start} = {_shown(value)}"


def entity_shown(decl: syntax.EntityDecl) -> str:
    """A per-entity value as its declaration reads."""
    tracks = f" tracks {decl.criterion}" if decl.criterion is not None else ""
    return f"entity {decl.type.value} {decl.name}{tracks}"


def _pasted(value: _Constant) -> str:
    """A value as `${...}` writes it into text: a `bool` is `1` or `0`, as in a command."""
    return value.value if isinstance(value, checked.Text) else str(value.value)


def _in_json(value: _Constant) -> str:
    """A value as `${...}` writes it into a JSON file: a `bool` is `true` or `false` there."""
    if isinstance(value, checked.Text):
        return value.value
    return _shown(value)


def _excerpt(text: str, at: int) -> str:
    """A few characters of a line of text around one place, for a hint."""
    start = max(text.rfind("\n", 0, at) + 1, at - 30)
    end = text.find("\n", at)
    end = min(len(text) if end == -1 else end, at + 30)
    return text[start:end].strip()


def _joined(parts: list[str | checked.Expression]) -> list[str | checked.Expression]:
    """The parts of a command, with pieces of plain text that touch made into one."""
    joined: list[str | checked.Expression] = []
    for part in parts:
        if isinstance(part, str) and joined and isinstance(joined[-1], str):
            joined[-1] += part
        elif part != "":
            joined.append(part)
    return joined


@dataclass(frozen=True)
class _Declared:
    """What a name inside a function or entry block stands for."""

    what: checked.Variable | _Constant | None
    """A parameter or local variable, or the value of a constant. `None` is a
    constant whose value could not be worked out, which was reported."""
    span: Span
    kind: str
    """"a parameter", "a variable" or "a constant", for messages."""


class _Analyser:
    def __init__(
        self,
        files: Sequence[tuple[Module, syntax.File]],
        declarations: Declarations,
        diagnostics: Diagnostics,
        commands: CommandChecker | None = None,
        uses: list[Use] | None = None,
    ) -> None:
        self.files = files
        self.declarations = declarations
        self.diagnostics = diagnostics
        self.commands = commands
        self.uses = uses
        self.variables: dict[tuple[str, ...], checked.Variable] = {}
        self.entity_values: dict[tuple[str, ...], checked.EntityValue] = {}
        self.units: dict[tuple[str, ...], checked.Unit] = {}
        self.json_files: list[checked.JsonFile] = []
        self._constants: dict[tuple[str, ...], _Constant | None] = {}
        self._working: list[ConstantSymbol] = []  # the constants being worked out, outermost first

    def run(self) -> checked.Program:
        # First everything that can be named, so that a file can use what a
        # later file declares.
        work: list[tuple[checked.Unit, syntax.FunctionDecl | syntax.EntryBlock]] = []
        for module, file in self.files:
            counts = dict.fromkeys(EntryKind, 0)
            written: dict[tuple[str, str], Span] = {}  # the JSON files of this source file
            for item in file.items:
                if isinstance(item, syntax.ImportDecl):
                    continue  # the table of declarations has what it stands for
                if isinstance(item, syntax.JsonDecl):
                    first_span = written.setdefault((item.folder, item.name), item.name_span)
                    if first_span is not item.name_span:
                        self.diagnostics.error(
                            f"there is already a `{item.folder}` file called `{item.name}` "
                            "in this file",
                            item.name_span,
                            f"The first one is on line {first_span.line}. "
                            "Give one of them another name.",
                        )
                        continue
                    made = _Checker(self, module).json_file(item)
                    if made is not None:
                        self.json_files.append(made)
                    continue
                path = (*module.path, item.name) if not isinstance(item, syntax.EntryBlock) else ()
                first = self.declarations.symbols.get(path)
                match item:
                    case syntax.VariableDecl():
                        if isinstance(first, VariableSymbol) and first.decl is item:
                            self.variables[path] = self._variable(module, item)
                    case syntax.ConstantDecl():
                        # A constant nothing uses is worked out too, so that a
                        # mistake in it is reported.
                        if isinstance(first, ConstantSymbol) and first.decl is item:
                            self.constant(first, item.name_span)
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

        bodies = [_BodyChecker(self, unit, item).check() for unit, item in work]
        return checked.Program(
            tuple(bodies),
            tuple(self.variables.values()),
            tuple(self.entity_values.values()),
            tuple(self.json_files),
        )

    def constant(self, symbol: ConstantSymbol, used_at: Span) -> _Constant | None:
        """The value of a top-level constant, worked out the first time it is asked for.

        `used_at` is where the constant is named. `None` means that its value
        could not be worked out, which was reported.
        """
        path = symbol.path
        if path in self._constants:
            return self._constants[path]
        if symbol in self._working:
            circle = self._working[self._working.index(symbol) :]
            same_file = all(item.module is symbol.module for item in circle)
            names = [f"`{item.decl.name if same_file else '.'.join(item.path)}`" for item in circle]
            if len(circle) == 1:
                message = f"{names[0]} is worked out from itself"
            else:
                message = f"{names[0]} is worked out from " + ", which is worked out from ".join(
                    names[1:]
                )
                message += f", which is worked out from {names[0]} again"
            self.diagnostics.error(
                message,
                used_at,
                "One of them has to be given a value that does not use the others.",
            )
            return None
        self._working.append(symbol)
        value = _Checker(self, symbol.module).constant_decl(symbol.decl)
        self._working.pop()
        self._constants[path] = value
        return value

    def _variable(self, module: Module, item: syntax.VariableDecl) -> checked.Variable:
        unset = checked.Variable(item.name, item.type, module, None)
        if item.value is None:
            return unset
        value = _Checker(self, module).constant_value(item.value, _START_VALUE)
        if value is None:
            return unset
        found = _type_of(value)
        if found is not item.type:
            self.diagnostics.error(
                f"`{item.name}` is {_a(item.type)}, but its starting value is {_a(found)}",
                item.value.span,
                _TYPE_HINTS[item.type],
            )
            return unset
        if isinstance(value, checked.Text):
            # A `string` variable, which the parser has reported.
            return unset
        return checked.Variable(item.name, item.type, module, None, value.value)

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


class _Checker:
    """Looks up names and checks expressions, for one file.

    On its own it works out what is declared at the top level of a file: the
    value of a constant, and the starting value of a variable.
    """

    def __init__(self, analyser: _Analyser, module: Module) -> None:
        self._analyser = analyser
        self._declarations = analyser.declarations
        self._diagnostics = analyser.diagnostics
        self._module = module
        self._scopes: list[dict[str, _Declared]] = [{}]
        self._building: _BuildTime | None = None  # set while a value is worked out for the build
        self._dead: int = 0  # how many blocks that are left out of the pack are around this
        # The constants of the `const for` loops being copied, with their values now.
        self._steps: list[tuple[str, checked.Literal]] = []
        # The first call of each function from a block that is left out of the pack.
        self._left_out_calls: dict[checked.Unit, Span] = {}

    def _error(self, message: str, span: Span, hint: str | None = None) -> None:
        self._diagnostics.error(message, span, hint)

    def _use(self, span: Span, declared: Span, kind: str, shown: str) -> None:
        """Note what a name stands for, when someone has asked for that."""
        if self._analyser.uses is not None:
            self._analyser.uses.append(Use(span, declared, kind, shown))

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
        imported = self._declarations.imported(self._module, parts[0])
        if imported is None:
            path = parts
        elif imported == ():
            # The `import` line of this name has a mistake, which was reported there.
            return None
        else:
            path = (*imported, *parts[1:])
        if path[:-1] not in self._declarations.modules:
            if imported is None:
                hint = self._other_file(parts, before, after) or _PATH_HINT
            else:
                hint = (
                    f"`{parts[0]}` is the file `{_source_name(imported)}` in this file, "
                    f"because it is imported. A name in that file is written "
                    f"`{before}{parts[0]}.{parts[-1]}{after}`."
                )
            self._error(f"there is no file `{_source_name(path[:-1])}`", span, hint)
            return None
        return path

    def _other_file(self, parts: tuple[str, ...], before: str, after: str) -> str | None:
        """A hint that names the file a path most likely meant."""
        folders = parts[:-1]
        modules = sorted(self._declarations.modules)
        # `round.number` for `game.round.number`: the folders were left out.
        inside = [path for path in modules if path[-len(folders) :] == folders]
        if len(inside) == 1:
            short = self._declarations.short_name(self._module, inside[0])
            if short is not None:
                return (
                    f"`{_source_name(inside[0])}` is imported as `{short}` in this file, "
                    f"so this is written `{before}{short}.{parts[-1]}{after}`."
                )
            dotted = ".".join((*inside[0], parts[-1]))
            written = f"{before}{dotted}{after}"
            hint = f"A path starts at `{SOURCE_FOLDER}/`, so this is written `{written}`."
            if len(folders) == 1 and not any(path[0] == folders[0] for path in modules):
                hint += (
                    f" To write `{before}{'.'.join(parts)}{after}`, "
                    f"add the line `import {'.'.join(inside[0])}` to this file."
                )
            return hint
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
                short = self._declarations.short_name(self._module, symbol.module.path)
                dotted = ".".join(symbol.path) if short is None else f"{short}.{name}"
                return (
                    f"`{name}` is declared in `{symbol.module.source.name}`. "
                    f"From this file it is written `{dotted}{after}`."
                )
        return None

    def _spelling(self, path: tuple[str, ...]) -> str:
        """The hint for a path whose file exists and does not have the name."""
        return f"Check the spelling, or declare it in `{_source_name(path[:-1])}`."

    def _missing(self, parts: tuple[str, ...], path: tuple[str, ...], what: str) -> str:
        """The message for a name that is not declared. `path` is the full path of `parts`."""
        if len(parts) == 1:
            return f"there is no {what} called `{parts[0]}` here"
        return f"`{_source_name(path[:-1])}` has no {what} called `{parts[-1]}`"

    def _lookup(self, name: syntax.Name) -> checked.Variable | _Constant | None:
        """What a name stands for: a variable, or the value of a constant.

        `None` means that a mistake was reported, here or where the name was declared.
        """
        if len(name.parts) == 1:
            for scope in reversed(self._scopes):
                declared = scope.get(name.parts[0])
                if declared is None:
                    continue
                if isinstance(declared.what, checked.Variable):
                    shown = f"{declared.what.type.value} {declared.what.name}"
                else:
                    shown = constant_shown(None, name.parts[0], declared.what)
                self._use(name.span, declared.span, declared.kind, shown)
                if isinstance(declared.what, checked.Variable) and self._refuse(
                    f"`{name.dotted}` is {declared.kind}", name.span
                ):
                    return None
                return declared.what
        path = self._resolve(name.parts, name.span)
        if path is None:
            return None

        building = self._building is not None
        match self._declarations.symbols.get(path):
            case VariableSymbol(decl=decl):
                self._use(name.span, decl.name_span, "a variable", f"{decl.type.value} {decl.name}")
                if self._refuse(f"`{name.dotted}` is a variable", name.span):
                    return None
                return self._analyser.variables.get(path)
            case ConstantSymbol(decl=decl) as symbol:
                value = self._analyser.constant(symbol, name.span)
                self._use(
                    name.span,
                    decl.name_span,
                    "a constant",
                    constant_shown(decl.type, decl.name, value),
                )
                return value
            case FunctionSymbol():
                self._error(
                    f"`{name.dotted}` is a function, not a "
                    + ("constant" if building else "variable"),
                    name.span,
                    None if building else f"To call it, write `{name.dotted}()`.",
                )
            case EntitySymbol():
                if not self._refuse(f"`{name.dotted}` is a per-entity value", name.span):
                    self._error(
                        f"`{name.dotted}` is a per-entity value, so it needs a selector",
                        name.span,
                        f"For example: `@s.{name.dotted}`.",
                    )
            case None:
                values = [
                    found
                    for found, symbol in self._declarations.symbols.items()
                    if isinstance(symbol, VariableSymbol | ConstantSymbol)
                ]
                hint = self._nearly(name.parts, path, values)
                if len(name.parts) == 1:
                    declare = ("const " if building else "") + f"int {name.parts[0]} = 0"
                    hint = (
                        self._elsewhere(name.parts[0], VariableSymbol)
                        or self._elsewhere(name.parts[0], ConstantSymbol)
                        or hint
                        or f"Check the spelling, or declare it first, as in `{declare}`."
                    )
                self._error(
                    self._missing(name.parts, path, "constant" if building else "variable"),
                    name.span,
                    hint or self._spelling(path),
                )
        return None

    def _refuse(self, what: str, span: Span) -> bool:
        """Report something from the game in a place that is worked out while building.

        `what` starts the message: "`steps` is a variable". The result says
        whether this is such a place.
        """
        if self._building is None:
            return False
        self._error(
            f"{what}, so it cannot be used in {self._building.where}", span, self._building.hint
        )
        return True

    def _entity_value(self, ref: syntax.EntityRef) -> checked.EntityValue | None:
        path = self._resolve(ref.parts, ref.span, before=f"{ref.selector}.")
        if path is None:
            return None
        value = self._analyser.entity_values.get(path)
        symbol = self._declarations.symbols.get(path)
        if value is not None:
            if isinstance(symbol, EntitySymbol):
                self._use(
                    ref.span, symbol.decl.name_span, "a per-entity value", entity_shown(symbol.decl)
                )
            return value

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
                self._missing(ref.parts, path, "per-entity value"),
                ref.span,
                hint or self._spelling(path),
            )
        return None

    def _call(
        self, call: syntax.Call
    ) -> tuple[checked.Unit, tuple[checked.Expression, ...]] | None:
        if self._refuse(f"`{call.dotted}()` runs in the game", call.span):
            return None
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
                    self._missing(call.parts, path, "function"),
                    call.name_span,
                    hint or self._spelling(path),
                )
            return None

        self._use(call.name_span, unit.name_span, "a function", unit.header)
        if self._dead:
            self._left_out_calls.setdefault(unit, call.name_span)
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
            found = _type_of(value)
            if found is not parameter.type:
                self._error(
                    f"the argument for `{parameter.name}` must be {_a(parameter.type)}, "
                    f"but this is {_a(found)}",
                    written.span,
                    f"`{call.dotted}` is declared as `{unit.header}`.",
                )
            elif not isinstance(value, checked.Text):
                # Text can only meet a `string` parameter, which the parser has reported.
                values.append(value)
        if len(values) != len(arguments):
            return None
        return unit, tuple(values)

    # --- expressions ---------------------------------------------------------

    def _expression(self, expression: syntax.Expression) -> _Value | None:
        """Check an expression. `None` means a mistake in it was reported."""
        match expression:
            case syntax.IntLiteral(value=number):
                return checked.Literal(number, Type.INT)
            case syntax.BoolLiteral(value=truth):
                return checked.Literal(int(truth), Type.BOOL)
            case syntax.StringLiteral():
                return self._text(expression)
            case syntax.Name():
                found_name = self._lookup(expression)
                if isinstance(found_name, checked.Variable):
                    return checked.VariableRead(found_name)
                return found_name
            case syntax.EntityRef():
                written = f"`{expression.selector}.{expression.dotted}`"
                if self._refuse(f"{written} is read in the game", expression.span):
                    return None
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
                if isinstance(value, checked.Literal):
                    # Nothing here comes from the game, so the answer is worked out now.
                    if operator == "!":
                        return checked.Literal(1 - value.value, Type.BOOL)
                    return self._in_range(-value.value, expression.span)
                return checked.Not(value) if operator == "!" else checked.Negate(value)
            case syntax.Binary():
                return self._binary(expression)
            case syntax.Test(span=span, parts=parts):
                if self._refuse("a Minecraft test runs in the game", span):
                    return None
                text = self._minecraft_text(parts, "test")
                return None if text is None else checked.MinecraftTest(text)

    def _filled(
        self, written: tuple[str | syntax.Insert, ...], what: str
    ) -> list[str | checked.Expression] | None:
        """Text for Minecraft with its `${...}` parts worked out.

        Text is pasted in, and so is what else is known while building. A
        value from the game stays as an expression. `what` names the text in
        a message: "command", "header", "move", "test" or "selector".
        """
        parts: list[str | checked.Expression] = []
        failed = False
        macro_text: Span | None = None  # the first pasted text that holds `$(`
        for part in written:
            if isinstance(part, str):
                parts.append(part)
                continue
            value = self._expression(part.value)
            if value is None:
                failed = True
            elif isinstance(value, checked.Text):
                # Text is known while building, so it is written straight in.
                parts.append(value.value)
                if "$(" in value.value and macro_text is None:
                    macro_text = part.span
            else:
                parts.append(value)
        if failed:
            return None
        from_game = any(not isinstance(part, str | checked.Literal) for part in parts)
        if macro_text is not None and from_game:
            ending = ", or put that part in a command of its own." if what == "command" else "."
            self._error(
                f"this text holds `$(`, and the {what} also inserts a value from the game",
                macro_text,
                f"Minecraft fills in such a {'command' if what == 'command' else 'line'} "
                "itself, and would try to fill in the `$(...)` as well. Take the `$(` out "
                f"of the text{ending}",
            )
            return None
        return parts

    def _minecraft_text(
        self, written: tuple[str | syntax.Insert, ...], what: str
    ) -> checked.MinecraftText | None:
        """A header, a move, a test or a selector, with its constants pasted in.

        The result is plain text when nothing in it comes from the game.
        """
        filled = self._filled(written, what)
        if filled is None:
            return None
        parts = _joined(
            [str(part.value) if isinstance(part, checked.Literal) else part for part in filled]
        )
        if all(isinstance(part, str) for part in parts):
            return "".join(part for part in parts if isinstance(part, str))
        return checked.Template(tuple(parts))

    def _text(self, literal: syntax.StringLiteral) -> checked.Text | None:
        """Put text in quotes together. What its `${...}` parts hold is pasted in."""
        pieces: list[str] = []
        failed = False
        for part in literal.parts:
            if isinstance(part, str):
                pieces.append(part)
                continue
            value = self.constant_value(part.value, _TEXT_INSERT)
            if value is None:
                failed = True
            else:
                pieces.append(_pasted(value))
        return None if failed else checked.Text("".join(pieces))

    def _entity_read(self, ref: syntax.EntityRef) -> checked.EntityRead | None:
        value = self._entity_value(ref)
        selector = self._minecraft_text(ref.selector_parts, "selector")
        if value is None or selector is None:
            return None
        if not is_single_selector(_selector_text(selector)):
            self._error(
                f"`{ref.selector}` can match several entities, so this cannot be read",
                ref.span,
                "Add `limit=1` to the selector, or use an `as` block and read "
                f"`@s.{ref.dotted}` inside it.",
            )
            return None
        return checked.EntityRead(selector, value)

    def _operand(
        self, operand: syntax.Expression, operator: str, expected: Type, side: str = ""
    ) -> checked.Expression | None:
        """Check one side of an operator that needs a given type."""
        value = self._expression(operand)
        if value is None:
            return None
        found = _type_of(value)
        if isinstance(value, checked.Text) or found is not expected:
            where = f"the {side} side" if side else "this"
            both = " on both sides" if side else ""
            hint = _BOOL_HINT if expected is Type.BOOL else None
            if found is Type.STRING:
                hint = _JOIN_HINT if operator == "+" else None
                if expected is Type.BOOL:
                    hint = _TEXT_BOOL_HINT
            self._error(
                f"`{operator}` needs {_a(expected)}{both}, but {where} is {_a(found)}",
                operand.span,
                hint,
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
            left_type, right_type = _type_of(left), _type_of(right)
            if left_type is not right_type:
                self._error(
                    f"`{operator}` compares two values of the same type, but the left side is "
                    f"{_a(left_type)} and the right side is {_a(right_type)}",
                    expression.operator_span,
                )
                return None
            if isinstance(left, checked.Text) or isinstance(right, checked.Text):
                if isinstance(left, checked.Text) and isinstance(right, checked.Text):
                    return checked.Literal(
                        int(_COMPARE[operator](left.value, right.value)), Type.BOOL
                    )
                # The other side is a `string` from the game, which the parser has reported.
                return None
            if isinstance(left, checked.Literal) and isinstance(right, checked.Literal):
                return checked.Literal(int(_COMPARE[operator](left.value, right.value)), Type.BOOL)
            return checked.Comparison(operator, left, right)

        needs = Type.BOOL if operator in ("&&", "||") else Type.INT
        left = self._operand(expression.left, operator, needs, "left")
        right = self._operand(expression.right, operator, needs, "right")
        if left is None or right is None:
            return None
        if isinstance(left, checked.Literal) and isinstance(right, checked.Literal):
            # Nothing here comes from the game, so the answer is worked out now.
            if operator == "&&":
                return checked.Literal(left.value & right.value, Type.BOOL)
            if operator == "||":
                return checked.Literal(left.value | right.value, Type.BOOL)
            if operator in _COMPARE:
                return checked.Literal(int(_COMPARE[operator](left.value, right.value)), Type.BOOL)
            return self._calculate(operator, left, right, expression.span, expression.right.span)
        if operator in ("&&", "||"):
            return checked.Logic(operator, left, right)
        if operator in ("<", "<=", ">", ">="):
            return checked.Comparison(operator, left, right)
        return checked.Arithmetic(operator, left, right)

    # --- working out values while building -----------------------------------

    def constant_value(
        self, expression: syntax.Expression, building: _BuildTime
    ) -> _Constant | None:
        """Work out an expression while building. `None` means a mistake was reported."""
        outer, self._building = self._building, building
        value = self._expression(expression)
        self._building = outer
        if value is None:
            return None
        # Everything that comes from the game was refused on the way.
        assert isinstance(value, checked.Literal | checked.Text)
        return value

    def json_file(self, decl: syntax.JsonDecl) -> checked.JsonFile | None:
        """The text of a JSON file with its `${...}` parts filled in, checked to be JSON."""
        pieces: list[str] = []
        # Where each piece of the text came from: its start in the text, then
        # its place in the source. An inserted value has the span of its `${...}`.
        origins: list[tuple[int, Span | int]] = []
        length = 0
        source = decl.body_span.start
        failed = False
        for part in decl.parts:
            if isinstance(part, str):
                piece = part
                origins.append((length, source))
                # `\${` in the source is `${` here, one character shorter.
                source += len(part) + part.count("${")
            else:
                value = self.constant_value(part.value, _JSON_FILE)
                source = part.span.end
                if value is None:
                    failed = True
                    continue
                piece = _in_json(value)
                origins.append((length, part.span))
            pieces.append(piece)
            length += len(piece)
        if failed:
            return None

        text = "".join(pieces)
        error = check_json(text)
        if error is None:
            return checked.JsonFile(
                self._module, decl.folder, decl.name, text, decl.name_span, decl.folder_span
            )

        # The piece the mistake starts in: the last one that starts at or before it.
        index = max(number for number, (start, _) in enumerate(origins) if start <= error.start)
        start, origin = origins[index]
        after_pasting = (
            f"After the `${{...}}` parts are filled in, this place reads "
            f"`{_excerpt(text, error.start)}`." + (f" {error.hint}" if error.hint else "")
        )
        if isinstance(origin, Span):
            self._error(error.message, origin, after_pasting)
            return None
        # In text that is written out, the mistake is at its own characters.
        # A `\${` in the source is `${` here, one character shorter.
        piece = pieces[index]
        before = piece[: error.start - start]
        inside = piece[error.start - start : error.end - start]
        offset = origin + len(before) + before.count("${")
        end = min(offset + len(inside) + inside.count("${"), decl.body_span.end)
        runs_on = error.end > start + len(piece)  # into a value that was pasted
        self._error(
            error.message,
            Span(decl.body_span.file, offset, max(end, offset)),
            after_pasting if runs_on else error.hint,
        )
        return None

    def constant_decl(self, decl: syntax.ConstantDecl) -> _Constant | None:
        """The value of a constant, checked against the type it is declared with."""
        value = self.constant_value(decl.value, _CONSTANT_VALUE)
        if value is not None and _type_of(value) is not decl.type:
            self._error(
                f"`{decl.name}` is {_a(decl.type)}, but its value is {_a(_type_of(value))}",
                decl.value.span,
                _TYPE_HINTS[decl.type],
            )
            return None
        return value

    def _bool_constant(
        self, expression: syntax.Expression, building: _BuildTime, word: str
    ) -> checked.Literal | None:
        """A condition that is decided while building."""
        value = self.constant_value(expression, building)
        if value is None:
            return None
        if isinstance(value, checked.Text) or value.type is not Type.BOOL:
            found = _type_of(value)
            self._error(
                f"the condition of {word} must be a `bool`, but this is {_a(found)}",
                expression.span,
                _not_bool_hint(found),
            )
            return None
        return value

    def _calculate(
        self,
        symbol: str,
        left: checked.Literal,
        right: checked.Literal,
        span: Span,
        right_span: Span,
    ) -> checked.Literal | None:
        """`left <symbol> right` for two numbers, rounding as Minecraft does."""
        first, second = left.value, right.value
        if symbol in ("/", "%") and second == 0:
            self._value_error("this divides by zero", right_span)
            return None
        match symbol:
            case "+":
                result = first + second
            case "-":
                result = first - second
            case "*":
                result = first * second
            case "/":
                result = first // second
            case _:
                result = first % second
        return self._in_range(result, span)

    def _in_range(self, result: int, span: Span) -> checked.Literal | None:
        if _INT_MIN <= result <= _INT_MAX:
            return checked.Literal(result, Type.INT)
        self._value_error(
            f"this works out to {result}, which does not fit in an `int`", span, _RANGE_HINT
        )
        return None

    def _value_error(self, message: str, span: Span, hint: str | None = None) -> None:
        """Report a mistake that depends on the values of constants.

        Nothing is said in a block that is left out of the pack: there the
        values may be ones the block is never built with. Inside a
        `const for` the message names the step.
        """
        if self._dead:
            return
        if self._steps:
            steps = " and ".join(f"`{name}` is {_shown(value)}" for name, value in self._steps)
            message += f", in the copy where {steps}"
        self._error(message, span, hint)


class _BodyChecker(_Checker):
    """Checks the body of one function or entry block."""

    def __init__(
        self,
        analyser: _Analyser,
        unit: checked.Unit,
        item: syntax.FunctionDecl | syntax.EntryBlock,
    ) -> None:
        super().__init__(analyser, unit.module)
        self._unit = unit
        self._item = item
        self._loops = 0  # how many loops are around the statement being checked
        self._contexts = 0  # how many context blocks are around it
        self._const_loops = 0  # how many `const for` bodies are around it
        self._copies: dict[int, int] = {}  # how often each `const for` was copied, by where it is
        if isinstance(item, syntax.FunctionDecl):
            spans = {parameter.name: parameter.name_span for parameter in item.parameters}
            for variable in unit.parameters:
                self._scopes[0][variable.name] = _Declared(
                    variable, spans[variable.name], "a parameter"
                )

    def check(self) -> checked.Body:
        block = self._block(self._item.body)
        if self._unit.return_type is not None and not _always_returns(self._item.body):
            self._error(
                f"not every path through `{self._unit.name}` ends in a `return`",
                self._unit.name_span,
                f"`{self._unit.name}` returns {_a(self._unit.return_type)}, "
                "so it needs a `return` with a value at the end.",
            )
        return checked.Body(self._unit, block, tuple(self._left_out_calls.items()))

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
            case syntax.Context(header=header, body=body, span=span, parts=parts):
                modifiers = self._minecraft_text(parts, "header")
                self._contexts += 1
                block = self._block(body)
                self._contexts -= 1
                if modifiers is None:
                    return None
                return checked.Context(header, block, span, modifiers)
            case syntax.ConstantDecl():
                self._check_free(statement.name, statement.name_span)
                value = self.constant_decl(statement)
                # When a name is declared twice in one block, the first one stays.
                self._scopes[-1].setdefault(
                    statement.name, _Declared(value, statement.name_span, "a constant")
                )
                return None
            case syntax.ConstFor():
                return self._const_for(statement)
            case syntax.ConstIf():
                return self._const_if(statement)

    def _in_loop(self, word: str, span: Span) -> bool:
        if self._loops == 0:
            place = "a function" if self._unit.entry is None else "the block"
            instead = f"leave {place} early" if word == "break" else f"skip the rest of {place}"
            if self._const_loops:
                hint = _CONST_FOR_LEAVE_HINT
            elif self._contexts:
                hint = _CONTEXT_HINT
            else:
                hint = f"To {instead}, use `return`."
            self._error(f"`{word}` can only be used inside a `while` or `for` loop", span, hint)
        return self._loops > 0

    def _command(self, statement: syntax.Command) -> checked.Command | None:
        parts = self._filled(statement.parts, "command")
        if parts is None or not self._check_command(statement, parts):
            return None
        return checked.Command(tuple(_joined(parts)), statement.span)

    def _check_command(
        self, statement: syntax.Command, parts: list[str | checked.Expression]
    ) -> bool:
        """Read a command against Minecraft's own list. The result says whether it fits.

        The command is read as it goes into the pack, with what is known
        while building pasted in. A value from the game is a whole number
        there, and the piece of the command that holds it is not checked.
        """
        checker = self._analyser.commands
        if checker is None or len(statement.origins) != len(statement.parts):
            return True
        pieces: list[str] = []
        # For each character of the command: where it is in the file, or the
        # `${...}` that it came out of.
        places: list[int | Span] = []
        for written, origins, part in zip(statement.parts, statement.origins, parts, strict=True):
            if isinstance(written, str):
                pieces.append(written)
                places += origins
                continue
            if isinstance(part, str):
                piece = part
            elif isinstance(part, checked.Literal):
                piece = str(part.value)
            else:
                piece = UNKNOWN
            pieces.append(piece)
            places += [written.span] * len(piece)
        text = "".join(pieces)
        problem = checker.check(text)
        if problem is None:
            return True

        file = statement.span.file
        hint = problem.hint
        first = places[problem.start] if problem.start < len(places) else None
        if first is None:
            # The command stops too early: the place is just after its last character.
            last = places[-1]
            end = last.end if isinstance(last, Span) else last + 1
            span = Span(file, end, end)
        elif isinstance(first, Span):
            span = first
            reads = f"With its `${{...}}` parts filled in, the command reads `{shown(text)}`."
            hint = reads if hint is None else f"{hint} {reads}"
        else:
            last = places[max(problem.start, min(problem.end, len(places)) - 1)]
            end = last.end if isinstance(last, Span) else last + 1
            span = Span(file, first, max(end, first))

        pasted = any(isinstance(written, syntax.Insert) for written in statement.parts)
        message = shown(problem.message)
        hint = None if hint is None else shown(hint)
        if pasted:
            # What was pasted in may differ from one copy of a `const for` to the next.
            self._value_error(message, span, hint)
            return self._dead > 0
        self._error(message, span, hint)
        return False

    def _check_free(self, name: str, span: Span) -> None:
        """Report a new name that a parameter, variable or constant of this function still has."""
        for scope in self._scopes:
            first = scope.get(name)
            if first is None:
                continue
            self._error(
                f"there is already {first.kind} called `{name}` here",
                span,
                (
                    f"It is a parameter of `{self._unit.name}`. "
                    if first.kind == "a parameter"
                    else f"It is declared on line {first.span.line} and still exists here. "
                )
                + "Choose another name.",
            )
            break

    def _declare(self, name: str, type_: Type, span: Span) -> checked.Variable:
        self._check_free(name, span)
        variable = checked.Variable(name, type_, self._module, self._unit.name)
        # When a name is declared twice in one block, the first one stays.
        self._scopes[-1].setdefault(name, _Declared(variable, span, "a variable"))
        return variable

    def _local(self, statement: syntax.Local) -> checked.Assign | None:
        # The value is worked out before the name exists, so `int x = x + 1`
        # reads a top-level `x`.
        value = self._expression(statement.value)
        variable = self._declare(statement.name, statement.type, statement.name_span)
        if value is None:
            return None
        found = _type_of(value)
        if found is not statement.type:
            self._error(
                f"`{statement.name}` is {_a(statement.type)}, but this value is {_a(found)}",
                statement.value.span,
                _stored_hint(statement.type, found),
            )
            return None
        if isinstance(value, checked.Text):
            # A `string` variable, which the parser has reported.
            return None
        return checked.Assign(checked.VariableTarget(variable), "=", value, statement.span)

    def _assign(self, statement: syntax.Assign) -> checked.Assign | None:
        target: checked.VariableTarget | checked.EntityTarget | None = None
        expected = Type.INT
        written: str
        match statement.target:
            case syntax.Name() as name:
                written = name.dotted
                found_name = self._lookup(name)
                if isinstance(found_name, checked.Variable):
                    target = checked.VariableTarget(found_name)
                    expected = found_name.type
                elif found_name is not None:
                    if isinstance(found_name, checked.Text):
                        instead = (
                            "Text cannot change in the game: "
                            "it exists only while the pack is built."
                        )
                    else:
                        kept = "bool" if found_name.type is Type.BOOL else "int"
                        start = "false" if found_name.type is Type.BOOL else "0"
                        instead = (
                            "For a value that changes in the game, declare a variable, "
                            f"as in `{kept} {name.parts[-1]} = {start}`."
                        )
                    self._error(
                        f"`{written}` is a constant, so nothing can be stored in it",
                        name.span,
                        f"A constant keeps the value it was given. {instead}",
                    )
            case syntax.EntityRef() as ref:
                written = f"{ref.selector}.{ref.dotted}"
                entity_value = self._entity_value(ref)
                selector = self._minecraft_text(ref.selector_parts, "selector")
                if entity_value is not None and selector is not None:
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
                            selector, entity_value, is_single_selector(_selector_text(selector))
                        )
        value = self._expression(statement.value)
        if target is None or value is None:
            return None

        found = _type_of(value)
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
                _stored_hint(expected, found),
            )
            return None
        if isinstance(value, checked.Text):
            # Stored in a `string` variable, which the parser has reported.
            return None
        return checked.Assign(target, operator, value, statement.span)

    def _condition(self, condition: syntax.Expression, word: str) -> checked.Expression | None:
        value = self._expression(condition)
        if value is None:
            return None
        found = _type_of(value)
        if isinstance(value, checked.Text) or found is not Type.BOOL:
            self._error(
                f"the condition of {word} must be a `bool`, but this is {_a(found)}",
                condition.span,
                _not_bool_hint(found),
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
            case syntax.If() | syntax.ConstIf() as nested:
                otherwise = self._nested(nested)
            case None:
                pass
        if condition is None:
            return None
        header = _written(statement.span, statement.then.span)
        return checked.If(condition, then, otherwise, header, statement.span, statement.else_span)

    def _nested(self, statement: syntax.If | syntax.ConstIf) -> checked.Block:
        """The `if` or `const if` that follows an `else`, as the block it stands for."""
        inner = (
            self._if(statement) if isinstance(statement, syntax.If) else self._const_if(statement)
        )
        return checked.Block(() if inner is None else (inner,))

    # --- what is worked out while building -----------------------------------

    def _const_if(self, statement: syntax.ConstIf) -> checked.Inline | None:
        """Choose one block of a `const if`. The other is checked and then left out."""
        condition = self._bool_constant(statement.condition, _CONST_IF_CONDITION, "a `const if`")
        chosen = None if condition is None else bool(condition.value)

        then = self._block_if(statement.then, live=chosen is True)
        otherwise: checked.Block | None = None
        match statement.otherwise:
            case syntax.Block() as block:
                otherwise = self._block_if(block, live=chosen is False)
            case syntax.If() | syntax.ConstIf() as nested:
                if chosen is not False:
                    self._dead += 1
                otherwise = self._nested(nested)
                if chosen is not False:
                    self._dead -= 1
            case None:
                pass

        kept = then if chosen else otherwise
        if chosen is None or kept is None or not kept.statements:
            return None
        return checked.Inline(kept)

    def _block_if(self, block: syntax.Block, *, live: bool) -> checked.Block:
        """Check a block. One that is not `live` is checked and then left out of the pack."""
        if live:
            return self._block(block)
        self._dead += 1
        checked_block = self._block(block)
        self._dead -= 1
        return checked_block

    def _const_for(self, statement: syntax.ConstFor) -> checked.Inline | None:
        """Copy the body of a `const for` once for each step."""
        start = statement.start
        name = start.name
        value = self.constant_value(start.value, _CONST_FOR_HEADER)
        if value is not None and _type_of(value) is not start.type:
            self._error(
                f"`{name}` is {_a(start.type)}, but this value is {_a(_type_of(value))}",
                start.value.span,
                _BOOL_HINT if start.type is Type.BOOL and _type_of(value) is Type.INT else None,
            )
            value = None
        if isinstance(value, checked.Text):
            # A `string` that counts the steps, which the parser has reported.
            value = None
        self._check_free(name, start.name_span)
        for change in statement.change:
            target = change.target
            if not isinstance(target, syntax.Name) or target.parts != (name,):
                self._error(
                    f"the last part of a `const for` header can only change `{name}`",
                    target.span,
                    f"`{name}` is the constant that counts the steps. To change something "
                    "in the game on every step, do it in the body.",
                )
                value = None

        if value is None or self._dead:
            self._check_uncopied(statement, header=True)
            return None

        copies: list[checked.Statement] = []
        at = statement.span.start
        made = 0
        failed = False
        self._scopes.append({})
        self._steps.append((name, value))
        self._const_loops += 1
        while not failed:
            self._scopes[-1][name] = _Declared(value, start.name_span, "a constant")
            self._steps[-1] = (name, value)
            condition = self._bool_constant(statement.condition, _CONST_FOR_HEADER, "a `const for`")
            if condition is None:
                failed = True
                break
            if not condition.value:
                break
            if self._copies.get(at, 0) == COPY_LIMIT:
                self._error(
                    f"this `const for` has been copied {COPY_LIMIT} times, which is the limit",
                    statement.span,
                    f"Check that the header reaches its end: does `{name}` ever make the "
                    "condition false? Every copy goes into the pack, so a loop this long "
                    "belongs in the game: write `for` without `const`.",
                )
                failed = True
                break
            self._copies[at] = self._copies.get(at, 0) + 1
            made += 1

            errors = self._diagnostics.error_count
            copies += self._block(statement.body).statements
            if self._diagnostics.error_count != errors:
                # The copies after this one would say the same again, or run for ever.
                failed = True
                break
            for change in statement.change:
                changed = self._changed(change, name, value)
                if changed is None:
                    failed = True
                    break
                value = changed
                self._scopes[-1][name] = _Declared(value, start.name_span, "a constant")
                self._steps[-1] = (name, value)
        self._const_loops -= 1
        self._steps.pop()
        self._scopes.pop()

        if failed:
            return None
        if made == 0:
            # Nothing was copied, and a mistake in the body should still be found.
            self._check_uncopied(statement, header=False)
        return checked.Inline(checked.Block(tuple(copies))) if copies else None

    def _check_uncopied(self, statement: syntax.ConstFor, *, header: bool) -> None:
        """Check a `const for` that is not copied out, as far as that goes without its steps.

        The constant that counts the steps has no value here, so what uses it
        is not checked.
        """
        self._scopes.append(
            {statement.start.name: _Declared(None, statement.start.name_span, "a constant")}
        )
        self._dead += 1
        self._const_loops += 1
        if header:
            self.constant_value(statement.condition, _CONST_FOR_HEADER)
            for change in statement.change:
                self.constant_value(change.value, _CONST_FOR_HEADER)
        self._block(statement.body)
        self._const_loops -= 1
        self._dead -= 1
        self._scopes.pop()

    def _changed(
        self, change: syntax.Assign, name: str, current: checked.Literal
    ) -> checked.Literal | None:
        """The value of the constant of a `const for` after one item of the header's last part."""
        amount = self.constant_value(change.value, _CONST_FOR_HEADER)
        if amount is None:
            return None
        symbol = change.operator
        if symbol == "=":
            if isinstance(amount, checked.Text) or amount.type is not current.type:
                found = _type_of(amount)
                self._error(
                    f"`{name}` is {_a(current.type)}, but this value is {_a(found)}",
                    change.value.span,
                    _BOOL_HINT if current.type is Type.BOOL and found is Type.INT else None,
                )
                return None
            return amount
        if current.type is not Type.INT:
            self._error(
                f"`{symbol}` needs an `int`, but `{name}` is {_a(current.type)}",
                change.target.span,
            )
            return None
        if isinstance(amount, checked.Text) or amount.type is not Type.INT:
            self._error(
                f"`{symbol}` needs an `int`, but this value is {_a(_type_of(amount))}",
                change.value.span,
            )
            return None
        return self._calculate(symbol[0], current, amount, change.span, change.value.span)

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
        moves: list[checked.MinecraftText] = []
        for item in statement.change:
            match item:
                case syntax.Move(parts=parts):
                    move = self._minecraft_text(parts, "move")
                    if move is None:
                        failed = True
                    else:
                        moves.append(move)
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
        found = _type_of(value)
        if found is not expected:
            self._error(
                f"`{self._unit.name}` returns {_a(expected)}, but this value is {_a(found)}",
                statement.value.span,
                _BOOL_HINT if expected is Type.BOOL and found is Type.INT else None,
            )
            return None
        if isinstance(value, checked.Text):
            # Returned from a `string` function, which the parser has reported.
            return None
        return checked.Return(value, statement.span)
