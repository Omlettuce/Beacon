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

from beaconmc import floats
from beaconmc.naming import VECTOR_PARTS
from beaconmc.project import Module
from beaconmc.source import Span
from beaconmc.syntax import EntryKind, Type

# --- what names stand for ----------------------------------------------------


@dataclass(frozen=True, eq=False)
class Variable:
    """A top-level variable, a parameter or a local variable."""

    name: str
    """Its name. For one part of a `vec3`, the name and the part: `offset.x`."""
    type: Type
    module: Module
    owner: str | None
    """The function or entry block it belongs to, or `None` for a top-level variable."""
    start: int | tuple[int, int, int] | None = None
    """For a top-level variable: its starting value, when it has one. For a
    `vec3`, the starting values of its three parts."""


@dataclass(frozen=True)
class TrackedData:
    """Where Beacon reads a per-entity value from every tick: `tracks data Health for @a`."""

    path: str
    """The path in the data of each entity, as `/data get entity` takes it. For one
    part of a `vec3`, the path of the list with the place of the part: `Motion[0]`."""
    selector: str
    """The entities whose data is read."""


@dataclass(frozen=True, eq=False)
class EntityValue:
    """A per-entity value."""

    name: str
    """Its name. For one part of a `vec3`, the name and the part: `velocity.x`."""
    type: Type
    module: Module
    criterion: str | None
    """The scoreboard criterion it tracks, when it tracks one."""
    data: TrackedData | None = None
    """Where in the data of an entity it is read from, when it tracks that. Then
    Minecraft does not change it, and nothing can be stored in it."""
    resource: tuple[str, ...] | None = None
    """For a `resource` of the Origins module, the name of its power as the mod
    names it, without the namespace: `("main", "mana")`, or `("main",
    "smoke_heat")` in a power. Then it is not a score: it is read and changed
    with the mod's commands."""

    def objective(self, namespace: str) -> str:
        """The objective that holds it."""
        return f"{namespace}.{self.module.dotted}.{self.name}"


def variable_parts(variable: Variable) -> tuple[Variable, Variable, Variable]:
    """The three `float`s that a `vec3` variable is made of, each a score of its own."""
    assert variable.type is Type.VEC3
    starts = variable.start if isinstance(variable.start, tuple) else (None, None, None)
    x, y, z = (
        Variable(f"{variable.name}.{part}", Type.FLOAT, variable.module, variable.owner, start)
        for part, start in zip(VECTOR_PARTS, starts, strict=True)
    )
    return x, y, z


def value_parts(value: EntityValue) -> tuple[EntityValue, EntityValue, EntityValue]:
    """The three `float`s that a `vec3` per-entity value is made of, each with its objective."""
    assert value.type is Type.VEC3
    data = value.data
    x, y, z = (
        EntityValue(
            f"{value.name}.{part}",
            Type.FLOAT,
            value.module,
            None,
            None if data is None else TrackedData(f"{data.path}[{index}]", data.selector),
        )
        for index, part in enumerate(VECTOR_PARTS)
    )
    return x, y, z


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
    event: str | None = None
    """For an `on` block of a power: its event, as `on key primary`. Its name
    is then the power's, a slash, `on-` and the sub-power's: `smoke/on-tick`.
    For a test in its `when`, `when-` in place of `on-`."""
    answers: bool = False
    """For a test in the `when` of an `on` block: the function gives back 1 when
    its `return` is true and 0 otherwise, to the command that runs it."""
    life: str | None = None
    """For `on start` and `on stop`: `start` or `stop`. The function first tests
    and sets a score of the power's, so that neither runs twice in a row."""

    @property
    def dotted(self) -> str:
        return f"{self.module.dotted}.{self.name}"

    @property
    def made(self) -> bool:
        """Whether Beacon names the function, as for an entry block: nothing can call it."""
        return self.entry is not None or self.event is not None


# --- expressions -------------------------------------------------------------


@dataclass(frozen=True)
class Literal:
    value: int
    """The number. For a `bool`: 1 for `true`, 0 for `false`. For a `float`:
    its number of thousandths, which is the score that holds it."""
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
    """Both sides have the same type, `int` or `float`, and so has the result."""


