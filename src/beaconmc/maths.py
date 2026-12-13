"""The maths functions that a pack gets as functions of its own.

`sqrt`, `sin`, `cos`, `atan2`, `length` and `normalize` each take between
sixteen and fifty-three scoreboard commands. So a pack that uses one of them
gets it once, as a function under `_beacon/built-in/`, and every place that
uses it calls that function. The arguments go into scores that belong to the
function, and it leaves its answer in another, or for `normalize` in the
three scores of its argument. Nothing else is touched: no entity, no storage
and no other score.

Every number here is a `float` as a score holds it, a number of thousandths.
An angle is in degrees, so its score is a number of thousandths of a degree.

When the arguments are known while building, `worked_out` runs the same
instructions here. So a value that is worked out while building is the value
the game would give, to the last digit.

A sum in the game is done in 32 bits, and one that does not fit wraps round.
Only `length` counts on that, in its last step, which its text explains. No
other step of any function here leaves the range of a score.

The constants were found by trying them with every step done in whole
numbers, as the game does it, and keeping the ones with the smallest largest
error. `tests/test_maths.py` measures how far each function is from the true
answer, and checks that no step leaves the range of a score.
"""

from __future__ import annotations

from dataclasses import dataclass

from beaconmc.ir import (
    GENERATED_FOLDER,
    INT_MAX,
    INT_MIN,
    Add,
    Condition,
    Constant,
    Execute,
    Function,
    FunctionId,
    Instruction,
    Operand,
    Operation,
    Return,
    ScoreCompare,
    ScoreMatches,
    Set,
    Slot,
    StoreCondition,
)
from beaconmc.naming import BUILT_IN_FUNCTIONS

FOLDER = "built-in"
"""The folder of these functions under `_beacon/`, and the first part of the
names of their scores. It has a hyphen, which a name in a Beacon program
cannot have, so neither can be the same as something a program declares."""


@dataclass(frozen=True)
class BuiltIn:
    """One of the functions, as a pack gets it."""

    name: str
    parameters: tuple[Slot, ...]
    """The scores its arguments go into, in the order of the arguments. A
    vector takes three, for `x`, `y` and `z`."""
    results: tuple[Slot, ...]
    """The scores it leaves its answer in: one for a number, three for a vector."""
    body: tuple[Instruction, ...]

    @property
    def result(self) -> Slot:
        """The score it leaves its answer in, when the answer is one number."""
        (only,) = self.results
        return only

    @property
    def comment(self) -> str:
        """The first line of its file."""
        names = [f"#{parameter.name}" for parameter in self.parameters]
        reads = " and ".join(part for part in (", ".join(names[:-1]), names[-1]) if part)
        if self.results == self.parameters:
            leaves = "the same three scores" if len(names) == 3 else "the same score"
        else:
            leaves = " and ".join(f"#{result.name}" for result in self.results)
        return (
            f"Part of Beacon: `{BUILT_IN_FUNCTIONS[self.name]}`. "
            f"It reads {reads} and leaves its answer in {leaves}."
        )


def function_id(namespace: str, name: str) -> FunctionId:
    """The Minecraft function that one of these becomes."""
    return FunctionId(namespace, f"{GENERATED_FOLDER}/{FOLDER}/{name}")


def function(namespace: str, name: str) -> Function:
    """One of these functions, for a pack that uses it."""
    built_in = FUNCTIONS[name]
    return Function(function_id(namespace, name), built_in.comment, built_in.body)


# --- writing the instructions ---------------------------------------------------


def _slots(function_name: str, *names: str) -> tuple[Slot, ...]:
    return tuple(Slot(f"{FOLDER}:{function_name}.{name}") for name in names)


def _do(target: Slot, operator: str, source: Slot | int) -> Operation:
    """`target <operator> source`, where the source may be a fixed number."""
    return Operation(target, operator, Constant(source) if isinstance(source, int) else source)


def _when(score: Slot, low: int, high: int, run: Instruction) -> Execute:
    """Do something only when a score is from `low` to `high`."""
    return Execute((Condition(False, ScoreMatches(score, low, high)),), run)


# --- the square root -----------------------------------------------------------


