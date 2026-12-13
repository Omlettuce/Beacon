"""The type `float`: the helpers of `floats.py`, and the sums a built pack does.

A `float` is a score of thousandths. Multiplying, dividing and rounding take
several commands each, and the packs under `tests/cases/projects/` only show
which ones. Here they are run, on the scoreboard of `scoreboard.py`, with
numbers of every size, and compared with the exact answer.
"""

from __future__ import annotations

import random

import pytest

from beaconmc import floats
from beaconmc.ir import INT_MAX, INT_MIN, dump
from harness import lower_sources
from scoreboard import Scoreboard

# --- the helpers --------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("0.25", 250),
        ("1.5", 1500),
        ("12.345", 12345),
        ("0.2500", 250),
        ("3.0", 3000),
        ("0.001", 1),
        ("2147483.647", INT_MAX),
    ],
)
def test_a_number_with_a_point_is_its_thousandths(text: str, value: int) -> None:
    assert floats.thousandths(text) == value


@pytest.mark.parametrize("text", ["0.0001", "1.2345", "3.14159"])
def test_more_than_three_places_is_not_a_float(text: str) -> None:
    assert floats.thousandths(text) is None


@pytest.mark.parametrize(
    ("text", "value"), [("0.0005", 1), ("0.0004", 0), ("1.23449", 1234), ("0.9996", 1000)]
)
def test_the_nearest_float_to_a_longer_number(text: str, value: int) -> None:
    assert floats.nearest(text) == value


@pytest.mark.parametrize(
    ("value", "code", "pasted"),
    [
        (1500, "1.5", "1.5"),
        (-250, "-0.25", "-0.25"),
        (2000, "2.0", "2"),
        (0, "0.0", "0"),
        (-1, "-0.001", "-0.001"),
        (12340, "12.34", "12.34"),
        (INT_MAX, "2147483.647", "2147483.647"),
        (INT_MIN, "-2147483.648", "-2147483.648"),
    ],
)
def test_a_float_as_text(value: int, code: str, pasted: str) -> None:
    assert floats.written(value) == code
    assert floats.pasted(value) == pasted


def test_sums_on_floats_round_down() -> None:
    assert floats.multiplied(1500, 1500) == 2250
    assert floats.multiplied(1, 1) == 0  # 0.001 * 0.001
    assert floats.multiplied(-1, 1) == -1  # just below zero rounds down to -0.001
    assert floats.divided(1000, 3000) == 333
    assert floats.divided(-1000, 3000) == -334
    assert floats.divided(7000, 2000) == 3500


@pytest.mark.parametrize(
    ("value", "floor", "nearest", "ceil"),
    [
        (2700, 2, 3, 3),
        (2500, 2, 3, 3),
        (2499, 2, 2, 3),
        (2000, 2, 2, 2),
        (-2100, -3, -2, -2),
        (-2500, -3, -2, -2),
        (-2501, -3, -3, -2),
        (INT_MAX, 2147483, 2147484, 2147484),
        (INT_MIN, -2147484, -2147484, -2147483),
    ],
)
def test_rounding_to_a_whole_number(value: int, floor: int, nearest: int, ceil: int) -> None:
    assert floats.rounded("floor", value) == floor
    assert floats.rounded("round", value) == nearest
    assert floats.rounded("ceil", value) == ceil


@pytest.mark.parametrize(
    ("operator", "value", "expected"),
    [
        ("*", 1500, (3, 2)),
        ("/", 1500, (2, 3)),
        ("*", 500, (1, 2)),
        ("*", -500, (-1, 2)),
        ("/", -500, (-2, 1)),
        ("/", 1, (1000, 1)),
        ("*", 3142, (1571, 500)),
        ("/", 300000500, (2, 600001)),
        # 999 times this is the largest such product that still fits in a score.
        ("*", 2149633, (2149633, 1000)),
        ("*", 2149637, None),
        ("/", 214748363, None),
    ],
)
def test_a_fixed_float_as_a_fraction(
    operator: str, value: int, expected: tuple[int, int] | None
) -> None:
    assert floats.fraction(operator, value) == expected


def test_a_fraction_that_is_one_command() -> None:
    assert floats.one_command(3, 1)
    assert floats.one_command(1, 2)
    assert floats.one_command(-1, 2)
    assert not floats.one_command(3, 2)


# --- running what is built ----------------------------------------------------

_EDGES = [
    0,
    1,
    -1,
    499,
    500,
    501,
    -499,
    -500,
    -501,
    999,
    1000,
    1001,
    -999,
    -1000,
    -1001,
    1500,
    -2500,
    123456,
    -123456,
    INT_MAX,
    INT_MAX - 499,
    INT_MAX - 500,
    INT_MIN,
    INT_MIN + 1,
]


def _numbers(seed: int, count: int) -> list[int]:
    """Scores of every size, the same ones each time: the awkward ones, then random ones."""
    rng = random.Random(seed)
    made = list(_EDGES)
    for _ in range(count):
        bits = rng.randint(1, 31)
        made.append(rng.randint(-(2**bits), 2**bits - 1))
    return made


