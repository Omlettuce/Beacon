"""The example `examples/sway`, run on the stand-in for the scoreboard.

The pack in `examples/sway/expected/` shows which commands the example
becomes. These tests run its tick: where each segment of the tail is sent,
that a walking player's tail is sent ahead by the player's speed, and how
many commands one tick runs (task 7.6.1).
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import pytest

from harness import lower_project
from scoreboard import Scoreboard

EXAMPLE = Path(__file__).parent.parent / "examples" / "sway"
PLAYER = "@a[tag=sway_owner,limit=1]"
SEGMENTS = 6

_TP = re.compile(
    r"execute at (?P<who>\S+) positioned 0\.0 0\.0 0\.0 run tp \S+ "
    r"~(?P<x>\S+) ~(?P<y>\S+) ~(?P<z>\S+)"
)
_FACING = re.compile(r"execute at (?P<who>\S+) run tp \S+ ~ ~ ~ facing ~(\S+) ~(\S+) ~(\S+)")

type Place = tuple[float, float, float]


@pytest.fixture
def board() -> Scoreboard:
    return Scoreboard(lower_project(EXAMPLE))


def _tick(
    board: Scoreboard, here: Place, last: Place, yaw: float
) -> tuple[list[Place], list[Place], int]:
    """Run one tick for a player. The result is where each segment is sent, where
    it looks, and how many commands ran."""
    board.place(PLAYER, *here)
    board.turn(PLAYER, yaw, 0.0)
    for part, number in zip("xyz", last, strict=True):
        board.set_entity(PLAYER, f"sway.main.last.{part}", round(number * 1000))
    before = len(board.ran)
    commands = board.run("_beacon/main/tick-0")
    places: list[Place] = []
    looks: list[Place] = []
    for line in board.ran[before:]:
        if moved := _TP.fullmatch(line):
            assert moved["who"] == f"@e[tag=sway_{len(places)},limit=1]"
            places.append((float(moved["x"]), float(moved["y"]), float(moved["z"])))
        elif looking := _FACING.fullmatch(line):
            assert looking["who"] == f"@e[tag=sway_{len(looks)},limit=1]"
            x, y, z = (float(number) for number in looking.groups()[1:])
            looks.append((x, y, z))
        else:
            raise AssertionError(f"not a line of the tail: {line}")
    return places, looks, commands


def _swing(segment: int, wave: int) -> float:
    """How far out to the side the example puts a segment, as the source says."""
    return math.sin(math.radians(wave - segment * 40)) * 0.3 * segment / (SEGMENTS - 1)


def test_a_tail_behind_a_player_who_stands_still(board: Scoreboard) -> None:
    # Facing south, which is along `z`: straight back is towards `-z`, and
    # the side is `x`. The wave is at 12 degrees after the first tick.
    places, looks, _ = _tick(board, (10.0, 64.0, 20.0), (10.0, 64.0, 20.0), 0.0)
    assert len(places) == len(looks) == SEGMENTS
    for segment, (x, y, z) in enumerate(places):
        assert y == 64.8
        assert z == pytest.approx(19.75 - 0.25 * segment, abs=0.0015)
        assert x == pytest.approx(10.0 + _swing(segment, 12), abs=0.002)
    # The first segment looks at the middle of the player's back, and each
    # other one at the segment in front of it.
    assert looks[0] == (0.0, 0.0, 0.25)
    for segment in range(1, SEGMENTS):
        ahead, here = places[segment - 1], places[segment]
        between = [a - b for a, b in zip(ahead, here, strict=True)]
        for found, wanted in zip(looks[segment], between, strict=True):
            assert found == pytest.approx(wanted, abs=0.0015)


def test_a_walking_player_s_tail_is_sent_ahead_by_three_ticks_of_walking(
    board: Scoreboard,
) -> None:
    standing, _, _ = _tick(board, (10.0, 64.0, 20.0), (10.0, 64.0, 20.0), 0.0)
    board.set("main:wave", 0)
    # The player went 0.2 blocks along `x` and 0.1 down since the last tick.
    walking, _, _ = _tick(board, (10.0, 64.0, 20.0), (9.8, 64.1, 20.0), 0.0)
    for still, moving in zip(standing, walking, strict=True):
        assert moving[0] - still[0] == pytest.approx(0.6, abs=0.0015)
        assert moving[1] - still[1] == pytest.approx(-0.3, abs=0.0015)
        assert moving[2] == still[2]


def test_the_tail_turns_with_the_player(board: Scoreboard) -> None:
    # Facing east, along `x`: straight back is towards `-x`.
    places, _, _ = _tick(board, (0.0, 70.0, 0.0), (0.0, 70.0, 0.0), -90.0)
    for segment, (x, y, z) in enumerate(places):
        assert y == 70.8
        assert x == pytest.approx(-0.25 - 0.25 * segment, abs=0.002)
        assert z == pytest.approx(-_swing(segment, 12), abs=0.002)


def test_where_the_player_was_is_kept_for_the_next_tick(board: Scoreboard) -> None:
    _tick(board, (1.5, 2.0, -3.25), (0.0, 0.0, 0.0), 0.0)
    kept = [board.get_entity(PLAYER, f"sway.main.last.{part}") for part in "xyz"]
    assert kept == [1500, 2000, -3250]


def test_how_many_commands_a_tick_runs(board: Scoreboard) -> None:
    # Task 7.6.1, for one player with a tail of six segments. Of the 570,
    # 112 run inside the seven calls of `sin` and `cos`, 102 move and turn
    # the segments (an `as` for each, three numbers stored for each of the
    # two macro lines, and the lines), and 3 move the wave on. The other
    # 353 are the sums on the scores of the tail.
    _, _, commands = _tick(board, (10.0, 64.0, 20.0), (9.8, 64.0, 20.0), 30.0)
    assert commands == 570
