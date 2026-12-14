"""The intermediate representation: a program as Minecraft functions.

The stages before this one deal with Beacon source. The stages after it deal
with command text and files. In between, a program is a list of functions,
each with a Minecraft name and a list of instructions, plus the functions
that the load and tick tags run.

Every instruction is one Minecraft command, held as data instead of text.
Where a value lives is data too: a fixed score slot, a score of an entity,
or a constant. `commands.py` writes the text for a Minecraft version.

Text the user wrote for Minecraft, such as a selector or the header of a
context block, is a `str`. When a value from the game is inserted into it, it
is a `Template`, and the instruction that holds it is written as a macro
line: it is the only instruction of a function that is called with the values.

`check` finds programs that are put together wrongly. It is for the tests of
the compiler; a wrong program here is a mistake in the compiler, not in the
user's source.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from beaconmc.source import Span

INT_MIN = -2147483648
INT_MAX = 2147483647

GENERATED_FOLDER = "_beacon"
"""Everything the compiler makes, as opposed to what the user named, is under this folder."""


@dataclass(frozen=True)
class FunctionId:
    """The name of a Minecraft function: `<namespace>:<path>`."""

    namespace: str
    path: str

    def __str__(self) -> str:
        return f"{self.namespace}:{self.path}"


@dataclass(frozen=True)
class Origin:
    """The piece of source a generated function came from."""

    file: str
    line: int
    text: str

    def __str__(self) -> str:
        return f"{self.file}:{self.line}  {self.text}"


def variables_objective(namespace: str) -> str:
    """The objective that holds every variable, parameter and temporary value."""
    return f"{namespace}.vars"


# --- text for Minecraft ------------------------------------------------------


@dataclass(frozen=True)
class Template:
    """Text for Minecraft with values from the game inserted: `@e[tag=tail_<0>]`."""

    parts: tuple[str | int, ...]
    """Plain text, and the numbers of the macro arguments to insert."""


type Text = str | Template


# --- where values live -------------------------------------------------------


@dataclass(frozen=True)
class Slot:
    """A fixed score: the holder `#<name>` in the objective for variables."""

    name: str


@dataclass(frozen=True)
class EntityScore:
    """The score of the entities a selector picks, in the objective of a per-entity value."""

    selector: Text
    objective: str


@dataclass(frozen=True)
class Constant:
    """A number as a score, for commands that only take scores. Setup creates it."""

    value: int


type Location = Slot | EntityScore
type Operand = Slot | EntityScore | Constant


# --- conditions --------------------------------------------------------------


@dataclass(frozen=True)
class ScoreMatches:
    """`score <score> matches <low>..<high>`, both ends included."""

    score: Operand
    low: int
    high: int


@dataclass(frozen=True)
class ScoreCompare:
    """`score <left> <operator> <right>`, with `<`, `<=`, `=`, `>=` or `>`."""

    left: Operand
    operator: str
    right: Operand


@dataclass(frozen=True)
class Test:
    """A Minecraft test, as the user wrote it: `block ~ ~ ~ #minecraft:air`."""

    text: Text


@dataclass(frozen=True)
class Condition:
    """One `if ...` or `unless ...` of an `execute` command."""

    negated: bool
    check: ScoreMatches | ScoreCompare | Test


@dataclass(frozen=True)
class Modifiers:
    """`execute` modifiers as the user wrote them: `as @a at @s`."""

    text: Text


# --- instructions ------------------------------------------------------------


@dataclass(frozen=True)
class RawCommand:
    """A command the user wrote, passed on as it is."""

    text: str


@dataclass(frozen=True)
class Set:
    """Store a number."""

    target: Location
    value: int


@dataclass(frozen=True)
class Add:
    """Add a number, which may be negative."""

    target: Location
    amount: int


@dataclass(frozen=True)
class Operation:
    """`target <operator> source`, with `=`, `+=`, `-=`, `*=`, `/=` or `%=`.

    Three more are Minecraft's own: `<` keeps the smaller of the two in the
    target, `>` keeps the larger, and `><` swaps them, which writes to the
    source as well.
    """

    target: Location
    operator: str
    source: Operand


@dataclass(frozen=True)
class ReadData:
    """Store a number from the data of one entity, such as where it is.

    The number is multiplied by `scale` and rounded down, which is how a
    decimal number of the game becomes the score of a `float`.
    """

    target: Location
    selector: Text
    """The entity. It has to be one that the selector cannot find several of."""
    path: str
    """Where the number is in the entity's data: `Pos[0]`, `Rotation[1]`."""
    scale: int | None
    """`None` writes no scale. Minecraft then rounds a number down, and gives the
    length of a list or of text, and the number of entries in a compound."""


