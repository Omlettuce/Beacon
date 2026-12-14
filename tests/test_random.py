"""`random(low, high)`, run on the stand-in for the scoreboard.

The stand-in draws each `random value` with a seeded generator, so a run is
always the same, or gives the numbers a test lists in `draws`. It fails a
test when a number is outside the range the command names. The messages
are in `tests/cases/errors/random_numbers.txt`, and the pack is the project
`tests/cases/projects/random_numbers`.
"""

from __future__ import annotations

import pytest

from harness import lower_sources
from scoreboard import Scoreboard

_SOURCE = """\
int pick = 0
float pitch = 0.0
float coarse = 0.0
int two = 0
int rare = 0
entity int roll

void die() {
    pick = random(1, 6)
}

void tone() {
    pitch = random(0.85, 1.1)
}

void coarse_tone() {
    coarse = random(85, 110) * 0.01
}

void dice() {
    two = random(1, 6) + random(1, 6)
}

void once_in_ten() {
    rare = 0
    if (random(0, 9) == 0) {
        rare = 1
    }
}

void own_roll() {
    @s.roll = random(1, 6)
}
"""


@pytest.fixture
def board() -> Scoreboard:
    return Scoreboard(lower_sources({"main": _SOURCE}))


def test_every_number_of_the_range_comes_up_and_no_other(board: Scoreboard) -> None:
    seen: set[int] = set()
    for _ in range(600):
        assert board.run("main/die") == 1
        seen.add(board.get("main:pick"))
    assert seen == {1, 2, 3, 4, 5, 6}


def test_a_float_is_drawn_in_thousandths(board: Scoreboard) -> None:
    seen: set[int] = set()
    for _ in range(5000):
        assert board.run("main/tone") == 1
        seen.add(board.get("main:pitch"))
    # 0.850, 0.851 and so on up to 1.100: every one of the 251.
    assert seen == set(range(850, 1101))


def test_a_whole_number_made_a_float_is_drawn_in_hundredths(board: Scoreboard) -> None:
    for drawn in (85, 97, 110):
        board.draws = [drawn]
        assert board.run("main/coarse_tone") == 3
        assert board.get("main:coarse") == drawn * 10


def test_two_calls_are_two_draws(board: Scoreboard) -> None:
    board.draws = [2, 5]
    board.run("main/dice")
    assert board.get("main:two") == 7


def test_a_draw_in_a_condition(board: Scoreboard) -> None:
    board.draws = [0]
    board.run("main/once_in_ten")
    assert board.get("main:rare") == 1
    board.draws = [3]
    board.run("main/once_in_ten")
    assert board.get("main:rare") == 0


def test_a_draw_into_a_per_entity_value(board: Scoreboard) -> None:
    board.draws = [4]
    assert board.run("main/own_roll") == 1
    assert board.get_entity("@s", "demo.main.roll") == 4
