"""A small Minecraft scoreboard, to run what the compiler builds.

The packs under `tests/cases/` show which commands a program becomes. They
cannot show that the commands work out the right numbers. For that, a test
lowers a program and runs its functions here.

This follows Minecraft for the instructions that only use scores:

- A score is a 32-bit whole number. Adding, subtracting and multiplying wrap
  round when the answer does not fit.
- `/=` rounds down and `%=` gives an answer with the sign of the divisor, and
  both fail and change nothing when they divide by zero.
- `<` keeps the smaller of two scores, `>` the larger, and `><` swaps them.
- A score that was never set reads as 0 in an operation, and fails every
  test of `execute if score`.
- `return` leaves the function it is in.

Very little here knows about the world. A selector is just a name for one
holder, and `execute as` with one selector runs its command once, with `@s`
standing for that selector. An entity has the numbers a test gives it with
`set_data`, and `data get` reads them as Minecraft does: times the scale,
rounded down, and 0 when there is no such number. A command that is passed on as text is not
run: it is kept in `ran`, so a test can see what would have run, with the
values a macro line inserts written in. Text that shows a score is kept
the way the game fills it in, as text with the number: `{"text":"3"}`, and
with no number when the score was never set. Anything else that needs more
than scores raises `NotImplementedError`.

A value that a macro line inserts is written here as the number its score
stands for. The game works it out as a decimal number, which can add digits
far behind the point.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import replace

from beaconmc import floats
from beaconmc.ir import (
    Add,
    AddObjective,
    Call,
    Condition,
    Constant,
    DefineConstant,
    EntityScore,
    Execute,
    FunctionId,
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
    Text,
)


def wrapped(number: int) -> int:
    """A whole number as a 32-bit score holds it."""
    return (number + 2**31) % 2**32 - 2**31


class _LeftError(Exception):
    """A `return` was run: the function it is in ends here."""


class Scoreboard:
    """The scores of one program. Making it runs the program's setup function."""

    def __init__(self, program: Program) -> None:
        self._program = program
        self._functions = {function.id: function for function in program.functions}
        self._scores: dict[Operand, int] = {}
        self._data: dict[tuple[str, str], float] = {}
        self._stored: dict[int, str] = {}
        self._inserted: dict[int, str] = {}
        self._self: str | None = None
        """What `@s` stands for, inside `execute as`."""
        self.ran: list[str] = []
        """The commands that were passed on as text, in the order they came up."""
        self.returned: int | None = None
        """What the last `return` without a command gave back."""
        self.results: dict[str, int] = {}
        """What a command whose number is stored gives back, by its text. Any
        other such command gives 0, as one that fails does."""
        self.commands = 0
        """How many commands have run so far."""
        self.overflows = 0
        """How many sums so far had an answer that does not fit in a score, and wrapped round."""
        self.draws: list[int] = []
        """The numbers `random value` gives, in order, for a test that needs
        to know them. Once they are used up, a number is drawn with `random`
        below, which is seeded so that a run is always the same."""
        self.random = random.Random(0)
        if program.setup is not None:
            self._call(program.setup)
        self.commands = 0

    # --- for the tests -------------------------------------------------------

    def set(self, name: str, value: int) -> None:
        """Give a score its value: `main:speed` is the variable `speed` of `src/main.bcon`."""
        self._scores[Slot(name)] = value

    def get(self, name: str) -> int:
        """The value of a score. One that was never set reads as 0."""
        return self._scores.get(Slot(name), 0)

    def scores(self) -> dict[Operand, int]:
        """Every score that has been set, as it is now."""
        return dict(self._scores)

    def set_entity(self, selector: str, objective: str, value: int) -> None:
        self._scores[EntityScore(selector, objective)] = value

    def get_entity(self, selector: str, objective: str) -> int:
        return self._scores.get(EntityScore(selector, objective), 0)

    def set_data(self, selector: str, path: str, number: float) -> None:
        """Give an entity a number in its data: `Pos[0]` is the `x` of where it is."""
        self._data[selector, path] = number

    def place(self, selector: str, x: float, y: float, z: float) -> None:
        """Put an entity somewhere."""
        for index, number in enumerate((x, y, z)):
            self.set_data(selector, f"Pos[{index}]", number)

    def turn(self, selector: str, yaw: float, pitch: float) -> None:
        """Turn an entity: `yaw` and `pitch` as Minecraft counts them, in degrees."""
        self.set_data(selector, "Rotation[0]", yaw)
        self.set_data(selector, "Rotation[1]", pitch)

    def run(self, path: str) -> int:
        """Run a function by its path, as in `main/area`. The result is how many commands ran."""
        before = self.commands
        self._call(FunctionId(self._program.namespace, path))
        return self.commands - before

    # --- running -------------------------------------------------------------

    def _call(self, function: FunctionId) -> None:
        try:
            for instruction in self._functions[function].body:
                self._run(instruction)
        except _LeftError:
            pass

    def _text(self, text: Text) -> str:
        """Text for Minecraft, with the values of the macro call written in.

        Inside `execute as`, `@s` is written as the selector it stands for.
        """
        if not isinstance(text, str):
            text = "".join(
                part if isinstance(part, str) else self._inserted[part] for part in text.parts
            )
        return text if self._self is None else text.replace("@s", self._self)

    def _place(self, operand: Operand) -> Operand:
        """A score, with the values of the macro call written into its selector."""
        if isinstance(operand, EntityScore):
            selector = self._text(operand.selector)
            if selector != operand.selector:
                return replace(operand, selector=selector)
        return operand

    def _entity(self, modifier: Modifiers) -> str:
        """The entity that `execute as` with one selector runs its command as."""
        word, _, selector = self._text(modifier.text).partition(" ")
        if word != "as" or not selector or " " in selector:
            raise NotImplementedError("a change of context other than `as` with one selector")
        return selector

    def _shown(self, part: str | Slot) -> str:
        """A piece of text that shows scores, as the game fills it in."""
        if isinstance(part, str):
            return self._text(part)
        number = self._scores.get(self._place(part))
        return json.dumps({"text": "" if number is None else str(number)}, separators=(",", ":"))

    def _read(self, operand: Operand) -> int:
        if isinstance(operand, Constant) and operand not in self._scores:
            raise AssertionError(f"setup does not define the constant {operand.value}")
        return self._scores.get(self._place(operand), 0)

    def _holds(self, condition: Condition) -> bool:
        match condition.check:
            case ScoreMatches(score=score, low=low, high=high):
                score = self._place(score)
                held = score in self._scores and low <= self._scores[score] <= high
            case ScoreCompare(left=left, operator=operator, right=right):
                left, right = self._place(left), self._place(right)
                if left not in self._scores or right not in self._scores:
                    held = False
                else:
                    first, second = self._scores[left], self._scores[right]
                    held = {
                        "<": first < second,
                        "<=": first <= second,
                        "=": first == second,
                        ">=": first >= second,
                        ">": first > second,
                    }[operator]
            case _:
                raise NotImplementedError("a test of the world")
        return held != condition.negated

    def _run(self, instruction: Instruction) -> None:
        self.commands += 1
        match instruction:
            case Set(target=target, value=value):
                self._scores[self._place(target)] = value
            case Add(target=target, amount=amount):
                self._store(target, self._read(target) + amount)
            case Operation(target=target, operator="><", source=source):
                first, second = self._read(target), self._read(source)
                self._scores[self._place(target)] = second
                self._scores[self._place(source)] = first
            case Operation(target=target, operator=operator, source=source):
                self._operate(target, operator, self._read(source))
            case ReadData(target=target, selector=selector, path=path, scale=scale):
                # A command that fails stores 0, and so does a number that is not there.
                number = self._data.get((self._text(selector), path), 0.0)
                self._store(target, math.floor(number * (1 if scale is None else scale)))
            case StoreCondition(target=target, condition=condition):
                self._scores[self._place(target)] = int(self._holds(condition))
            case StoreResult(target=target, command=command):
                text = self._text(command)
                self.ran.append(text)
                self._store(target, self.results.get(text, 0))
            case Random(target=target, low=low, high=high):
                number = self.draws.pop(0) if self.draws else self.random.randint(low, high)
                assert low <= number <= high, f"{number} is not in {low}..{high}"
                self._store(target, number)
            case ScoreCommand(before=before, score=score, after=after):
                # Kept with the number the score holds where the score is named.
                self.ran.append(f"{self._text(before)}{self._read(score)}{after}")
            case RawCommand(text=text):
                self.ran.append(self._text(text))
            case ScoreText(parts=parts):
                self.ran.append("".join(self._shown(part) for part in parts))
            case MacroCommand(parts=parts):
                self.ran.append(self._text(Template(parts)))
            case StoreMacroArgument(index=index, source=source, decimal=decimal):
                number = self._read(source)
                self._stored[index] = floats.pasted(number) if decimal else str(number)
            case MacroCall(function=function):
                outside = self._inserted
                self._inserted = dict(self._stored)
                self._call(function)
                self._inserted = outside
            case Execute(parts=parts, run=run):
                outside = self._self
                try:
                    for part in parts:
                        if isinstance(part, Modifiers):
                            self._self = self._entity(part)
                        elif not self._holds(part):
                            return
                    self.commands -= 1  # the instruction inside counts itself
                    self._run(run)
                finally:
                    self._self = outside
            case Call(function=function):
                self._call(function)
            case Return(run=run, value=value):
                if run is not None:
                    self.commands -= 1
                    self._run(run)
                else:
                    self.returned = value
                raise _LeftError
            case DefineConstant(value=value):
                self._scores[Constant(value)] = value
            case AddObjective():
                pass
            case _:
                raise NotImplementedError(type(instruction).__name__)

    def _operate(self, target: Operand, operator: str, second: int) -> None:
        first = self._read(target)
        match operator:
            case "=":
                result = second
            case "+=":
                result = first + second
            case "-=":
                result = first - second
            case "*=":
                result = first * second
            case "/=" | "%=" if second == 0:
                return  # the command fails
            case "/=":
                result = first // second
            case "%=":
                result = first % second
            case "<":
                result = min(first, second)
            case ">":
                result = max(first, second)
            case _:
                raise NotImplementedError(operator)
        self._store(target, result)

    def _store(self, target: Operand, result: int) -> None:
        """Keep the answer of a sum, as much of it as a score has room for."""
        self.overflows += wrapped(result) != result
        self._scores[self._place(target)] = wrapped(result)