@dataclass(frozen=True)
class StoreResult:
    """Store the number a command gives back. A command that fails gives 0."""

    target: Location
    command: Text


@dataclass(frozen=True)
class Random:
    """Store a number from `low` to `high`, both included, that the game draws.

    `low` is below `high`, and the range holds at most 2147483646 numbers,
    which is what Minecraft's `random value` takes.
    """

    target: Location
    low: int
    high: int


RANDOM_MOST = 2147483646
"""How many numbers `random value` can choose from at most."""


@dataclass(frozen=True)
class ScoreCommand:
    """A command that names a score: the text before it, the score, and the text
    after it. The command reads the score, as `resource operation` of the
    Origins mod does."""

    before: Text
    score: Operand
    """A constant is the score that holds it, which setup defines."""
    after: str = ""


@dataclass(frozen=True)
class ScoreText:
    """A command whose text shows scores, for a version without macro functions.

    Each score is written where it goes as JSON text that shows it, which
    the game fills in when the command runs:
    `{"score":{"name":"#main:kills","objective":"mypack.vars"}}`.
    """

    parts: tuple[str | Slot, ...]


@dataclass(frozen=True)
class StoreCondition:
    """Store 1 when a condition holds and 0 when it does not."""

    target: Location
    condition: Condition


@dataclass(frozen=True)
class Execute:
    """Run an instruction under conditions, in another context, or both."""

    parts: tuple[Condition | Modifiers, ...]
    run: Instruction


@dataclass(frozen=True)
class Call:
    function: FunctionId


@dataclass(frozen=True)
class Return:
    """Leave the function. With `run`: do that first, then leave. Without it, the
    function gives back `value` to the command that ran it."""

    run: Instruction | None
    value: int = 0


@dataclass(frozen=True)
class StoreMacroArgument:
    """Copy a value into storage, as argument number `index` of the next macro call."""

    index: int
    source: Operand
    decimal: bool = False
    """Whether the score holds a `float`. It is then stored as a decimal
    number, which is how Minecraft writes it into the macro line."""


@dataclass(frozen=True)
class MacroCall:
    """Call a macro function with the arguments that were stored."""

    function: FunctionId


@dataclass(frozen=True)
class MacroCommand:
    """A command with values inserted. It is the only instruction of a macro function."""

    parts: tuple[str | int, ...]
    """Plain text, and the numbers of the arguments to insert."""


@dataclass(frozen=True)
class AddObjective:
    """Create a scoreboard objective. Only setup does this."""

    objective: str
    criterion: str


@dataclass(frozen=True)
class DefineConstant:
    """Give a constant its value. Only setup does this."""

    value: int


type Instruction = (
    RawCommand
    | Set
    | Add
    | Operation
    | ReadData
    | StoreResult
    | Random
    | ScoreCommand
    | ScoreText
    | StoreCondition
    | Execute
    | Call
    | Return
    | StoreMacroArgument
    | MacroCall
    | MacroCommand
    | AddObjective
    | DefineConstant
)

OPERATORS = ("=", "+=", "-=", "*=", "/=", "%=", "<", ">", "><")
COMPARISONS = ("<", "<=", "=", ">=", ">")