def _sqrt() -> BuiltIn:
    """The square root, within 0.001 and exact when the root has three decimal places.

    The score of the answer is the root of 1000 times the score of the
    number, and that product does not fit in a score. So the root is found
    in two parts.

    First a rough root. A copy of the number is multiplied by a power of 4
    until it is from 2^29 to 2^31, which keeps as many of its digits as a
    score has room for. A straight line gives the root of that to within 5
    in 100, and one step of Newton's method, `(root + number / root) / 2`,
    to within 1 in 1000. Dividing by the power of 2 that goes with the power
    of 4, and multiplying by the root of 1000, gives a rough root of the
    full product. The 1000 that the root of 1000 is scaled by is in the
    divisor from the start.

    Then one more step of Newton's method on the full product, which
    doubles the number of right digits. The product is divided by the rough
    root without ever being written down: the number is split into a
    multiple of the root and what is left over, and each part is multiplied
    by 1000 after it is divided, or before, whichever fits.

    The answer is never below the true root rounded down, and never more
    than 1 above it. A number that is not above zero gives 0.
    """
    x, out, scaled, divisor, high = _slots("sqrt", "x", "out", "scaled", "divisor", "high")
    body: list[Instruction] = [
        _when(x, INT_MIN, 0, Return(Set(out, 0))),
        _do(scaled, "=", x),
        Set(divisor, 1000),
    ]
    for below, by, root in (
        (2**15, 2**16, 2**8),
        (2**23, 2**8, 2**4),
        (2**27, 16, 4),
        (2**29, 4, 2),
    ):
        # The divisor first: its test reads the copy before the copy changes.
        body.append(_when(scaled, INT_MIN, below - 1, _do(divisor, "*=", root)))
        body.append(_when(scaled, INT_MIN, below - 1, _do(scaled, "*=", by)))
    body += [
        # The straight line: the root of a number from 2^29 to 2^31.
        _do(out, "=", scaled),
        _do(out, "/=", 69505),
        Add(out, 16411),
        # One step for the scaled copy, which is not needed afterwards.
        _do(scaled, "/=", out),
        _do(out, "+=", scaled),
        _do(out, "/=", 2),
        # The rough root of the full product. 31623 is the root of 1000, times 1000.
        _do(out, "*=", 31623),
        _do(out, "/=", divisor),
        # One step for the full product: `1000 * x / out` in two parts.
        _do(high, "=", x),
        _do(high, "/=", out),
        _do(high, "*=", 1000),
        _do(scaled, "=", x),
        _do(scaled, "%=", out),
        _do(scaled, "*=", 1000),
        _do(scaled, "/=", out),
        _do(out, "+=", high),
        _do(out, "+=", scaled),
        _do(out, "/=", 2),
    ]
    return BuiltIn("sqrt", (x,), (out,), tuple(body))


# --- the sine and the cosine ---------------------------------------------------


