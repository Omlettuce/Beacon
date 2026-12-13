"""The syntax tree: what the parser makes of one source file.

The tree follows the grammar in sections 3 and 4 of `docs/language.md`. It
records what was written and where. What a name means, and whether the types
fit, is worked out later, in `analysis.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from beaconmc.source import SourceFile, Span


class Type(Enum):
    INT = "int"
    FLOAT = "float"
    """A number with three decimal places. It is held as its number of thousandths."""
    BOOL = "bool"
    STRING = "string"
    """Text. It exists only while building, so only a constant can be one."""
    VEC3 = "vec3"
    """Three `float`s kept together: `x`, `y` and `z`."""


def type_name(type_: Type | None) -> str:
    """A type as Beacon code writes it. No type at all is `void`."""
    return "void" if type_ is None else type_.value


# --- expressions -------------------------------------------------------------


@dataclass(frozen=True)
class IntLiteral:
    value: int
    span: Span


@dataclass(frozen=True)
class FloatLiteral:
    """A number written with a decimal point: `0.25`."""

    value: int
    """The number of thousandths: 250 for `0.25`."""
    span: Span


@dataclass(frozen=True)
class BoolLiteral:
    value: bool
    span: Span


@dataclass(frozen=True)
class Name:
    """A single name such as `steps`, or a path such as `game.round.number`."""

    parts: tuple[str, ...]
    span: Span

    @property
    def dotted(self) -> str:
        return ".".join(self.parts)


@dataclass(frozen=True)
class EntityRef:
    """A per-entity value reached through a selector: `@s.cooldown`."""

    selector: str
    """The selector as it was written: `@e[tag=tail_${i},limit=1]`."""
    selector_span: Span
    parts: tuple[str, ...]
    """The name, or the path to it: `("game", "players", "lives")`."""
    span: Span
    selector_parts: tuple[str | Insert, ...]
    """The plain text of the selector and its `${...}` parts, in order."""

    @property
    def dotted(self) -> str:
        return ".".join(self.parts)


@dataclass(frozen=True)
class Call:
    """`dash()` or `helpers.clamp(x, 0, 10)`.

    Also `floor(x)`, `float(n)` and `vec3(x, y, z)`, which are built in.
    """

    parts: tuple[str, ...]
    name_span: Span
    arguments: tuple[Expression, ...]
    span: Span

    @property
    def dotted(self) -> str:
        return ".".join(self.parts)


@dataclass(frozen=True)
class Unary:
    """`!x` or `-x`."""

    operator: str
    operand: Expression
    span: Span


@dataclass(frozen=True)
class Binary:
    """Two values joined by an operator, such as `a + b` or `a && b`."""

    operator: str
    left: Expression
    right: Expression
    operator_span: Span
    span: Span


@dataclass(frozen=True)
class Test:
    """A Minecraft test: `entity @e[type=zombie,distance=..5]`."""

    text: str
    """The test as it was written."""
    span: Span
    parts: tuple[str | Insert, ...]
    """What goes after `execute if`: the plain text and the `${...}` parts, in order."""


@dataclass(frozen=True)
class Insert:
    """A `${...}`, with the expression inside it.

    It can stand in a command, in text in quotes, in the text of a JSON file
    and in other text for Minecraft: a header, a move, a test or a selector.
    """

    value: Expression
    span: Span


@dataclass(frozen=True)
class StringLiteral:
    """Text in quotes: `"tail_${i}"`."""

    parts: tuple[str | Insert, ...]
    """The plain text and the `${...}` parts, in order. The plain text is what
    the quotes hold, with `\\"`, `\\\\` and `\\${` already `"`, `\\` and `${`."""
    span: Span
    """From the opening quote to the closing quote."""


type Expression = (
    IntLiteral
    | FloatLiteral
    | BoolLiteral
    | StringLiteral
    | Name
    | EntityRef
    | Call
    | Unary
    | Binary
    | Test
)


# --- statements --------------------------------------------------------------


@dataclass(frozen=True)
class Command:
    """A raw Minecraft command: a line that starts with `/`."""

    text: str
    """The command as written, without the slash and with continued lines joined."""
    span: Span
    parts: tuple[str | Insert, ...]
    """The plain text, as it goes into the pack, and the `${...}` parts, in order."""
    origins: tuple[tuple[int, ...], ...] = ()
    """One entry for each part: for plain text, where each of its characters
    is in the file; for a `${...}`, nothing. It is what lets a message about
    one word of a command point at that word."""


@dataclass(frozen=True)
class Local:
    """A variable declared inside a block: `int drawn = 0`."""

    type: Type
    name: str
    name_span: Span
    value: Expression
    span: Span


@dataclass(frozen=True)
class Assign:
    """`x = 1`, `@s.cooldown -= 1`."""

    target: Name | EntityRef
    operator: str
    """`=`, `+=`, `-=`, `*=`, `/=` or `%=`."""
    value: Expression
    span: Span


@dataclass(frozen=True)
class CallStatement:
    """A call whose result, if it has one, is not used."""

    call: Call
    span: Span


@dataclass(frozen=True)
class If:
    condition: Expression
    then: Block
    otherwise: Block | If | ConstIf | None
    """The `else` block, or the `if` of an `else if`."""
    span: Span
    """The header, from `if` to the closing parenthesis."""
    else_span: Span | None
    """The word `else`."""


@dataclass(frozen=True)
class Move:
    """A move in the change part of a loop header: `positioned ^ ^ ^0.1`."""

    text: str
    """The move as it was written."""
    span: Span
    parts: tuple[str | Insert, ...]
    """What goes after `execute`: the plain text and the `${...}` parts, in order."""


@dataclass(frozen=True)
class While:
    condition: Expression
    change: tuple[Assign | Move, ...]
    body: Block
    span: Span
    """The header, from `while` to the closing parenthesis."""


@dataclass(frozen=True)
class For:
    start: Local | Assign
    condition: Expression
    change: tuple[Assign | Move, ...]
    body: Block
    span: Span
    """The header, from `for` to the closing parenthesis."""


@dataclass(frozen=True)
class Break:
    span: Span


@dataclass(frozen=True)
class Continue:
    span: Span


@dataclass(frozen=True)
class Return:
    value: Expression | None
    span: Span


@dataclass(frozen=True)
class Context:
    """A block headed by `execute` modifiers: `as @a at @s { ... }`."""

    header: str
    """The header as it was written."""
    body: Block
    span: Span
    """The header."""
    parts: tuple[str | Insert, ...]
    """What goes after `execute`: the plain text and the `${...}` parts, in order."""


@dataclass(frozen=True)
class ConstantDecl:
    """A constant: `const int SEGMENTS = 6`. At the top level of a file or inside a block."""

    type: Type
    name: str
    name_span: Span
    value: Expression
    span: Span


@dataclass(frozen=True)
class ConstFor:
    """`const for (int i = 0; i < 6; i += 1) { ... }`: the body is copied once for each step."""

    start: Local
    """The first part of the header, which declares the constant that counts the steps."""
    condition: Expression
    change: tuple[Assign, ...]
    body: Block
    span: Span
    """The header, from `const` to the closing parenthesis."""


@dataclass(frozen=True)
class ConstIf:
    """`const if (DEBUG) { ... } else { ... }`: one block is chosen while building."""

    condition: Expression
    then: Block
    otherwise: Block | If | ConstIf | None
    """The `else` block, or the `if` or `const if` that follows `else`."""
    span: Span
    """The header, from `const` to the closing parenthesis."""
    else_span: Span | None
    """The word `else`."""


type Statement = (
    Command
    | Local
    | Assign
    | CallStatement
    | If
    | While
    | For
    | Break
    | Continue
    | Return
    | Context
    | ConstantDecl
    | ConstFor
    | ConstIf
)


@dataclass(frozen=True)
class Block:
    statements: tuple[Statement, ...]
    span: Span
    """From the opening brace to the closing brace."""


# --- declarations ------------------------------------------------------------


@dataclass(frozen=True)
class Parameter:
    type: Type
    name: str
    name_span: Span


@dataclass(frozen=True)
class FunctionDecl:
    """`void dash() { ... }` or `int clamp(int x, int low, int high) { ... }`."""

    return_type: Type | None
    """`None` for a `void` function."""
    name: str
    name_span: Span
    parameters: tuple[Parameter, ...]
    body: Block
    span: Span
    """The header, from the return type to the closing parenthesis."""

    @property
    def header(self) -> str:
        """The header in its standard spelling, for comments in the built pack."""
        parameters = ", ".join(f"{item.type.value} {item.name}" for item in self.parameters)
        return f"{type_name(self.return_type)} {self.name}({parameters})"


@dataclass(frozen=True)
class VariableDecl:
    """A top-level variable: `int ticks_left = 0` or `int high_score`."""

    type: Type
    name: str
    name_span: Span
    value: Expression | None
    """The starting value, when it has one. It is worked out while building."""
    span: Span


@dataclass(frozen=True)
class TrackedData:
    """`data Health for @a` after `tracks`: where in the data of each entity the value is."""

    path: str
    """The path as it was written: `Health`, `Inventory[0].count`."""
    path_parts: tuple[str | Insert, ...]
    """The plain text of the path and its `${...}` parts, in order."""
    path_span: Span
    selector: str
    """The selector after `for`, as it was written: the entities that are read."""
    selector_parts: tuple[str | Insert, ...]
    selector_span: Span


@dataclass(frozen=True)
class EntityDecl:
    """A per-entity value: `entity int cooldown`, `entity int deaths tracks deathCount`,
    `entity float hp tracks data Health for @a`."""

    type: Type
    name: str
    name_span: Span
    criterion: str | None
    """The scoreboard criterion after `tracks`, as Minecraft writes it."""
    span: Span
    data: TrackedData | None = None
    """What follows `tracks data`, when the value is read from the entity's data."""


