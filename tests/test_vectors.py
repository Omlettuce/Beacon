"""Vectors, run and compared with the true answer.

A `vec3` is three `float`s, each in a score of its own. The packs under
`tests/cases/projects/` show which commands a program with vectors becomes.
Here the commands are run, on the scoreboard of `scoreboard.py`, and the
numbers they leave are measured.

What the documentation says about vectors is checked here: what each sum
gives, how close `length`, `normalize` and the direction of an entity are to
the true answer, how many commands they take, and what the `tp` line that
moves or turns an entity looks like.
"""

from __future__ import annotations

import math
import random
import struct
from collections.abc import Callable

import pytest

from beaconmc import floats, maths
from beaconmc.commandcheck import CommandChecker
from beaconmc.commands import command
from beaconmc.ir import INT_MAX
from beaconmc.target import load_target
from harness import lower_sources
from scoreboard import Scoreboard

type Vector = tuple[int, int, int]
"""The scores of the three parts: the numbers of thousandths."""


def _function(name: str, *lines: str) -> str:
    body = "".join(f"    {line}\n" for line in lines)
    return f"void {name}() {{\n{body}}}\n\n"


_SOURCE = (
    "vec3 a\nvec3 b\nvec3 out\nfloat s = 0.0\nfloat f = 0.0\nint n = 0\nint order = 0\n"
    "entity vec3 speed\nentity float reach\n"
    "const vec3 UP = vec3(0.0, 1.0, 0.0)\n"
    "const float LONG = length(vec3(3.0, 4.0, 0.0))\n"
    "const vec3 UNIT = normalize(vec3(3.0, 4.0, 0.0))\n"
    "const vec3 MIXED = (UP * 2.5 - vec3(1.0, 0.0, 0.5)) / 2 + cross(UP, vec3(1.0, 0.0, 0.0))\n\n"
    "vec3 doubled(vec3 v) {\n    return v * 2\n}\n\n"
    "vec3 sum(vec3 p, vec3 q) {\n    return p + q\n}\n\n"
    "vec3 passed(vec3 v) {\n    return doubled(v)\n}\n\n"
    "vec3 unit(vec3 v) {\n    return normalize(v)\n}\n\n"
    "vec3 built(float x) {\n    return vec3(x, length(doubled(vec3(x, 0.0, 0.0))), 1.0)\n}\n\n"
    "float first() {\n    order = order * 10 + 1\n    return 1.0\n}\n\n"
    "float second() {\n    order = order * 10 + 2\n    return 2.0\n}\n\n"
    "vec3 changing() {\n    a = vec3(100.0, 100.0, 100.0)\n    return vec3(1.0, 1.0, 1.0)\n}\n\n"
    # Sums.
    + _function("added", "out = a + b")
    + _function("taken", "out = a - b")
    + _function("negated", "out = -a")
    + _function("times", "out = a * s")
    + _function("times_first", "out = s * a")
    + _function("times_whole", "out = a * n")
    + _function("times_fixed", "out = a * 2.5")
    + _function("over", "out = a / s")
    + _function("over_whole", "out = a / n")
    + _function("grow", "a += b")
    + _function("shrink", "a -= b")
    + _function("scale", "a *= s")
    + _function("divide", "a /= n")
    + _function("part", "a.y += 1.5")
    + _function("read_part", "f = a.z")
    + _function("made", "out = vec3(s, n, a.x + b.x)")
    # The functions.
    + _function("dotted", "f = dot(a, b)")
    + _function("crossed", "out = cross(a, b)")
    + _function("long", "f = length(a)")
    + _function("pointed", "out = normalize(a)")
    + _function("between", "out = lerp(a, b, s)")
    + _function("towards", "a = lerp(a, b, 0.25)")
    + _function("apart", "f = length(a - b)")
    # A value that reads what it is stored into.
    + _function("swap", "a = vec3(a.y, a.x, 0.0)")
    + _function("cross_self", "a = cross(a, b)")
    + _function("scale_self", "a *= a.y")
    + _function("times_self", "a = a * a.y")
    + _function("pointed_self", "a = normalize(a)")
    # Functions of the program.
    + _function("call", "out = doubled(a)")
    + _function("nested", "out = doubled(doubled(a))")
    + _function("two_calls", "out = sum(doubled(a), doubled(b))")
    + _function("call_sum", "out = doubled(a) + doubled(b)")
    + _function("call_through", "out = passed(a)")
    + _function("call_unit", "out = unit(a)")
    + _function("call_built", "out = built(s)")
    + _function("in_order", "out = vec3(first(), second(), 0.0) + vec3(second(), first(), 0.0)")
    + _function("call_changes", "out = a + changing()")
    + _function("call_into_itself", "a = vec3(1.0, first(), a.x)")
    + _function("statement", "doubled(a)")
    # Values that are known while building.
    + _function("constants", "/say ${UP} and ${LONG} and ${UNIT} and ${MIXED} and ${MIXED.z}")
    + _function("constant_parts", "out = UP * 3 + UNIT", "f = UP.y + dot(UP, UNIT)")
    # A value of an entity.
    + _function("keep", "@s.speed = a")
    + _function("keep_more", "@s.speed += b")
    + _function("kept", "out = @s.speed")
    + _function("kept_part", "f = @s.speed.y", "@s.speed.z = 9.5")
    + _function("slow", "@s.speed *= 0.5")
    + _function("measure", "@s.reach = length(@s.speed)")
    + _function("keep_swapped", "@s.speed = vec3(@s.speed.z, 0.0, @s.speed.x)")
    + _function("keep_for_all", "@e[tag=part].speed = a", "@e[tag=part].speed += b")
    # Where an entity is and how it is turned.
    + _function("where", "out = @s.position")
    + _function("height", "f = @s.position.y")
    + _function("turn", "f = @s.yaw")
    + _function("tilt", "f = @s.pitch")
    + _function("looking", "out = @s.direction")
    + _function("looking_up", "f = @s.direction.y")
    + _function("looking_along", "f = @s.direction.z")
    + _function("ahead", "out = @s.position + @s.direction * 2.5")
    + _function("far", "f = length(@e[tag=goal,limit=1].position - @s.position)")
    # Moving and turning an entity.
    + _function("put", "@s.position = a")
    + _function("put_fixed", "@s.position = vec3(8.0, 64.5, -3.0)")
    + _function("move", "@s.position += a")
    + _function("move_back", "@s.position -= a")
    + _function("move_fixed", "@s.position += UP * 0.5")
    + _function("put_others", "@e[tag=part].position = a")
    + _function("move_others", "@e[tag=part].position += a")
    + _function("stretch", "@s.position *= 2")
    + _function("lift", "@s.position.y = f")
    + _function("push", "@s.position.x += f", "@s.position.z -= 1.5")
    + _function("face", "@s.yaw = f")
    + _function("spin", "@s.yaw += 5")
    + _function("spin_back", "@s.yaw -= f")
    + _function("nod", "@s.pitch = f")
    + _function("nod_more", "@s.pitch += f", "@e[tag=part].pitch = -45.0")
    + _function("half_turn", "@s.yaw /= 2")
    # How a display entity is drawn, and where an entity looks.
    + _function("size", "@s.scale = a")
    + _function("size_fixed", "@s.scale = vec3(0.3, 0.3, 0.3)")
    + _function(
        "size_others",
        "@e[tag=part].scale = a",
        "@e[tag=part].translation = vec3(-0.15, 0.0, 0.15)",
    )
    + _function("taller", "@s.scale.y = f", "@s.translation.x = -0.5")
    + _function("enlarge", "@s.scale *= 1.5")
    + _function("shift", "@s.translation += a")
    + _function("shift_down", "@s.translation.y -= f")
    + _function("sized", "out = @s.scale")
    + _function("offset", "out = @s.translation", "f = @s.translation.y")
    + _function("look", "@s.direction = a")
    + _function("look_fixed", "@s.direction = vec3(0.6, 0.0, -0.8)")
    + _function("look_others", "@e[tag=part].direction = a - @s.position")
    # A vector in a command.
    + _function("shown", "/particle minecraft:flame ${a} 0 0 0 0 1")
    + _function("shown_sum", "/say ${a + b} then ${s}")
    + _function("shown_mixed", "/say ${vec3(1.5, s, -2.0)}")
    # A selector with a value from the game in it.
    + _function("where_numbered", "out = @e[tag=part_${n},limit=1].position")
    + _function("kept_numbered", "out = @e[tag=part_${n},limit=1].speed")
    + _function("keep_numbered", "@e[tag=part_${n}].speed = a")
    + _function("put_numbered", "@e[tag=part_${n}].position = a")
    + _function("looking_numbered", "out = @e[tag=part_${n},limit=1].direction")
    + _function("size_numbered", "@e[tag=part_${n}].scale.y = f")
    + _function("sized_numbered", "out = @e[tag=part_${n},limit=1].scale")
)