@dataclass(frozen=True)
class ToFloat:
    """An `int` used as a `float`: the same number with nothing after the point."""

    operand: Expression


@dataclass(frozen=True)
class Round:
    """`floor(x)`, `round(x)` or `ceil(x)`: the `int` that a `float` is rounded to."""

    mode: str
    """`floor`, `round` or `ceil`."""
    operand: Expression


@dataclass(frozen=True)
class Maths:
    """A call of one of the maths functions that are part of Beacon.

    `clamp` is not one of these: it is the smaller of its highest value and
    the larger of the other two, so it is a `min` of a `max`.
    """

    name: str
    """`abs`, `min`, `max`, `lerp`, `sqrt`, `sin`, `cos`, `atan2` or
    `random`, which work on numbers, or `dot`, `cross`, `length` or
    `normalize`, which take vectors. `lerp` takes two vectors and a number
    as well."""
    arguments: tuple[Expression, ...]
    """For a function on numbers, all of them have the type of the result.
    The two of `random` are `Literal`s, the lowest and highest number, and
    the lowest is below the highest."""
    type: Type
    """`int`, `float` or `vec3`. Only `abs`, `min`, `max` and `random` can be
    an `int`, and only `cross`, `normalize` and `lerp` can be a `vec3`."""


@dataclass(frozen=True)
class Vector:
    """`vec3(x, y, z)`: three `float`s as one value.

    A `vec3` that is known while building is one of these with three
    `Literal`s in it.
    """

    x: Expression
    y: Expression
    z: Expression

    @property
    def parts(self) -> tuple[Expression, Expression, Expression]:
        return self.x, self.y, self.z


@dataclass(frozen=True)
class Scaled:
    """A vector times a number, or divided by one: `v * 2.5`, `v / count`."""

    operator: str
    """`*` or `/`."""
    vector: Expression
    number: Expression
    """A `float`."""
    number_first: bool = False
    """Whether the source has the number on the left, as in `2.5 * v`. It is
    then worked out before the vector."""


@dataclass(frozen=True)
class Part:
    """One part of a vector that is worked out in the game: `@s.direction.y`.

    The part of a variable is not one of these: it is a variable of its own,
    which `variable_parts` gives.
    """

    vector: Expression
    index: int
    """0, 1 or 2, for `x`, `y` or `z`."""


@dataclass(frozen=True)
class Pose:
    """One number of where an entity is, how it is turned or how it is drawn, from the game."""

    selector: MinecraftText
    what: str
    """`x`, `y` or `z` of its position, `yaw` or `pitch`, or a part of the size
    or the offset of a display entity: `scale.x`, `translation.y`."""


@dataclass(frozen=True)
class Direction:
    """The direction an entity looks in, as a vector of length 1: `@s.direction`."""

    selector: MinecraftText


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


@dataclass(frozen=True)
class HasTest:
    """A test of the Origins module: whether an entity the selector finds has a
    power, or an origin in a layer."""

    word: str
    """`power` or `origin`."""
    selector: MinecraftText
    name: Reference
    layer: Reference | None
    """The layer after `in`. Without one, the layer is the build's own."""


