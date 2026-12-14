"""A value from the game shown in text, for a version without macro functions.

Minecraft 1.20.1 cannot insert a value into a command. Where the value
stands in the words of text that `tellraw`, `title` or `bossbar` shows, the
text shows the score that holds it instead (`scoretext.py`).

The tests of `shown` say how the JSON is taken apart. The others lower the
same programs for 1.21.1 and for 1.20.1, run both on the stand-in for the
scoreboard, and compare what a player would see. The stand-in writes the
values into a macro line, and fills in a score in text with its number as
the game does; each text is then read as runs of words, each with its
style. The snapshot of what 1.20.1 is given is the project
`older_target_text` in `tests/cases/projects/`, and the messages for what
it cannot be given are in `older_target_text_with_mistakes`.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Literal

import pytest

from beaconmc.commandcheck import UNKNOWN, CommandChecker
from beaconmc.commands import check_target
from beaconmc.diagnostics import Diagnostics
from beaconmc.ir import MacroCall, Program, ScoreText, walk
from beaconmc.lower import lower
from beaconmc.scoretext import Json, Refused, shown
from beaconmc.source import SourceFile
from beaconmc.target import load_target
from harness import checked_sources
from scoreboard import Scoreboard

NEWER = load_target("1.21.1")
OLDER = load_target("1.20.1")
READER = CommandChecker(OLDER)
U = UNKNOWN

# --- taking the JSON apart --------------------------------------------------------


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        # A string becomes a list of its pieces.
        ('tellraw @a "Kills: ' + U + '"', ('tellraw @a ["Kills: ",', 0, "]")),
        ('tellraw @a "' + U + '"', ("tellraw @a ", 0)),
        ('tellraw @a "' + U + U + '"', ("tellraw @a [", 0, ",", 1, "]")),
        # An object keeps its style, and the pieces go first in its `extra`.
        (
            'title @a actionbar {"text":"' + U + ' left","color":"red"}',
            ('title @a actionbar {"text":"","color":"red","extra":[', 0, '," left"]}'),
        ),
        (
            'tellraw @a {"text":"a' + U + '","extra":["b"]}',
            ('tellraw @a {"text":"","extra":["a",', 0, ',"b"]}'),
        ),
        # Text inside text: a list, `extra` and the arguments of `translate`.
        (
            'tellraw @a ["a", {"text":"x","extra":["' + U + '"]}]',
            ('tellraw @a ["a",{"text":"x","extra":[', 0, "]}]"),
        ),
        (
            'tellraw @a {"translate":"%s!","with":["' + U + '"]}',
            ('tellraw @a {"translate":"%s!","with":[', 0, "]}"),
        ),
        # In a list the pieces of a string take its place. Each argument of
        # `translate` is text of its own, so there they stay a list.
        ('tellraw @a ["a' + U + 'b", "c"]', ('tellraw @a ["a",', 0, ',"b","c"]')),
        (
            'tellraw @a {"translate":"%s %s","with":["a' + U + '","b"]}',
            ('tellraw @a {"translate":"%s %s","with":[["a",', 0, '],"b"]}'),
        ),
        # The command can be after `run`; `bossbar` fills in scores too.
        (
            'execute as @a run tellraw @s "' + U + '"',
            ("execute as @a run tellraw @s ", 0),
        ),
        ('bossbar set demo:hp name "HP ' + U + '"', ('bossbar set demo:hp name ["HP ",', 0, "]")),
        ('bossbar add demo:hp "' + U + '"', ("bossbar add demo:hp ", 0)),
        # Characters that JSON escapes stay escaped.
        (
            'tellraw @a {"text":"\\"' + U + '\\" é"}',
            ('tellraw @a {"text":"","extra":["\\"",', 0, ',"\\" é"]}'),
        ),
    ],
)
def test_a_value_in_the_words_of_text_becomes_a_score(
    command: str, expected: tuple[str | int, ...]
) -> None:
    assert shown(READER, command) == expected


def test_text_with_no_value_from_the_game_is_left_alone() -> None:
    assert shown(READER, 'tellraw @a {"text": "hi"}') == ('tellraw @a {"text": "hi"}',)


def test_the_number_of_each_value_counts_every_text_of_the_command() -> None:
    command = 'title @a title "' + U + '"'
    assert shown(READER, command) == ("title @a title ", 0)
    two = 'bossbar add demo:a "' + U + '"'
    assert shown(READER, two) == ("bossbar add demo:a ", 0)


@pytest.mark.parametrize(
    ("command", "reason"),
    [
        ("say there are " + U, "command"),
        ("tp @s ~ ~" + U + " ~", "command"),
        ('team modify red prefix "' + U + '"', "command"),
        ('scoreboard objectives modify demo displayname "' + U + '"', "command"),
        ('tellraw @a {"text":"a","color":"' + U + '"}', "part"),
        ('tellraw @a {"text":"a","clickEvent":{"value":"/say ' + U + '"}}', "part"),
        ('tellraw @a {"selector":"@e[tag=' + U + ']"}', "part"),
        ('tellraw @a {"te' + U + 'xt":"a"}', "part"),
        ("tellraw @a " + U, "part"),
        ("tellraw @a {'text':'" + U + "'}", "json"),
        ('mod_command "' + U + '"', "command"),
    ],
)
def test_a_value_anywhere_else_is_refused(
    command: str, reason: Literal["command", "part", "json"]
) -> None:
    reader = CommandChecker(OLDER, mod_commands=["mod_command"])
    assert shown(reader, command) == Refused(command.index(U), reason)


def test_the_first_value_that_cannot_be_shown_is_named() -> None:
    command = 'tellraw @a ["' + U + '", {"color":"' + U + '"}, {"font":"' + U + '"}]'
    second = command.index(U, command.index(U) + 1)
    assert shown(READER, command) == Refused(second, "part")


# --- what a player sees -----------------------------------------------------------

STYLE = (
    "color",
    "bold",
    "italic",
    "underlined",
    "strikethrough",
    "obfuscated",
    "font",
    "insertion",
    "clickEvent",
    "hoverEvent",
)


def _style(component: Json) -> dict[str, Json]:
    """The style an object of text sets for itself and the text that follows it."""
    if not isinstance(component, dict):
        return {}
    return {key: component[key] for key in STYLE if key in component}


def _runs(component: Json, style: dict[str, Json]) -> list[tuple[str, str]]:
    """Text as Minecraft draws it: each piece of words, with its style as JSON."""
    match component:
        case str():
            return [(component, json.dumps(style, sort_keys=True))]
        case list():
            first, *rest = component
            # The rest of a list are added to the first, and take its style.
            after = {**style, **_style(first)}
            return [*_runs(first, style), *(run for item in rest for run in _runs(item, after))]
        case dict():
            own = {**style, **_style(component)}
            assert "score" not in component, "the stand-in fills scores in"
            pieces: list[tuple[str, str]] = []
            if isinstance(text := component.get("text"), str):
                pieces.append((text, json.dumps(own, sort_keys=True)))
            if isinstance(key := component.get("translate"), str):
                arguments = component.get("with", [])
                assert isinstance(arguments, list)
                for position, word in enumerate(key.split("%s")):
                    pieces.append((word, json.dumps(own, sort_keys=True)))
                    if position < len(arguments):
                        pieces += _runs(arguments[position], own)
            extra = component.get("extra", [])
            assert isinstance(extra, list)
            return [*pieces, *(run for item in extra for run in _runs(item, own))]
        case _:
            raise AssertionError(f"not text: {component!r}")


def drawn(component: Json) -> list[tuple[str, str]]:
    """Text as runs of words, with the runs that look the same made one."""
    joined: list[tuple[str, str]] = []
    for text, style in _runs(component, {}):
        if not text:
            continue
        if joined and joined[-1][1] == style:
            joined[-1] = (joined[-1][0] + text, style)
        else:
            joined.append((text, style))
    return joined


def seen(command: str) -> tuple[str, list[list[tuple[str, str]]]]:
    """A command with each text it shows cut out, and that text as a player sees it."""
    arguments = READER.arguments(command) or []
    texts = [item for item in arguments if item.node.parser == "minecraft:component"]
    rest = command
    for item in reversed(texts):
        rest = rest[: item.start] + "<text>" + rest[item.end :]
    return rest, [drawn(json.loads(command[item.start : item.end])) for item in texts]


def both(source: str) -> tuple[Program, Program]:
    program = checked_sources({"main": source})
    return lower("demo", program, None, NEWER), lower("demo", program, None, OLDER)


def outcome(
    program: Program,
    path: str,
    scores: Mapping[str, int],
    entities: Mapping[tuple[str, str], int],
) -> list[tuple[str, list[list[tuple[str, str]]]]]:
    board = Scoreboard(program)
    for name, value in scores.items():
        board.set(name, value)
    for (selector, objective), value in entities.items():
        board.set_entity(selector, objective, value)
    board.run(path)
    return [seen(command) for command in board.ran]


def compare(
    programs: tuple[Program, Program],
    path: str,
    starts: Sequence[Mapping[str, int]],
    entities: Mapping[tuple[str, str], int] | None = None,
) -> None:
    newer, older = programs
    for scores in starts:
        expected = outcome(newer, path, scores, entities or {})
        assert outcome(older, path, scores, entities or {}) == expected, f"{path} with {scores}"


TEXT = """\
int kills = 0
bool ready = true
entity int lives

