"""The maths functions that are part of Beacon, run and compared with the true answer.

`abs`, `min`, `max`, `clamp` and `lerp` are written out where they are used.
`sqrt`, `sin`, `cos` and `atan2` are functions of their own in the pack, which
`maths.py` writes. The packs under `tests/cases/projects/` show which commands
a call becomes. Here the commands are run, on the scoreboard of
`scoreboard.py`, and the numbers they leave are measured.

What the documentation says about each function is checked here: how far its
answer can be from the true one, which answers are exact, and how many
commands it takes.
"""

from __future__ import annotations

import math
import random

import pytest

from beaconmc import floats, maths
from beaconmc.commandcheck import CommandChecker
from beaconmc.commands import command
from beaconmc.ir import INT_MAX, INT_MIN
from beaconmc.target import load_target
from harness import lower_sources
from scoreboard import Scoreboard


def _function(name: str, line: str) -> str:
    return f"void {name}() {{\n    {line}\n}}\n\n"


_SOURCE = (
    "float a = 0.0\nfloat b = 0.0\nfloat c = 0.0\nfloat out = 0.0\n"
    "int i = 0\nint j = 0\nint k = 0\nint whole = 0\nentity float reach\n\n"
    + _function("absolute", "out = abs(a)")
    + _function("smaller", "out = min(a, b)")
    + _function("larger", "out = max(a, b)")
    + _function("kept", "out = clamp(a, b, c)")
    + _function("between", "out = lerp(a, b, c)")
    + _function("whole_absolute", "whole = abs(i)")
    + _function("whole_smaller", "whole = min(i, j)")
    + _function("whole_larger", "whole = max(i, j)")
    + _function("whole_kept", "whole = clamp(i, j, k)")
    + _function("mixed", "out = max(i, a)")
    + _function("in_place", "a = clamp(a, -1.5, 1.5)")
    + _function("smaller_of_itself", "a = min(b, a)")
    + _function("towards", "a = lerp(a, b, 0.25)")
    + _function("entity_absolute", "@s.reach = abs(@s.reach)")
    + _function("entity_kept", "@s.reach = clamp(@s.reach, 0, b)")
    + _function("entity_towards", "@s.reach = lerp(@s.reach, b, 0.5)")
    + _function("entity_between", "@s.reach = lerp(a, b, c)")
    + _function("root", "out = sqrt(a)")
    + _function("sine", "out = sin(a)")
    + _function("cosine", "out = cos(a)")
    + _function("angle", "out = atan2(a, b)")
    + _function("length", "out = sqrt(a * a + b * b)")
    + _function("nested", "out = sqrt(sqrt(a))")
    + _function("one", "out = sin(a) * sin(a) + cos(a) * cos(a)")
    + _function("entity_root", "@s.reach = sqrt(@s.reach)")
)


@pytest.fixture(scope="module")
def board() -> Scoreboard:
    return Scoreboard(lower_sources({"main": _SOURCE}))


def _numbers(seed: int, count: int, *, lowest: int = INT_MIN) -> list[int]:
    """Scores of every size, the same ones each time: awkward ones, then random ones."""
    rng = random.Random(seed)
    made = [0, 1, -1, 999, 1000, 1001, -1000, 1500, -2500, 123456, -123456, INT_MAX, INT_MIN + 1]
    for _ in range(count):
        bits = rng.randint(1, 31)
        made.append(rng.randint(-(2**bits), 2**bits - 1))
    return [number for number in made if number >= lowest]


def _fits(number: int) -> bool:
    return INT_MIN <= number <= INT_MAX


def _result(board: Scoreboard, function: str, **scores: int) -> int:
    """Run a function of the program with its variables set, and read `out`."""
    for name, value in scores.items():
        board.set(f"main:{name}", value)
    board.run(f"main/{function}")
    return board.get("main:out")


# --- the functions that are written out ---------------------------------------