def _wave(x: Slot, out: Slot) -> list[Instruction]:
    """Leave in `out` the cosine of the angle in `x`, which is from -90 to 90 degrees.

    With `v` for minus the square of half the angle, divided by 160000, the
    score of the cosine is very nearly

        1000 + v * (157321 + v * (166906 + v) / 65536) / 1614172

    This is the cosine's series up to the sixth power, with the constants
    moved a little so that the largest error is as small as it can be.
    Starting from minus the square makes every step an addition.

    The last division rounds to the nearest thousandth. For that, half of
    1614172 is added before it, and the 1000 is added before it as well, as
    1000 times 1614172, which saves a command.
    """
    return [
        _do(x, "/=", 2),  # the square of 90000 does not fit in a score
        _do(x, "*=", x),
        _do(x, "/=", -160000),
        _do(out, "=", x),
        Add(out, 166906),
        _do(out, "*=", x),
        _do(out, "/=", 65536),
        Add(out, 157321),
        _do(out, "*=", x),
        Add(out, 1000 * 1614172 + 1614172 // 2),
        _do(out, "/=", 1614172),
    ]


def _sin() -> BuiltIn:
    """The sine of an angle in degrees, within 0.0006.

    The angle is brought into one turn. The second half of a turn is the
    first half with the sign changed, and the sine of an angle in the first
    half is the cosine of the angle less 90 degrees.
    """
    x, out, flip = _slots("sin", "x", "out", "flip")
    body = [
        _do(x, "%=", 360000),
        StoreCondition(flip, Condition(False, ScoreMatches(x, 180000, INT_MAX))),
        _when(flip, 1, 1, Add(x, -180000)),
        Add(x, -90000),
        *_wave(x, out),
        _when(flip, 1, 1, _do(out, "*=", -1)),
    ]
    return BuiltIn("sin", (x,), (out,), tuple(body))


def _cos() -> BuiltIn:
    """The cosine of an angle in degrees, within 0.0006.

    The angle is brought into one turn. From 90 to 270 degrees the cosine is
    that of the angle less 180 degrees with the sign changed, and from 270
    degrees on it is that of the angle less a whole turn.
    """
    x, out, flip = _slots("cos", "x", "out", "flip")
    body = [
        _do(x, "%=", 360000),
        StoreCondition(flip, Condition(False, ScoreMatches(x, 90001, 269999))),
        _when(flip, 1, 1, Add(x, -180000)),
        _when(x, 270000, INT_MAX, Add(x, -360000)),
        *_wave(x, out),
        _when(flip, 1, 1, _do(out, "*=", -1)),
    ]
    return BuiltIn("cos", (x,), (out,), tuple(body))


# --- the angle of a direction --------------------------------------------------


def _atan2() -> BuiltIn:
    """The angle of the direction `x` along and `y` up, in degrees, within 0.005.

    The answer is from -180 to 180: 0 along `x`, 90 along `y`. Two zeros
    give 0.

    Only an angle from 0 to 45 degrees is worked out. The larger of the two
    numbers without their signs divides the smaller, which gives a ratio
    from 0 to 1. The three steps after that undo it: swapping the two is the
    angle taken from 90 degrees, a negative `x` is the angle taken from 180
    degrees, and a negative `y` changes the sign.

    The ratio is a number out of 32768. For the division, the smaller
    number is multiplied by 32768 first, so both are first divided by
    whatever brings the larger one below 65536.

    With `r` for the ratio and `v` for minus its square, divided by 90000,
    the angle is very nearly

        r * (56874 + v * (103146 + v * (153952 + v * (49480 + v) / 8192) / 32768) / 65536) / 32531

    This is the arc tangent's series up to the ninth power, with the
    constants moved so that the largest error is as small as it can be and
    a ratio of 1 gives 45 degrees exactly.
    """
    y, x, out, larger, smaller, swapped = _slots(
        "atan2", "y", "x", "out", "larger", "smaller", "swapped"
    )
    body = [
        _do(larger, "=", x),
        _when(larger, INT_MIN, -1, _do(larger, "*=", -1)),
        _do(smaller, "=", y),
        _when(smaller, INT_MIN, -1, _do(smaller, "*=", -1)),
        StoreCondition(swapped, Condition(False, ScoreCompare(smaller, ">", larger))),
        _when(swapped, 1, 1, _do(smaller, "><", larger)),
        _when(larger, 0, 0, Return(Set(out, 0))),
        # Bring the larger one below 65536. `out` is free until the sum starts.
        _do(out, "=", larger),
        _do(out, "/=", 65536),
        Add(out, 1),
        _do(larger, "/=", out),
        _do(smaller, "/=", out),
        # The ratio, in `smaller`. Then minus its square, in `larger`.
        _do(smaller, "*=", 32768),
        _do(smaller, "/=", larger),
        _do(larger, "=", smaller),
        _do(larger, "*=", smaller),
        _do(larger, "/=", -90000),
        _do(out, "=", larger),
        Add(out, 49480),
        _do(out, "*=", larger),
        _do(out, "/=", 8192),
        Add(out, 153952),
        _do(out, "*=", larger),
        _do(out, "/=", 32768),
        Add(out, 103146),
        _do(out, "*=", larger),
        _do(out, "/=", 65536),
        Add(out, 56874),
        _do(out, "*=", smaller),
        Add(out, 32531 // 2),
        _do(out, "/=", 32531),
        _when(swapped, 1, 1, _do(out, "*=", -1)),
        _when(swapped, 1, 1, Add(out, 90000)),
        _when(x, INT_MIN, -1, _do(out, "*=", -1)),
        _when(x, INT_MIN, -1, Add(out, 180000)),
        _when(y, INT_MIN, -1, _do(out, "*=", -1)),
    ]
    return BuiltIn("atan2", (y, x), (out,), tuple(body))


# --- the length of a vector ----------------------------------------------------

_LARGEST = 26751
"""The largest part of a vector, after it is brought to a size whose square
fits. Three squares of one more than this still fit in a score, and it is
odd, which keeps a vector that was divided from being multiplied again."""
LENGTH_LIMIT = 2_000_000
"""`length` is within 0.001 when no part of the vector is beyond this many
thousandths, on either side of zero."""


def _resized(
    parts: tuple[Slot, Slot, Slot], largest: Slot, divisor: Slot, factor: Slot
) -> list[Instruction]:
    """Bring a vector to a size whose squares can be added up.

    `largest` holds its largest part without the sign, which is not zero.
    Afterwards the largest part is from 13376 to 26752. A vector that is
    too long was divided by `divisor`, and one that is too short was
    multiplied by `factor`. Whichever of the two was not needed is 1.
    """
    x, y, z = parts
    return [
        _do(divisor, "=", largest),
        _do(divisor, "/=", _LARGEST + 1),
        Add(divisor, 1),
        _do(x, "/=", divisor),
        _do(y, "/=", divisor),
        _do(z, "/=", divisor),
        _do(largest, "/=", divisor),
        Set(factor, _LARGEST),
        _do(factor, "/=", largest),
        _do(x, "*=", factor),
        _do(y, "*=", factor),
        _do(z, "*=", factor),
    ]


def _whole_root(square: Slot, out: Slot, spare: Slot) -> list[Instruction]:
    """Leave in `out` the root of a whole number from 13376 squared to 2^31, or one above it.

    A straight line gives the root to within 10 in 100. Two steps of
    Newton's method, `(root + number / root) / 2`, make that the root
    rounded down, or 1 more.
    """
    body: list[Instruction] = [_do(out, "=", square), _do(out, "/=", 54750), Add(out, 11320)]
    for _ in range(2):
        body += [
            _do(spare, "=", square),
            _do(spare, "/=", out),
            _do(out, "+=", spare),
            _do(out, "/=", 2),
        ]
    return body


def _length() -> BuiltIn:
    """How long a vector is, within 0.001 when no part is beyond 2000 either way.

    The score of the answer is the root of the sum of three squares, and the
    square of a part above 46.34 does not fit in a score. So a copy of the
    vector, without its signs, is brought to a size whose squares do fit,
    and the root of their sum is brought back to the size of the vector.
    That is right to about 1 part in 13000, which is what the copy keeps of
    a long vector.

    One step of Newton's method on the vector itself then makes it exact.
    With `out` for the rough answer, the step adds

        (x * x + y * y + z * z - out * out) / (2 * out)

    None of the four squares fits in a score, but what is left of their
    sum does: it is about twice the answer times how far the rough answer
    is off. Minecraft does a sum in 32 bits and lets it wrap round, so the
    four squares wrap, and what is left of them comes out right. This is
    the one place in these functions that counts on a sum wrapping round.

    For a vector with a part beyond 2000 what is left may not fit, so
    the function leaves before that step with the rough answer, which is
    never more than 8 in 100000 off.

    After the step the answer is the true length rounded down, or 1 above
    it, and it is exact when the true length has three decimal places. A
    vector of three zeros gives 0.
    """
    x, y, z, out = _slots("length", "x", "y", "z", "out")
    a, b, c, largest, size, divisor, factor = _slots(
        "length", "a", "b", "c", "largest", "size", "divisor", "factor"
    )
    body: list[Instruction] = []
    for part, copy in ((x, a), (y, b), (z, c)):
        body += [_do(copy, "=", part), _when(copy, INT_MIN, -1, _do(copy, "*=", -1))]
    body += [
        _do(largest, "=", a),
        _do(largest, ">", b),
        _do(largest, ">", c),
        _when(largest, 0, 0, Return(Set(out, 0))),
        # The test before the last step reads this, and `_resized` changes `largest`.
        _do(size, "=", largest),
        *_resized((a, b, c), largest, divisor, factor),
        _do(a, "*=", a),
        _do(b, "*=", b),
        _do(c, "*=", c),
        _do(a, "+=", b),
        _do(a, "+=", c),
        *_whole_root(a, out, b),
        _do(out, "*=", divisor),
        _do(out, "/=", factor),
        _when(size, LENGTH_LIMIT + 1, INT_MAX, Return(None)),
        # The step on the vector itself. Its sums wrap round, as the text above says.
        _do(x, "*=", x),
        _do(y, "*=", y),
        _do(z, "*=", z),
        _do(x, "+=", y),
        _do(x, "+=", z),
        _do(a, "=", out),
        _do(a, "*=", out),
        _do(x, "-=", a),
        _do(x, "/=", out),
        _do(x, "/=", 2),
        _do(out, "+=", x),
    ]
    return BuiltIn("length", (x, y, z), (out,), tuple(body))


def _normalize() -> BuiltIn:
    """The vector of length 1 that points the same way, each part within 0.001.

    The vector is brought to a size whose squares fit in a score, as in
    `length`, and each part is divided by the root of the sum of the
    squares. The division rounds to the nearest thousandth: with `n` for
    the root, a part becomes `(part * 2000 + n) / (2 * n)`.

    A vector of three zeros stays three zeros. The answer is left in the
    three scores the vector came in.
    """
    x, y, z = _slots("normalize", "x", "y", "z")
    largest, spare, divisor, factor, square, root = _slots(
        "normalize", "largest", "spare", "divisor", "factor", "square", "root"
    )
    body: list[Instruction] = [
        # The largest part without its sign: the largest, or minus the smallest.
        _do(largest, "=", x),
        _do(largest, ">", y),
        _do(largest, ">", z),
        _do(spare, "=", x),
        _do(spare, "<", y),
        _do(spare, "<", z),
        _do(spare, "*=", -1),
        _do(largest, ">", spare),
        _when(largest, 0, 0, Return(None)),
        *_resized((x, y, z), largest, divisor, factor),
        _do(square, "=", x),
        _do(square, "*=", x),
        _do(spare, "=", y),
        _do(spare, "*=", y),
        _do(square, "+=", spare),
        _do(spare, "=", z),
        _do(spare, "*=", z),
        _do(square, "+=", spare),
        *_whole_root(square, root, spare),
    ]
    for part in (x, y, z):
        body += [_do(part, "*=", 2000), _do(part, "+=", root)]
    body.append(_do(root, "*=", 2))
    body += [_do(part, "/=", root) for part in (x, y, z)]
    return BuiltIn("normalize", (x, y, z), (x, y, z), tuple(body))


FUNCTIONS = {
    built_in.name: built_in
    for built_in in (_sqrt(), _sin(), _cos(), _atan2(), _length(), _normalize())
}
"""The functions, by name, in the order a pack lists them."""


# --- working one out while building ---------------------------------------------


def worked_out(name: str, *arguments: int) -> int:
    """What one of these functions gives for its arguments, by the sums the game does."""
    (only,) = worked_out_all(name, *arguments)
    return only


def worked_out_all(name: str, *arguments: int) -> tuple[int, ...]:
    """The same for a function whose answer may be a vector: one number or three.

    A vector among the arguments is three numbers in a row.
    """
    built_in = FUNCTIONS[name]
    scores: dict[Operand, int] = {}
    for parameter, argument in zip(built_in.parameters, arguments, strict=True):
        scores[parameter] = argument
    for instruction in built_in.body:
        if not _run(instruction, scores):
            break
    return tuple(scores[result] for result in built_in.results)


def _wrapped(number: int) -> int:
    """A whole number as a score holds it, which is in 32 bits."""
    return (number + 2**31) % 2**32 - 2**31


def _read(operand: Operand, scores: dict[Operand, int]) -> int:
    return operand.value if isinstance(operand, Constant) else scores.get(operand, 0)


def _holds(condition: Condition, scores: dict[Operand, int]) -> bool:
    match condition.check:
        case ScoreMatches(score=score, low=low, high=high):
            held = low <= _read(score, scores) <= high
        case ScoreCompare(left=left, operator=operator, right=right):
            first, second = _read(left, scores), _read(right, scores)
            held = {
                "<": first < second,
                "<=": first <= second,
                "=": first == second,
                ">=": first >= second,
                ">": first > second,
            }[operator]
        case _:
            raise AssertionError("these functions only test scores")
    return held != condition.negated


def _run(instruction: Instruction, scores: dict[Operand, int]) -> bool:
    """Do one instruction as the game does. False means that it leaves the function."""
    match instruction:
        case Set(target=target, value=value):
            scores[target] = value
        case Add(target=target, amount=amount):
            scores[target] = _wrapped(_read(target, scores) + amount)
        case Operation(target=target, operator="><", source=source):
            scores[target], scores[source] = _read(source, scores), _read(target, scores)
        case Operation(target=target, operator=operator, source=source):
            first, second = _read(target, scores), _read(source, scores)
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
                    return True  # the command fails and changes nothing
                case "/=":
                    result = first // second
                case "%=":
                    result = first % second
                case "<":
                    result = min(first, second)
                case ">":
                    result = max(first, second)
                case _:
                    raise AssertionError(f"`{operator}` is not an operation")
            scores[target] = _wrapped(result)
        case StoreCondition(target=target, condition=condition):
            scores[target] = int(_holds(condition, scores))
        case Execute(parts=parts, run=run):
            for part in parts:
                assert isinstance(part, Condition), "these functions do not change the context"
                if not _holds(part, scores):
                    return True
            return _run(run, scores)
        case Return(run=run):
            if run is not None:
                _run(run, scores)
            return False
        case _:
            raise AssertionError(f"`{instruction}` is not something these functions do")
    return True
