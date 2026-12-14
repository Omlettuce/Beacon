"""Writing instructions of the intermediate representation as Minecraft commands.

This is the one place that knows what the commands look like. The text is
the syntax of Minecraft 1.21.1. The names of objectives, score holders and
storage are fixed by `docs/output.md`.

So it is also the place that knows what each line needs from the game:
`needs` names the rows of the capability table (`targets/features.toml`) for
one instruction, and `check_target` reports a program that needs something
the target version does not have.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

from beaconmc import floats
from beaconmc.diagnostics import Diagnostics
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
    Instruction,
    MacroCall,
    MacroCommand,
    Modifiers,
    Operand,
    Operation,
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
    Text,
    is_macro,
    variables_objective,
    walk,
)
from beaconmc.source import Span
from beaconmc.target import Target, feature

MACRO_PATH = "macro"
"""Where in storage the values for a macro call go, as `v0`, `v1` and so on."""


def storage(namespace: str) -> str:
    """The storage the compiler uses."""
    return f"{namespace}:{GENERATED_FOLDER}"


def function_text(function: Function, namespace: str) -> str:
    """The content of the `.mcfunction` file of a function."""
    lines = [f"# {function.comment}"]
    lines += [command(instruction, namespace) for instruction in function.body]
    return "\n".join(lines) + "\n"


def _text(text: Text) -> str:
    """Text for Minecraft, with `$(v0)` where macro argument 0 goes."""
    if isinstance(text, str):
        return text
    return "".join(part if isinstance(part, str) else f"$(v{part})" for part in text.parts)


def _score(operand: Operand, namespace: str) -> str:
    """A score as commands name it: the holder, then the objective."""
    match operand:
        case Slot(name):
            return f"#{name} {variables_objective(namespace)}"
        case EntityScore(selector, objective):
            return f"{_text(selector)} {objective}"
        case Constant(value):
            return f"#{value} {variables_objective(namespace)}"


def _shown_score(slot: Slot, namespace: str) -> str:
    """JSON text that shows a score, which the game fills in."""
    score = {"name": f"#{slot.name}", "objective": variables_objective(namespace)}
    return json.dumps({"score": score}, separators=(",", ":"))


def _range(low: int, high: int) -> str:
    if low == high:
        return str(low)
    if (low, high) == (INT_MIN, INT_MAX):
        return f"{low}.."  # `..` on its own is not a range Minecraft reads
    return f"{'' if low == INT_MIN else low}..{'' if high == INT_MAX else high}"


def _condition(condition: Condition, namespace: str) -> str:
    word = "unless" if condition.negated else "if"
    match condition.check:
        case ScoreMatches(score, low, high):
            return f"{word} score {_score(score, namespace)} matches {_range(low, high)}"
        case ScoreCompare(left, comparison, right):
            return f"{word} score {_score(left, namespace)} {comparison} {_score(right, namespace)}"
        case Test(text):
            return f"{word} {_text(text)}"


def command(instruction: Instruction, namespace: str) -> str:
    """One instruction as one line of a function file.

    A line that has values from the game inserted starts with `$`, which is
    how Minecraft marks a macro line.
    """
    line = _line(instruction, namespace)
    return f"${line}" if is_macro(instruction) else line


def _line(instruction: Instruction, namespace: str) -> str:
    match instruction:
        case ScoreText(parts):
            return "".join(
                part if isinstance(part, str) else _shown_score(part, namespace) for part in parts
            )
        case RawCommand(text):
            return text
        case Set(target, value):
            return f"scoreboard players set {_score(target, namespace)} {value}"
        case Add(target, amount):
            # `add` does not take a negative number.
            word = "add" if amount >= 0 else "remove"
            return f"scoreboard players {word} {_score(target, namespace)} {abs(amount)}"
        case Operation(target, operation, source):
            return (
                f"scoreboard players operation {_score(target, namespace)} "
                f"{operation} {_score(source, namespace)}"
            )
        case ReadData() | StoreResult() | Random():
            return f"execute {_store(instruction, namespace)}"
        case ScoreCommand(before, score, after):
            return f"{_text(before)}{_score(score, namespace)}{after}"
        case StoreCondition(target, condition):
            return (
                f"execute store success score {_score(target, namespace)} "
                f"{_condition(condition, namespace)}"
            )
        case Execute(parts, run):
            written = [
                _text(part.text) if isinstance(part, Modifiers) else _condition(part, namespace)
                for part in parts
            ]
            if isinstance(run, ReadData | StoreResult | Random):
                # `store` is a part of `execute` as well, so the two are one command.
                return f"execute {' '.join(written)} {_store(run, namespace)}"
            return f"execute {' '.join(written)} run {_line(run, namespace)}"
        case Call(function):
            return f"function {function}"
        case Return(run):
            if run is None:
                return f"return {instruction.value}"
            return f"return run {_line(run, namespace)}"
        case StoreMacroArgument(index, source, decimal):
            stored_as = floats.STORED_AS if decimal else "int 1"
            return (
                f"execute store result storage {storage(namespace)} {MACRO_PATH}.v{index} "
                f"{stored_as} run scoreboard players get {_score(source, namespace)}"
            )
        case MacroCall(function):
            return f"function {function} with storage {storage(namespace)} {MACRO_PATH}"
        case MacroCommand(parts):
            return _text(Template(parts))
        case AddObjective(objective, criterion):
            return f"scoreboard objectives add {objective} {criterion}"
        case DefineConstant(value):
            return f"scoreboard players set {_score(Constant(value), namespace)} {value}"


def _store(instruction: ReadData | StoreResult | Random, namespace: str) -> str:
    """The `store` and `run` parts of the `execute` command that stores a result."""
    store = f"store result score {_score(instruction.target, namespace)}"
    if isinstance(instruction, StoreResult):
        return f"{store} run {_text(instruction.command)}"
    if isinstance(instruction, Random):
        return f"{store} run random value {instruction.low}..{instruction.high}"
    times = "" if instruction.scale is None else f" {instruction.scale}"
    return f"{store} run data get entity {_text(instruction.selector)} {instruction.path}{times}"


# --- what the commands need from the game -------------------------------------


def needs(instruction: Instruction) -> Iterator[str]:
    """The rows of the capability table that the line of an instruction needs.

    This goes with `_line` above: a change to how an instruction is written
    is a change to what it needs.
    """
    yield "commands"
    for inner in walk(instruction):
        match inner:
            case Return(run=None):
                yield "return"
            case Return():
                yield "return"
                yield "return_run"
            case StoreMacroArgument():
                yield "storage"
            case MacroCall() | MacroCommand():
                yield "macros"
            case ReadData():
                yield "data"
            case Random():
                yield "random"
            case _:
                pass
    if is_macro(instruction):
        yield "macros"


def check_target(program: Program, target: Target, at: Span, diagnostics: Diagnostics) -> None:
    """Report what a program needs that the target version does not have.

    Each feature is reported once, at the first function that needs it. A
    function the compiler made for a block comes after the function the
    block is in, and is reported there. The setup function comes first and
    has no place in the source: it is reported at `at`.
    """
    reported: set[str] = set()
    place = at
    for function in program.functions:
        if function.span is not None:
            place = function.span
        for instruction in function.body:
            for key in needs(instruction):
                if key in reported:
                    continue
                reported.add(key)
                needed = feature(key)
                if target.has(needed):
                    continue
                diagnostics.error(
                    f"Minecraft {target.version} does not have {needed.what}",
                    place,
                    f"Beacon needs this for {needed.used_for}, and it came with Minecraft "
                    f"{needed.since}. Build for that version or a newer one.",
                )
