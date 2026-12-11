"""The checked tree: a project after its names and types have been worked out.

The syntax tree says what was written. This tree says what it means. A name
is the variable it stands for, a call is the function it calls, and every
expression has a type. `analysis.py` builds it and `lower.py` turns it into
the intermediate representation. Nothing in this tree can be wrong in a way
the user has to be told about.

Nothing that is worked out while building is left in this tree. A constant
is the `Literal` it stands for, a calculation on constants is its result, a
`const for` is the copies of its body and a `const if` is the block that was
chosen.

Text for Minecraft, such as a selector or the header of a context block, is
a `str` when the whole of it is known while building. When a `${...}` in it
holds a value from the game, it is a `Template`.
"""

from __future__ import annotations

from dataclasses import dataclass

from beaconmc.project import Module
from beaconmc.source import Span
from beaconmc.syntax import EntryKind, Type

# --- what names stand for ----------------------------------------------------


@dataclass(frozen=True, eq=False)
class Variable:
    """A top-level variable, a parameter or a local variable."""

    name: str
    type: Type
    module: Module
    owner: str | None
    """The function or entry block it belongs to, or `None` for a top-level variable."""
    start: int | None = None
    """For a top-level variable: its starting value, when it has one."""


@dataclass(frozen=True, eq=False)
class EntityValue:
    """A per-entity value."""

    name: str
    type: Type
    module: Module
    criterion: str | None
    """The scoreboard criterion it tracks, when it tracks one."""


@dataclass(frozen=True, eq=False)
class Unit:
    """A function or an entry block: what becomes a Minecraft function with a name of its own."""

    module: Module
    name: str
    """The function's name. For an entry block: `load-0`, `tick-1` and so on."""
    entry: EntryKind | None
    """Which kind of entry block this is, or `None` for a function."""
    parameters: tuple[Variable, ...]
    return_type: Type | None
    header: str
    """The header in its standard spelling: `int clamp(int x, int low, int high)`."""
    span: Span
    name_span: Span

    @property
    def dotted(self) -> str:
        return f"{self.module.dotted}.{self.name}"


# --- expressions -------------------------------------------------------------


@dataclass(frozen=True)
class Literal:
    value: int
    """The number. For a `bool`: 1 for `true`, 0 for `false`."""
    type: Type


@dataclass(frozen=True)
class Text:
    """The value of text in quotes, after everything in it was pasted in.

    Text exists only while building. The checker writes it into the commands
    that use it, so it is not an `Expression` and the stages after the
    checker never see one.
    """

    value: str


@dataclass(frozen=True)
class Template:
    """Text for Minecraft that holds values from the game: `@e[tag=tail_${i}]`."""

    parts: tuple[str | Expression, ...]
    """Plain text and the values to insert, in order. Constants are pasted in
    already, so at least one part is a value."""


type MinecraftText = str | Template


@dataclass(frozen=True)
class VariableRead:
    variable: Variable


@dataclass(frozen=True)
class EntityRead:
    selector: MinecraftText
    value: EntityValue


@dataclass(frozen=True)
class CallValue:
    """A call whose result is used. The function has a return type."""

    unit: Unit
    arguments: tuple[Expression, ...]
    span: Span


@dataclass(frozen=True)
class Negate:
    """`-x`"""

    operand: Expression


@dataclass(frozen=True)
class Not:
    """`!x`"""

    operand: Expression


@dataclass(frozen=True)
class Arithmetic:
    operator: str
    """`+`, `-`, `*`, `/` or `%`."""
    left: Expression
    right: Expression


@dataclass(frozen=True)
class Comparison:
    operator: str
    """`<`, `<=`, `>`, `>=`, `==` or `!=`."""
    left: Expression
    right: Expression


@dataclass(frozen=True)
class Logic:
    operator: str
    """`&&` or `||`."""
    left: Expression
    right: Expression


@dataclass(frozen=True)
class MinecraftTest:
    text: MinecraftText
    """What goes after `execute if`."""


type Expression = (
    Literal
    | VariableRead
    | EntityRead
    | CallValue
    | Negate
    | Not
    | Arithmetic
    | Comparison
    | Logic
    | MinecraftTest
)