def _fits(number: int) -> bool:
    return INT_MIN <= number <= INT_MAX


def _function(name: str, line: str) -> str:
    return f"void {name}() {{\n    {line}\n}}\n\n"


_TWO = (
    "float a = 0.0\nfloat b = 0.0\nfloat out = 0.0\nentity float reach\n\n"
    + _function("multiply", "out = a * b")
    + _function("divide", "out = a / b")
    + _function("multiply_in_place", "a *= b")
    + _function("divide_in_place", "a /= b")
    + _function("square", "a *= a")
    + _function("entity_times", "@s.reach *= b")
    + _function("entity_over", "@s.reach /= b")
    + _function("entity_product", "@s.reach = a * b")
    + _function("entity_share", "@s.reach = a / b")
)


def test_multiplying_two_floats_is_exact_whenever_the_answer_fits() -> None:
    board = Scoreboard(lower_sources({"main": _TWO}))
    tried = 0
    for a in _numbers(1, 120):
        for b in _numbers(2, 120):
            expected = floats.multiplied(a, b)
            if not _fits(expected):
                continue
            tried += 1
            board.set("main:a", a)
            board.set("main:b", b)
            board.run("main/multiply")
            assert board.get("main:out") == expected, (a, b)
            board.run("main/multiply_in_place")
            assert board.get("main:a") == expected, (a, b)
            assert board.get("main:b") == b
    assert tried > 5000


def test_dividing_two_floats_is_exact_whenever_the_answer_fits() -> None:
    board = Scoreboard(lower_sources({"main": _TWO}))
    tried = 0
    for a in _numbers(3, 120):
        for b in _numbers(4, 120):
            if b == 0 or abs(b) > floats.DIVISOR_LIMIT:
                continue
            expected = floats.divided(a, b)
            if not _fits(expected):
                continue
            tried += 1
            board.set("main:a", a)
            board.set("main:b", b)
            board.run("main/divide")
            assert board.get("main:out") == expected, (a, b)
            board.run("main/divide_in_place")
            assert board.get("main:a") == expected, (a, b)
            assert board.get("main:b") == b
    assert tried > 5000


def test_the_largest_divisor_that_is_exact() -> None:
    board = Scoreboard(lower_sources({"main": _TWO}))
    for b in (floats.DIVISOR_LIMIT, -floats.DIVISOR_LIMIT):
        for a in (INT_MAX, INT_MIN, b - 1, 1 - b, 12345):
            board.set("main:a", a)
            board.set("main:b", b)
            board.run("main/divide")
            assert board.get("main:out") == floats.divided(a, b), (a, b)


def test_a_float_times_itself() -> None:
    board = Scoreboard(lower_sources({"main": _TWO}))
    for a in _numbers(5, 200):
        expected = floats.multiplied(a, a)
        if _fits(expected):
            board.set("main:a", a)
            board.run("main/square")
            assert board.get("main:a") == expected, a


def test_multiplying_and_dividing_the_float_of_an_entity() -> None:
    board = Scoreboard(lower_sources({"main": _TWO}))
    objective = "demo.main.reach"
    for a, b in [(1500, 2500), (-1500, 300), (7000, -2000), (INT_MAX, 1000), (333, 333)]:
        board.set("main:b", b)
        board.set_entity("@s", objective, a)
        board.run("main/entity_times")
        assert board.get_entity("@s", objective) == floats.multiplied(a, b)
        board.set_entity("@s", objective, a)
        board.run("main/entity_over")
        assert board.get_entity("@s", objective) == floats.divided(a, b)


def test_a_product_for_an_entity_is_worked_out_apart_and_stored_once() -> None:
    # Each command with a selector looks for its entity again, and `@r` may
    # find another one each time. So the entity is named on one line only.
    program = lower_sources({"main": _TWO})
    board = Scoreboard(program)
    objective = "demo.main.reach"
    for a, b in [(1500, 2500), (-1500, 300), (7000, -2000), (333, 333)]:
        board.set("main:a", a)
        board.set("main:b", b)
        assert board.run("main/entity_product") == 15  # a copy, 13, and the store
        assert board.get_entity("@s", objective) == floats.multiplied(a, b)
        assert board.run("main/entity_share") == 21
        assert board.get_entity("@s", objective) == floats.divided(a, b)
    text = dump(program)
    for name in ("entity_product", "entity_share"):
        body = text.split(f"main/{name}")[1].split("\nfunction ")[0]
        assert body.count("@s") == 1, body


_FIXED = [
    "0.5",
    "-0.5",
    "0.125",
    "8.0",
    "1.5",
    "-1.5",
    "0.75",
    "0.3",
    "2.5",
    "3.142",
    "0.001",
    "0.007",
    "-0.007",
    "-250.25",
    "1234.567",
    "2147.483",
    "2149.633",
    "2149.637",
    "99999.999",
    "214748.364",
    "300000.5",
]
_FIXED_SOURCE = "float a = 0.0\nfloat out = 0.0\n\n" + "".join(
    _function(f"times_{index}", f"out = a * {number}")
    + _function(f"over_{index}", f"out = a / {number}")
    + _function(f"times_in_place_{index}", f"a *= {number}")
    for index, number in enumerate(_FIXED)
)


