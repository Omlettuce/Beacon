"""Per-entity values that track data, run on the scoreboard of `scoreboard.py`.

The pack under `tests/cases/projects/tracked_data/` shows which commands
they become. Here the commands are run: every tick, each value takes the
number at its path in the data of the entity, times 1000 and rounded down
for a `float`, rounded down for an `int`, and 0 where there is no number.
"""

from __future__ import annotations

from harness import lower_sources
from scoreboard import Scoreboard

_SOURCE = (
    "entity float hp tracks data Health for @a\n"
    "entity int fire tracks data Fire for @a\n"
    "entity vec3 speed tracks data Motion for @a\n"
    "float seen = 0.0\n"
    "\n"
    "on tick {\n"
    "    as @a {\n"
    "        seen = @s.hp + @s.speed.y\n"
    "    }\n"
    "}\n"
)


def _board() -> Scoreboard:
    return Scoreboard(lower_sources({"main": _SOURCE}))


def test_each_value_is_read_from_the_data_of_the_entity() -> None:
    board = _board()
    board.set_data("@a", "Health", 19.5)
    board.set_data("@a", "Fire", -20)
    board.set_data("@a", "Motion[0]", 0.25)
    board.set_data("@a", "Motion[1]", -0.0784)
    # One command for each value, and one for each part of a `vec3`.
    assert board.run("_beacon/track") == 5
    assert board.get_entity("@a", "demo.main.hp") == 19500
    assert board.get_entity("@a", "demo.main.fire") == -20
    assert board.get_entity("@a", "demo.main.speed.x") == 250
    # Rounded down, as `data get` does: -78.4 thousandths is -79.
    assert board.get_entity("@a", "demo.main.speed.y") == -79
    # A path with no number reads as 0.
    assert board.get_entity("@a", "demo.main.speed.z") == 0


def test_the_values_follow_the_data_from_tick_to_tick() -> None:
    board = _board()
    board.set_data("@a", "Health", 20.0)
    board.run("_beacon/track")
    board.run("_beacon/main/tick-0")
    assert board.get("main:seen") == 20000

    board.set_data("@a", "Health", 4.25)
    board.set_data("@a", "Motion[1]", 0.5)
    board.run("_beacon/track")
    board.run("_beacon/main/tick-0")
    assert board.get("main:seen") == 4750