@dataclass(frozen=True)
class Function:
    id: FunctionId
    comment: str
    """The first line of the file: what this function was made from."""
    body: tuple[Instruction, ...]
    span: Span | None = None
    """For a function the user named: its declaration, for messages about it."""


@dataclass(frozen=True)
class JsonFile:
    """A JSON file the source declares with `json`."""

    kind: str
    """The folder for this kind of file, as the source names it: `predicate`, `tags/block`."""
    path: str
    """Its place under that folder, without the ending: `main/is_sneaking`."""
    text: str
    span: Span | None = None
    """Its name in the source, for messages about it."""
    kind_span: Span | None = None
    """Its folder in the source, for messages about the folder."""
    namespace: str | None = None
    """Its namespace, when it is not the pack's: `origins` for a layer of Origins."""


@dataclass(frozen=True)
class Program:
    namespace: str
    functions: tuple[Function, ...]
    load: tuple[FunctionId, ...]
    """The functions made from `on load` blocks, in the order they run."""
    tick: tuple[FunctionId, ...]
    """The functions made from `on tick` blocks, in the order they run."""
    setup: FunctionId | None = None
    """The function that creates objectives and starting values. It runs first on load."""
    track: FunctionId | None = None
    """The function that reads the per-entity values that track data. It runs first every tick."""
    json_files: tuple[JsonFile, ...] = ()
    """The JSON files the source declares, which go into the pack as they are."""


# --- text dump ---------------------------------------------------------------


def _show_text(text: Text) -> str:
    """Text for Minecraft, with `<0>` where macro argument 0 goes."""
    if isinstance(text, str):
        return text
    return "".join(part if isinstance(part, str) else f"<{part}>" for part in text.parts)


def _show_operand(operand: Operand) -> str:
    match operand:
        case Slot(name):
            return f"#{name}"
        case EntityScore(selector, objective):
            return f"{_show_text(selector)}.{objective}"
        case Constant(value):
            return str(value)


def _show_range(low: int, high: int) -> str:
    if low == high:
        return str(low)
    return f"{'' if low == INT_MIN else low}..{'' if high == INT_MAX else high}"


def _show_condition(condition: Condition) -> str:
    word = "unless" if condition.negated else "if"
    match condition.check:
        case ScoreMatches(score, low, high):
            return f"{word} {_show_operand(score)} in {_show_range(low, high)}"
        case ScoreCompare(left, operator, right):
            return f"{word} {_show_operand(left)} {operator} {_show_operand(right)}"
        case Test(text):
            return f"{word} test {_show_text(text)}"


def show(instruction: Instruction) -> str:
    """One instruction as text, for the dump."""
    match instruction:
        case RawCommand(text):
            return f"raw {text}"
        case Set(target, value):
            return f"set {_show_operand(target)} {value}"
        case Add(target, amount):
            return f"add {_show_operand(target)} {amount}"
        case Operation(target, operator, source):
            return f"{_show_operand(target)} {operator} {_show_operand(source)}"
        case ReadData(target, selector, path, scale):
            times = "" if scale is None else f" * {scale}"
            return f"{_show_operand(target)} = data {_show_text(selector)} {path}{times}"
        case StoreResult(target, command):
            return f"{_show_operand(target)} = result {_show_text(command)}"
        case Random(target, low, high):
            return f"{_show_operand(target)} = random {low}..{high}"
        case ScoreCommand(before, score, after):
            return f"raw {_show_text(before)}<{_show_operand(score)}>{after}"
        case ScoreText(parts):
            shown = (
                part if isinstance(part, str) else f"<{_show_operand(part)}>" for part in parts
            )
            return f"text {''.join(shown)}"
        case StoreCondition(target, condition):
            return f"{_show_operand(target)} = {_show_condition(condition)}"
        case Execute(parts, run):
            shown = [
                f"context {_show_text(part.text)}"
                if isinstance(part, Modifiers)
                else _show_condition(part)
                for part in parts
            ]
            return f"{', '.join(shown)}: {show(run)}"
        case Call(function):
            return f"call {function}"
        case Return(run, value):
            if run is None:
                return "return" if value == 0 else f"return {value}"
            return f"return after {show(run)}"
        case StoreMacroArgument(index, source, decimal):
            return f"argument {index} = {_show_operand(source)}{' as float' if decimal else ''}"
        case MacroCall(function):
            return f"call macro {function}"
        case MacroCommand(parts):
            return f"macro {_show_text(Template(parts))}"
        case AddObjective(objective, criterion):
            return f"objective {objective} {criterion}"
        case DefineConstant(value):
            return f"constant {value}"


