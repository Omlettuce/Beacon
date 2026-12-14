"""Leaving a block in a version without `return run`, such as Minecraft 1.20.1.

`return run` came with 1.20.3. Lowering uses it to leave a function and do
one more thing on the same line: run the block of an `if` that always
leaves, or set a flag back to 0. For a version without it, lowering writes
the two apart (see "Older versions" in `lower.py`).

These tests lower the same programs for 1.21.1 and for 1.20.1 and run both
on the stand-in for the scoreboard, from the same starting scores. The two
must say the same commands and leave the same scores behind, apart from
temporary ones. The snapshot of what 1.20.1 is given is the project
`older_target` in `tests/cases/projects/`.

The stand-in leaves only the function a `return` is in, which is what
1.20.1 does too: it ends the rest of that function, also when the function
was called through `execute`, and nothing else.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Mapping

import pytest

from beaconmc.commands import check_target
from beaconmc.diagnostics import Diagnostics
from beaconmc.ir import Operand, Program, Return, Slot, walk
from beaconmc.lower import lower
from beaconmc.source import SourceFile
from beaconmc.target import load_target
from harness import CASES, checked_sources
from scoreboard import Scoreboard

NEWER = load_target("1.21.1")
OLDER = load_target("1.20.1")


def both(sources: Mapping[str, str], namespace: str = "demo") -> tuple[Program, Program]:
    """A program lowered for 1.21.1 and for 1.20.1."""
    program = checked_sources(sources)
    return lower(namespace, program, None, NEWER), lower(namespace, program, None, OLDER)


_FLAGS = (".return", ".break", ".continue")


def _kept(operand: Operand, value: int) -> bool:
    """Whether a score says something about what a program did.

    Working values are left out. So is a flag that is 0: one that was never
    set means the same, and 1.20.1 sets a flag back where 1.21.1 only sets it
    back when it is 1.
    """
    if not isinstance(operand, Slot):
        return True
    if ".tmp-" in operand.name or operand.name.endswith("-was"):
        return False
    return not (operand.name.endswith(_FLAGS) and value == 0)


def outcome(
    program: Program,
    path: str,
    scores: Mapping[str, int],
    entities: Mapping[tuple[str, str], int] | None = None,
) -> tuple[list[str], dict[Operand, int]]:
    """What running one function does: the commands it says, and the scores it leaves."""
    board = Scoreboard(program)
    for name, value in scores.items():
        board.set(name, value)
    for (selector, objective), value in (entities or {}).items():
        board.set_entity(selector, objective, value)
    board.run(path)
    return board.ran, {
        place: value for place, value in board.scores().items() if _kept(place, value)
    }


def compare(
    programs: tuple[Program, Program],
    path: str,
    starts: Iterable[Mapping[str, int]],
    entities: Mapping[tuple[str, str], int] | None = None,
) -> None:
    newer, older = programs
    for scores in starts:
        assert outcome(older, path, scores, entities) == outcome(newer, path, scores, entities), (
            f"{path} with {dict(scores)}"
        )


def without_return_run(program: Program) -> bool:
    return not any(
        isinstance(inner, Return) and inner.run is not None
        for function in program.functions
        for instruction in function.body
        for inner in walk(instruction)
    )


# --- the project `leaving` --------------------------------------------------------

LEAVING = (CASES / "projects" / "leaving" / "src" / "main.bcon").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def leaving() -> tuple[Program, Program]:
    return both({"main": LEAVING}, "leave")


def test_the_older_program_has_no_return_run(leaving: tuple[Program, Program]) -> None:
    newer, older = leaving
    assert not without_return_run(newer)  # so that the comparison means something
    assert without_return_run(older)
    diagnostics = Diagnostics()
    check_target(older, OLDER, SourceFile("beacon.toml").start(), diagnostics)
    assert len(diagnostics) == 0


@pytest.mark.parametrize(
    "path",
    [
        "main/break_at_once",
        "main/break_after_work",
        "main/break_from_deep",
        "main/continue_at_once",
        "main/continue_from_deep",
        "main/break_and_continue",
        "main/loop_that_always_leaves",
        "main/return_in_one_block",
        "main/return_from_two_loops",
    ],
)
def test_a_function_that_leaves_does_the_same(leaving: tuple[Program, Program], path: str) -> None:
    compare(leaving, path, [{"main:found": found} for found in range(-1, 7)])


@pytest.mark.parametrize(
    ("path", "parameter"),
    [
        ("main/first_square_over", "limit"),
        ("main/return_from_deep", "x"),
        ("main/return_in_both_blocks", "x"),
        ("main/return_from_a_loop_with_continue", "limit"),
    ],
)
def test_a_function_that_returns_a_value_does_the_same(
    leaving: tuple[Program, Program], path: str, parameter: str
) -> None:
    name = f"main:{path.removeprefix('main/')}.{parameter}"
    compare(leaving, path, [{name: number} for number in range(-3, 40)])


def test_an_entry_block_that_leaves_does_the_same(leaving: tuple[Program, Program]) -> None:
    compare(leaving, "_beacon/main/tick-0", [{"main:found": found} for found in range(0, 7)])


# --- what the older way of writing it has to take care of -------------------------

CASES_OF_LEAVING = """\
int x = 0
int y = 0
int seen = 0
entity int stop

# The block changes what the test of its `if` reads.
int changes_its_test() {
    if (x > 0) {
        x = 0
        return 1
    }
    return 2
}