_OBJECTIVES = tuple(f"demo.main.speed.{part}" for part in "xyz")


@pytest.fixture(scope="module")
def board() -> Scoreboard:
    return Scoreboard(lower_sources({"main": _SOURCE}))


def _set(board: Scoreboard, name: str, vector: Vector) -> None:
    for part, value in zip("xyz", vector, strict=True):
        board.set(f"main:{name}.{part}", value)


def _get(board: Scoreboard, name: str) -> Vector:
    x, y, z = (board.get(f"main:{name}.{part}") for part in "xyz")
    return x, y, z


def _set_entity(board: Scoreboard, selector: str, vector: Vector) -> None:
    for objective, value in zip(_OBJECTIVES, vector, strict=True):
        board.set_entity(selector, objective, value)


def _get_entity(board: Scoreboard, selector: str) -> Vector:
    x, y, z = (board.get_entity(selector, objective) for objective in _OBJECTIVES)
    return x, y, z


def _run(board: Scoreboard, function: str, **values: Vector | int) -> int:
    """Run a function of the program with its variables set. The result is how many commands ran."""
    for name, value in values.items():
        if isinstance(value, tuple):
            _set(board, name, value)
        else:
            board.set(f"main:{name}", value)
    return board.run(f"main/{function}")


def _ran(board: Scoreboard, function: str, **values: Vector | int) -> list[str]:
    """The commands a function passes on as text, with the values from the game written in."""
    before = len(board.ran)
    _run(board, function, **values)
    return board.ran[before:]


def _vectors(seed: int, count: int, bits: int = 20) -> list[Vector]:
    """Vectors of every size up to `bits` bits, the same ones each time."""
    rng = random.Random(seed)
    made: list[Vector] = [(0, 0, 0), (1000, 2000, 3000), (-1500, 250, 0), (1, -1, 999)]
    for _ in range(count):
        size = rng.randint(1, bits)
        x, y, z = (rng.randint(-(2**size), 2**size) for _ in range(3))
        made.append((x, y, z))
    return made