def dump(program: Program) -> str:
    """The program as text, for tests and for looking at by eye.

    program hello

    function hello:main/report
      # src/main.bcon:18  void report()
      raw tellraw @a "hi"

    tag load
      hello:_beacon/main/load-0

    tag tick
      (nothing)
    """
    lines = [f"program {program.namespace}"]
    for function in program.functions:
        lines += ["", f"function {function.id}", f"  # {function.comment}"]
        lines += [f"  {show(instruction)}" for instruction in function.body]
    load = [*([program.setup] if program.setup is not None else []), *program.load]
    tick = [*([program.track] if program.track is not None else []), *program.tick]
    for name, tag in (("load", load), ("tick", tick)):
        lines += ["", f"tag {name}"]
        lines += [f"  {entry}" for entry in tag] or ["  (nothing)"]
    for file in program.json_files:
        lines += ["", f"json {file.kind} {program.namespace}:{file.path}"]
        lines += [f"  {line}" for line in file.text.splitlines()]
    return "\n".join(lines) + "\n"


# --- checking ----------------------------------------------------------------


def walk(instruction: Instruction) -> Iterator[Instruction]:
    """An instruction, then the instructions inside it."""
    yield instruction
    match instruction:
        case Execute(run=run):
            yield from walk(run)
        case Return(run=run) if run is not None:
            yield from walk(run)
        case _:
            pass


def operands(instruction: Instruction) -> Iterator[Operand]:
    """Every place one instruction reads or writes, not counting instructions inside it."""
    match instruction:
        case (
            Set(target=target)
            | Add(target=target)
            | ReadData(target=target)
            | StoreResult(target=target)
            | Random(target=target)
        ):
            yield target
        case Operation(target=target, source=source):
            yield target
            yield source
        case StoreCondition(target=target, condition=condition):
            yield target
            yield from _condition_operands(condition)
        case Execute(parts=parts):
            for part in parts:
                if isinstance(part, Condition):
                    yield from _condition_operands(part)
        case StoreMacroArgument(source=source) | ScoreCommand(score=source):
            yield source
        case ScoreText(parts=parts):
            for part in parts:
                if isinstance(part, Slot):
                    yield part
        case _:
            pass


def _condition_operands(condition: Condition) -> Iterator[Operand]:
    match condition.check:
        case ScoreMatches(score=score):
            yield score
        case ScoreCompare(left=left, right=right):
            yield left
            yield right
        case Test():
            pass


def texts(instruction: Instruction) -> Iterator[Text]:
    """Every piece of text the user wrote in one instruction, leaving out instructions inside it."""
    match instruction:
        case RawCommand(text=text):
            yield text
        case ScoreText(parts=parts):
            yield "".join(part for part in parts if isinstance(part, str))
        case MacroCommand(parts=parts):
            yield Template(parts)
        case ReadData(selector=selector):
            yield selector
        case StoreResult(command=command):
            yield command
        case ScoreCommand(before=before):
            yield before
        case StoreCondition(condition=Condition(check=Test(text=text))):
            yield text
        case Execute(parts=parts):
            for part in parts:
                match part:
                    case Modifiers(text=text) | Condition(check=Test(text=text)):
                        yield text
                    case _:
                        pass
        case _:
            pass
    for operand in operands(instruction):
        if isinstance(operand, EntityScore):
            yield operand.selector