int twice(int n) {
    return n * 2
}

# The test reads the result of a call, which the `return` overwrites.
int result_in_its_test() {
    if (twice(x) > 0) {
        return -1
    }
    return 5
}

# Two tests on one line, and the block changes one of them.
int both_in_its_test() {
    if (x > 0 && y > 0) {
        y = 0
        return 3
    }
    return 4
}

# The inner `break` sets the flag that the outer one uses too, and the inner
# loop has to set it back, or the outer loop would stop as well.
void nested_breaks() {
    for (int i = 0; i < 4; i += 1) {
        if (i >= 0) {
            for (int j = 0; j < 4; j += 1) {
                if (j >= 0) {
                    if (j == x) {
                        break
                    }
                    seen += 1
                }
            }
            if (i == y) {
                break
            }
            seen += 10
        }
    }
    seen += 100
}

void nested_continues() {
    for (int i = 0; i < 4; i += 1) {
        if (i >= 0) {
            for (int j = 0; j < 4; j += 1) {
                if (j >= 0) {
                    if (j == x) {
                        continue
                    }
                    seen += 1
                }
            }
            if (i == y) {
                continue
            }
            seen += 10
        }
    }
    seen += 100
}

# The body of the context block runs for each entity, and tests the flag first.
void first_to_stop() {
    as @a {
        if (@s.stop > 0) {
            return
        }
        seen += 1
    }
    seen += 100
}

int returns_from_else(int n) {
    if (n > 0) {
        seen += 1
    } else {
        seen += 2
        return 0 - n
    }
    return n
}

# A `return` that is not inside anything, after an `if` that always leaves.
int leaves_at_the_end(int n) {
    if (n > 2) {
        seen += n
        return n
    }
    seen += 1
    return 0
}
"""


@pytest.fixture(scope="module")
def cases() -> tuple[Program, Program]:
    return both({"main": CASES_OF_LEAVING})


def test_these_cases_need_return_run_in_1_21_1(cases: tuple[Program, Program]) -> None:
    newer, older = cases
    assert not without_return_run(newer)
    assert without_return_run(older)


GRID = [{"main:x": x, "main:y": y} for x, y in itertools.product(range(-1, 5), repeat=2)]


@pytest.mark.parametrize(
    "path",
    [
        "main/changes_its_test",
        "main/result_in_its_test",
        "main/both_in_its_test",
        "main/nested_breaks",
        "main/nested_continues",
    ],
)
def test_each_case_does_the_same(cases: tuple[Program, Program], path: str) -> None:
    compare(cases, path, GRID)


@pytest.mark.parametrize("stop", [0, 1])
def test_a_context_block_that_leaves_does_the_same(
    cases: tuple[Program, Program], stop: int
) -> None:
    compare(cases, "main/first_to_stop", [{}], {("@a", "demo.main.stop"): stop})


@pytest.mark.parametrize("path", ["main/returns_from_else", "main/leaves_at_the_end"])
def test_a_return_with_a_value_does_the_same(cases: tuple[Program, Program], path: str) -> None:
    name = f"main:{path.removeprefix('main/')}.n"
    compare(cases, path, [{name: number} for number in range(-3, 6)])


def test_the_block_is_run_before_leaving_and_the_flag_is_set_back(
    cases: tuple[Program, Program],
) -> None:
    _, older = cases
    board = Scoreboard(older)
    board.set("main:x", 1)
    board.run("main/changes_its_test")
    assert (board.get("main:x"), board.get("return")) == (0, 1)
    board.set("main:x", 2)
    board.set("main:y", 1)
    board.run("main/nested_breaks")
    assert board.get("main:nested_breaks.break") == 0
    assert board.get("main:seen") == 2 + 10 + 2 + 100


# --- the maths functions -------------------------------------------------------------

MATHS = """\
float a = 0.0
float b = 0.0
float c = 0.0
float out = 0.0
vec3 v = vec3(0.0, 0.0, 0.0)

void root() {
    out = sqrt(a)
}

void long() {
    out = length(vec3(a, b, c))
}

void unit() {
    v = normalize(vec3(a, b, c))
}

void angle() {
    out = atan2(a, b)
}
"""


@pytest.fixture(scope="module")
def maths() -> tuple[Program, Program]:
    return both({"main": MATHS})


def test_the_maths_functions_have_no_return_run_for_1_20_1(maths: tuple[Program, Program]) -> None:
    newer, older = maths
    assert not without_return_run(newer)
    assert without_return_run(older)


NUMBERS = [-2_000_000, -1500, -1, 0, 1, 7, 999, 1000, 2000, 123_456, 2_000_000]


@pytest.mark.parametrize("path", ["main/root", "main/angle"])
def test_a_maths_function_gives_the_same_answers(maths: tuple[Program, Program], path: str) -> None:
    compare(maths, path, [{"main:a": a, "main:b": b} for a in NUMBERS for b in NUMBERS[::3]])


@pytest.mark.parametrize("path", ["main/long", "main/unit"])
def test_a_vector_function_gives_the_same_answers(
    maths: tuple[Program, Program], path: str
) -> None:
    starts = [
        {"main:a": a, "main:b": b, "main:c": c}
        for a, b, c in itertools.product([0, 1, -1000, 3500, 2_000_000], repeat=3)
    ]
    compare(maths, path, starts)