def _each(work: Callable[[int], int], vector: Vector) -> Vector:
    """A vector with something done to each part."""
    x, y, z = (work(part) for part in vector)
    return x, y, z


def _both(work: Callable[[int, int], int], first: Vector, second: Vector) -> Vector:
    """A vector made part by part from two others."""
    x, y, z = (work(one, other) for one, other in zip(first, second, strict=True))
    return x, y, z


def _cross(a: Vector, b: Vector) -> Vector:
    times = floats.multiplied
    return (
        times(a[1], b[2]) - times(a[2], b[1]),
        times(a[2], b[0]) - times(a[0], b[2]),
        times(a[0], b[1]) - times(a[1], b[0]),
    )


def _true_length(vector: Vector) -> float:
    return math.sqrt(sum(part * part for part in vector))


# --- sums ------------------------------------------------------------------------


def test_adding_subtracting_and_the_sign() -> None:
    board = Scoreboard(lower_sources({"main": _SOURCE}))
    vectors = _vectors(1, 40, bits=29)
    for a, b in zip(vectors, reversed(vectors), strict=True):
        # Two commands for each part: a copy, and the sum.
        assert _run(board, "added", a=a, b=b) == 6
        assert _get(board, "out") == _both(lambda x, y: x + y, a, b)
        assert _run(board, "taken") == 6
        assert _get(board, "out") == _both(lambda x, y: x - y, a, b)
        _run(board, "negated")
        assert _get(board, "out") == _each(lambda x: -x, a)
        assert _run(board, "grow", a=a) == 3
        assert _get(board, "a") == _both(lambda x, y: x + y, a, b)
        assert _run(board, "shrink", a=a) == 3
        assert _get(board, "a") == _both(lambda x, y: x - y, a, b)
    assert board.overflows == 0


def test_a_vector_times_a_number(board: Scoreboard) -> None:
    for a in _vectors(2, 30):
        for s in (0, 1, 500, 1000, 2500, -1500, 12345):
            expected = _each(lambda x, s=s: floats.multiplied(x, s), a)
            for function in ("times", "times_first"):
                _run(board, function, a=a, s=s)
                assert _get(board, "out") == expected, (function, a, s)
            _run(board, "scale", a=a, s=s)
            assert _get(board, "a") == expected, (a, s)
        _run(board, "times_fixed", a=a)
        assert _get(board, "out") == _each(lambda x: floats.multiplied(x, 2500), a)
        for n in (0, 1, 3, -7):
            # A whole number is one command for each part, after the copy.
            assert _run(board, "times_whole", a=a, n=n) == 6
            assert _get(board, "out") == _each(lambda x, n=n: x * n, a)


