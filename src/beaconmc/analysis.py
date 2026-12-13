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
import math
import operator
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from beaconmc import checked, floats, maths, syntax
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
from beaconmc.naming import BUILT_IN_FUNCTIONS, ENTITY_FACTS, READ_ONLY_CRITERIA, VECTOR_PARTS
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
_VECTOR_BOOL_HINT = (
    "To get a yes or no from a `vec3`, compare one of its parts or its length, "
    "as in `length(v) > 0.0`."
)
_HOLD_TEXT_HINT = (
    "Text exists only while the pack is built, so only a constant can hold it, "
    'as in `const string TAG = "tail"`.'
)
_JOIN_HINT = 'To join pieces of text, put `${...}` inside the quotes, as in `"${TAG}_${i}"`.'
_TYPE_HINTS = {
    Type.INT: "An `int` is a whole number, such as `0`.",
    Type.FLOAT: "A `float` is a number with up to three decimal places, such as `0.5`.",
    Type.BOOL: "A `bool` is `true` or `false`.",
    Type.STRING: 'A `string` is text in quotes, such as `"tail"`.',
    Type.VEC3: "A `vec3` is three numbers kept together, written `vec3(0.0, 1.5, -0.4)`.",
}

_NUMBERS = (Type.INT, Type.FLOAT)
_START_VALUES = {
    Type.INT: "0",
    Type.FLOAT: "0.0",
    Type.BOOL: "false",
    Type.VEC3: "vec3(0.0, 0.0, 0.0)",
}
_BUILT_IN = {
    "floor": "`floor(x)` rounds a `float` down to an `int`: "
    "`floor(2.7)` is 2 and `floor(-2.7)` is -3.",
    "round": "`round(x)` rounds a `float` to the nearest `int`, and a half goes up: "
    "`round(2.5)` is 3 and `round(-2.5)` is -2.",
    "ceil": "`ceil(x)` rounds a `float` up to an `int`: `ceil(2.1)` is 3 and `ceil(-2.1)` is -2.",
    "float": "`float(n)` makes a `float` of an `int`: `float(3)` is 3.0.",
    "abs": "`abs(x)` is a number without its sign: `abs(-2.5)` is 2.5 and `abs(3)` is 3.",
    "min": "`min(a, b)` is the smaller of two numbers: `min(3, 7)` is 3.",
    "max": "`max(a, b)` is the larger of two numbers: `max(3, 7)` is 7.",
    "clamp": "`clamp(x, low, high)` keeps a number from `low` to `high`: "
    "`clamp(15, 0, 10)` is 10 and `clamp(-3, 0, 10)` is 0.",
    "lerp": "`lerp(a, b, t)` is the number that is the share `t` of the way from `a` to `b`: "
    "`lerp(10.0, 20.0, 0.25)` is 12.5.",
    "sqrt": "`sqrt(x)` is the square root of a number: `sqrt(6.25)` is 2.5.",
    "sin": "`sin(angle)` is the sine of an angle in degrees: `sin(30.0)` is 0.5.",
    "cos": "`cos(angle)` is the cosine of an angle in degrees: `cos(60.0)` is 0.5.",
    "atan2": "`atan2(y, x)` is the angle, in degrees, of the direction that goes `x` along "
    "and `y` up: `atan2(1.0, 1.0)` is 45.0.",
    "vec3": "`vec3(x, y, z)` makes a vector of three numbers: `vec3(0.0, 1.5, -0.4)`.",
    "dot": "`dot(a, b)` is the dot product of two vectors, a number: "
    "`dot(vec3(1.0, 2.0, 3.0), vec3(4.0, 5.0, 6.0))` is 32.0.",
    "cross": "`cross(a, b)` is the cross product of two vectors, a vector at right angles "
    "to both: `cross(vec3(1.0, 0.0, 0.0), vec3(0.0, 1.0, 0.0))` is `vec3(0.0, 0.0, 1.0)`.",
    "length": "`length(v)` is how long a vector is: `length(vec3(3.0, 4.0, 0.0))` is 5.0.",
    "normalize": "`normalize(v)` is the vector of length 1 that points the same way: "
    "`normalize(vec3(3.0, 4.0, 0.0))` is `vec3(0.6, 0.8, 0.0)`.",
}
"""What each function that is part of Beacon does, for the hints about it."""
_CONVERSIONS = frozenset({"floor", "round", "ceil", "float"})
"""The functions that turn an `int` into a `float` or back. The others are maths."""
_ARGUMENT_COUNTS = {
    "min": 2,
    "max": 2,
    "clamp": 3,
    "lerp": 3,
    "atan2": 2,
    "vec3": 3,
    "dot": 2,
    "cross": 2,
}
"""How many arguments a function that is part of Beacon takes, when it is not 1."""
_VECTOR_FUNCTIONS = frozenset({"dot", "cross", "length", "normalize"})
"""The functions that take vectors and nothing else."""
_PARTS_HINT = "A `vec3` has the parts `.x`, `.y` and `.z`."
_NO_PARTS_HINT = "Only a `vec3` has parts: `.x`, `.y` and `.z`."
# What an editor says `position` is in `@s.position`, and the same for `yaw` and the rest.
_FACT_KIND = "a value that every entity has"
_COMPARE_HINT = (
    "Compare the parts, as in `a.x == b.x`, or see how far apart two vectors are "
    "with `length(a - b)`."
)
_OVER_HINT = "A `vec3` can be divided by a number, as in `v / 2`."
_TIMES_HINT = (
    "A `vec3` is multiplied by a number, as in `v * 2.5`. For two vectors there are "
    "`dot(a, b)`, which gives a number, and `cross(a, b)`, which gives a vector."
)
_KEEP_INT = frozenset({"abs", "min", "max", "clamp"})
"""The maths functions that give an `int` when every argument is one."""
_WHOLE_DIVISION_HINT = (
    "Dividing one `int` by another gives an `int`, rounded down. To keep the decimal places, "
    "make one side a `float` first, as in `float(a) / b`."
)
_SEVERAL_HINT = (
    "This takes more than one command for each entity. Do it inside an `as` block, "
    "where `@s` is one entity at a time."
)