int bonus() {
    kills += 1
    return kills * 2
}

void report() {
    /tellraw @a "Kills: ${kills}"
    /title @a actionbar {"text":"${kills} kills","color":"red","extra":[{"text":"!","bold":true}]}
    /bossbar set demo:kills name ["Ready: ", {"text":"${ready}","bold":true}, " now"]
    /tellraw @a {"translate":"%s of %s","with":["${kills}", {"text":"${kills + 10}","italic":true}]}
    /tellraw @a ["${kills}${kills}", {"text":"[${kills}]","color":"gold"}, "end"]
    /tellraw @a [{"text":"head","color":"blue"}, " ${kills} tail"]
}

void each() {
    as @a {
        /tellraw @s {"text":"Lives: ${@s.lives}"}
    }
    /execute as @a run tellraw @s ["Bonus: ${bonus()}, kills: ${kills}"]
}
"""


@pytest.fixture(scope="module")
def text() -> tuple[Program, Program]:
    return both(TEXT)


def test_the_older_program_has_no_macro_lines(text: tuple[Program, Program]) -> None:
    newer, older = text
    every = [inner for function in older.functions for top in function.body for inner in walk(top)]
    assert not any(isinstance(inner, MacroCall) for inner in every)
    assert sum(isinstance(inner, ScoreText) for inner in every) == 8
    assert any(
        isinstance(inner, MacroCall)
        for function in newer.functions
        for top in function.body
        for inner in walk(top)
    )
    diagnostics = Diagnostics()
    check_target(older, OLDER, SourceFile("beacon.toml").start(), diagnostics)
    assert len(diagnostics) == 0


def test_text_shows_the_same_as_a_macro_line_would(text: tuple[Program, Program]) -> None:
    starts = [
        {"main:kills": kills, "main:ready": ready} for kills in (-3, 0, 7) for ready in (0, 1)
    ]
    compare(text, "main/report", starts)


def test_the_score_of_an_entity_shows_0_when_it_has_none(text: tuple[Program, Program]) -> None:
    compare(text, "main/each", [{"main:kills": 4}])
    compare(text, "main/each", [{"main:kills": 4}], {("@a", "demo.main.lives"): 2})


def test_a_score_is_written_as_json_that_shows_it(text: tuple[Program, Program]) -> None:
    _, older = text
    lines = Scoreboard(older)
    lines.set("main:kills", 5)
    lines.run("main/report")
    assert lines.ran[0] == 'tellraw @a ["Kills: ",{"text":"5"}]'
