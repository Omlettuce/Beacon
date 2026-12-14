"""Values from the game shown in text, for a version without macro functions.

Before Minecraft 1.20.2 a function cannot have values inserted into its
commands. Text that a command shows can name a score, though, and the game
writes in the number the score holds when the command runs:

    tellraw @a ["Kills: ",{"score":{"name":"#main:kills","objective":"mypack.vars"}}]

So for such a version a value from the game that stands in the words of that
text becomes the score that holds it, and the JSON around it is taken apart
to make room: a string becomes a list of its pieces, and an object with
`"text"` keeps its style, has `""` for its text, and has the pieces first in
its `"extra"`, which take the object's style.

`tellraw`, `title` and `bossbar` fill in the scores of the text they are
given. Other commands that take text, such as `team modify`, keep it as it
is, so a value from the game cannot stand in them.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from beaconmc.commandcheck import UNKNOWN, CommandChecker

SHOWING = ("tellraw", "title", "bossbar")
"""The commands that fill in the scores of the text they are given."""

_TEXT = "minecraft:component"
"""What the command tree calls text."""

_MARK = re.compile("(\\d+)")
"""Where a value goes in the words of text that has been read as JSON."""

_SIBLINGS = "extra"
"""The key of an object of text whose value is text that follows it, in its style."""
_ARGUMENTS = "with"
"""The key of an object of text whose value is the text that goes into its `translate`."""

type Json = str | int | float | bool | list[Json] | dict[str, Json] | None
type _Shown = Json | _Score | list[_Shown] | dict[str, _Shown]


@dataclass(frozen=True)
class Refused:
    """Why a value from the game cannot be shown as a score."""

    at: int
    """Where in the command the value is."""
    reason: Literal["command", "part", "json"]
    """`command` when it is not in text that a command fills in, `part` when it
    is in such text but not in its words, `json` when the text is not JSON."""


@dataclass(frozen=True)
class _Score:
    """Where the score goes that holds the value with this number."""

    number: int


class _NotInWordsError(Exception):
    def __init__(self, number: int) -> None:
        super().__init__(number)
        self.number = number


def shown(checker: CommandChecker, text: str) -> tuple[str | int, ...] | Refused:
    """A command with each value from the game shown as the score that holds it.

    `text` is the command with `UNKNOWN` where each value goes. The result is
    the command in pieces: text, and the number of each value, counted from
    0, where the JSON of its score goes. Or it says why a value cannot be
    shown; the first one that cannot.
    """
    places = [at for at, char in enumerate(text) if char == UNKNOWN]
    found = checker.arguments(text)
    if not places:
        return (text,)
    if found is None:
        return Refused(places[0], "command")
    pieces: list[str | int] = []
    done = 0
    placed = 0
    for argument in found:
        inside = [n for n, at in enumerate(places) if argument.start <= at < argument.end]
        if not inside:
            continue
        if inside[0] != placed:
            break  # an earlier value is not in a value of the command
        if argument.node.parser != _TEXT or argument.command not in SHOWING:
            return Refused(places[inside[0]], "command")
        written = _rewritten(text[argument.start : argument.end], inside)
        if isinstance(written, Refused):
            at = places[written.at]
            return Refused(at, written.reason)
        pieces += [text[done : argument.start], *written]
        done = argument.end
        placed += len(inside)
    if placed != len(places):
        return Refused(places[placed], "command")
    pieces.append(text[done:])
    return tuple(_joined(pieces))


def _rewritten(value: str, numbers: Sequence[int]) -> list[str | int] | Refused:
    """Text with values from the game in it, as JSON with their scores in it.

    `numbers` are the numbers of the values in `value`, in order. The `at`
    of what is refused is one of those numbers.
    """
    marks = iter(numbers)
    marked = "".join(f"{next(marks)}" if char == UNKNOWN else char for char in value)
    try:
        component: Json = json.loads(marked)
    except ValueError:
        try:
            json.loads(value.replace(UNKNOWN, "0"))
        except ValueError:
            return Refused(numbers[0], "json")
        return Refused(numbers[0], "part")  # the value stands outside a string
    try:
        return _dumped(_component(component))
    except _NotInWordsError as outside:
        return Refused(outside.number, "part")


def _component(value: Json) -> _Shown:
    """Text, with each value from the game in its words split out as a score."""
    match value:
        case str():
            pieces = _split(value)
            return pieces[0] if len(pieces) == 1 else list(pieces)
        case list():
            return _siblings(value)
        case dict():
            result: dict[str, _Shown] = {}
            for key, item in value.items():
                _unmarked(key)
                if key == _SIBLINGS and isinstance(item, list):
                    result[key] = _siblings(item)
                elif key == _ARGUMENTS and isinstance(item, list):
                    result[key] = [_component(part) for part in item]  # one text each
                elif key == "text" and isinstance(item, str):
                    result[key] = item
                else:
                    _unmarked(item)
                    result[key] = item
            text = value.get("text")
            if isinstance(text, str) and _MARK.search(text):
                after = result.get("extra", [])
                if not isinstance(after, list):
                    _unmarked(text)  # refused: the pieces have no list to go first in
                    after = []
                result["text"] = ""
                result["extra"] = [*_split(text), *after]
            return result
        case _:
            return value


def _siblings(items: list[Json]) -> list[_Shown]:
    """A list of text, in which each piece follows the one before in its style.

    The pieces of a string go into the list in its place. That means the
    same as a list of them would: a string has no style of its own.
    """
    result: list[_Shown] = []
    for item in items:
        if isinstance(item, str):
            result += _split(item)
        else:
            result.append(_component(item))
    return result


def _split(text: str) -> list[_Shown]:
    """The words of text in pieces: the text between values, and each value."""
    pieces: list[_Shown] = []
    done = 0
    for found in _MARK.finditer(text):
        if found.start() > done:
            pieces.append(text[done : found.start()])
        pieces.append(_Score(int(found.group(1))))
        done = found.end()
    if done < len(text) or not pieces:
        pieces.append(text[done:])
    return pieces


def _unmarked(value: Json) -> None:
    """Refuse a value from the game that stands in a part of text that is not its words."""
    match value:
        case str():
            found = _MARK.search(value)
            if found is not None:
                raise _NotInWordsError(int(found.group(1)))
        case list():
            for item in value:
                _unmarked(item)
        case dict():
            for key, item in value.items():
                _unmarked(key)
                _unmarked(item)
        case _:
            pass


def _dumped(value: _Shown) -> list[str | int]:
    """JSON as text, with the number of a value where its score goes."""
    match value:
        case _Score(number):
            return [number]
        case list():
            pieces: list[str | int] = ["["]
            for position, item in enumerate(value):
                if position:
                    pieces.append(",")
                pieces += _dumped(item)
            return _joined([*pieces, "]"])
        case dict():
            pieces = ["{"]
            for position, (key, item) in enumerate(value.items()):
                if position:
                    pieces.append(",")
                pieces.append(f"{json.dumps(key, ensure_ascii=False)}:")
                pieces += _dumped(item)
            return _joined([*pieces, "}"])
        case _:
            return [json.dumps(value, ensure_ascii=False)]


def _joined(pieces: Sequence[str | int]) -> list[str | int]:
    """Pieces with text that follows text made one, and no empty text."""
    result: list[str | int] = []
    for piece in pieces:
        if isinstance(piece, int):
            result.append(piece)
        elif piece and result and isinstance(result[-1], str):
            result[-1] += piece
        elif piece:
            result.append(piece)
    return result