def test_a_vector_divided_by_a_number(board: Scoreboard) -> None:
    for a in _vectors(3, 30):
        for s in (1, 500, 1000, 2500, -1500, 12345):
            _run(board, "over", a=a, s=s)
            assert _get(board, "out") == _each(lambda x, s=s: floats.divided(x, s), a), (a, s)
        for n in (1, 3, -7):
            _run(board, "over_whole", a=a, n=n)
            assert _get(board, "out") == _each(lambda x, n=n: x // n, a)
            assert _run(board, "divide", a=a, n=n) == 3
            assert _get(board, "a") == _each(lambda x, n=n: x // n, a)


def test_a_part_is_a_number_of_its_own(board: Scoreboard) -> None:
    assert _run(board, "part", a=(1000, 2000, 3000)) == 1
    assert _get(board, "a") == (1000, 3500, 3000)
    assert _run(board, "read_part") == 1
    assert board.get("main:f") == 3000
    _run(board, "made", a=(1000, 0, 0), b=(250, 0, 0), s=1500, n=4)
    assert _get(board, "out") == (1500, 4000, 1250)


def test_a_vector_starts_as_its_three_scores() -> None:
    source = "vec3 home = vec3(0.5, 64.0, -2.25)\nvec3 other\n\nvoid f() {\n    other = home\n}\n"
    board = Scoreboard(lower_sources({"main": source}))
    assert _get(board, "home") == (500, 64000, -2250)
    assert _get(board, "other") == (0, 0, 0)
    assert board.run("main/f") == 3
    assert _get(board, "other") == (500, 64000, -2250)


# --- the functions ---------------------------------------------------------------


def test_dot_and_cross(board: Scoreboard) -> None:
    vectors = _vectors(4, 60, bits=14)
    for a, b in zip(vectors, reversed(vectors), strict=True):
        _run(board, "dotted", a=a, b=b)
        expected = sum(floats.multiplied(x, y) for x, y in zip(a, b, strict=True))
        assert board.get("main:f") == expected, (a, b)
        _run(board, "crossed")
        assert _get(board, "out") == _cross(a, b), (a, b)
    _run(board, "crossed", a=(1000, 0, 0), b=(0, 1000, 0))
    assert _get(board, "out") == (0, 0, 1000)
    _run(board, "dotted", a=(1000, 2000, 3000), b=(4000, 5000, 6000))
    assert board.get("main:f") == 32000


@pytest.mark.parametrize(
    ("vector", "length"),
    [
        ((0, 0, 0), 0),
        ((3000, 4000, 0), 5000),
        ((0, -4000, 3000), 5000),
        ((1000, 2000, 2000), 3000),
        ((-2000, 3000, 6000), 7000),
        ((1, 0, 0), 1),
        ((1000, 1000, 1000), 1732),
        ((0, 0, -250), 250),
        ((1_000_000, 0, 0), 1_000_000),
        ((30_000, 40_000, 0), 50_000),
        ((1_200_000, 1_600_000, 0), 2_000_000),
    ],
)
def test_length(board: Scoreboard, vector: Vector, length: int) -> None:
    _run(board, "long", a=vector)
    assert board.get("main:f") == length
    assert maths.worked_out("length", *vector) == length


def test_length_is_the_root_rounded_down_or_one_above(board: Scoreboard) -> None:
    exact = above = 0
    limit = maths.LENGTH_LIMIT
    for vector in _vectors(5, 3000, bits=21):
        x, y, z = (max(-limit, min(limit, part)) for part in vector)
        _run(board, "long", a=(x, y, z))
        found = board.get("main:f")
        assert found == maths.worked_out("length", x, y, z)
        off = found - math.isqrt(x * x + y * y + z * z)
        assert off in (0, 1), (x, y, z)
        exact += off == 0
        above += off == 1
    assert exact > 2500
    assert above > 0  # it does happen


def test_length_of_a_vector_with_three_whole_parts_is_exact(board: Scoreboard) -> None:
    rng = random.Random(6)
    tried = 0
    while tried < 400:
        # Four numbers give a vector whose length is a whole number.
        m, n, p, q = (rng.randint(-25, 25) for _ in range(4))
        scale = rng.choice((1, 10, 250, 1000))
        vector = (
            scale * (m * m + n * n - p * p - q * q),
            scale * 2 * (m * q + n * p),
            scale * 2 * (n * q - m * p),
        )
        length = scale * (m * m + n * n + p * p + q * q)
        if max(map(abs, vector)) > maths.LENGTH_LIMIT:
            continue
        tried += 1
        _run(board, "long", a=vector)
        assert board.get("main:f") == length, vector


def test_length_of_a_vector_with_a_part_beyond_2000(board: Scoreboard) -> None:
    rng = random.Random(7)
    worst = 0.0
    for _ in range(3000):
        size = rng.randint(21, 30)
        x, y, z = (rng.randint(-(2**size), 2**size) for _ in range(3))
        true = _true_length((x, y, z))
        if max(abs(x), abs(y), abs(z)) <= maths.LENGTH_LIMIT or true > INT_MAX:
            continue
        _run(board, "long", a=(x, y, z))
        worst = max(worst, abs(board.get("main:f") - true) / true)
    # What the documentation says: never more than 8 in 100000 off.
    assert 0.00004 < worst < 0.00008


def test_the_step_that_makes_length_exact_wraps_round(board: Scoreboard) -> None:
    # The squares of the parts do not fit in a score, and what is left of
    # their sum does. This is the one place that counts on a sum wrapping.
    before = board.overflows
    _run(board, "long", a=(3000, 4000, 0))
    assert board.get("main:f") == 5000
    assert board.overflows == before  # these squares still fit
    _run(board, "long", a=(300_000, 400_000, 0))
    assert board.get("main:f") == 500_000
    assert board.overflows > before


@pytest.mark.parametrize(
    ("vector", "unit"),
    [
        ((0, 0, 0), (0, 0, 0)),
        ((3000, 4000, 0), (600, 800, 0)),
        ((0, 0, -1), (0, 0, -1000)),
        ((1000, 1000, 1000), (577, 577, 577)),
        ((-5000, 12000, 0), (-385, 923, 0)),
        ((2_000_000_000, 0, -2_000_000_000), (707, 0, -707)),
        ((7, 0, 0), (1000, 0, 0)),
    ],
)
def test_normalize(board: Scoreboard, vector: Vector, unit: Vector) -> None:
    _run(board, "pointed", a=vector)
    assert _get(board, "out") == unit
    assert maths.worked_out_all("normalize", *vector) == unit
    _run(board, "pointed_self", a=vector)
    assert _get(board, "a") == unit


def test_normalize_is_within_a_thousandth(board: Scoreboard) -> None:
    worst = 0.0
    nearest = total = 0
    before = board.overflows
    for vector in _vectors(8, 3000, bits=30):
        if not any(vector):
            continue
        _run(board, "pointed", a=vector)
        found = _get(board, "out")
        assert found == maths.worked_out_all("normalize", *vector)
        true = _true_length(vector)
        for part, got in zip(vector, found, strict=True):
            worst = max(worst, abs(got - 1000 * part / true))
            nearest += got == round(1000 * part / true)
            total += 1
    assert 0.5 < worst < 0.6
    assert nearest / total > 0.98  # nearly always the nearest thousandth
    assert board.overflows == before  # no sum of it leaves the range of a score


def test_lerp_of_two_vectors(board: Scoreboard) -> None:
    vectors = _vectors(9, 30, bits=18)
    for a, b in zip(vectors, reversed(vectors), strict=True):
        for s in (0, 250, 500, 1000, 1500, -500):
            _run(board, "between", a=a, b=b, s=s)
            expected = _both(lambda x, y, s=s: x + floats.multiplied(y - x, s), a, b)
            assert _get(board, "out") == expected, (a, b, s)
    # Towards a vector: the way to go is added to what is there, four commands a part.
    assert _run(board, "towards", a=(2000, 0, -4000), b=(10000, 0, 4000)) == 12
    assert _get(board, "a") == (4000, 0, -2000)


def test_how_far_apart_two_vectors_are(board: Scoreboard) -> None:
    _run(board, "apart", a=(1000, 5000, 2000), b=(4000, 1000, 2000))
    assert board.get("main:f") == 5000


@pytest.mark.parametrize(
    ("function", "values", "commands"),
    [
        # Three arguments, the call and the answer.
        ("long", {"a": (3000, 4000, 0)}, 58),
        ("long", {"a": (0, 0, 0)}, 15),
        ("long", {"a": (3_000_000, 4_000_000, 0)}, 47),
        # Three arguments, the call and three numbers of the answer.
        ("pointed", {"a": (3000, 4000, 0)}, 57),
        ("pointed", {"a": (0, 0, 0)}, 16),
        ("pointed_self", {"a": (3000, 4000, 0)}, 57),
        ("dotted", {"a": (1000, 2000, 3000), "b": (4000, 5000, 6000)}, 44),
        ("crossed", {"a": (1000, 2000, 3000), "b": (4000, 5000, 6000)}, 87),
        ("between", {"a": (0, 0, 0), "b": (1000, 1000, 1000), "s": 500}, 48),
    ],
)
def test_how_many_commands_a_function_runs(
    board: Scoreboard, function: str, values: dict[str, Vector | int], commands: int
) -> None:
    assert _run(board, function, **values) == commands


@pytest.mark.parametrize(("name", "commands"), [("length", 53), ("normalize", 50)])
def test_how_many_commands_each_function_is(name: str, commands: int) -> None:
    assert len(maths.FUNCTIONS[name].body) == commands


# --- a value that reads what it is stored into -------------------------------------


def test_every_part_is_worked_out_before_the_first_is_stored(board: Scoreboard) -> None:
    _run(board, "swap", a=(1000, 2000, 3000))
    assert _get(board, "a") == (2000, 1000, 0)

    a, b = (1000, 2000, 3000), (-4000, 500, 6000)
    _run(board, "cross_self", a=a, b=b)
    assert _get(board, "a") == _cross(a, b)

    _run(board, "scale_self", a=(1000, 2000, 3000))
    assert _get(board, "a") == (2000, 4000, 6000)
    _run(board, "times_self", a=(1000, 2000, 3000))
    assert _get(board, "a") == (2000, 4000, 6000)


# --- functions of the program ------------------------------------------------------


def test_a_vector_as_an_argument_and_as_a_result(board: Scoreboard) -> None:
    a, b = (1000, -2000, 3500), (10, 20, 30)
    # Three arguments, the call, two commands a part inside, three for the answer.
    assert _run(board, "call", a=a, b=b) == 13
    assert _get(board, "out") == (2000, -4000, 7000)
    _run(board, "nested")
    assert _get(board, "out") == (4000, -8000, 14000)
    _run(board, "two_calls")
    assert _get(board, "out") == (2020, -3960, 7060)
    _run(board, "call_sum")
    assert _get(board, "out") == (2020, -3960, 7060)
    _run(board, "call_through")
    assert _get(board, "out") == (2000, -4000, 7000)
    _run(board, "call_unit", a=(0, 3000, -4000))
    assert _get(board, "out") == (0, 600, -800)
    _run(board, "call_built", s=1500)
    assert _get(board, "out") == (1500, 3000, 1000)
    # A call on a line of its own: the result is left where it is.
    assert _run(board, "statement") == 10


def test_both_sides_of_a_sum_are_worked_out_in_the_order_of_the_source(
    board: Scoreboard,
) -> None:
    _run(board, "in_order", order=0)
    assert board.get("main:order") == 1221
    assert _get(board, "out") == (3000, 3000, 0)
    # The left side is read before the function on the right changes it.
    _run(board, "call_changes", a=(1000, 2000, 3000))
    assert _get(board, "out") == (2000, 3000, 4000)
    assert _get(board, "a") == (100000, 100000, 100000)
    _run(board, "call_into_itself", a=(7000, 8000, 9000))
    assert _get(board, "a") == (1000, 1000, 7000)


# --- values that are known while building -------------------------------------------


def test_a_vector_that_is_known_is_written_into_the_command(board: Scoreboard) -> None:
    # `length` and `normalize` of fixed numbers are worked out by the sums the game does.
    assert _ran(board, "constants") == [
        "say 0 1 0 and 5 and 0.6 0.8 0 and -0.5 1.25 -1.25 and -1.25"
    ]
    assert _run(board, "constant_parts") == 4
    assert _get(board, "out") == (600, 3800, 0)
    assert board.get("main:f") == 1800


# --- a value of an entity ----------------------------------------------------------


def test_a_vector_of_an_entity_is_three_scores(board: Scoreboard) -> None:
    assert _run(board, "keep", a=(1000, 2000, 3000), b=(10, 20, 30)) == 3
    assert _get_entity(board, "@s") == (1000, 2000, 3000)
    assert _run(board, "keep_more") == 3
    assert _get_entity(board, "@s") == (1010, 2020, 3030)
    assert _run(board, "kept") == 3
    assert _get(board, "out") == (1010, 2020, 3030)
    _run(board, "kept_part")
    assert board.get("main:f") == 2020
    assert _get_entity(board, "@s") == (1010, 2020, 9500)
    assert _run(board, "slow") == 3
    assert _get_entity(board, "@s") == (505, 1010, 4750)
    _set_entity(board, "@s", (3000, 0, -4000))
    _run(board, "measure")
    assert board.get_entity("@s", "demo.main.reach") == 5000
    _run(board, "keep_swapped")
    assert _get_entity(board, "@s") == (-4000, 0, 3000)
    assert _run(board, "keep_for_all") == 6
    assert _get_entity(board, "@e[tag=part]") == (1010, 2020, 3030)


# --- where an entity is and how it is turned ----------------------------------------


def test_where_an_entity_is(board: Scoreboard) -> None:
    board.place("@s", 12.5, 64.0, -3.0625)
    # One `data get` for each part. It rounds down, as a `float` does.
    assert _run(board, "where") == 3
    assert _get(board, "out") == (12500, 64000, -3063)
    assert _run(board, "height") == 1
    assert board.get("main:f") == 64000
    board.place("@e[tag=goal,limit=1]", 15.5, 68.0, -3.0625)
    _run(board, "far")
    assert board.get("main:f") == 5000


def test_how_an_entity_is_turned(board: Scoreboard) -> None:
    board.turn("@s", -135.5, 30.25)
    assert _run(board, "turn") == 1
    assert board.get("main:f") == -135500
    assert _run(board, "tilt") == 1
    assert board.get("main:f") == 30250


def test_an_entity_that_is_not_there_reads_as_zero(board: Scoreboard) -> None:
    _run(board, "where_numbered", n=404, out=(1, 2, 3))
    assert _get(board, "out") == (0, 0, 0)


@pytest.mark.parametrize(
    ("yaw", "pitch", "direction"),
    [
        (0.0, 0.0, (0, 0, 1000)),  # south
        (90.0, 0.0, (-1000, 0, 0)),  # west
        (180.0, 0.0, (0, 0, -1000)),  # north
        (-90.0, 0.0, (1000, 0, 0)),  # east
        (0.0, -90.0, (0, 1000, 0)),  # straight up
        (0.0, 90.0, (0, -1000, 0)),  # straight down
        (45.0, 0.0, (-707, 0, 707)),
        (0.0, -30.0, (0, 500, 866)),
        (-90.0, 60.0, (500, -866, 0)),
        (725.0, 0.0, (-87, 0, 996)),  # more than a whole turn
    ],
)
def test_the_direction_an_entity_looks_in(
    board: Scoreboard, yaw: float, pitch: float, direction: Vector
) -> None:
    board.turn("@s", yaw, pitch)
    _run(board, "looking")
    assert _get(board, "out") == direction
    _run(board, "looking_up")
    assert board.get("main:f") == direction[1]
    _run(board, "looking_along")
    assert board.get("main:f") == direction[2]


def test_the_direction_is_within_two_thousandths(board: Scoreboard) -> None:
    rng = random.Random(10)
    worst = 0.0
    before = board.overflows
    for _ in range(2000):
        yaw, pitch = rng.uniform(-180, 180), rng.uniform(-90, 90)
        board.turn("@s", yaw, pitch)
        _run(board, "looking")
        level = math.cos(math.radians(pitch))
        true = (
            -math.sin(math.radians(yaw)) * level,
            -math.sin(math.radians(pitch)),
            math.cos(math.radians(yaw)) * level,
        )
        for got, part in zip(_get(board, "out"), true, strict=True):
            worst = max(worst, abs(got - 1000 * part))
    assert 1.0 < worst < 2.0
    assert board.overflows == before


@pytest.mark.parametrize(
    ("function", "commands"),
    [
        # Two angles, four sines and cosines of 19 commands, and what joins them.
        ("looking", 88),
        # Only what the part needs: one angle and one sine.
        ("looking_up", 22),
        ("looking_along", 44),
    ],
)
def test_how_many_commands_the_direction_runs(
    board: Scoreboard, function: str, commands: int
) -> None:
    board.turn("@s", 30.0, 10.0)
    assert _run(board, function) == commands


def test_a_point_in_front_of_an_entity(board: Scoreboard) -> None:
    board.place("@s", 10.0, 64.0, 10.0)
    board.turn("@s", 0.0, 0.0)
    _run(board, "ahead")
    assert _get(board, "out") == (10000, 64000, 12500)


# --- moving and turning an entity ---------------------------------------------------


def test_storing_where_an_entity_is_moves_it(board: Scoreboard) -> None:
    a = (1500, 64000, -2250)
    # The numbers are distances from the point where every part is 0: a
    # whole number written as a place would mean the middle of a block.
    assert _ran(board, "put", a=a) == [
        "execute at @s positioned 0.0 0.0 0.0 run tp @s ~1.5 ~64 ~-2.25"
    ]
    assert _ran(board, "put_fixed") == [
        "execute at @s positioned 0.0 0.0 0.0 run tp @s ~8 ~64.5 ~-3"
    ]
    assert _ran(board, "move") == ["execute at @s run tp @s ~1.5 ~64 ~-2.25"]
    assert _ran(board, "move_back") == ["execute at @s run tp @s ~-1.5 ~-64 ~2.25"]
    assert _ran(board, "move_fixed") == ["execute at @s run tp @s ~0 ~0.5 ~0"]
    assert _ran(board, "put_others") == [
        "execute as @e[tag=part] at @s positioned 0.0 0.0 0.0 run tp @s ~1.5 ~64 ~-2.25"
    ]
    assert _ran(board, "move_others") == ["execute as @e[tag=part] at @s run tp @s ~1.5 ~64 ~-2.25"]


def test_storing_one_part_of_where_an_entity_is(board: Scoreboard) -> None:
    assert _ran(board, "lift", f=70500) == ["execute at @s positioned ~ 0.0 ~ run tp @s ~ ~70.5 ~"]
    assert _ran(board, "push", f=-250) == [
        "execute at @s run tp @s ~-0.25 ~ ~",
        "execute at @s run tp @s ~ ~ ~-1.5",
    ]


def test_a_sum_on_where_an_entity_is_reads_it_first(board: Scoreboard) -> None:
    board.place("@s", 1.5, 10.0, -4.0)
    assert _ran(board, "stretch") == ["execute at @s positioned 0.0 0.0 0.0 run tp @s ~3 ~20 ~-8"]
    board.turn("@s", 90.0, 0.0)
    assert _ran(board, "half_turn") == ["execute at @s run tp @s ~ ~ ~ 45 ~"]


def test_storing_an_angle_turns_the_entity(board: Scoreboard) -> None:
    assert _ran(board, "face", f=-135500) == ["execute at @s run tp @s ~ ~ ~ -135.5 ~"]
    assert _ran(board, "spin") == ["execute at @s run tp @s ~ ~ ~ ~5 ~"]
    assert _ran(board, "spin_back", f=30000) == ["execute at @s run tp @s ~ ~ ~ ~-30 ~"]
    assert _ran(board, "nod", f=30250) == ["execute at @s run tp @s ~ ~ ~ ~ 30.25"]
    assert _ran(board, "nod_more", f=-10000) == [
        "execute at @s run tp @s ~ ~ ~ ~ ~-10",
        "execute as @e[tag=part] at @s run tp @s ~ ~ ~ ~ -45",
    ]


@pytest.mark.parametrize(
    ("function", "commands"),
    [
        # Three numbers are stored for the line that has them, which is called.
        ("put", 5),
        ("move", 5),
        # Nothing comes from the game, so the line stands where it is.
        ("put_fixed", 1),
        ("spin", 1),
        ("face", 3),
    ],
)
def test_how_many_commands_moving_an_entity_runs(
    board: Scoreboard, function: str, commands: int
) -> None:
    assert _run(board, function) == commands


# --- how a display entity is drawn, and where an entity looks ---------------------


def _shape(board: Scoreboard, selector: str, name: str, vector: tuple[float, ...]) -> None:
    for index, number in enumerate(vector):
        board.set_data(selector, f"transformation.{name}[{index}]", number)


def test_the_size_and_the_offset_of_a_display_entity(board: Scoreboard) -> None:
    _shape(board, "@s", "scale", (0.5, 1.25, 2.0))
    _shape(board, "@s", "translation", (-0.25, 0.75, 0.0))
    assert _run(board, "sized") == 3
    assert _get(board, "out") == (500, 1250, 2000)
    assert _run(board, "offset") == 4
    assert _get(board, "out") == (-250, 750, 0)
    assert board.get("main:f") == 750


def test_a_size_the_game_keeps_inexactly_can_read_a_thousandth_low(board: Scoreboard) -> None:
    # The game keeps these numbers in 32 bits, where 0.35 is a little less
    # than 0.35, and `data get` rounds down.
    below, above = struct.unpack("<2f", struct.pack("<2f", 0.35, 0.3))
    assert below < 0.35 and above > 0.3
    _shape(board, "@s", "scale", (below, above, -above))
    _run(board, "sized")
    assert _get(board, "out") == (349, 300, -301)


def test_storing_the_size_or_the_offset(board: Scoreboard) -> None:
    # One `data merge` sets the whole list and starts a glide.
    assert _ran(board, "size", a=(1500, 250, -2000)) == [
        "data merge entity @s {transformation:{scale:[1.5f,0.25f,-2f]},start_interpolation:0}"
    ]
    assert _ran(board, "size_fixed") == [
        "data merge entity @s {transformation:{scale:[0.3f,0.3f,0.3f]},start_interpolation:0}"
    ]
    assert _ran(board, "size_others", a=(500, 500, 500)) == [
        "execute as @e[tag=part] run data merge entity @s "
        "{transformation:{scale:[0.5f,0.5f,0.5f]},start_interpolation:0}",
        "execute as @e[tag=part] run data merge entity @s "
        "{transformation:{translation:[-0.15f,0f,0.15f]},start_interpolation:0}",
    ]


def test_storing_one_part_of_the_size_takes_a_second_line(board: Scoreboard) -> None:
    assert _ran(board, "taller", f=1750) == [
        "data modify entity @s transformation.scale[1] set value 1.75f",
        "data modify entity @s start_interpolation set value 0",
        "data modify entity @s transformation.translation[0] set value -0.5f",
        "data modify entity @s start_interpolation set value 0",
    ]


def test_a_sum_on_the_size_reads_it_first(board: Scoreboard) -> None:
    _shape(board, "@s", "scale", (0.2, 0.5, 1.0))
    assert _ran(board, "enlarge") == [
        "data merge entity @s {transformation:{scale:[0.3f,0.75f,1.5f]},start_interpolation:0}"
    ]
    _shape(board, "@s", "translation", (0.0, 0.5, -1.0))
    assert _ran(board, "shift", a=(250, 250, 250)) == [
        "data merge entity @s {transformation:{translation:[0.25f,0.75f,-0.75f]},"
        "start_interpolation:0}"
    ]
    assert _ran(board, "shift_down", f=125) == [
        "data modify entity @s transformation.translation[1] set value 0.375f",
        "data modify entity @s start_interpolation set value 0",
    ]


def test_storing_a_direction_turns_the_entity_to_look_along_it(board: Scoreboard) -> None:
    # The place to look at is a distance from the entity's feet, which is
    # where Minecraft looks from, so any length does.
    assert _ran(board, "look", a=(3000, -1500, 0)) == [
        "execute at @s run tp @s ~ ~ ~ facing ~3 ~-1.5 ~0"
    ]
    assert _ran(board, "look_fixed") == ["execute at @s run tp @s ~ ~ ~ facing ~0.6 ~0 ~-0.8"]
    board.place("@s", 1.0, 2.0, 3.0)
    assert _ran(board, "look_others", a=(1000, 1000, 1000)) == [
        "execute as @e[tag=part] at @s run tp @s ~ ~ ~ facing ~0 ~-1 ~-2"
    ]


@pytest.mark.parametrize(
    ("function", "commands"),
    [
        # Three numbers are stored for the line that has them, which is called.
        ("size", 5),
        ("look", 5),
        # Nothing comes from the game.
        ("size_fixed", 1),
        ("look_fixed", 1),
        # One number for the first line, and a line that starts the glide.
        ("taller", 6),
    ],
)
def test_how_many_commands_a_display_entity_takes(
    board: Scoreboard, function: str, commands: int
) -> None:
    assert _run(board, function) == commands


# --- a vector in a command ----------------------------------------------------------


def test_a_vector_in_a_command_is_its_three_numbers(board: Scoreboard) -> None:
    a, b = (1500, 64000, -2250), (500, 0, 250)
    assert _ran(board, "shown", a=a, b=b) == ["particle minecraft:flame 1.5 64 -2.25 0 0 0 0 1"]
    assert _ran(board, "shown_sum", s=750) == ["say 2 64 -2 then 0.75"]
    # A part that is known is written in, and the others come from the game.
    assert _ran(board, "shown_mixed") == ["say 1.5 0.75 -2"]


# --- a selector with a value from the game in it --------------------------------------


def test_a_selector_with_a_value_from_the_game(board: Scoreboard) -> None:
    board.place("@e[tag=part_3,limit=1]", 1.0, 2.0, 3.0)
    _run(board, "where_numbered", n=3)
    assert _get(board, "out") == (1000, 2000, 3000)

    _set_entity(board, "@e[tag=part_3,limit=1]", (40, 50, 60))
    _run(board, "kept_numbered")
    assert _get(board, "out") == (40, 50, 60)

    _run(board, "keep_numbered", a=(7, 8, 9))
    assert _get_entity(board, "@e[tag=part_3]") == (7, 8, 9)

    assert _ran(board, "put_numbered", a=(1500, 0, -1000)) == [
        "execute as @e[tag=part_3] at @s positioned 0.0 0.0 0.0 run tp @s ~1.5 ~0 ~-1"
    ]

    board.turn("@e[tag=part_3,limit=1]", 90.0, 0.0)
    _run(board, "looking_numbered")
    assert _get(board, "out") == (-1000, 0, 0)

    # Both lines find the same entities, with the number worked out once.
    assert _ran(board, "size_numbered", f=500) == [
        "execute as @e[tag=part_3] run "
        "data modify entity @s transformation.scale[1] set value 0.5f",
        "execute as @e[tag=part_3] run data modify entity @s start_interpolation set value 0",
    ]
    _shape(board, "@e[tag=part_3,limit=1]", "scale", (0.5, 0.25, 0.125))
    _run(board, "sized_numbered")
    assert _get(board, "out") == (500, 250, 125)


# --- the commands -------------------------------------------------------------------


def test_every_line_is_a_command_the_game_takes() -> None:
    checker = CommandChecker(load_target())
    program = lower_sources({"main": _SOURCE})
    lines = [
        command(instruction, "demo")
        for function in program.functions
        for instruction in function.body
    ]
    assert any(" run data get entity @s Pos[0] 1000" in line for line in lines)
    assert any(" run tp @s " in line for line in lines)
    assert any("data merge entity @s {transformation:" in line for line in lines)
    assert any(" run tp @s ~ ~ ~ facing " in line for line in lines)
    # A macro line is read without its `$`, with a number where each value goes.
    plain = [
        line[1:].replace("$(v", "1").replace(")", "") if line[0] == "$" else line for line in lines
    ]
    assert [(line, checker.check(line)) for line in plain if checker.check(line)] == []


def test_a_pack_only_gets_the_functions_it_uses() -> None:
    source = "vec3 a\nfloat f = 0.0\n\nvoid g() {\n    f = length(a) + dot(a, a)\n}\n"
    program = lower_sources({"main": source})
    paths = [function.id.path for function in program.functions]
    assert paths == ["_beacon/setup", "main/g", "_beacon/built-in/length"]
    assert program.functions[-1].comment == (
        "Part of Beacon: `float length(vec3 v)`. It reads #built-in:length.x, "
        "#built-in:length.y and #built-in:length.z and leaves its answer in #built-in:length.out."
    )

    source = "vec3 a\n\nvoid g() {\n    a = normalize(@s.direction)\n}\n"
    program = lower_sources({"main": source})
    paths = [function.id.path for function in program.functions]
    assert paths == [
        "_beacon/setup",
        "main/g",
        "_beacon/built-in/sin",
        "_beacon/built-in/cos",
        "_beacon/built-in/normalize",
    ]
    assert program.functions[-1].comment == (
        "Part of Beacon: `vec3 normalize(vec3 v)`. It reads #built-in:normalize.x, "
        "#built-in:normalize.y and #built-in:normalize.z and leaves its answer in "
        "the same three scores."
    )