class EntryKind(Enum):
    LOAD = "load"
    TICK = "tick"


@dataclass(frozen=True)
class EntryBlock:
    """`on load { ... }` or `on tick { ... }`"""

    kind: EntryKind
    body: Block
    span: Span
    """The header: `on load` or `on tick`."""

    @property
    def header(self) -> str:
        """The header in its standard spelling, for comments in the built pack."""
        return f"on {self.kind.value}"


@dataclass(frozen=True)
class ImportDecl:
    """`import game.players` or `import game.players as p`: a short name for another file."""

    parts: tuple[str, ...]
    """The path of the file, from `src/`: `("game", "players")`."""
    path_span: Span
    name: str
    """What the file is called in this file: the last part of the path, or the name after `as`."""
    name_span: Span
    renamed: bool
    """Whether the name was chosen with `as`."""
    span: Span

    @property
    def dotted(self) -> str:
        return ".".join(self.parts)


@dataclass(frozen=True)
class JsonDecl:
    """`json predicate is_sneaking { ... }`: a JSON file that is written into the pack."""

    folder: str
    """The datapack folder for this kind of file, as it is written: `predicate`, `tags/block`."""
    folder_span: Span
    name: str
    name_span: Span
    parts: tuple[str | Insert, ...]
    """The text of the file, from its `{` to its `}`: plain text and `${...}` parts."""
    body_span: Span
    span: Span
    """From `json` to the name."""


type TopItem = (
    FunctionDecl | VariableDecl | EntityDecl | EntryBlock | ConstantDecl | ImportDecl | JsonDecl
)


@dataclass(frozen=True)
class File:
    source: SourceFile
    items: tuple[TopItem, ...]