def arguments(instruction: Instruction) -> set[int]:
    """The numbers of the macro arguments that an instruction and those inside it insert."""
    return {
        part
        for inner in walk(instruction)
        for text in texts(inner)
        if isinstance(text, Template)
        for part in text.parts
        if isinstance(part, int)
    }


def is_macro(instruction: Instruction) -> bool:
    """Whether an instruction has to be written as a macro line."""
    return any(isinstance(text, Template) for inner in walk(instruction) for text in texts(inner))


def check(program: Program) -> list[str]:
    """What is wrong with a program. An empty list means nothing was found."""
    problems: list[str] = []
    functions: dict[FunctionId, Function] = {}
    for function in program.functions:
        if function.id in functions:
            problems.append(f"{function.id}: there are two functions with this name")
        functions[function.id] = function

    for name, entries in (("load", program.load), ("tick", program.tick)):
        problems += [
            f"tag {name}: {entry} is not a function of the program"
            for entry in entries
            if entry not in functions
        ]

    setup = functions.get(program.setup) if program.setup is not None else None
    if program.setup is not None and setup is None:
        problems.append(f"setup: {program.setup} is not a function of the program")
    if program.track is not None and program.track not in functions:
        problems.append(f"track: {program.track} is not a function of the program")
    objectives: set[str] = set()
    constants: set[int] = set()
    for instruction in setup.body if setup is not None else ():
        match instruction:
            case AddObjective(objective=objective):
                objectives.add(objective)
            case DefineConstant(value=value):
                constants.add(value)
            case _:
                pass

    for function in program.functions:
        where = str(function.id)
        if function.id.namespace != program.namespace:
            problems.append(f"{where}: is not in the namespace of the program")
        macros = [item for item in function.body if is_macro(item)]
        if macros and len(function.body) != 1:
            problems.append(f"{where}: a macro command must be the only instruction")
        stored: set[int] = set()
        for top in function.body:
            for instruction in walk(top):
                if instruction is not top and isinstance(
                    instruction, MacroCommand | AddObjective | DefineConstant
                ):
                    problems.append(f"{where}: `{show(instruction)}` cannot be inside another")
                problems += [
                    f"{where}: {problem}"
                    for problem in _check_instruction(instruction, functions, stored)
                ]
                problems += [
                    f"{where}: `{show(instruction)}`: text with nothing to insert must be "
                    "plain text"
                    for text in texts(instruction)
                    if isinstance(text, Template)
                    and not isinstance(instruction, MacroCommand)
                    and not any(isinstance(part, int) for part in text.parts)
                ]
                if function is not setup and isinstance(instruction, AddObjective | DefineConstant):
                    problems.append(f"{where}: only setup may run `{show(instruction)}`")
                for operand in operands(instruction):
                    match operand:
                        case Slot():
                            needed = variables_objective(program.namespace)
                        case EntityScore(objective=needed):
                            pass
                        case Constant(value=value):
                            needed = variables_objective(program.namespace)
                            if value not in constants:
                                problems.append(f"{where}: setup does not define constant {value}")
                    if needed not in objectives:
                        problems.append(f"{where}: setup does not create objective {needed}")
    return list(dict.fromkeys(problems))