def test_abs_min_max_and_clamp_of_floats(board: Scoreboard) -> None:
    for a in _numbers(1, 40, lowest=INT_MIN + 1):
        assert _result(board, "absolute", a=a) == abs(a)
        for b in _numbers(2, 40):
            assert _result(board, "smaller", a=a, b=b) == min(a, b)
            assert _result(board, "larger", a=a, b=b) == max(a, b)
            for c in (-2500, 0, 1, 123456, INT_MAX):
                assert _result(board, "kept", a=a, b=b, c=c) == min(max(a, b), c)


def test_abs_min_max_and_clamp_of_whole_numbers(board: Scoreboard) -> None:
    for i, j, k in ((7, 3, 9), (-7, 3, 9), (12, -3, 9), (0, 0, 0), (-5, -9, -6)):
        board.set("main:i", i)
        board.set("main:j", j)
        board.set("main:k", k)
        for function, expected in (
            ("whole_absolute", abs(i)),
            ("whole_smaller", min(i, j)),
            ("whole_larger", max(i, j)),
            ("whole_kept", min(max(i, j), k)),
        ):
            board.run(f"main/{function}")
            assert board.get("main:whole") == expected, (function, i, j, k)


def test_an_int_beside_a_float_is_used_as_a_float(board: Scoreboard) -> None:
    board.set("main:i", 3)
    assert _result(board, "mixed", a=2500) == 3000
    assert _result(board, "mixed", a=3001) == 3001


def test_a_variable_can_be_an_argument_of_its_own_new_value(board: Scoreboard) -> None:
    for a, expected in ((-9000, -1500), (250, 250), (9000, 1500)):
        board.set("main:a", a)
        assert board.run("main/in_place") == 2
        assert board.get("main:a") == expected
    board.set("main:a", 700)
    board.set("main:b", 300)
    # `a = min(b, a)` is the one command `a < b`.
    assert board.run("main/smaller_of_itself") == 1
    assert board.get("main:a") == 300


def test_lerp_is_the_share_of_the_way(board: Scoreboard) -> None:
    tried = 0
    for a in _numbers(3, 30):
        for b in _numbers(4, 30):
            for c in (0, 1, 250, 500, 1000, 1500, -500, 123456):
                expected = a + floats.multiplied(b - a, c)
                if not (_fits(b - a) and _fits(floats.multiplied(b - a, c)) and _fits(expected)):
                    continue
                tried += 1
                assert _result(board, "between", a=a, b=b, c=c) == expected, (a, b, c)
    assert tried > 3000


def test_lerp_towards_a_value_adds_the_way_to_go(board: Scoreboard) -> None:
    board.set("main:a", 2000)
    board.set("main:b", 10000)
    # The difference, a quarter of it, and adding that: four commands.
    assert board.run("main/towards") == 4
    assert board.get("main:a") == 4000
    board.run("main/towards")
    assert board.get("main:a") == 5500


def test_the_value_of_an_entity_as_an_argument_and_as_the_place(board: Scoreboard) -> None:
    objective = "demo.main.reach"
    board.set_entity("@s", objective, -2500)
    board.run("main/entity_absolute")
    assert board.get_entity("@s", objective) == 2500

    board.set("main:b", 2000)
    for before, after in ((-300, 0), (1200, 1200), (7000, 2000)):
        board.set_entity("@s", objective, before)
        # `>` and `<` are one command each, and each changes the score where it is.
        assert board.run("main/entity_kept") == 2
        assert board.get_entity("@s", objective) == after

    board.set_entity("@s", objective, 1000)
    board.set("main:b", 4000)
    board.run("main/entity_towards")
    assert board.get_entity("@s", objective) == 2500

    board.set("main:a", 1000)
    board.set("main:b", 2000)
    board.set("main:c", 333)
    board.run("main/entity_between")
    assert board.get_entity("@s", objective) == 1333


# --- the square root ----------------------------------------------------------


@pytest.mark.parametrize(
    ("number", "root"),
    [
        (0, 0),
        (1, 31),  # 0.001: the root is 0.0316...
        (250, 500),
        (1000, 1000),
        (2000, 1414),
        (2250, 1500),
        (4000, 2000),
        (6250, 2500),
        (9000, 3000),
        (10_000_000, 100_000),
        (INT_MAX, 1465429),
        (-1, 0),
        (-4000, 0),
        (INT_MIN, 0),
    ],
)
def test_square_roots(board: Scoreboard, number: int, root: int) -> None:
    assert _result(board, "root", a=number) == root
    assert maths.worked_out("sqrt", number) == root


