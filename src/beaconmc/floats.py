"""The type `float`: a number with three decimal places, kept as a whole number.

A `float` is not a floating-point number. It is a Minecraft score that holds
the value times 1000, so `1.5` is the score 1500. Every stage of the compiler
holds a `float` that way, as its number of thousandths, and only the text a
person reads or Minecraft is given has a decimal point in it.
"""

from __future__ import annotations

import math

PLACES = 3
"""How many decimal places a `float` keeps."""

SCALE = 1000
"""What a `float` is multiplied by to give its score: 10 to the power of `PLACES`."""

_SCORE_MAX = 2147483647

DIVISOR_LIMIT = _SCORE_MAX // 10
"""The largest divisor, in thousandths, that dividing one `float` by another
is exact for. The division works a digit at a time, and each step multiplies
what is left over, which is smaller than the divisor, by 10."""

RANGE_HINT = "A `float` holds numbers from -2147483.648 to 2147483.647, with three decimal places."
ROUND_HINT = (
    "To make an `int` of a `float`, say how to round it: `floor(x)` rounds down, `round(x)` "
    "goes to the nearest whole number and `ceil(x)` rounds up."
)

STORED_AS = "double 0.001"
"""How a `float` is copied from its score into storage for a macro line: as a
decimal number, the score times 0.001. Minecraft then writes it into the line
with up to 15 decimal places and without zeros at the end."""


def thousandths(text: str) -> int | None:
    """The value of a number written with a decimal point, such as `0.25`.

    `None` means that it has more decimal places than a `float` keeps. Zeros
    at the end do not count: `0.2500` is `0.25`.
    """
    whole, _, fraction = text.partition(".")
    fraction = fraction.rstrip("0")
    if len(fraction) > PLACES:
        return None
    return int(whole) * SCALE + int(fraction.ljust(PLACES, "0"))


def nearest(text: str) -> int:
    """The `float` nearest to a number that is written with too many decimal places."""
    whole, _, fraction = text.partition(".")
    kept = int(whole) * SCALE + int(fraction[:PLACES])
    return kept + (1 if fraction[PLACES : PLACES + 1] >= "5" else 0)


def _split(value: int) -> tuple[str, str]:
    """The digits before the point, with the sign, and those after it without zeros at the end."""
    sign = "-" if value < 0 else ""
    whole, fraction = divmod(abs(value), SCALE)
    return f"{sign}{whole}", f"{fraction:0{PLACES}d}".rstrip("0")


def written(value: int) -> str:
    """A `float` as Beacon code writes it: `1.5`, `-0.25`, and `2.0` for two."""
    whole, fraction = _split(value)
    return f"{whole}.{fraction or '0'}"


def pasted(value: int) -> str:
    """A `float` as `${...}` writes it into text for Minecraft: `1.5`, `-0.25`, and `2` for two.

    It has no more digits than it needs, and a whole number has no point, so
    that it also fits where Minecraft wants a whole number. Minecraft writes
    a `float` from the game in nearly the same way when it fills in a macro
    line. `docs/output.md` says where the two differ.
    """
    whole, fraction = _split(value)
    return f"{whole}.{fraction}" if fraction else whole


def multiplied(first: int, second: int) -> int:
    """The product of two `float`s, rounded down to three places as the game does."""
    return first * second // SCALE


def divided(first: int, second: int) -> int:
    """One `float` divided by another, rounded down to three places as the game does."""
    return first * SCALE // second


def rounded(mode: str, value: int) -> int:
    """The whole number that `floor`, `round` or `ceil` makes of a `float`.

    `round` goes to the nearest whole number, and a half goes up: 2.5 is 3
    and -2.5 is -2.
    """
    match mode:
        case "floor":
            return value // SCALE
        case "ceil":
            return -(-value // SCALE)
        case _:
            return (value + SCALE // 2) // SCALE


def fraction(operator: str, value: int) -> tuple[int, int] | None:
    """Multiplying or dividing by a fixed `float`, as a fraction to multiply by.

    `operator` is `*` or `/` and `value` is the `float`, which is not zero.
    The result `(p, q)` means: multiply by `p` and divide by `q`, and `q` is
    above zero. Times 1.5 is `(3, 2)`, and divided by 1.5 is `(2, 3)`.

    `None` means that the steps would not fit in a score. The score is split
    into a multiple of `q` and a rest below `q`, and the rest is multiplied
    by `p` before it is divided.
    """
    above, below = (value, SCALE) if operator == "*" else (SCALE, value)
    if below < 0:
        above, below = -above, -below
    shared = math.gcd(above, below)
    above //= shared
    below //= shared
    if one_command(above, below) or (below - 1) * abs(above) <= _SCORE_MAX:
        return above, below
    return None


def one_command(above: int, below: int) -> bool:
    """Whether multiplying by the fraction `above / below` is one scoreboard command.

    It is when there is only a multiplication or only a division to do.
    """
    return below == 1 or abs(above) == 1