@pytest.fixture(scope="module")
def fixed_board() -> Scoreboard:
    return Scoreboard(lower_sources({"main": _FIXED_SOURCE}))


@pytest.mark.parametrize("index", range(len(_FIXED)), ids=_FIXED)
def test_multiplying_and_dividing_by_a_fixed_number(fixed_board: Scoreboard, index: int) -> None:
    number = _FIXED[index]
    negative = number.startswith("-")
    value = floats.thousandths(number.lstrip("-"))
    assert value is not None
    value = -value if negative else value
    for a in _numbers(6 + index, 300):
        for name, expected in (
            (f"times_{index}", floats.multiplied(a, value)),
            (f"over_{index}", floats.divided(a, value)),
        ):
            if _fits(expected):
                fixed_board.set("main:a", a)
                fixed_board.run(f"main/{name}")
                assert fixed_board.get("main:out") == expected, (a, name)
        expected = floats.multiplied(a, value)
        if _fits(expected):
            fixed_board.set("main:a", a)
            fixed_board.run(f"main/times_in_place_{index}")
            assert fixed_board.get("main:a") == expected, a


@pytest.mark.parametrize(
    ("line", "commands"),
    [
        ("out = a * 0.5", 2),  # a copy, then one division by 2
        ("out = a / 0.001", 2),
        ("out = a * 3", 2),
        ("out = a / 4", 2),
        ("out = a * 1.5", 8),
        ("out = a / 1.5", 8),
        ("out = a * b", 14),
        ("out = a / b", 20),
        ("out = 2.5 * a", 8),  # the fixed number goes second
        ("out = n * a", 2),  # and so does the whole number
        ("out = a * n", 2),
        ("out = a / n", 2),
    ],
)
def test_how_many_commands_a_product_takes(line: str, commands: int) -> None:
    source = "float a = 0.0\nfloat b = 0.0\nfloat out = 0.0\nint n = 0\n\n" + _function("f", line)
    board = Scoreboard(lower_sources({"main": source}))
    board.set("main:a", 6000)
    board.set("main:b", 1500)
    board.set("main:n", 3)
    assert board.run("main/f") == commands


_ROUNDING = (
    "float a = 0.0\nint n = 0\nentity int kept\n\n"
    + _function("down", "n = floor(a)")
    + _function("near", "n = round(a)")
    + _function("up", "n = ceil(a)")
    + _function("entity_near", "@s.kept = round(a)")
    + _function("entity_up", "@s.kept = ceil(a)")
)


def test_rounding_a_float_from_the_game() -> None:
    board = Scoreboard(lower_sources({"main": _ROUNDING}))
    for a in _numbers(40, 400):
        board.set("main:a", a)
        for function, mode in (("down", "floor"), ("near", "round"), ("up", "ceil")):
            board.run(f"main/{function}")
            assert board.get("main:n") == floats.rounded(mode, a), (a, mode)
        board.run("main/entity_near")
        assert board.get_entity("@s", "demo.main.kept") == floats.rounded("round", a)
        board.run("main/entity_up")
        assert board.get_entity("@s", "demo.main.kept") == floats.rounded("ceil", a)


_MIXED = (
    "float a = 0.0\nfloat out = 0.0\nint n = 0\nbool same = false\nbool less = false\n\n"
    + _function("times", "out = n * a")
    + _function("share", "out = a / n")
    + _function("convert", "out = n")
    + _function("half", "out = float(n) / 2")
    + _function("ratio", "out = float(n) / a")
    + _function("add", "out = a + n")
    + _function("take", "out = n - a")
    + _function("rest", "out = a % 0.5")
    + _function("negate", "out = -a")
    + _function("equal", "same = a == n")
    + _function("below", "less = n < a")
    + _function("add_in_place", "a += n")
    + _function("times_in_place", "a *= n")
)


@pytest.mark.parametrize(
    ("a", "n"), [(1500, 3), (-2500, 7), (3000, 3), (250, -4), (0, 5), (999, 1), (7001, 7)]
)
def test_an_int_fits_in_where_a_float_is_wanted(a: int, n: int) -> None:
    board = Scoreboard(lower_sources({"main": _MIXED}))
    scaled = n * floats.SCALE

    def run(function: str) -> int:
        board.set("main:a", a)
        board.set("main:n", n)
        board.run(f"main/{function}")
        return board.get("main:out")

    assert run("times") == n * a
    assert run("share") == a // n
    assert run("convert") == scaled
    assert run("half") == scaled // 2
    if a != 0:
        assert run("ratio") == floats.divided(scaled, a)
    assert run("add") == a + scaled
    assert run("take") == scaled - a
    assert run("rest") == a % 500
    assert run("negate") == -a
    run("equal")
    assert board.get("main:same") == int(a == scaled)
    run("below")
    assert board.get("main:less") == int(scaled < a)
    run("add_in_place")
    assert board.get("main:a") == a + scaled
    run("times_in_place")
    assert board.get("main:a") == a * n