def test_a_square_root_is_within_a_thousandth(board: Scoreboard) -> None:
    rng = random.Random(5)
    numbers = _numbers(6, 3000, lowest=1) + list(range(1, 3000))
    numbers += [round(10 ** rng.uniform(0, 9.33)) for _ in range(3000)]
    above = 0
    for number in numbers:
        number = min(number, INT_MAX)
        found = _result(board, "root", a=number)
        down = math.isqrt(1000 * number)  # the true root, rounded down
        assert found in (down, down + 1), number
        assert found == maths.worked_out("sqrt", number)
        above += found != down
    # Nearly every answer is the true root rounded down.
    assert above < len(numbers) // 50


def test_a_root_with_three_decimal_places_is_exact(board: Scoreboard) -> None:
    for root in list(range(1, 2000)) + list(range(2000, 1_465_000, 3331)):
        if root * root % 1000 == 0:
            assert _result(board, "root", a=root * root // 1000) == root


def test_the_root_of_a_root_and_the_length_of_a_line(board: Scoreboard) -> None:
    assert _result(board, "nested", a=16000) == 2000
    assert _result(board, "length", a=3000, b=4000) == 5000
    assert _result(board, "length", a=-1500, b=2000) == 2500
    board.set_entity("@s", "demo.main.reach", 9000)
    board.run("main/entity_root")
    assert board.get_entity("@s", "demo.main.reach") == 3000


# --- the sine and the cosine --------------------------------------------------


@pytest.mark.parametrize(
    ("degrees", "sine", "cosine"),
    [
        (0, 0, 1000),
        (30, 500, 866),
        (45, 707, 707),
        (60, 866, 500),
        (90, 1000, 0),
        (120, 866, -500),
        (180, 0, -1000),
        (210, -500, -866),
        (270, -1000, 0),
        (330, -500, 866),
        (360, 0, 1000),
        (450, 1000, 0),
        (-30, -500, 866),
        (-90, -1000, 0),
        (-720, 0, 1000),
    ],
)
def test_sines_and_cosines_of_round_angles(
    board: Scoreboard, degrees: int, sine: int, cosine: int
) -> None:
    assert _result(board, "sine", a=degrees * 1000) == sine
    assert _result(board, "cosine", a=degrees * 1000) == cosine


def test_a_sine_and_a_cosine_are_within_six_parts_in_ten_thousand(board: Scoreboard) -> None:
    rng = random.Random(8)
    angles = list(range(-360_000, 720_001, 173)) + _numbers(9, 2000)
    angles += [rng.randint(-360_000, 360_000) for _ in range(3000)]
    worst = 0.0
    for angle in angles:
        for function, name, true in (("sine", "sin", math.sin), ("cosine", "cos", math.cos)):
            found = _result(board, function, a=angle)
            assert found == maths.worked_out(name, angle)
            worst = max(worst, abs(found - 1000 * true(math.radians(angle / 1000))))
    assert 0.5 < worst < 0.6


def test_a_sine_never_goes_down_on_the_way_up(board: Scoreboard) -> None:
    before = -1000
    for angle in range(-90_000, 90_001, 7):
        found = _result(board, "sine", a=angle)
        assert found >= before, angle
        before = found
    assert before == 1000


def test_the_square_of_a_sine_and_of_a_cosine_add_up_to_one(board: Scoreboard) -> None:
    # Each is up to 0.0006 off and each product rounds down, which adds up
    # to less than 0.004.
    for angle in range(-200_000, 400_000, 1777):
        assert abs(_result(board, "one", a=angle) - 1000) <= 3, angle


# --- the angle of a direction -------------------------------------------------


@pytest.mark.parametrize(
    ("y", "x", "angle"),
    [
        (0, 1000, 0),
        (1000, 1000, 45_000),
        (1000, 0, 90_000),
        (1000, -1000, 135_000),
        (0, -1000, 180_000),
        (-1000, -1000, -135_000),
        (-1000, 0, -90_000),
        (-1000, 1000, -45_000),
        (0, 0, 0),
        (1, 1, 45_000),
        (INT_MAX, INT_MAX, 45_000),
        (INT_MAX, -INT_MAX, 135_000),
        (5000, 5000, 45_000),
    ],
)
def test_angles_of_round_directions(board: Scoreboard, y: int, x: int, angle: int) -> None:
    assert _result(board, "angle", a=y, b=x) == angle
    assert maths.worked_out("atan2", y, x) == angle


def test_an_angle_is_within_five_thousandths_of_a_degree(board: Scoreboard) -> None:
    rng = random.Random(10)
    worst = 0.0
    for _ in range(12000):
        size = min(round(10 ** rng.uniform(0, 9.33)), INT_MAX)
        y, x = rng.randint(-size, size), rng.randint(-size, size)
        if x == 0 and y == 0:
            continue
        found = _result(board, "angle", a=y, b=x)
        assert found == maths.worked_out("atan2", y, x)
        assert -180_000 <= found <= 180_000
        off = abs(found - 1000 * math.degrees(math.atan2(y, x)))
        worst = max(worst, min(off, 360_000 - off))  # 180 and -180 are one direction
    assert 2.0 < worst < 5.0


# --- what the functions cost, and that their sums fit --------------------------


@pytest.mark.parametrize(
    ("name", "commands"), [("sqrt", 29), ("sin", 16), ("cos", 16), ("atan2", 36)]
)
def test_how_many_commands_each_function_is(name: str, commands: int) -> None:
    assert len(maths.FUNCTIONS[name].body) == commands


@pytest.mark.parametrize(
    ("function", "scores", "commands"),
    [
        # The argument, the call and the answer are one command each.
        ("root", {"a": 2000}, 32),
        ("root", {"a": -2000}, 4),
        ("sine", {"a": 30000}, 19),
        ("cosine", {"a": 30000}, 19),
        ("angle", {"a": 1000, "b": 2000}, 40),
        ("angle", {"a": 0, "b": 0}, 11),
    ],
)
def test_how_many_commands_a_call_runs(
    board: Scoreboard, function: str, scores: dict[str, int], commands: int
) -> None:
    for name, value in scores.items():
        board.set(f"main:{name}", value)
    assert board.run(f"main/{function}") == commands


def test_no_sum_of_a_function_leaves_the_range_of_a_score() -> None:
    board = Scoreboard(lower_sources({"main": _SOURCE}))
    rng = random.Random(12)
    numbers = _numbers(13, 1500, lowest=INT_MIN + 1)
    for number in numbers:
        other = rng.choice(numbers)
        for function in ("root", "sine", "cosine", "angle"):
            _result(board, function, a=number, b=other)
    assert board.overflows == 0


def test_every_line_is_a_command_the_game_takes() -> None:
    # The check of raw commands reads the lines Beacon writes here too: the
    # built pack has `<`, `>` and `><`, which no other part of it uses.
    checker = CommandChecker(load_target())
    program = lower_sources({"main": _SOURCE})
    lines = [
        command(instruction, "demo")
        for function in program.functions
        for instruction in function.body
    ]
    assert any(" < " in line for line in lines)
    assert any(" > " in line for line in lines)
    assert any(" >< " in line for line in lines)
    assert [(line, checker.check(line)) for line in lines if checker.check(line)] == []


def test_a_pack_only_gets_the_functions_it_uses() -> None:
    program = lower_sources({"main": "float a = 0.0\n\nvoid f() {\n    a = cos(a) + abs(a)\n}\n"})
    paths = [function.id.path for function in program.functions]
    assert paths == ["_beacon/setup", "main/f", "_beacon/built-in/cos"]
    comment = program.functions[-1].comment
    assert comment == (
        "Part of Beacon: `float cos(float degrees)`. "
        "It reads #built-in:cos.x and leaves its answer in #built-in:cos.out."
    )