type _Constant = checked.Literal | checked.Text | checked.Vector
"""What is worked out while building: a number, a truth value, text, or a
vector whose three parts are numbers."""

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
_DATA_PATH = _BuildTime(
    "the path after `tracks data`",
    "Beacon reads the path every tick in a function of its own, so a `${...}` in it can "
    "only hold numbers, constants, text and calculations on them.",
)
_DATA_SELECTOR = _BuildTime(
    "the selector after `tracks data`",
    "Beacon reads the data of these entities every tick in a function of its own, so a "
    "`${...}` in the selector can only hold numbers, constants, text and calculations on them.",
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
    declared: Span | None
    """The name at the place that declares it.

    `None` for a name that is part of Beacon, which nothing declares: `sin`
    in `sin(30.0)`, or `position` in `@s.position`.
    """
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


def _number(number: checked.Literal) -> str:
    """A number that is known while building, as a message shows it."""
    return floats.written(number.value) if number.type is Type.FLOAT else str(number.value)


def _smaller_or_larger(
    name: str, left: checked.Expression, right: checked.Expression, type_: Type
) -> checked.Expression:
    """`min` or `max` of two numbers of one type, worked out now when both are known."""
    if isinstance(left, checked.Literal) and isinstance(right, checked.Literal):
        pick = min if name == "min" else max
        return checked.Literal(pick(left.value, right.value), type_)
    return checked.Maths(name, (left, right), type_)


def _fixed_parts(
    value: checked.Expression,
) -> tuple[checked.Literal, checked.Literal, checked.Literal] | None:
    """The three numbers of a vector that is known while building, or `None` when it is not."""
    if not isinstance(value, checked.Vector):
        return None
    x, y, z = value.parts
    if (
        isinstance(x, checked.Literal)
        and isinstance(y, checked.Literal)
        and isinstance(z, checked.Literal)
    ):
        return x, y, z
    return None


def _vector_of(parts: Sequence[checked.Expression | None]) -> checked.Vector | None:
    """The vector of three parts, or `None` when one of them could not be worked out."""
    x, y, z = parts
    if x is None or y is None or z is None:
        return None
    return checked.Vector(x, y, z)


def _not_bool_hint(found: Type) -> str:
    """What to do with a value that should have been a `bool`."""
    if found is Type.VEC3:
        return _VECTOR_BOOL_HINT
    return _TEXT_BOOL_HINT if found is Type.STRING else _BOOL_HINT


def _wrong_type_hint(expected: Type | None, found: Type) -> str | None:
    """What to do about a value of the wrong type, when there is something to say."""
    if expected is Type.BOOL and found in _NUMBERS:
        return _BOOL_HINT
    if expected is Type.BOOL and found is Type.VEC3:
        return _VECTOR_BOOL_HINT
    if expected is Type.INT and found is Type.FLOAT:
        return floats.ROUND_HINT
    if expected is Type.VEC3:
        return _TYPE_HINTS[Type.VEC3]
    if found is Type.VEC3 and expected in _NUMBERS:
        return "To use one number of a `vec3`, name the part: `.x`, `.y` or `.z`."
    return None


def _declared_hint(expected: Type, found: Type) -> str:
    """What to say when a constant or a starting value is not of the declared type."""
    if expected is Type.INT and found is Type.FLOAT:
        return floats.ROUND_HINT
    return _TYPE_HINTS[expected]


def _stored_hint(expected: Type, found: Type) -> str | None:
    """What to say when a value of the wrong type is stored in a variable."""
    if found is Type.STRING:
        return _HOLD_TEXT_HINT
    return _wrong_type_hint(expected, found)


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


def _shown(value: checked.Literal | checked.Vector) -> str:
    """The value of a constant as Beacon code writes it."""
    if isinstance(value, checked.Vector):
        numbers = (_shown(part) for part in value.parts if isinstance(part, checked.Literal))
        return f"vec3({', '.join(numbers)})"
    if value.type is Type.BOOL:
        return "true" if value.value else "false"
    if value.type is Type.FLOAT:
        return floats.written(value.value)
    return str(value.value)


def constant_shown(type_: Type | None, name: str, value: _Constant | None) -> str:
    """A constant as its declaration reads, with the value it was worked out to."""
    if type_ is None and value is not None:
        type_ = _type_of(value)
    start = f"const {type_.value} {name}" if type_ is not None else f"const {name}"
    if value is None:
        return start
    if isinstance(value, checked.Text):
        return f'{start} = "{value.value}"'
    return f"{start} = {_shown(value)}"


def entity_shown(decl: syntax.EntityDecl) -> str:
    """A per-entity value as its declaration reads."""
    if decl.data is not None:
        tracks = f" tracks data {decl.data.path} for {decl.data.selector}"
    elif decl.criterion is not None:
        tracks = f" tracks {decl.criterion}"
    else:
        tracks = ""
    return f"entity {decl.type.value} {decl.name}{tracks}"


def _pasted(value: _Constant) -> str:
    """A value as `${...}` writes it into text: a `bool` is `1` or `0`, as in a command."""
    return value.value if isinstance(value, checked.Text) else checked.pasted(value)


def _in_json(value: _Constant) -> str:
    """A value as `${...}` writes it into a JSON file: a `bool` is `true` or `false` there."""
    if isinstance(value, checked.Text):
        return value.value
    if isinstance(value, checked.Vector):
        # A list of three numbers, which is how JSON holds a position.
        numbers = (
            checked.pasted(part) for part in value.parts if isinstance(part, checked.Literal)
        )
        return f"[{', '.join(numbers)}]"
    return _shown(value) if value.type is Type.BOOL else checked.pasted(value)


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
class _Fact:
    """Something every entity has, named after a selector: `@s.position`, `@s.yaw`."""

    name: str
    """`position`, `yaw`, `pitch`, `direction`, `scale` or `translation`."""
    part: int | None = None
    """For one part of a vector, as in `@s.position.y`: 0, 1 or 2."""

    @property
    def written(self) -> str:
        return self.name if self.part is None else f"{self.name}.{VECTOR_PARTS[self.part]}"

    @property
    def type(self) -> Type:
        whole = self.part is None and ENTITY_FACTS[self.name].startswith("vec3 ")
        return Type.VEC3 if whole else Type.FLOAT

    @property
    def stored(self) -> str:
        """What a store names: `position`, `x`, `yaw`, `scale` or `scale.x`."""
        if self.part is None:
            return self.name
        if self.name == "position":
            return VECTOR_PARTS[self.part]
        return self.written

    @property
    def moves(self) -> bool:
        """Whether `+=` can be a move or a turn from where the entity is, with `~`."""
        return self.name in ("position", "yaw", "pitch")


@dataclass(frozen=True)
class _Owner:
    """A variable or constant that a path with a part after it starts with: the `v` of `v.x`."""

    what: checked.Variable | _Constant | None
    span: Span
    """Where it is declared."""
    kind: str
    shown: str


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
                        if item.type is Type.FLOAT and item.criterion is not None:
                            self.diagnostics.error(
                                f"`{item.name}` is a `float`, so it cannot track "
                                f"`{item.criterion}`",
                                item.span,
                                "Minecraft counts a criterion in whole numbers, and a `float` "
                                "is held as its number of thousandths. Declare it as "
                                f"`entity int {item.name} tracks {item.criterion}`, and write "
                                f"`float(@s.{item.name})` where a `float` is needed.",
                            )
                        if item.type is Type.VEC3:
                            self._check_vector_value(item)
                        data = (
                            None
                            if item.data is None
                            else _Checker(self, module).tracked_data(item.data)
                        )
                        if isinstance(first, EntitySymbol) and first.decl is item:
                            self.entity_values[path] = checked.EntityValue(
                                item.name, item.type, module, item.criterion, data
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

    def _check_vector_value(self, item: syntax.EntityDecl) -> None:
        """Report a `vec3` per-entity value that cannot be built."""
        if item.criterion is not None:
            self.diagnostics.error(
                f"`{item.name}` is a `vec3`, so it cannot track `{item.criterion}`",
                item.span,
                "Minecraft counts a criterion as one whole number, and a `vec3` is three "
                "numbers with decimal places. Declare it as "
                f"`entity int {item.name} tracks {item.criterion}`.",
            )
        # Each part has an objective of its own, named after the value and
        # the part: `<namespace>.<file>.<name>.x`. Only a value `x` of a file
        # `<file>/<name>.bcon` could get the same name, and a file beside a
        # folder of its own name is a mistake already.

    def _variable(self, module: Module, item: syntax.VariableDecl) -> checked.Variable:
        unset = checked.Variable(item.name, item.type, module, None)
        if item.value is None:
            return unset
        checker = _Checker(self, module)
        value = checker.constant_as(
            checker.constant_value(item.value, _START_VALUE), item.type, item.value
        )
        if value is None:
            return unset
        found = _type_of(value)
        if found is not item.type:
            self.diagnostics.error(
                f"`{item.name}` is {_a(item.type)}, but its starting value is {_a(found)}",
                item.value.span,
                _declared_hint(item.type, found),
            )
            return unset
        if isinstance(value, checked.Text):
            # A `string` variable, which the parser has reported.
            return unset
        if isinstance(value, checked.Vector):
            x, y, z = (part.value for part in value.parts if isinstance(part, checked.Literal))
            return checked.Variable(item.name, item.type, module, None, (x, y, z))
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

    def _use(self, span: Span, declared: Span | None, kind: str, shown: str) -> None:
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
        if len(name.parts) > 1:
            owner = self._owner(name.parts[:-1], name.span)
            if owner is not None and self._has_part(owner, name.parts):
                return self._part(name, owner)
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

    def _quiet_path(self, parts: tuple[str, ...]) -> tuple[str, ...] | None:
        """The full path a name or path stands for. Nothing is reported.

        `None` is a path through an `import` line that has a mistake.
        """
        if len(parts) == 1:
            return (*self._module.path, parts[0])
        imported = self._declarations.imported(self._module, parts[0])
        if imported is None:
            return parts
        return None if imported == () else (*imported, *parts[1:])

    def _file_exists(self, parts: tuple[str, ...]) -> bool:
        """Whether a path names something in a file that exists."""
        path = self._quiet_path(parts)
        return path is not None and path[:-1] in self._declarations.modules

    def _owner(self, parts: tuple[str, ...], span: Span) -> _Owner | None:
        """The variable or constant that a path names, when it names one. Nothing is reported."""
        if len(parts) == 1:
            for scope in reversed(self._scopes):
                declared = scope.get(parts[0])
                if declared is None:
                    continue
                if isinstance(declared.what, checked.Variable):
                    shown = f"{declared.what.type.value} {declared.what.name}"
                else:
                    shown = constant_shown(None, parts[0], declared.what)
                return _Owner(declared.what, declared.span, declared.kind, shown)
        path = self._quiet_path(parts)
        if path is None:
            return None
        match self._declarations.symbols.get(path):
            case VariableSymbol(decl=decl):
                return _Owner(
                    self._analyser.variables.get(path),
                    decl.name_span,
                    "a variable",
                    f"{decl.type.value} {decl.name}",
                )
            case ConstantSymbol(decl=decl) as symbol:
                value = self._analyser.constant(symbol, span)
                shown = constant_shown(decl.type, decl.name, value)
                return _Owner(value, decl.name_span, "a constant", shown)
            case _:
                return None

    def _has_part(self, owner: _Owner, parts: tuple[str, ...]) -> bool:
        """Whether the last name of a path is a part of the variable or constant before it.

        `v.x` is a part when `v` is a `vec3`. Any other path is a name in
        another file, when that file exists.
        """
        what = owner.what
        if what is not None:
            found = what.type if isinstance(what, checked.Variable) else _type_of(what)
            if found is Type.VEC3 and parts[-1] in VECTOR_PARTS:
                return True
        return not self._file_exists(parts)

    def _part(self, name: syntax.Name, owner: _Owner) -> checked.Variable | _Constant | None:
        """One part of a `vec3` variable or constant: `offset.x`."""
        self._use(name.span, owner.span, owner.kind, owner.shown)
        what = owner.what
        if what is None:
            return None  # a constant whose value could not be worked out, which was reported
        whole = ".".join(name.parts[:-1])
        part = name.parts[-1]
        found = what.type if isinstance(what, checked.Variable) else _type_of(what)
        if found is not Type.VEC3:
            self._error(
                f"`{whole}` is {_a(found)}, so it has no part `.{part}`", name.span, _NO_PARTS_HINT
            )
            return None
        if part not in VECTOR_PARTS:
            self._error(f"a `vec3` has no part called `{part}`", name.span, _PARTS_HINT)
            return None
        index = VECTOR_PARTS.index(part)
        if isinstance(what, checked.Variable):
            if self._refuse(f"`{name.dotted}` is {owner.kind}", name.span):
                return None
            return checked.variable_parts(what)[index]
        assert isinstance(what, checked.Vector)
        number = what.parts[index]
        assert isinstance(number, checked.Literal)
        return number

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

    def _entity_thing(self, ref: syntax.EntityRef) -> checked.EntityValue | _Fact | None:
        """What the name after a selector stands for.

        A per-entity value that is declared under the name comes first. Then
        one part of a `vec3` value that is declared, and then what every
        entity has: `position`, `yaw`, `pitch`, `direction`, `scale` and
        `translation`.
        """
        parts = ref.parts
        full = self._quiet_path(parts)
        if full is not None and isinstance(self._declarations.symbols.get(full), EntitySymbol):
            return self._entity_value(ref)

        first, last, count = parts[0], parts[-1], len(parts)
        before = self._quiet_path(parts[:-1]) if count > 1 else None
        symbol = None if before is None else self._declarations.symbols.get(before)
        owner = None if before is None else self._analyser.entity_values.get(before)
        if isinstance(symbol, EntitySymbol) and owner is not None:
            vector = owner.type is Type.VEC3
            if (vector and last in VECTOR_PARTS) or not self._file_exists(parts):
                self._use(
                    ref.span, symbol.decl.name_span, "a per-entity value", entity_shown(symbol.decl)
                )
                if not vector:
                    self._error(
                        f"`{ref.selector}.{'.'.join(parts[:-1])}` is {_a(owner.type)}, "
                        f"so it has no part `.{last}`",
                        ref.span,
                        _NO_PARTS_HINT,
                    )
                    return None
                if last not in VECTOR_PARTS:
                    self._error(f"a `vec3` has no part called `{last}`", ref.span, _PARTS_HINT)
                    return None
                return checked.value_parts(owner)[VECTOR_PARTS.index(last)]

        if first in ENTITY_FACTS and count <= 2:
            fact = _Fact(first)
            if count == 1:
                self._use(ref.span, None, _FACT_KIND, ENTITY_FACTS[first])
                return fact
            if fact.type is not Type.VEC3:
                self._error(
                    f"`{ref.selector}.{first}` is a `float`, so it has no part `.{last}`",
                    ref.span,
                    _NO_PARTS_HINT,
                )
                return None
            if last in VECTOR_PARTS:
                self._use(ref.span, None, _FACT_KIND, ENTITY_FACTS[first])
                return _Fact(first, VECTOR_PARTS.index(last))
            if not self._file_exists(parts):
                self._error(f"a `vec3` has no part called `{last}`", ref.span, _PARTS_HINT)
                return None
        return self._entity_value(ref)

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
            value = self.converted(value, parameter.type, written)
            if value is None:
                continue
            found = _type_of(value)
            if found is not parameter.type:
                declared = f"`{call.dotted}` is declared as `{unit.header}`."
                if parameter.type is Type.INT and found is Type.FLOAT:
                    declared += f" {floats.ROUND_HINT}"
                self._error(
                    f"the argument for `{parameter.name}` must be {_a(parameter.type)}, "
                    f"but this is {_a(found)}",
                    written.span,
                    declared,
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
            case syntax.FloatLiteral(value=number):
                return checked.Literal(number, Type.FLOAT)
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
                if self._is_built_in(expression):
                    return self._built_in(expression)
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
                value = self._operand(
                    operand, operator, Type.BOOL if operator == "!" else None, vectors=True
                )
                if value is None:
                    return None
                if operator == "-":
                    return self._negated(value, expression.span)
                if isinstance(value, checked.Literal):
                    # Nothing here comes from the game, so the answer is worked out now.
                    return checked.Literal(1 - value.value, Type.BOOL)
                return checked.Not(value)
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
            elif isinstance(value, checked.Vector) and checked.is_fixed(value):
                # Three numbers that are known: they are written straight in too.
                parts.append(checked.pasted(value))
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
            [checked.pasted(part) if isinstance(part, checked.Literal) else part for part in filled]
        )
        if all(isinstance(part, str) for part in parts):
            return "".join(part for part in parts if isinstance(part, str))
        return checked.Template(tuple(parts))

    def _text(self, literal: syntax.StringLiteral) -> checked.Text | None:
        """Put text in quotes together. What its `${...}` parts hold is pasted in."""
        text = self._known_text(literal.parts, _TEXT_INSERT)
        return None if text is None else checked.Text(text)

    def _known_text(
        self, written: tuple[str | syntax.Insert, ...], place: _BuildTime
    ) -> str | None:
        """Text whose `${...}` parts must be known while building, with them pasted in."""
        pieces: list[str] = []
        failed = False
        for part in written:
            if isinstance(part, str):
                pieces.append(part)
                continue
            value = self.constant_value(part.value, place)
            if value is None:
                failed = True
            else:
                pieces.append(_pasted(value))
        return None if failed else "".join(pieces)

    def tracked_data(self, data: syntax.TrackedData) -> checked.TrackedData | None:
        """What follows `tracks data`, with its `${...}` parts pasted in and checked."""
        path = self._known_text(data.path_parts, _DATA_PATH)
        selector = self._known_text(data.selector_parts, _DATA_SELECTOR)
        if path is None or selector is None or not self._check_tracking(data, path, selector):
            return None
        return checked.TrackedData(path, selector)

    def _check_tracking(self, data: syntax.TrackedData, path: str, selector: str) -> bool:
        """Read the line that reads a tracked value against Minecraft's own list.

        A line Minecraft refuses stops it from loading the whole function
        that reads every tracked value each tick, so a mistake in the
        selector or the path is reported here. The result says whether the
        line fits.
        """
        checker = self._analyser.commands
        if checker is None:
            return True
        before, between = "execute as ", " run data get entity @s "
        text = f"{before}{selector}{between}{path}"
        problem = checker.check(text)
        if problem is None:
            return True
        offset = len(before) + len(selector) + len(between)
        if problem.start >= offset:
            span, written, pasted = data.path_span, data.path, path
        else:
            span, written, pasted, offset = data.selector_span, data.selector, selector, len(before)
        hint = None if problem.hint is None else shown(problem.hint)
        if written == pasted:
            # The text is as it was written, so the mistake can be pointed at.
            start = min(span.start + max(problem.start - offset, 0), span.end)
            end = min(max(span.start + problem.end - offset, start), span.end)
            span = Span(span.file, start, end)
        else:
            reads = f"With its `${{...}}` parts filled in, it reads `{pasted}`."
            hint = reads if hint is None else f"{hint} {reads}"
        self._error(shown(problem.message), span, hint)
        return False

    def _entity_read(self, ref: syntax.EntityRef) -> checked.Expression | None:
        value = self._entity_thing(ref)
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
        if isinstance(value, _Fact):
            return self._fact_read(value, selector)
        return checked.EntityRead(selector, value)

    def _fact_read(self, fact: _Fact, selector: checked.MinecraftText) -> checked.Expression:
        """Where an entity is, how it is turned or how it is drawn, read from the game."""
        match fact.name:
            case "position" | "scale" | "translation":
                if fact.part is not None:
                    return checked.Pose(selector, fact.stored)
                x, y, z = (
                    checked.Pose(selector, _Fact(fact.name, index).stored) for index in range(3)
                )
                return checked.Vector(x, y, z)
            case "direction":
                whole = checked.Direction(selector)
                return whole if fact.part is None else checked.Part(whole, fact.part)
            case _:
                return checked.Pose(selector, fact.name)

    def _operand(
        self,
        operand: syntax.Expression,
        operator: str,
        expected: Type | None,
        side: str = "",
        *,
        vectors: bool = False,
    ) -> checked.Expression | None:
        """Check one side of an operator that needs a given type.

        Without a type, the operator needs a number: an `int` or a `float`.
        With `vectors`, a `vec3` passes as well, for the caller to look at.
        """
        value = self._expression(operand)
        if value is None:
            return None
        found = _type_of(value)
        if expected is None:
            fits = found in _NUMBERS or (vectors and found is Type.VEC3)
        else:
            fits = found is expected
        if isinstance(value, checked.Text) or not fits:
            where = f"the {side} side" if side else "this"
            both = " on both sides" if side else ""
            hint = _not_bool_hint(found) if expected is Type.BOOL else None
            if found is Type.STRING and expected is not Type.BOOL:
                hint = _JOIN_HINT if operator == "+" else None
            needed = "a number" if expected is None else _a(expected)
            self._error(
                f"`{operator}` needs {needed}{both}, but {where} is {_a(found)}",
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
            if (
                left_type in _NUMBERS
                and right_type in _NUMBERS
                and not isinstance(left, checked.Text)
                and not isinstance(right, checked.Text)
            ):
                pair = self._alike(left, right, expression)
                if pair is None:
                    return None
                left, right = pair
            elif left_type is not right_type:
                self._error(
                    f"`{operator}` compares two values of the same type, but the left side is "
                    f"{_a(left_type)} and the right side is {_a(right_type)}",
                    expression.operator_span,
                )
                return None
            elif left_type is Type.VEC3:
                self._error(
                    f"`{operator}` cannot compare `vec3`s", expression.operator_span, _COMPARE_HINT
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

        needs = Type.BOOL if operator in ("&&", "||") else None
        left = self._operand(expression.left, operator, needs, "left", vectors=True)
        right = self._operand(expression.right, operator, needs, "right", vectors=True)
        if left is None or right is None:
            return None
        if needs is None and Type.VEC3 in (checked.type_of(left), checked.type_of(right)):
            return self._vector_binary(expression, left, right)
        if needs is None:
            pair = self._alike(left, right, expression)
            if pair is None:
                return None
            left, right = pair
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
        if operator == "/" and not self._divides_exactly(right, expression.right.span):
            return None
        return checked.Arithmetic(operator, left, right)

    # --- numbers with decimal places ------------------------------------------

    def converted(
        self, value: _Value | None, wanted: Type | None, written: syntax.Expression
    ) -> _Value | None:
        """A value as the type its place wants, where Beacon changes the type by itself.

        That is an `int` where a `float` is wanted. Any other value comes
        back as it is, for the caller to check. `None` means a mistake was
        reported.
        """
        if (
            value is None
            or wanted is not Type.FLOAT
            or isinstance(value, checked.Text)
            or checked.type_of(value) is not Type.INT
        ):
            return value
        return self._to_float(value, written, implied=True)

    def constant_as(
        self, value: _Constant | None, wanted: Type | None, written: syntax.Expression
    ) -> _Constant | None:
        """`converted`, for a value that is worked out while building and stays one."""
        changed = self.converted(value, wanted, written)
        assert changed is None or isinstance(
            changed, checked.Literal | checked.Text | checked.Vector
        )
        return changed

    def _to_float(
        self, value: checked.Expression, written: syntax.Expression, *, implied: bool
    ) -> checked.Expression | None:
        """An `int` as a `float`. `implied` says that the source does not ask for it."""
        if implied and isinstance(written, syntax.Binary) and written.operator == "/":
            self._diagnostics.warning(
                "this division is done on whole numbers, so it rounds down before it "
                "becomes a `float`",
                written.span,
                f"{_WHOLE_DIVISION_HINT} If rounding down is what you want, write "
                "`float(a / b)` and this warning goes away.",
            )
        if isinstance(value, checked.Literal):
            return self._in_range(value.value * floats.SCALE, written.span, Type.FLOAT)
        return checked.ToFloat(value)

    def _alike(
        self, left: checked.Expression, right: checked.Expression, expression: syntax.Binary
    ) -> tuple[checked.Expression, checked.Expression] | None:
        """The two sides of an operator on numbers as one type.

        When one side is a `float`, the other is used as a `float` too.
        """
        if checked.type_of(left) is checked.type_of(right):
            return left, right
        if checked.type_of(left) is Type.INT:
            changed = self._to_float(left, expression.left, implied=True)
            return None if changed is None else (changed, right)
        changed = self._to_float(right, expression.right, implied=True)
        return None if changed is None else (left, changed)

    # --- vectors ----------------------------------------------------------------

    def _negated(self, value: checked.Expression, span: Span) -> checked.Expression | None:
        """`-value`, for a number or a vector. It is worked out now when the value is known."""
        if isinstance(value, checked.Literal):
            return self._in_range(-value.value, span, value.type)
        fixed = _fixed_parts(value)
        if fixed is not None:
            return self._each(lambda part: self._in_range(-part.value, span, Type.FLOAT), fixed)
        return checked.Negate(value)

    def _each(
        self,
        work: Callable[[checked.Literal], checked.Literal | None],
        parts: tuple[checked.Literal, checked.Literal, checked.Literal],
    ) -> checked.Vector | None:
        """A vector whose parts are worked out one by one. It stops at the first mistake."""
        done: list[checked.Expression] = []
        for part in parts:
            result = work(part)
            if result is None:
                return None
            done.append(result)
        return _vector_of(done)

    def _vector_binary(
        self, expression: syntax.Binary, left: checked.Expression, right: checked.Expression
    ) -> checked.Expression | None:
        """An operator with a `vec3` on at least one side."""
        operator = expression.operator
        left_is = checked.type_of(left) is Type.VEC3
        right_is = checked.type_of(right) is Type.VEC3
        match operator:
            case "+" | "-":
                if left_is and right_is:
                    return self._vector_sum(operator, left, right, expression)
                if left_is:
                    side, written, other = "right", expression.right, right
                else:
                    side, written, other = "left", expression.left, left
                self._error(
                    f"`{operator}` needs a `vec3` on both sides here, "
                    f"but the {side} side is {_a(checked.type_of(other))}",
                    written.span,
                    "To change one part, name it, as in `v.x + 1`. To change all three, "
                    "write the other side as a vector: `vec3(x, y, z)`.",
                )
            case "*":
                if left_is and right_is:
                    self._error(
                        "`*` cannot multiply two `vec3`s", expression.operator_span, _TIMES_HINT
                    )
                elif left_is:
                    return self._scaled("*", left, right, expression.right, expression.span)
                else:
                    return self._scaled(
                        "*", right, left, expression.left, expression.span, number_first=True
                    )
            case "/":
                if right_is:
                    self._error("`/` cannot divide by a `vec3`", expression.right.span, _OVER_HINT)
                else:
                    return self._scaled("/", left, right, expression.right, expression.span)
            case "%":
                self._error(
                    "`%` cannot be used on a `vec3`",
                    expression.operator_span,
                    "Take the remainder of one part, as in `v.x % 2`.",
                )
            case _:
                self._error(
                    f"`{operator}` cannot compare `vec3`s",
                    expression.operator_span,
                    "Compare their lengths, as in `length(a) < length(b)`, or their parts.",
                )
        return None

    def _vector_sum(
        self,
        operator: str,
        left: checked.Expression,
        right: checked.Expression,
        expression: syntax.Binary,
    ) -> checked.Expression | None:
        """`left + right` or `left - right` for two vectors."""
        first, second = _fixed_parts(left), _fixed_parts(right)
        if first is None or second is None:
            return checked.Arithmetic(operator, left, right)
        others = iter(second)
        return self._each(
            lambda part: self._calculate(
                operator, part, next(others), expression.span, expression.right.span
            ),
            first,
        )

    def _scaled(
        self,
        symbol: str,
        vector: checked.Expression,
        number: checked.Expression,
        written: syntax.Expression,
        span: Span,
        *,
        number_first: bool = False,
    ) -> checked.Expression | None:
        """A vector times (`*`) a number, or divided by (`/`) one.

        `written` is the number in the source, and `span` the whole sum.
        """
        if checked.type_of(number) is Type.INT:
            changed = self._to_float(number, written, implied=True)
            if changed is None:
                return None
            number = changed
        if symbol == "/" and not self._divides_exactly(number, written.span):
            return None
        fixed = _fixed_parts(vector)
        if fixed is None or not isinstance(number, checked.Literal):
            return checked.Scaled(symbol, vector, number, number_first)
        return self._each(
            lambda part: self._calculate(symbol, part, number, span, written.span), fixed
        )

    def _vector_maths(
        self, call: syntax.Call, arguments: Sequence[_Value | None]
    ) -> checked.Expression | None:
        """A call of a function that is part of Beacon and makes or takes vectors."""
        name = call.parts[0]
        span = call.span
        # Which arguments are vectors. The others are numbers.
        if name == "vec3":
            wanted = (Type.FLOAT, Type.FLOAT, Type.FLOAT)
        elif name == "lerp":
            wanted = (Type.VEC3, Type.VEC3, Type.FLOAT)
        else:
            wanted = (Type.VEC3,) * len(arguments)
        values: list[checked.Expression] = []
        for value, written, kind in zip(arguments, call.arguments, wanted, strict=True):
            if value is None:
                continue
            found = _type_of(value)
            if kind is Type.FLOAT and not isinstance(value, checked.Text) and found is Type.INT:
                changed = self._to_float(value, written, implied=True)
                if changed is None:
                    continue
                value, found = changed, Type.FLOAT
            if isinstance(value, checked.Text) or found is not kind:
                needed = "a number" if kind is Type.FLOAT else "a `vec3`"
                hint = _BUILT_IN[name]
                if name == "lerp":
                    hint = (
                        "`lerp(a, b, t)` goes from one vector to another when both `a` and `b` "
                        "are a `vec3`, and `t` is a number."
                    )
                self._error(
                    f"`{name}` needs {needed} here, but this is {_a(found)}", written.span, hint
                )
            else:
                values.append(value)
        if len(values) != len(arguments):
            return None

        match name:
            case "vec3":
                return checked.Vector(values[0], values[1], values[2])
            case "lerp":
                start, end, share = values
                first, second = _fixed_parts(start), _fixed_parts(end)
                if first is None or second is None or not isinstance(share, checked.Literal):
                    return checked.Maths("lerp", (start, end, share), Type.VEC3)
                ends = iter(second)
                return self._each(lambda part: self._lerp(part, next(ends), share, span), first)
            case "dot":
                first, second = _fixed_parts(values[0]), _fixed_parts(values[1])
                if first is None or second is None:
                    return checked.Maths("dot", (values[0], values[1]), Type.FLOAT)
                total: checked.Literal | None = checked.Literal(0, Type.FLOAT)
                for one, other in zip(first, second, strict=True):
                    product = self._calculate("*", one, other, span, span)
                    if total is None or product is None:
                        return None
                    total = self._calculate("+", total, product, span, span)
                return total
            case "cross":
                first, second = _fixed_parts(values[0]), _fixed_parts(values[1])
                if first is None or second is None:
                    return checked.Maths("cross", (values[0], values[1]), Type.VEC3)
                parts: list[checked.Expression | None] = []
                for index in range(3):
                    after, last = (index + 1) % 3, (index + 2) % 3
                    left = self._calculate("*", first[after], second[last], span, span)
                    right = self._calculate("*", first[last], second[after], span, span)
                    if left is None or right is None:
                        return None
                    parts.append(self._calculate("-", left, right, span, span))
                return _vector_of(parts)
            case _:
                fixed = _fixed_parts(values[0])
                if fixed is None:
                    type_ = Type.FLOAT if name == "length" else Type.VEC3
                    return checked.Maths(name, (values[0],), type_)
                if name == "length":
                    # The true length says whether the answer fits. The sums
                    # of the game would wrap round and give a number that
                    # means nothing.
                    longest = math.isqrt(sum(part.value * part.value for part in fixed))
                    if self._in_range(longest, span, Type.FLOAT) is None:
                        return None
                # Worked out by the same sums as in the game, so that the
                # answer is the one the game would give.
                results = maths.worked_out_all(name, *(part.value for part in fixed))
                numbers = [checked.Literal(result, Type.FLOAT) for result in results]
                return numbers[0] if name == "length" else _vector_of(numbers)

    def _lerp(
        self, start: checked.Literal, end: checked.Literal, share: checked.Literal, span: Span
    ) -> checked.Literal | None:
        """`lerp` of three numbers that are known: `start + (end - start) * share`."""
        apart = self._calculate("-", end, start, span, span)
        part = None if apart is None else self._calculate("*", apart, share, span, span)
        return None if part is None else self._calculate("+", start, part, span, span)

    def _divides_exactly(self, value: checked.Expression, span: Span) -> bool:
        """Report a fixed number that a `float` cannot be divided by exactly.

        The result says whether the division can be built.
        """
        if (
            isinstance(value, checked.Literal)
            and value.type is Type.FLOAT
            and checked.whole(value) is None
            and abs(value.value) > floats.DIVISOR_LIMIT
            and floats.fraction("/", value.value) is None
        ):
            limit = floats.written(floats.DIVISOR_LIMIT)
            self._value_error(
                "a `float` cannot be divided by a number this big",
                span,
                f"Dividing by a number with decimal places is exact from -{limit} to {limit}. "
                "Dividing by a whole number has no such limit.",
            )
            return False
        return True

    def _is_built_in(self, call: syntax.Call) -> bool:
        """Whether a call means a function that is part of Beacon.

        A function that this file declares under the same name comes first.
        """
        if len(call.parts) != 1 or call.parts[0] not in BUILT_IN_FUNCTIONS:
            return False
        own = self._declarations.symbols.get((*self._module.path, call.parts[0]))
        return not isinstance(own, FunctionSymbol)

    def _built_in(self, call: syntax.Call) -> checked.Expression | None:
        """A call of a function that is part of Beacon.

        It is worked out now when its argument is known while building.
        """
        name = call.parts[0]
        self._use(
            call.name_span, None, "a function that is part of Beacon", BUILT_IN_FUNCTIONS[name]
        )
        arguments = [self._expression(argument) for argument in call.arguments]
        takes = _ARGUMENT_COUNTS.get(name, 1)
        if len(arguments) != takes:
            self._error(
                f"`{name}` takes {takes} argument{'' if takes == 1 else 's'}, "
                f"but this call gives {len(arguments)}",
                call.span,
                _BUILT_IN[name],
            )
            return None
        if name not in _CONVERSIONS:
            return self._maths(call, arguments)
        value, written = arguments[0], call.arguments[0]
        if value is None:
            return None
        found = _type_of(value)
        if name == "float":
            if isinstance(value, checked.Text) or found not in _NUMBERS:
                self._error(
                    f"`float` needs a number, but this is {_a(found)}",
                    written.span,
                    _BUILT_IN[name],
                )
                return None
            if found is Type.FLOAT:
                return value
            return self._to_float(value, written, implied=False)
        if isinstance(value, checked.Text) or found is not Type.FLOAT:
            hint = _BUILT_IN[name]
            if found is Type.INT:
                divides = isinstance(written, syntax.Binary) and written.operator == "/"
                hint = (
                    _WHOLE_DIVISION_HINT
                    if divides
                    else "An `int` is a whole number already, so there is nothing to round."
                )
            self._error(f"`{name}` rounds a `float`, but this is {_a(found)}", written.span, hint)
            return None
        if isinstance(value, checked.Literal):
            return checked.Literal(floats.rounded(name, value.value), Type.INT)
        return checked.Round(name, value)

    def _maths(
        self, call: syntax.Call, arguments: Sequence[_Value | None]
    ) -> checked.Expression | None:
        """A call of a maths function that is part of Beacon, with the right number of arguments.

        `abs`, `min`, `max` and `clamp` work on whole numbers when every
        argument is one. Everything else works on `float`s, and an `int` is
        used as one.
        """
        name = call.parts[0]
        if (
            name in _VECTOR_FUNCTIONS
            or name == "vec3"
            or (
                name == "lerp"
                and any(
                    value is not None and _type_of(value) is Type.VEC3 for value in arguments[:2]
                )
            )
        ):
            return self._vector_maths(call, arguments)
        numbers: list[checked.Expression] = []
        for value, written in zip(arguments, call.arguments, strict=True):
            if value is None:
                continue
            if isinstance(value, checked.Text) or checked.type_of(value) not in _NUMBERS:
                self._error(
                    f"`{name}` needs a number here, but this is {_a(_type_of(value))}",
                    written.span,
                    _BUILT_IN[name],
                )
            else:
                numbers.append(value)
        if len(numbers) != len(arguments):
            return None
        type_ = Type.FLOAT
        if name in _KEEP_INT and all(checked.type_of(number) is Type.INT for number in numbers):
            type_ = Type.INT
        else:
            for index, written in enumerate(call.arguments):
                if checked.type_of(numbers[index]) is Type.INT:
                    changed = self._to_float(numbers[index], written, implied=True)
                    if changed is None:
                        return None
                    numbers[index] = changed

        match name:
            case "abs":
                (number,) = numbers
                if isinstance(number, checked.Literal):
                    return self._in_range(abs(number.value), call.span, type_)
                return checked.Maths("abs", (number,), type_)
            case "min" | "max":
                return _smaller_or_larger(name, numbers[0], numbers[1], type_)
            case "clamp":
                number, low, high = numbers
                if (
                    isinstance(low, checked.Literal)
                    and isinstance(high, checked.Literal)
                    and low.value > high.value
                ):
                    self._value_error(
                        f"the lowest value of this `clamp` is {_number(low)}, "
                        f"which is above its highest value, {_number(high)}",
                        call.arguments[1].span,
                        "`clamp(x, low, high)` keeps `x` from `low` to `high`. "
                        "Swap the two values.",
                    )
                    return None
                kept_up = _smaller_or_larger("max", number, low, type_)
                return _smaller_or_larger("min", kept_up, high, type_)
            case "lerp":
                start, end, share = numbers
                if (
                    isinstance(start, checked.Literal)
                    and isinstance(end, checked.Literal)
                    and isinstance(share, checked.Literal)
                ):
                    return self._lerp(start, end, share, call.span)
            case "sqrt":
                (number,) = numbers
                if isinstance(number, checked.Literal) and number.value < 0:
                    self._value_error(
                        "`sqrt` needs a number that is not below zero, "
                        f"but this is {_number(number)}",
                        call.arguments[0].span,
                        "A number below zero has no square root. "
                        "In the game, `sqrt` gives 0 for one.",
                    )
                    return None
            case _:
                pass
        if name in maths.FUNCTIONS and all(
            isinstance(number, checked.Literal) for number in numbers
        ):
            values = [number.value for number in numbers if isinstance(number, checked.Literal)]
            return checked.Literal(maths.worked_out(name, *values), Type.FLOAT)
        return checked.Maths(name, tuple(numbers), type_)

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
        # Everything that comes from the game was refused on the way, so a
        # vector here is three numbers.
        assert isinstance(value, checked.Literal | checked.Text | checked.Vector)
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
        value = self.constant_as(
            self.constant_value(decl.value, _CONSTANT_VALUE), decl.type, decl.value
        )
        if value is not None and _type_of(value) is not decl.type:
            found = _type_of(value)
            self._error(
                f"`{decl.name}` is {_a(decl.type)}, but its value is {_a(found)}",
                decl.value.span,
                _declared_hint(decl.type, found),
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
        if not isinstance(value, checked.Literal) or value.type is not Type.BOOL:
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
        """`left <symbol> right` for two numbers of one type, rounding as the game does."""
        first, second = left.value, right.value
        if symbol in ("/", "%") and second == 0:
            self._value_error("this divides by zero", right_span)
            return None
        decimal = left.type is Type.FLOAT
        match symbol:
            case "+":
                result = first + second
            case "-":
                result = first - second
            case "*":
                result = floats.multiplied(first, second) if decimal else first * second
            case "/":
                result = floats.divided(first, second) if decimal else first // second
            case _:
                result = first % second
        return self._in_range(result, span, left.type)

    def _in_range(self, result: int, span: Span, type_: Type = Type.INT) -> checked.Literal | None:
        """A number that was worked out, when a score can hold it.

        For a `float`, `result` is its number of thousandths.
        """
        if _INT_MIN <= result <= _INT_MAX:
            return checked.Literal(result, type_)
        decimal = type_ is Type.FLOAT
        self._value_error(
            f"this works out to {floats.written(result) if decimal else result}, "
            f"which does not fit in {_a(type_)}",
            span,
            floats.RANGE_HINT if decimal else _RANGE_HINT,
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
                if self._is_built_in(call):
                    errors = self._diagnostics.error_count
                    result = self._built_in(call)
                    if self._diagnostics.error_count == errors:
                        name = call.parts[0]
                        kept = "float" if result is None else checked.type_of(result).value
                        self._error(
                            f"`{name}` gives a value, and this line does nothing with it",
                            call.span,
                            f"Store the value or use it, as in `{kept} result = {name}(...)`.",
                        )
                    return None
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
                piece = checked.pasted(part)
            elif checked.type_of(part) is Type.VEC3:
                # Three numbers with a space between them, each known or not.
                known = part.parts if isinstance(part, checked.Vector) else (None, None, None)
                piece = " ".join(
                    checked.pasted(number) if isinstance(number, checked.Literal) else UNKNOWN
                    for number in known
                )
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
        value = self.converted(self._expression(statement.value), statement.type, statement.value)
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
        if isinstance(statement.target, syntax.EntityRef):
            thing = self._entity_thing(statement.target)
            if isinstance(thing, _Fact):
                return self._assign_fact(statement, statement.target, thing)
        else:
            thing = None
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
                        kept = _type_of(found_name).value
                        start = _START_VALUES[_type_of(found_name)]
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
                entity_value = thing if isinstance(thing, checked.EntityValue) else None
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
                    elif entity_value.data is not None:
                        path = entity_value.data.path
                        self._error(
                            f"`{entity_value.name}` is read from `{path}` in the data of "
                            "the entity, so nothing can be stored in it",
                            ref.span,
                            "Beacon reads it again every tick. To change the entity, use a "
                            f"command, as in `/data modify entity @s {path} set value ...`. "
                            "Minecraft does not let a command change the data of a player.",
                        )
                    else:
                        target = checked.EntityTarget(
                            selector, entity_value, is_single_selector(_selector_text(selector))
                        )
        value = self._expression(statement.value)
        if target is None:
            return None
        operator = statement.operator
        scales = expected is Type.VEC3 and operator in ("*=", "/=")
        value = self.converted(value, Type.FLOAT if scales else expected, statement.value)
        if value is None:
            return None

        found = _type_of(value)
        if expected is Type.VEC3 and operator != "=":
            if not self._vector_change(operator, found, statement):
                return None
            if (
                scales
                and not isinstance(value, checked.Text)
                and not self._can_scale(target, statement, value)
            ):
                return None
        elif operator != "=":
            if expected not in _NUMBERS:
                self._error(
                    f"`{operator}` needs a number, but `{written}` is {_a(expected)}",
                    statement.target.span,
                )
                return None
            if isinstance(value, checked.Text) or found not in _NUMBERS:
                self._error(
                    f"`{operator}` needs a number, but this value is {_a(found)}",
                    statement.value.span,
                )
                return None
            if found is not expected:
                self._error(
                    f"`{written}` is an `int`, but this value is a `float`",
                    statement.value.span,
                    floats.ROUND_HINT,
                )
                return None
            if (
                expected is Type.FLOAT
                and operator in ("*=", "/=")
                and not self._can_scale(target, statement, value)
            ):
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

    def _vector_change(self, operator: str, found: Type, statement: syntax.Assign) -> bool:
        """Check `+=`, `-=`, `*=`, `/=` or `%=` on a `vec3`. The result says whether it fits.

        `found` is the type of the value, after an `int` became a `float`.
        """
        if operator == "%=":
            self._error(
                "`%=` cannot be used on a `vec3`",
                statement.span,
                "Take the remainder of one part, as in `v.x %= 2`.",
            )
            return False
        if operator in ("+=", "-=") and found is not Type.VEC3:
            self._error(
                f"`{operator}` on a `vec3` needs a `vec3`, but this value is {_a(found)}",
                statement.value.span,
                "To change one part, name it, as in `v.x += 1`.",
            )
            return False
        if operator in ("*=", "/=") and found is not Type.FLOAT:
            self._error(
                f"`{operator}` on a `vec3` needs a number, but this value is {_a(found)}",
                statement.value.span,
                _TIMES_HINT if operator == "*=" else _OVER_HINT,
            )
            return False
        return True

    def _assign_fact(
        self, statement: syntax.Assign, ref: syntax.EntityRef, fact: _Fact
    ) -> checked.Assign | None:
        """Store where an entity is, how it is turned or how it is drawn: `@s.yaw += 5`.

        Storing moves or turns the entity, which Minecraft does with `tp`, or
        changes the size or the offset of a display entity, which is a `data`
        command. For the place and the two angles, `+=` is a move or a turn
        from where the entity is, and `-=` is that with the sign changed.
        Everything else but `=` reads the old value first.
        """
        written = f"{ref.selector}.{ref.dotted}"
        operator = statement.operator
        expected = fact.type
        selector = self._minecraft_text(ref.selector_parts, "selector")
        value = self._expression(statement.value)
        if fact.name == "direction" and fact.part is not None:
            self._error(
                f"one part of `{ref.selector}.direction` cannot be stored",
                ref.span,
                "Store the whole direction, as in "
                f"`{ref.selector}.direction = vec3(0.0, 0.0, 1.0)`, or turn the entity "
                f"with `{ref.selector}.yaw` and `{ref.selector}.pitch`.",
            )
            return None
        if fact.name == "direction" and operator != "=":
            self._error(
                f"`{written}` can only be stored with `=`",
                statement.span,
                f"Write the sum out, as in `{written} = {written} + turn`, or turn the "
                f"entity by an angle, as in `{ref.selector}.yaw += 10`.",
            )
            return None
        if selector is None:
            return None
        scales = expected is Type.VEC3 and operator in ("*=", "/=")
        value = self.converted(value, Type.FLOAT if scales else expected, statement.value)
        if value is None:
            return None
        found = _type_of(value)
        if expected is Type.VEC3 and operator != "=":
            if not self._vector_change(operator, found, statement):
                return None
        elif isinstance(value, checked.Text) or found is not expected:
            if operator == "=":
                message = f"`{written}` is {_a(expected)}, but this value is {_a(found)}"
            else:
                message = f"`{operator}` needs a number, but this value is {_a(found)}"
            self._error(message, statement.value.span, _stored_hint(expected, found))
            return None
        if isinstance(value, checked.Text):
            return None

        target = checked.PoseTarget(selector, fact.stored)
        if operator == "=" or (fact.moves and operator == "+="):
            return checked.Assign(target, operator, value, statement.span)
        if fact.moves and operator == "-=":
            negated = self._negated(value, statement.value.span)
            if negated is None:
                return None
            return checked.Assign(target, "+=", negated, statement.span)

        # The old value is read, which takes one entity.
        if not is_single_selector(_selector_text(selector)):
            self._error(
                f"`{ref.selector}` can match several entities, so `{operator}` cannot be done "
                "for all of them at once",
                statement.span,
                f"{_SEVERAL_HINT} For example: "
                f"`as {ref.selector} {{ @s.{ref.dotted} {operator} ... }}`.",
            )
            return None
        old = self._fact_read(fact, selector)
        new: checked.Expression | None
        if expected is Type.VEC3 and operator in ("+=", "-="):
            new = checked.Arithmetic(operator[0], old, value)
        elif expected is Type.VEC3:
            new = self._scaled(operator[0], old, value, statement.value, statement.span)
        elif operator == "/=" and not self._divides_exactly(value, statement.value.span):
            new = None
        else:
            new = checked.Arithmetic(operator[0], old, value)
        return None if new is None else checked.Assign(target, "=", new, statement.span)

    def _can_scale(
        self,
        target: checked.VariableTarget | checked.EntityTarget,
        statement: syntax.Assign,
        value: checked.Expression,
    ) -> bool:
        """Check `*=` or `/=` on a `float`. The result says whether it can be built."""
        operator = statement.operator
        if operator == "/=" and not self._divides_exactly(value, statement.value.span):
            return False
        if (
            isinstance(target, checked.EntityTarget)
            and not target.single
            and isinstance(statement.target, syntax.EntityRef)
            and checked.one_step(operator[0], value) is None
        ):
            ref = statement.target
            self._error(
                f"`{ref.selector}` can match several entities, so `{operator}` by this value "
                "cannot be done for all of them at once",
                statement.span,
                f"{_SEVERAL_HINT} For example: "
                f"`as {ref.selector} {{ @s.{ref.dotted} {operator} ... }}`. "
                "Multiplying or dividing by a whole number works for several entities at once.",
            )
            return False
        return True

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
        value = self.constant_as(
            self.constant_value(start.value, _CONST_FOR_HEADER), start.type, start.value
        )
        if value is not None and _type_of(value) is not start.type:
            self._error(
                f"`{name}` is {_a(start.type)}, but this value is {_a(_type_of(value))}",
                start.value.span,
                _wrong_type_hint(start.type, _type_of(value)),
            )
            value = None
        if isinstance(value, checked.Text | checked.Vector):
            # A `string` or a `vec3` that counts the steps, which the parser has reported.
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
        amount = self.constant_as(
            self.constant_value(change.value, _CONST_FOR_HEADER), current.type, change.value
        )
        if amount is None:
            return None
        symbol = change.operator
        if symbol == "=":
            if not isinstance(amount, checked.Literal) or amount.type is not current.type:
                found = _type_of(amount)
                self._error(
                    f"`{name}` is {_a(current.type)}, but this value is {_a(found)}",
                    change.value.span,
                    _wrong_type_hint(current.type, found),
                )
                return None
            return amount
        if current.type not in _NUMBERS:
            self._error(
                f"`{symbol}` needs a number, but `{name}` is {_a(current.type)}",
                change.target.span,
            )
            return None
        if not isinstance(amount, checked.Literal) or amount.type not in _NUMBERS:
            self._error(
                f"`{symbol}` needs a number, but this value is {_a(_type_of(amount))}",
                change.value.span,
            )
            return None
        if amount.type is not current.type:
            self._error(
                f"`{name}` is an `int`, but this value is a `float`",
                change.value.span,
                floats.ROUND_HINT,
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
                    f"For example: `return {_START_VALUES.get(expected, 'false')}`.",
                )
                return None
            return checked.Return(None, statement.span)

        value = self.converted(self._expression(statement.value), expected, statement.value)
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
                _wrong_type_hint(expected, found),
            )
            return None
        if isinstance(value, checked.Text):
            # Returned from a `string` function, which the parser has reported.
            return None
        return checked.Return(value, statement.span)