def _check_instruction(
    instruction: Instruction, functions: dict[FunctionId, Function], stored: set[int]
) -> Iterator[str]:
    """Problems with one instruction. `stored` is the macro arguments stored so far."""
    shown = show(instruction)
    match instruction:
        case Set(target=target, value=value):
            yield from _check_target(target, shown)
            if not INT_MIN <= value <= INT_MAX:
                yield f"`{shown}`: the number does not fit in a score"
        case Add(target=target, amount=amount):
            yield from _check_target(target, shown)
            if not -INT_MAX <= amount <= INT_MAX:
                yield f"`{shown}`: the amount cannot be written as add or remove"
        case Operation(target=target, operator=operator, source=source):
            yield from _check_target(target, shown)
            if operator not in OPERATORS:
                yield f"`{shown}`: `{operator}` is not an operation"
            if operator == "><":
                yield from _check_target(source, shown)
        case ReadData(target=target, selector=selector, path=path, scale=scale):
            yield from _check_target(target, shown)
            if not _show_text(selector).strip() or not path.strip():
                yield f"`{shown}`: reading data needs an entity and a path"
            if scale is not None and scale < 1:
                yield f"`{shown}`: the scale has to be 1 or more"
        case StoreResult(target=target, command=command):
            yield from _check_target(target, shown)
            if not _show_text(command).strip():
                yield f"`{shown}`: the command is empty"
        case Random(target=target, low=low, high=high):
            yield from _check_target(target, shown)
            if not (INT_MIN <= low < high <= INT_MAX) or high - low + 1 > RANDOM_MOST:
                yield (
                    f"`{shown}`: `random value` needs 2 to {RANDOM_MOST} numbers in a score's range"
                )
        case ScoreCommand(before=before, after=after):
            if not _show_text(before).strip() or "\n" in _show_text(before) + after:
                yield f"`{shown}`: a command must be one line that starts with its name"
        case StoreCondition(target=target, condition=condition):
            yield from _check_target(target, shown)
            yield from _check_condition(condition, shown)
        case Execute(parts=parts, run=run):
            if not parts:
                yield f"`{shown}`: an execute needs a condition or a context"
            if isinstance(run, Execute):
                yield f"`{shown}`: an execute inside an execute should be one execute"
            for part in parts:
                if isinstance(part, Condition):
                    yield from _check_condition(part, shown)
                elif not _show_text(part.text).strip():
                    yield f"`{shown}`: the context is empty"
        case Call(function=function):
            if function not in functions:
                yield f"`{shown}`: there is no such function"
            elif any(is_macro(item) for item in functions[function].body):
                yield f"`{shown}`: a macro function must be called as a macro"
        case Return(run=run):
            if isinstance(run, Return):
                yield f"`{shown}`: a return inside a return"
        case StoreMacroArgument(index=index):
            stored.add(index)
        case MacroCall(function=function):
            target = functions.get(function)
            if target is None:
                yield f"`{shown}`: there is no such function"
            else:
                needed = {number for item in target.body for number in arguments(item)}
                if not needed:
                    yield f"`{shown}`: the function is not a macro"
                for index in sorted(needed - stored):
                    yield f"`{shown}`: argument {index} was not stored before the call"
            stored.clear()
        case MacroCommand(parts=parts):
            if not any(isinstance(part, int) for part in parts):
                yield f"`{shown}`: a macro command must insert at least one value"
        case RawCommand(text=text):
            if not text.strip() or "\n" in text:
                yield f"`{shown}`: a command must be one line that is not empty"
        case ScoreText(parts=parts):
            text = "".join(part for part in parts if isinstance(part, str))
            if not text.strip() or "\n" in text:
                yield f"`{shown}`: a command must be one line that is not empty"
            if not any(isinstance(part, Slot) for part in parts):
                yield f"`{shown}`: text that shows scores must show at least one"
        case AddObjective() | DefineConstant():
            pass


def _check_target(target: Operand, shown: str) -> Iterator[str]:
    if isinstance(target, Constant):
        yield f"`{shown}`: a constant cannot be written to"


def _check_condition(condition: Condition, shown: str) -> Iterator[str]:
    match condition.check:
        case ScoreMatches(low=low, high=high):
            if not INT_MIN <= low <= high <= INT_MAX:
                yield f"`{shown}`: the range {low}..{high} is not a range of scores"
        case ScoreCompare(operator=operator):
            if operator not in COMPARISONS:
                yield f"`{shown}`: `{operator}` is not a comparison of scores"
        case Test(text=text):
            if not _show_text(text).strip():
                yield f"`{shown}`: the test is empty"