def type_of(expression: Expression) -> Type:
    match expression:
        case Literal(type=type_):
            return type_
        case VariableRead(variable=variable):
            return variable.type
        case EntityRead(value=value):
            return value.type
        case CallValue(unit=unit):
            assert unit.return_type is not None
            return unit.return_type
        case Negate() | Arithmetic():
            return Type.INT
        case Not() | Comparison() | Logic() | MinecraftTest():
            return Type.BOOL


# --- statements --------------------------------------------------------------


@dataclass(frozen=True)
class VariableTarget:
    variable: Variable


@dataclass(frozen=True)
class EntityTarget:
    selector: MinecraftText
    value: EntityValue
    single: bool
    """Whether the selector can match only one entity."""


@dataclass(frozen=True)
class Assign:
    """Storing a value. Declaring a local variable is one of these too."""

    target: VariableTarget | EntityTarget
    operator: str
    """`=`, `+=`, `-=`, `*=`, `/=` or `%=`."""
    value: Expression
    span: Span


@dataclass(frozen=True)
class CallStatement:
    unit: Unit
    arguments: tuple[Expression, ...]
    span: Span


@dataclass(frozen=True)
class If:
    condition: Expression
    then: Block
    otherwise: Block | None
    """The `else` block. An `else if` is a block that holds one `if`."""
    header: str
    """The header as it was written: `if (@s.cooldown > 0)`."""
    span: Span
    else_span: Span | None


@dataclass(frozen=True)
class Loop:
    keyword: str
    """`while` or `for`."""
    start: Assign | None
    """What a `for` loop does before it begins."""
    condition: Expression
    changes: tuple[Assign, ...]
    """The assignments of the change part, in order."""
    moves: tuple[MinecraftText, ...]
    """The moves of the change part, in order."""
    body: Block
    header: str
    """The header as it was written: `while (steps < 100; positioned ^ ^ ^0.1)`."""
    span: Span


@dataclass(frozen=True)
class Break:
    pass


@dataclass(frozen=True)
class Continue:
    pass


@dataclass(frozen=True)
class Return:
    value: Expression | None
    span: Span


@dataclass(frozen=True)
class Context:
    header: str
    """The header as it was written: `as @e[tag=tail_${i}] at @s`."""
    body: Block
    span: Span
    modifiers: MinecraftText
    """What goes after `execute`."""


@dataclass(frozen=True)
class Command:
    parts: tuple[str | Expression, ...]
    """Plain text and the values to insert, in order."""
    span: Span


@dataclass(frozen=True)
class Inline:
    """Statements that run where they stand, with no test and no function of their own.

    It is what is left of a `const for`, whose body was copied once for each
    step, and of a `const if`, of which one block was chosen.
    """

    block: Block


type Statement = (
    Assign | CallStatement | If | Loop | Break | Continue | Return | Context | Command | Inline
)


@dataclass(frozen=True)
class Block:
    statements: tuple[Statement, ...]


# --- the whole project -------------------------------------------------------


@dataclass(frozen=True)
class Body:
    unit: Unit
    block: Block
    left_out_calls: tuple[tuple[Unit, Span], ...] = ()
    """The first call of each function from a block that was left out of the pack.

    Such a call is not built. It still counts for the check that no function
    calls itself, so that the answer does not depend on a constant."""


@dataclass(frozen=True)
class JsonFile:
    """A JSON file declared with `json`, with every `${...}` in it filled in."""

    module: Module
    folder: str
    """The datapack folder for this kind of file, as the source names it: `predicate`."""
    name: str
    text: str
    """The whole file, from its `{` to its `}`."""
    span: Span
    """The name in the declaration, for messages about the file."""
    folder_span: Span
    """The folder in the declaration, for messages about the folder."""


@dataclass(frozen=True)
class Program:
    bodies: tuple[Body, ...]
    """Every function and entry block: file by file in alphabetical order of
    path, top to bottom within a file."""
    variables: tuple[Variable, ...]
    """Every top-level variable, in the same order."""
    entity_values: tuple[EntityValue, ...]
    """Every per-entity value, in the same order."""
    json_files: tuple[JsonFile, ...] = ()
    """Every JSON file declared with `json`, in the same order."""