type Expression = (
    Literal
    | VariableRead
    | EntityRead
    | CallValue
    | Negate
    | Not
    | Arithmetic
    | ToFloat
    | Round
    | Maths
    | Vector
    | Scaled
    | Part
    | Pose
    | Direction
    | Comparison
    | Logic
    | MinecraftTest
    | HasTest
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
        case Negate(operand=inner) | Arithmetic(left=inner):
            return type_of(inner)
        case ToFloat():
            return Type.FLOAT
        case Round():
            return Type.INT
        case Maths(type=type_):
            return type_
        case Vector() | Scaled() | Direction():
            return Type.VEC3
        case Part() | Pose():
            return Type.FLOAT
        case Not() | Comparison() | Logic() | MinecraftTest() | HasTest():
            return Type.BOOL


def is_fixed(expression: Expression) -> bool:
    """Whether a value is known while building: a number, or a vector of three numbers."""
    return isinstance(expression, Literal) or (
        isinstance(expression, Vector)
        and all(isinstance(part, Literal) for part in expression.parts)
    )


def pasted(value: Literal | Vector) -> str:
    """A value that is known while building, as `${...}` writes it into text for Minecraft.

    A `bool` is `1` or `0`, and a `float` has no more digits than it needs.
    A vector is its three numbers with a space between them, which is how a
    command takes a position.
    """
    if isinstance(value, Vector):
        return " ".join(pasted(part) for part in value.parts if isinstance(part, Literal))
    if value.type is Type.FLOAT:
        return floats.pasted(value.value)
    return str(value.value)


def whole(expression: Expression) -> Expression | None:
    """The `int` that a `float` is a whole number of, when the tree shows that it is one.

    Multiplying or dividing by such a `float` is the same sum on the `int`.
    """
    match expression:
        case ToFloat(operand=operand):
            return operand
        case Literal(value=value, type=Type.FLOAT) if value % floats.SCALE == 0:
            return Literal(value // floats.SCALE, Type.INT)
        case _:
            return None


def one_step(symbol: str, value: Expression) -> tuple[str, Expression] | None:
    """Multiplying or dividing a `float` by a value, as one sum on whole numbers.

    `symbol` is `*` or `/`. The result is the operator to use, `*` or `/`,
    and the `int` to use it with: times 0.5 is `/` and 2. `None` means that
    it takes more than one sum, so more than one scoreboard command.
    """
    number = whole(value)
    if number is not None:
        return symbol, number
    if isinstance(value, Literal):
        found = floats.fraction(symbol, value.value)
        if found is not None and floats.one_command(*found):
            above, below = found
            if below == 1:
                return "*", Literal(above, Type.INT)
            return "/", Literal(above * below, Type.INT)
    return None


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
class PoseTarget:
    """Where the entities a selector picks are, how they are turned, or how they are drawn.

    Storing here moves or turns the entities, or changes the size or the
    offset of display entities: `@s.position`, `@s.scale.y`.
    """

    selector: MinecraftText
    what: str
    """`position`, `direction`, `scale` or `translation`, which take a `vec3`,
    or `x`, `y`, `z`, `yaw`, `pitch`, `scale.x` or `translation.z` and so on,
    which take a `float`."""


@dataclass(frozen=True)
class Assign:
    """Storing a value. Declaring a local variable is one of these too."""

    target: VariableTarget | EntityTarget | PoseTarget
    operator: str
    """`=`, `+=`, `-=`, `*=`, `/=` or `%=`. For a `vec3`, `+=` and `-=` take
    a `vec3`, `*=` and `/=` take a `float`, and there is no `%=`. For a
    `PoseTarget` it is `=` or `+=`."""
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


@dataclass(frozen=True)
class ActionLine:
    """`origins add_velocity { "y": 1.2 }` at the top level of an `on` block of a
    power, with its `${...}` parts filled in. Lowering leaves it to the power's
    file: the code above it and the code below it become functions of their
    own, which the power runs in order with the action between them."""

    name: str
    """The action as it is written: `add_velocity`, or `apoli:add_velocity`."""
    name_span: Span
    text: str
    """The fields, from the `{` to the `}`."""
    places: tuple[tuple[int, Span | int, str], ...]
    """Where the pieces of `text` come from, as for a `JsonFile`."""
    indent: int
    """How many spaces the line with `origins` starts with."""
    span: Span


type Statement = (
    Assign
    | CallStatement
    | If
    | Loop
    | Break
    | Continue
    | Return
    | Context
    | Command
    | Inline
    | ActionLine
)


@dataclass(frozen=True)
class Block:
    statements: tuple[Statement, ...]


def code_runs(block: Block) -> list[ActionLine | tuple[int, Block]]:
    """The top level of an `on` block of a power, cut at its action lines.

    In order: each action line, and each run of code between them with its
    number, counted from 0. A run with no statements is left out, and not
    counted. A block without action lines is one run, number 0.
    """
    found: list[ActionLine | tuple[int, Block]] = []
    run: list[Statement] = []
    number = 0
    for statement in block.statements:
        if isinstance(statement, ActionLine):
            if run:
                found.append((number, Block(tuple(run))))
                number += 1
                run = []
            found.append(statement)
        else:
            run.append(statement)
    if run or not found:
        found.append((number, Block(tuple(run))))
    return found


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
    places: tuple[tuple[int, Span | int, str], ...] = ()
    """Where the pieces of `text` come from, in order: where each starts in
    `text`, then its place in the source, then the piece. The place is an
    offset into the source file for text that is written out, and the span of
    the `${...}` for a value that was pasted in."""
    full: str | None = None
    """The file's full name, for one the compiler writes outside the folder of
    its source file: `origins:origin` for a layer of Origins."""
    check: bool = True
    """Whether a module checks what the file says. Not for the file of a block
    with a mistake in its lines: a field the mistake left out would be
    reported as missing."""

    def id(self, namespace: str) -> str:
        """The file's full name: `mypack:main/fox`."""
        return (
            self.full if self.full is not None else f"{namespace}:{self.module.slashed}/{self.name}"
        )

    def span_of(self, start: int, end: int) -> Span:
        """Where the characters of `text` from `start` up to `end` are in the source.

        A place inside a value that was pasted in is its whole `${...}`, and a
        stretch that runs over several pieces, such as `"${name}"`, reaches
        from the first to the last.
        """
        if not self.places:
            return self.span
        first = self._source_at(start, at_end=False)
        last = self._source_at(max(end, start + 1), at_end=True)
        return Span(self.span.file, first, max(last, first + 1))

    def _source_at(self, place: int, at_end: bool) -> int:
        """The offset in the source of a place in `text`.

        At the end of a stretch, the place is just after its last character,
        which is in the piece that holds the character before it.
        """
        looked_for = place - 1 if at_end else place
        index = max(number for number, (at, _, _) in enumerate(self.places) if at <= looked_for)
        at, origin, piece = self.places[index]
        if isinstance(origin, Span):
            return origin.end if at_end else origin.start
        # A `\${` in the source is `${` in the text, one character shorter.
        before = piece[: place - at]
        return origin + len(before) + before.count("${")


@dataclass(frozen=True)
class Reference:
    """A power, origin or layer that a line of settings names."""

    path: tuple[str, ...]
    """For a Beacon name: the path of its file and its name as the mod names
    it, without the namespace. A sub-power's name is its power's, `_` and its
    own: `("main", "smoke_eyes")`. Empty for a full name."""
    full: str | None
    """A full name as it is written: `origins:no_shield`."""
    span: Span

    def id(self, namespace: str) -> str:
        """The name as the mod reads it: `mypack:main/smoke_eyes`."""
        return self.full if self.full is not None else f"{namespace}:{'/'.join(self.path)}"


@dataclass(frozen=True)
class Field:
    """A line of settings of a `power`, `origin` or `layer` block, as an entry of its file."""

    field: str
    pieces: tuple[tuple[str | Reference, Span], ...]
    """The value as JSON, piece by piece, each with where it comes from: a
    list has a piece for each name in it. A `Reference` is written as its
    name in quotes, once the namespace is known."""
    span: Span
    """The line."""


@dataclass(frozen=True)
class MoreFields:
    """`json { ... }` in a block of settings: more entries of its file, with its
    `${...}` parts filled in."""

    text: str
    """The entries, from the `{` to the `}`."""
    span: Span
    places: tuple[tuple[int, Span | int, str], ...]
    """Where the pieces of `text` come from, as for a `JsonFile`."""
    indent: int
    fields: tuple[str, ...]
    """The names of its entries."""


@dataclass(frozen=True)
class WhenWord:
    """A word in a `when` that is no name of the file: a condition of the Origins
    mod that has no fields, `sneaking`."""

    word: str
    span: Span
    inverted: bool = False


@dataclass(frozen=True)
class WhenCompare:
    """`health < 6` in a `when`: a condition of the Origins mod that compares a number."""

    word: str
    comparison: str
    """As Apoli writes it: `<`, `<=`, `>`, `>=`, `==` or `!=`. The word is on the left."""
    number: Literal
    span: Span
    inverted: bool = False


@dataclass(frozen=True)
class WhenResource:
    """`@s.mana >= 10` in a `when`: the mod's condition on a resource."""

    value: EntityValue
    comparison: str
    """As for `WhenCompare`, with the resource on the left."""
    number: int
    span: Span
    inverted: bool = False


@dataclass(frozen=True)
class WhenTest:
    """Any other test in a `when`: a function that gives back 1 or 0, which the
    mod's `command` condition runs."""

    unit: Unit
    span: Span
    inverted: bool = False


@dataclass(frozen=True)
class WhenGroup:
    """`&&` or `||` in a `when`, between conditions of any of these kinds."""

    every: bool
    """`True` for `&&`, which needs every part, and `False` for `||`."""
    parts: tuple[WhenCondition, ...]
    span: Span
    inverted: bool = False


type WhenCondition = WhenWord | WhenCompare | WhenResource | WhenTest | WhenGroup
"""What follows `when`. `inverted` is a `!` in front of it."""


@dataclass(frozen=True)
class PowerEvent:
    """An `on` block of a power: the sub-power it builds, and the function its code becomes."""

    event: str
    """The word after `on`."""
    key: str | None
    """`primary` or `secondary`, for `on key`."""
    every: int | None
    cooldown: int | None
    name: str
    """The name of its sub-power in the power: `tick`, `key_primary`, `tick_2`."""
    unit: Unit
    span: Span
    """The header."""
    condition: WhenCondition | None = None
    """What follows `when`."""


@dataclass(frozen=True)
class SubPower:
    """A sub-power written as JSON in a `power` block, with its `${...}` parts filled in."""

    name: str
    text: str
    span: Span
    """Its name in the source."""
    places: tuple[tuple[int, Span | int, str], ...]
    """Where the pieces of `text` come from, as for a `JsonFile`."""
    indent: int = 0
    """How many spaces the line with `json` starts with. The lines after it
    are laid out again from there, to sit inside the power's file."""


@dataclass(frozen=True)
class ResourcePower:
    """A `resource` line: a power of its own at the top level of a file, or a
    sub-power of the power it is in."""

    module: Module
    name: str
    lowest: int
    highest: int
    start: int | None
    shown: bool
    span: Span
    """The line."""


@dataclass(frozen=True)
class TogglePower:
    """A `toggle` line: a power of its own at the top level of a file, or two
    sub-powers of the power it is in, one for the key and one that sets the
    value it starts at."""

    module: Module
    name: str
    key: str
    """`primary` or `secondary`."""
    default: bool
    value: EntityValue
    """The `bool` the key flips."""
    span: Span
    """The line."""


type PowerItem = Field | PowerEvent | SubPower | MoreFields | ResourcePower | TogglePower


@dataclass(frozen=True)
class Power:
    """A `power` block of the Origins module."""

    module: Module
    name: str
    span: Span
    """Its name in the declaration."""
    items: tuple[PowerItem, ...]
    """Its settings, `on` blocks and sub-powers, in the order they are written."""


@dataclass(frozen=True)
class Origin:
    """An `origin` block of the Origins module."""

    module: Module
    name: str
    span: Span
    items: tuple[Field | MoreFields, ...]
    layers: tuple[Reference, ...]
    """The layers its `choosable in` line puts it in."""


@dataclass(frozen=True)
class Layer:
    """A `layer` block of the Origins module."""

    module: Module
    name: str
    span: Span
    items: tuple[Field | MoreFields, ...]
    broken: bool = False
    """Whether a line of it had a mistake, which left an entry out of its file."""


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
    """Every JSON file declared with `json`, in the same order. With the
    Origins module, the file of each power is added after analysis."""
    powers: tuple[Power, ...] = ()
    """Every `power` block, in the same order."""
    origins: tuple[Origin, ...] = ()
    """Every `origin` block, in the same order."""
    layers: tuple[Layer, ...] = ()
    """Every `layer` block, in the same order."""
    module_tests: tuple[tuple[str, Span], ...] = ()
    """Every test of the Origins module, `power @s smoke`, with its word, for
    the message when the module is not switched on."""
    full_names: tuple[tuple[str, Reference], ...] = ()
    """Every full name in those tests, with `power`, `origin` or `layer`, for
    the check that one of the pack's own namespace is in the pack."""
    lone_powers: tuple[ResourcePower | TogglePower, ...] = ()
    """The `resource` and `toggle` lines at the top level of a file, which are
    powers of their own, in the same order."""
