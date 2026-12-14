"""Reading a raw command against Minecraft's list of commands for the target version.

Minecraft reads a command one piece at a time, with one space between the
pieces. Each piece is a fixed word or a value, and the command tree of the
version (`commandtree.py`) says which can come where. This module walks a
command through that tree the way the game does, and says where it stops
fitting.

The tree names what reads each value, such as `minecraft:entity`, but not
what a value may look like. For the kinds of value listed in `_CHECKS` this
module knows that and checks it. Every other kind is only measured: its
brackets and quotes must close, and it ends at the next space outside them.
Nothing is reported unless Minecraft is known to refuse it.

What differs between versions is not written here. The tree, the letters and
tests of a selector, the values that are one of a fixed list of words, and
the options of each particle in a version that reads them as separate words
all come from the target's data.

The same walk answers an editor: `CommandChecker.suggest` takes the start of
a command, up to where someone is typing, and says what can be written
there.
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass

from beaconmc import origins
from beaconmc.commandtree import Node, follow
from beaconmc.target import Target

UNKNOWN = ""
"""What stands in the text of a command for a value that is only known in the
game. Such a value is a whole number. A piece of a command that holds one is
measured but not checked."""

_SHOWN_UNKNOWN = "${...}"

_INT = re.compile(r"-?\d+")
_NUMBER = re.compile(r"-?(\d+\.?\d*|\.\d+)")
_TIME = re.compile(r"(\d+\.?\d*|\.\d+)([dst]?)")
_RANGE = re.compile(r"-?\d+|-?\d+\.\.(-?\d+)?|\.\.-?\d+")
_UNQUOTED = re.compile(r"[0-9A-Za-z_\-.+]+")
_RESOURCE = re.compile(r"([a-z0-9_.-]*:)?[a-z0-9_./-]+")
_QUOTES = "\"'"

_INT_MIN = -2147483648
_INT_MAX = 2147483647
_TICKS = {"": 1, "t": 1, "s": 20, "d": 24000}

_UNQUOTED_HINT = "Only letters, digits, `_`, `-`, `.` and `+` can be used in this word."
_RESOURCE_HINT = (
    "A name such as `minecraft:stone` is written in lowercase, with only `a-z`, `0-9`, "
    "`_`, `-`, `.` and `/`, and at most one `:`."
)
_COORDINATE_HINT = (
    "A coordinate is a number, or `~` or `^` with a number straight after it if one is "
    "needed, as in `~1.5`."
)
_ANGLE_HINT = "An angle is a number, or `~` with a number straight after it, as in `~90`."
_NBT_HINT = "NBT is written in braces, as in `{Invisible:1b}`."
_PATH_HINT = (
    "A path is names joined by `.`, with `[0]`, `[]` or `[{...}]` after a list, and "
    "`{...}` after a name to pick by what is inside: `Inventory[{Slot:0b}].count`."
)
_NBT_QUOTES_HINT = (
    "In NBT, text that has anything but letters, digits, `_`, `-`, `.` and `+` in it "
    'goes in quotes, as in `"minecraft:stone"`.'
)
_CLOSE_HINT = (
    "Close it on the same line. A command only carries on onto the next line after a backslash."
)

# What a value is, in plain words, by the parser the tree names for it.
_PHRASES = {
    "brigadier:bool": "`true` or `false`",
    "brigadier:double": "a number",
    "brigadier:float": "a number",
    "brigadier:integer": "a whole number",
    "brigadier:string": "text",
    "minecraft:angle": "an angle",
    "minecraft:block_pos": "a block position",
    "minecraft:block_predicate": "a block or a block tag",
    "minecraft:block_state": "a block",
    "minecraft:color": "a colour",
    "minecraft:column_pos": "two coordinates",
    "minecraft:component": "text as JSON",
    "minecraft:dimension": "a dimension",
    "minecraft:entity": "a selector or a player name",
    "minecraft:function": "a function",
    "minecraft:game_profile": "a player",
    "minecraft:int_range": "a range of whole numbers",
    "minecraft:item_predicate": "an item or an item tag",
    "minecraft:item_stack": "an item",
    "minecraft:message": "a message",
    "minecraft:nbt_compound_tag": "NBT in braces",
    "minecraft:nbt_path": "an NBT path",
    "minecraft:nbt_tag": "an NBT value",
    "minecraft:objective": "a scoreboard objective",
    "minecraft:resource_location": "a name",
    "minecraft:rotation": "a rotation",
    "minecraft:score_holder": "a selector or a name",
    "minecraft:time": "a time",
    "minecraft:vec2": "two coordinates",
    "minecraft:vec3": "a position",
}

# Values that are several pieces with a space between them: how many, what
# the value is called, and what its pieces are called.
_SEVERAL = {
    "minecraft:block_pos": (3, "a block position", "three coordinates"),
    "minecraft:vec3": (3, "a position", "three coordinates"),
    "minecraft:vec2": (2, "this position", "two coordinates"),
    "minecraft:column_pos": (2, "this position", "two coordinates"),
    "minecraft:rotation": (2, "a rotation", "two angles"),
}
_COUNT_WORDS = {1: "one", 2: "two"}

# The options of a particle in a version that reads them as separate words,
# in words: what one is called, and what several are called.
_OPTION_WORDS = {
    "decimal": ("a number", "numbers"),
    "integer": ("a whole number", "whole numbers"),
    "block": ("a block", "blocks"),
    "item": ("an item", "items"),
}
_COUNTED = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}

# Values that end at the next space, whatever is in them.
_ONE_WORD = frozenset(
    {
        "brigadier:bool",
        "brigadier:double",
        "brigadier:float",
        "brigadier:integer",
        "minecraft:angle",
        "minecraft:color",
        "minecraft:dimension",
        "minecraft:entity_anchor",
        "minecraft:function",
        "minecraft:gamemode",
        "minecraft:heightmap",
        "minecraft:int_range",
        "minecraft:item_slot",
        "minecraft:item_slots",
        "minecraft:objective",
        "minecraft:objective_criteria",
        "minecraft:operation",
        "minecraft:resource",
        "minecraft:resource_key",
        "minecraft:resource_location",
        "minecraft:resource_or_tag",
        "minecraft:resource_or_tag_key",
        "minecraft:scoreboard_slot",
        "minecraft:swizzle",
        "minecraft:team",
        "minecraft:template_mirror",
        "minecraft:template_rotation",
        "minecraft:time",
    }
)

# Values that hold a selector when they start with `@`.
_SELECTOR_KINDS = frozenset(
    {"minecraft:entity", "minecraft:score_holder", "minecraft:game_profile"}
)

# Names that are written like `minecraft:stone`. Those that can name a tag
# may start with `#`.
_RESOURCES = {
    "minecraft:dimension": False,
    "minecraft:function": True,
    "minecraft:resource": False,
    "minecraft:resource_key": False,
    "minecraft:resource_location": False,
    "minecraft:resource_or_tag": True,
    "minecraft:resource_or_tag_key": True,
}


@dataclass(frozen=True)
class Problem:
    """What is wrong with a command, and where in its text."""

    message: str
    start: int
    end: int
    hint: str | None = None


COMMAND = "command"
"""A suggestion that is the first word of a command."""
WORD = "word"
"""A fixed word of a command, such as `players` after `scoreboard`."""
VALUE = "value"
"""A value that is one of a fixed list, such as `survival`."""
SELECTOR = "selector"
TEST = "test"
"""A test of a selector, with its `=`: `type=`."""
NAME = "name"
"""Something the project itself has, such as one of its functions."""


@dataclass(frozen=True)
class Suggestion:
    """Something that can be written at the end of a command that is being typed."""

    text: str
    start: int
    """Where in the command the piece begins that this takes the place of.
    From there to the end of the command is what was typed of it so far."""
    kind: str
    detail: str | None = None
    """A few words about it, when there is something to say."""


@dataclass(frozen=True)
class Argument:
    """A value in a command, as the reading of the command that fits takes it."""

    node: Node
    start: int
    end: int
    command: str
    """The name of the command the value is part of: `tellraw` in
    `execute as @a run tellraw @s "hi"`."""


# What each selector stands for. A version says which letters it has.
_SELECTORS = {
    "a": "every player",
    "e": "every entity",
    "n": "the nearest entity",
    "p": "the nearest player",
    "r": "a random player",
    "s": "the entity that runs the command",
}

# Positions that can be counted from where the command looks, with `^`.
_LOCAL = frozenset({"minecraft:block_pos", "minecraft:vec3"})
_MOD_COMMAND = "a command of a mod, from `mod_commands`"


def _listed(words: Iterable[str], last: str = "or", most: int = 12) -> str:
    """Words as a sentence lists them, each in backticks: `a`, `b` or `c`."""
    shown = [f"`{word}`" for word in words]
    if len(shown) > most:
        return f"{', '.join(shown[:most])} and {len(shown) - most} more"
    if len(shown) < 2:
        return "".join(shown)
    return f"{', '.join(shown[:-1])} {last} {shown[-1]}"


def _close_to(word: str, candidates: Iterable[str]) -> str | None:
    """The word that was most likely meant, when one of the candidates is nearly the same."""
    names = sorted(set(candidates) - {word})
    for name in names:
        if name.lower() == word.lower():
            return name
    found = difflib.get_close_matches(word, names, n=1, cutoff=0.75)
    return found[0] if found else None


def _number(value: float) -> str:
    """A limit from the tree as a command would write it: `0`, not `0.0`."""
    return str(int(value)) if value == int(value) else str(value)


def _word_end(text: str, start: int) -> int:
    end = text.find(" ", start)
    return len(text) if end == -1 else end


def _closing_quote(text: str, start: int) -> int | None:
    """Where the quote that opens at `start` closes."""
    at = start + 1
    while at < len(text):
        if text[at] == "\\":
            at += 2
            continue
        if text[at] == text[start]:
            return at
        at += 1
    return None


def _split(text: str, separator: str) -> list[tuple[int, str]]:
    """The pieces of text between separators that are outside brackets and quotes.

    Each piece comes with where it starts in the text.
    """
    pieces: list[tuple[int, str]] = []
    depth = 0
    start = 0
    at = 0
    while at < len(text):
        char = text[at]
        if char in _QUOTES:
            close = _closing_quote(text, at)
            at = len(text) if close is None else close + 1
            continue
        if char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
        elif char == separator and depth == 0:
            pieces.append((start, text[start:at]))
            start = at + 1
        at += 1
    pieces.append((start, text[start:]))
    return pieces


class _NbtError(Exception):
    def __init__(self, problem: Problem) -> None:
        super().__init__(problem.message)
        self.problem = problem


class _Nbt:
    """Reads NBT as far as its shape goes: braces, brackets, names, `:` and `,`."""

    def __init__(self, text: str, base: int) -> None:
        self._text = text
        self._base = base  # where the text starts in the command
        self._at = 0

    def check(self) -> Problem | None:
        try:
            self._value()
            self._spaces()
            if self._at < len(self._text):
                rest = self._text[self._at :]
                self._fail(
                    f"this NBT is complete before `{rest}`",
                    self._at,
                    len(self._text),
                    "Remove what follows it, or put a space before the next part of the command.",
                )
        except _NbtError as error:
            return error.problem
        return None

    def compound_at(self, at: int) -> int:
        """Read NBT in braces that starts at `at`, and say where it ends.

        A mistake in it raises `_NbtError`.
        """
        self._at = at
        self._compound()
        return self._at

    def _fail(self, message: str, start: int, end: int, hint: str | None = None) -> None:
        raise _NbtError(Problem(message, self._base + start, self._base + max(end, start), hint))

    def _spaces(self) -> None:
        while self._at < len(self._text) and self._text[self._at] == " ":
            self._at += 1

    def _next(self) -> str:
        return self._text[self._at : self._at + 1]

    def _value(self) -> None:
        self._spaces()
        char = self._next()
        if char == "{":
            self._compound()
        elif char == "[":
            self._list()
        elif char and char in _QUOTES:
            self._quoted()
        else:
            self._bare("a value")

    def _quoted(self) -> str:
        # The text was measured before it came here, so every quote in it closes.
        close = _closing_quote(self._text, self._at)
        end = len(self._text) if close is None else close + 1
        text = self._text[self._at : end]
        self._at = end
        return text

    def _bare(self, what: str) -> str:
        """A name or a value without quotes."""
        text = self._text
        start = self._at
        found = _UNQUOTED.match(text, start)
        end = start if found is None else found.end()
        # The whole run of text up to what ends a value, to see whether all of it fits.
        stop = end
        while stop < len(text) and text[stop] not in ",:}] ":
            stop += 1
        if what == "a value" and text[stop : stop + 1] == ":":
            # `{id:minecraft:stone}`: the second `:` is part of the text.
            while stop < len(text) and text[stop] not in ",}] ":
                stop += 1
        if stop > end:
            self._fail(f"`{text[start:stop]}` needs quotes", start, stop, _NBT_QUOTES_HINT)
        if end == start:
            self._fail(f"{what} is missing here", start, start + 1)
        self._at = end
        return text[start:end]

    def _compound(self) -> None:
        text = self._text
        self._at += 1
        self._spaces()
        while self._at < len(text) and self._next() != "}":
            key = self._quoted() if self._next() in _QUOTES else self._bare("a name")
            self._spaces()
            if self._next() != ":":
                self._fail(
                    f"expected `:` after the name `{key}`",
                    self._at,
                    self._at + 1,
                    "Each entry in NBT is a name, a `:` and a value, as in `{Invisible:1b}`.",
                )
            self._at += 1
            self._value()
            self._spaces()
            if self._next() != ",":
                break
            self._at += 1
            self._spaces()
        if self._next() != "}":
            self._fail("expected `,` or `}` here", self._at, self._at + 1)
        self._at += 1

    def _list(self) -> None:
        text = self._text
        self._at += 1
        if text[self._at : self._at + 2] in ("B;", "I;", "L;"):
            self._at += 2
        self._spaces()
        while self._at < len(text) and self._next() != "]":
            self._value()
            self._spaces()
            if self._next() != ",":
                break
            self._at += 1
            self._spaces()
        if self._next() != "]":
            self._fail("expected `,` or `]` here", self._at, self._at + 1)
        self._at += 1


class _NbtPath:
    """Reads an NBT path the way Minecraft does: `Inventory[{Slot:0b}].components`.

    A path is a list of parts. A part is a name, in quotes or not, which may
    have `{...}` straight after it; `[0]`, `[]` or `[{...}]`; or, only as the
    first part, `{...}`. A `.` comes before each name after the first. What
    is inside braces is read as NBT is.
    """

    def __init__(self, text: str, base: int) -> None:
        self._text = text
        self._base = base  # where the text starts in the command
        self._at = 0

    def check(self) -> Problem | None:
        text = self._text
        try:
            first = True
            while self._at < len(text):
                self._part(first=first)
                first = False
                following = text[self._at : self._at + 1]
                if following and following not in "[{":
                    if following != ".":
                        self._fail(
                            f"expected `.` or `[` here, not `{following}`",
                            self._at,
                            self._at + 1,
                        )
                    self._at += 1
        except _NbtError as error:
            return error.problem
        return None

    def _fail(self, message: str, start: int, end: int, hint: str | None = _PATH_HINT) -> None:
        raise _NbtError(Problem(message, self._base + start, self._base + max(end, start), hint))

    def _part(self, *, first: bool) -> None:
        text = self._text
        char = text[self._at]
        if char == "[":
            self._index()
        elif char == "{":
            if not first:
                self._fail(
                    "`{` here needs a name before it",
                    self._at,
                    self._at + 1,
                    "Braces after a name pick it by what is inside, as in "
                    '`SelectedItem{id:"minecraft:stone"}`. In a list, write them inside '
                    "`[...]`: `Inventory[{Slot:0b}]`.",
                )
            self._compound()
        else:
            if char in _QUOTES:
                close = _closing_quote(text, self._at)
                self._at = len(text) if close is None else close + 1
            else:
                start = self._at
                while self._at < len(text) and text[self._at] not in " \"'[]{}.":
                    self._at += 1
                if self._at == start:
                    self._fail(f"a name is missing before `{char}`", start, start + 1)
            if text[self._at : self._at + 1] == "{":
                self._compound()

    def _index(self) -> None:
        """`[0]`, `[-1]`, `[]` or `[{Slot:0b}]`."""
        text = self._text
        self._at += 1
        if text[self._at : self._at + 1] == "{":
            self._compound()
        elif text[self._at : self._at + 1] != "]":
            found = _INT.match(text, self._at)
            end = self._at if found is None else found.end()
            if found is None or text[end : end + 1] != "]":
                close = text.find("]", self._at)
                end = len(text) if close == -1 else close
                self._fail(
                    f"`{text[self._at : end]}` is not a place in a list",
                    self._at,
                    end,
                    "Inside `[` and `]` goes a whole number such as `0` or `-1`, nothing for "
                    "every entry, or NBT in braces to pick entries by what is inside.",
                )
            self._at = end
        if text[self._at : self._at + 1] != "]":
            self._fail("expected `]` here", self._at, self._at + 1)
        self._at += 1

    def _compound(self) -> None:
        """NBT in braces, read as `_Nbt` reads it."""
        self._at = _Nbt(self._text, self._base).compound_at(self._at)


class CommandChecker:
    """Checks raw commands for one target version and one project."""

    def __init__(
        self,
        target: Target,
        mod_commands: Iterable[str] = (),
        module_commands: Mapping[str, str] | None = None,
    ) -> None:
        """`module_commands` are the commands of the modules that are switched
        on, each with the name of the mod it is for: `{"power": "Origins"}`."""
        assert target.commands is not None
        self._target = target
        self._root = target.commands
        self._modules = dict(module_commands or {})
        self._mods = frozenset(mod_commands) | self._modules.keys()
        self._checks: dict[str, Callable[[Node, str, int], Problem | None]] = {
            "brigadier:bool": self._bool,
            "brigadier:double": self._decimal,
            "brigadier:float": self._decimal,
            "brigadier:integer": self._integer,
            "brigadier:string": self._string,
            "minecraft:angle": self._angle,
            "minecraft:block_pos": self._position,
            "minecraft:column_pos": self._position,
            "minecraft:entity": self._entity,
            "minecraft:game_profile": self._entity,
            "minecraft:int_range": self._range,
            "minecraft:nbt_compound_tag": self._nbt,
            "minecraft:nbt_tag": self._nbt,
            "minecraft:nbt_path": self._nbt_path,
            "minecraft:objective": self._unquoted,
            "minecraft:rotation": self._position,
            "minecraft:score_holder": self._entity,
            "minecraft:team": self._unquoted,
            "minecraft:time": self._time,
            "minecraft:vec2": self._position,
            "minecraft:vec3": self._position,
        }
        for parser in _RESOURCES:
            self._checks[parser] = self._resource
        if target.particles is not None:
            self._checks["minecraft:particle"] = self._particle
        for parser, _ in target.words:
            self._checks[parser] = self._word

    @property
    def version(self) -> str:
        return self._target.version

    @property
    def target(self) -> Target:
        return self._target

    def check(self, text: str) -> Problem | None:
        """What is wrong with a command, given without its slash, or `None`.

        A line that starts with `$` is a macro line. Minecraft only reads it
        when the function runs, with values filled in, so it is not checked.
        """
        if not text.strip() or text.startswith("$"):
            return None
        run = _Run(self, text)
        if run.next(self._root, 0, 0):
            return None
        return run.worst

    def arguments(self, text: str) -> list[Argument] | None:
        """The values of a command, in order, as the reading that fits all of it
        takes them. `None` when no reading fits, and for the command of a mod,
        which is not read."""
        run = _Run(self, text)
        if not text.strip() or not run.next(self._root, 0, 0) or run.mod:
            return None
        return sorted(run.taken, key=lambda argument: argument.start)

    # --- what the tree says, in words ----------------------------------------

    def describe(self, node: Node) -> str:
        """An argument in plain words, with the name Minecraft's own help gives it."""
        phrase = _PHRASES.get(node.parser or "", "a value")
        if node.parser == "minecraft:entity" and node.properties.get("type") == "players":
            phrase = "a player"
        return f"{phrase} (`<{node.name}>`)"

    def expected(self, node: Node) -> str:
        """What can come after a node, as a sentence lists it."""
        following = follow(node, self._root)
        if following is self._root:
            return "a command, such as `say hello`"
        literals = [child.name for child in following.literals]
        choices = [_listed(literals, "or", 16)] if literals else []
        choices += [self.describe(child) for child in following.arguments]
        if len(choices) == 1:
            return choices[0]
        return f"{', '.join(choices[:-1])} or {choices[-1]}"

    def unknown_command(self, word: str, start: int, end: int, nested: bool) -> Problem:
        if word.startswith("/"):
            return Problem(
                "a command is written without a slash here",
                start,
                start + 1,
                "Only the slash at the start of the line marks a command."
                if not nested
                else "After `run`, write the command without its slash, as in `run say hello`.",
            )
        names = [child.name for child in self._root.literals]
        close = _close_to(word, [*names, *self._mods])
        if close is not None:
            hint = f"Did you mean `{close}`?"
        elif word in origins.every_command():
            hint = (
                f"`{word}` is a command of the Origins mod. Switch on Beacon's module for it "
                f'in beacon.toml: `modules = ["{origins.NAME}"]`.'
            )
        else:
            hint = (
                f'If a mod adds this command, name it in beacon.toml: `mod_commands = ["{word}"]`.'
            )
        return Problem(f"Minecraft {self.version} has no command `{word}`", start, end, hint)

    def is_mod_command(self, word: str) -> bool:
        return word in self._mods

    def mod_of(self, word: str) -> str | None:
        """The mod whose module lets a command through, or `None` for one of `mod_commands`."""
        return self._modules.get(word)

    def suggest(
        self, text: str, names: Mapping[str, Sequence[tuple[str, str | None]]] | None = None
    ) -> list[Suggestion]:
        """What can be written at the end of `text`, the start of a command.

        `text` is the command as far as it is typed, without its slash. Only
        what starts with the piece that is being typed is offered. `names`
        is what the project has for a kind of value, by the parser the tree
        names for it: each with a few words about it, or `None`.

        Offered are the commands, the fixed words of a command, the values
        that are one word from a list, selectors and their tests, and the
        marks of a position. A number, a name or NBT cannot be guessed, so
        where only those fit nothing is offered.
        """
        if text.startswith("$"):
            return []  # a macro line, which the game reads only when it runs
        walk = _Suggest(self, text, names or {})
        walk.after(self._root, 0)
        return list(walk.found.values())

    # --- measuring a value ----------------------------------------------------

    def kind(self, node: Node, text: str, start: int) -> str:
        """How a value is measured: `rest`, `several`, `word`, `particle` or `balanced`."""
        parser = node.parser or ""
        opening = text[start : start + 1]
        if parser == "minecraft:message":
            return "rest"
        if parser == "brigadier:string":
            form = node.properties.get("type")
            if form == "greedy":
                return "rest"
            return "balanced" if form == "phrase" and opening and opening in _QUOTES else "word"
        if parser in _SEVERAL:
            return "several"
        if parser in _ONE_WORD:
            return "word"
        if parser == "minecraft:entity":
            return "balanced" if opening == "@" or (opening and opening in _QUOTES) else "word"
        if parser in _SELECTOR_KINDS:
            return "balanced" if opening == "@" else "word"
        if parser == "minecraft:particle" and self._target.particles is not None:
            return "particle"
        return "balanced"

    def validate(self, node: Node, value: str, start: int) -> Problem | None:
        check = self._checks.get(node.parser or "")
        return None if check is None else check(node, value, start)

    # --- checking a value -------------------------------------------------------

    def _bool(self, node: Node, value: str, start: int) -> Problem | None:
        if value in ("true", "false"):
            return None
        return Problem(
            f"expected `true` or `false` for `<{node.name}>`, but found `{value}`",
            start,
            start + len(value),
        )

    def _limits(self, node: Node, value: str, number: float, start: int) -> Problem | None:
        least = node.properties.get("min")
        most = node.properties.get("max")
        if node.parser == "brigadier:integer":
            least = max(least, _INT_MIN) if isinstance(least, int | float) else _INT_MIN
            most = min(most, _INT_MAX) if isinstance(most, int | float) else _INT_MAX
        if isinstance(least, int | float) and number < least:
            return Problem(
                f"`{value}` is too small for `<{node.name}>`: the least is `{_number(least)}`",
                start,
                start + len(value),
            )
        if isinstance(most, int | float) and number > most:
            return Problem(
                f"`{value}` is too large for `<{node.name}>`: the most is `{_number(most)}`",
                start,
                start + len(value),
            )
        return None

    def _integer(self, node: Node, value: str, start: int) -> Problem | None:
        if _INT.fullmatch(value) is None:
            decimal = _NUMBER.fullmatch(value) is not None
            return Problem(
                f"expected a whole number for `<{node.name}>`, but found `{value}`",
                start,
                start + len(value),
                "A decimal point is not allowed here." if decimal else None,
            )
        return self._limits(node, value, int(value), start)

    def _decimal(self, node: Node, value: str, start: int) -> Problem | None:
        if _NUMBER.fullmatch(value) is None:
            return Problem(
                f"expected a number for `<{node.name}>`, but found `{value}`",
                start,
                start + len(value),
            )
        return self._limits(node, value, float(value), start)

    def _unquoted(self, node: Node, value: str, start: int) -> Problem | None:
        if _UNQUOTED.fullmatch(value) is not None:
            return None
        return Problem(
            f"`{value}` cannot be used for `<{node.name}>`",
            start,
            start + len(value),
            _UNQUOTED_HINT,
        )

    def _string(self, node: Node, value: str, start: int) -> Problem | None:
        form = node.properties.get("type")
        if form == "greedy" or (form == "phrase" and value[:1] in tuple(_QUOTES)):
            return None
        return self._unquoted(node, value, start)

    def _word(self, node: Node, value: str, start: int) -> Problem | None:
        words = self._target.words_of(node.parser or "") or ()
        if value in words:
            return None
        close = _close_to(value, words)
        fits = f"What fits here: {_listed(words, 'or', 20)}."
        return Problem(
            f"`{value}` cannot be used for `<{node.name}>`",
            start,
            start + len(value),
            f"Did you mean `{close}`?" if close is not None else fits,
        )

    def _resource(self, node: Node, value: str, start: int) -> Problem | None:
        name = value[1:] if _RESOURCES[node.parser or ""] and value.startswith("#") else value
        if _RESOURCE.fullmatch(name) is not None:
            return None
        return Problem(
            f"`{value}` is not a name Minecraft accepts for `<{node.name}>`",
            start,
            start + len(value),
            _RESOURCE_HINT,
        )

    def _time(self, node: Node, value: str, start: int) -> Problem | None:
        found = _TIME.fullmatch(value)
        if found is None:
            return Problem(
                f"expected a time for `<{node.name}>`, but found `{value}`",
                start,
                start + len(value),
                "A time is a number of ticks, or a number with `s` for seconds or `d` "
                "for days in the game, as in `10s`.",
            )
        ticks = round(float(found[1]) * _TICKS[found[2]])
        least = node.properties.get("min")
        if isinstance(least, int | float) and ticks < least:
            return Problem(
                f"`{value}` is too short for `<{node.name}>`: the least is `{_number(least)}`",
                start,
                start + len(value),
            )
        return None

    def _range(self, node: Node, value: str, start: int) -> Problem | None:
        if _RANGE.fullmatch(value) is not None:
            return None
        return Problem(
            f"expected a range of whole numbers for `<{node.name}>`, but found `{value}`",
            start,
            start + len(value),
            "A range is written `5`, `1..5`, `..5` or `1..`.",
        )

    def _coordinate(self, parser: str, piece: str, start: int) -> Problem | None:
        """Check one coordinate or angle of a value."""
        end = start + len(piece)
        angle = parser in ("minecraft:rotation", "minecraft:angle")
        if piece == "":
            return Problem(
                "there are two spaces in a row here",
                start - 1,
                start + 1,
                "Minecraft allows one space between the parts of a command.",
            )
        number = piece[1:] if piece[0] in "~^" else piece
        if number and _NUMBER.fullmatch(number) is None:
            return Problem(
                f"`{piece}` is not {'an angle' if angle else 'a coordinate'}",
                start,
                end,
                _ANGLE_HINT if angle else _COORDINATE_HINT,
            )
        whole = parser in ("minecraft:block_pos", "minecraft:column_pos")
        if whole and piece[0] not in "~^" and _INT.fullmatch(piece) is None:
            return Problem(
                f"`{piece}` must be a whole number here",
                start,
                end,
                "A block position counts whole blocks. A decimal is only allowed after "
                "`~` or `^`, as in `~0.5`.",
            )
        return None

    def _angle(self, node: Node, value: str, start: int) -> Problem | None:
        return self._coordinate("minecraft:angle", value, start)

    def _position(self, node: Node, value: str, start: int) -> Problem | None:
        parser = node.parser or ""
        count, name, parts = _SEVERAL[parser]
        pieces = _split_words(value)
        if len(pieces) < count:
            return Problem(
                f"{name} needs {parts}, and this has only {_COUNT_WORDS[len(pieces)]}",
                start,
                start + len(value),
                "`~ ~ ~` is the place the command runs at." if count == 3 else None,
            )
        for offset, piece in pieces:
            problem = self._coordinate(parser, piece, start + offset)
            if problem is not None:
                return problem
        if count == 3:
            first = pieces[0][1].startswith("^")
            for offset, piece in pieces[1:]:
                if piece.startswith("^") != first:
                    # The first coordinate of the other kind is the one marked,
                    # so that this is the reading that got furthest.
                    return Problem(
                        "`^` cannot be mixed with `~` or plain numbers in one position",
                        start + offset,
                        start + offset + len(piece),
                        "Use `^` for all three coordinates, as in `^ ^ ^1`, or for none of them.",
                    )
        return None

    def _particle(self, node: Node, value: str, start: int) -> Problem | None:
        """A particle and its options, in a version that reads the options as words."""
        end = _word_end(value, 0)
        name = value[:end]
        brace = min((name.find(mark) for mark in "{[" if mark in name), default=-1)
        if brace >= 0:
            return Problem(
                f"Minecraft {self.version} does not read the options of a particle in braces",
                start + brace,
                start + end,
                f"Until 1.20.5 they follow the name as separate words: {_PARTICLE_EXAMPLE}.",
            )
        options = self._target.particle_options(name)
        for option in options:
            if end >= len(value):
                return Problem(
                    f"`{name}` needs {_options_in_words(options)} after its name",
                    start + len(value),
                    start + len(value),
                    f"In Minecraft {self.version} the options of a particle follow its name "
                    f"as separate words: {_PARTICLE_EXAMPLE}.",
                )
            at = end + 1
            end = _option_end(value, at, option)
            piece = value[at:end]
            pattern = _INT if option == "integer" else _NUMBER
            if option in ("decimal", "integer") and pattern.fullmatch(piece) is None:
                return Problem(
                    f"expected {_OPTION_WORDS[option][0]} for `{name}`, but found `{piece}`",
                    start + at,
                    start + end,
                    f"`{name}` takes {_options_in_words(options)} after its name.",
                )
        return None

    def _nbt(self, node: Node, value: str, start: int) -> Problem | None:
        if node.parser == "minecraft:nbt_compound_tag" and not value.startswith("{"):
            return Problem(
                f"expected NBT in braces for `<{node.name}>`, but found `{value}`",
                start,
                start + len(value),
                _NBT_HINT,
            )
        return _Nbt(value, start).check()

    def _nbt_path(self, node: Node, value: str, start: int) -> Problem | None:
        return _NbtPath(value, start).check()

    def _entity(self, node: Node, value: str, start: int) -> Problem | None:
        if value.startswith("@"):
            return self._selector(node, value, start)
        if node.parser != "minecraft:entity" or value[:1] in tuple(_QUOTES):
            return None
        if _UNQUOTED.fullmatch(value) is not None:
            return None
        return Problem(
            f"`{value}` is not a selector or a player name",
            start,
            start + len(value),
            "A selector starts with `@`, as in `@s`. A player name has only letters, "
            "digits and `_`.",
        )

    def _selector(self, node: Node, value: str, start: int) -> Problem | None:
        target = self._target
        end = start + len(value)
        bracket = value.find("[")
        head = value if bracket == -1 else value[:bracket]
        if len(head) != 2 or head[1] not in target.selector_variables:
            selectors = _listed((f"@{letter}" for letter in target.selector_variables), "and")
            return Problem(
                f"`{head}` is not a selector",
                start,
                start + len(head),
                f"The selectors are {selectors}.",
            )
        options: dict[str, list[str]] = {}
        if bracket != -1:
            close = _matching_bracket(value, bracket)
            if close != len(value) - 1:
                rest = value[close + 1 :]
                return Problem(
                    f"a selector ends at its `]`, but `{rest}` follows it",
                    start + close + 1,
                    end,
                    "Put a space after the `]`.",
                )
            inside = value[bracket + 1 : close]
            for offset, piece in _split(inside, ","):
                if not piece.strip():
                    continue
                at = start + bracket + 1 + offset + (len(piece) - len(piece.lstrip()))
                key, equals, option = piece.partition("=")
                key = key.strip()
                if not equals:
                    return Problem(
                        f"`{piece.strip()}` has no `=`",
                        at,
                        at + len(piece.strip()),
                        "Each test in a selector is a name, `=` and a value, as in `type=zombie`.",
                    )
                if key[:1] in tuple(_QUOTES) or UNKNOWN in key:
                    continue
                if key not in target.selector_options:
                    close_to = _close_to(key, target.selector_options)
                    tests = _listed(target.selector_options, "and", 30)
                    return Problem(
                        f"a selector has no test called `{key}` in Minecraft {target.version}",
                        at,
                        at + len(key),
                        f"Did you mean `{close_to}`?"
                        if close_to is not None
                        else f"The tests are {tests}.",
                    )
                options.setdefault(key, []).append(option.strip())

        if node.parser != "minecraft:entity":
            return None
        letter = head[1]
        limits = options.get("limit", [])
        if node.properties.get("amount") == "single" and letter != "s":
            several = letter in "ae" if not limits else limits[-1] != "1"
            if several and not any(UNKNOWN in limit for limit in limits):
                return Problem(
                    f"`{value}` can match several entities, and only one is allowed "
                    f"for `<{node.name}>`",
                    start,
                    end,
                    "Add `limit=1` to the selector.",
                )
        if node.properties.get("type") == "players" and letter in "en":
            types = options.get("type", [])
            if not any(kind in ("player", "minecraft:player") for kind in types):
                return Problem(
                    f"`{value}` can match entities that are not players, and only players "
                    f"are allowed for `<{node.name}>`",
                    start,
                    end,
                    "Use `@a`, `@p` or `@r`, or add `type=player` to the selector.",
                )
        return None


_PARTICLE_EXAMPLE = "`particle dust 1.0 0.0 0.0 1.0 ~ ~ ~` for red `dust` of size 1"


def _options_in_words(options: Sequence[str]) -> str:
    """The options of a particle as a sentence names them: `three numbers and a whole number`."""
    groups: list[tuple[str, int]] = []
    for option in options:
        if groups and groups[-1][0] == option:
            groups[-1] = (option, groups[-1][1] + 1)
        else:
            groups.append((option, 1))
    named = [
        _OPTION_WORDS[option][0] if count == 1 else f"{_COUNTED[count]} {_OPTION_WORDS[option][1]}"
        for option, count in groups
    ]
    return named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"


def _option_end(text: str, start: int, option: str) -> int:
    """Where an option of a particle that starts at `start` ends.

    A number ends at the next space. A block or an item can have brackets,
    braces and quotes, and ends at the next space outside them; they are
    known to close, since the whole value was measured so.
    """
    if option in ("decimal", "integer"):
        return _word_end(text, start)
    depth = 0
    at = start
    while at < len(text):
        char = text[at]
        if char in _QUOTES:
            close = _closing_quote(text, at)
            at = len(text) if close is None else close + 1
            continue
        if char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
        elif char == " " and depth <= 0:
            break
        at += 1
    return at


def _split_words(value: str) -> list[tuple[int, str]]:
    """The pieces of a value that has spaces in it, each with where it starts."""
    pieces: list[tuple[int, str]] = []
    start = 0
    for piece in value.split(" "):
        pieces.append((start, piece))
        start += len(piece) + 1
    return pieces


def _matching_bracket(text: str, opening: int) -> int:
    """Where the bracket that opens at `opening` closes. The text is known to be balanced."""
    depth = 0
    at = opening
    while at < len(text):
        char = text[at]
        if char in _QUOTES:
            close = _closing_quote(text, at)
            at = len(text) if close is None else close + 1
            continue
        if char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
            if depth == 0:
                return at
        at += 1
    return len(text) - 1


class _Run:
    """One command being read. It keeps the problem that was found furthest along.

    A place in a command can often be read in more than one way: after
    `teleport @s` comes another entity or a position. Each way is tried, as
    the game does. The command is right when one way reads all of it. When
    none does, the way that got furthest is the one the writer most likely
    meant, so its problem is the one that is reported.
    """

    def __init__(self, checker: CommandChecker, text: str) -> None:
        self._checker = checker
        self._text = text
        self._root = checker._root  # pyright: ignore[reportPrivateUsage]
        self.worst: Problem | None = None
        self._rank = (-1, False, -1)
        self.taken: list[Argument] = []
        """The values of the reading that fits, once one does, last first."""
        self.mod = False
        """Whether the command is one of a mod, which is not read."""

    def _note(self, problem: Problem, *, left_over: bool = False) -> None:
        """Keep a problem if it is further along than the one kept so far.

        At the same place, text that is left over says the least: another
        way of reading the command took that text for the start of something,
        and what it found is closer to what was meant.
        """
        rank = (problem.start, not left_over, problem.end)
        if rank > self._rank:
            self._rank = rank
            self.worst = problem

    def _after(self, node: Node, at: int, begin: int) -> bool:
        """Whether the text from `at`, where `node` ends, completes the command.

        `begin` is where the command starts that `node` is part of, which is
        after the last `run`.
        """
        text = self._text
        if at >= len(text):
            if node.executable:
                return True
            self._note(
                Problem(
                    "this command is not finished",
                    len(text),
                    len(text),
                    f"After `{text[begin:at]}` comes {self._checker.expected(node)}.",
                )
            )
            return False
        following = follow(node, self._root)
        if not following.children:
            rest = text[at + 1 :]
            self._note(
                Problem(
                    f"`{rest}` is more than this command takes",
                    at + 1,
                    len(text),
                    f"`{text[begin:at]}` is a whole command already.",
                ),
                left_over=True,
            )
            return False
        if following is self._root:
            begin = at + 1
        return self.next(following, at + 1, begin)

    def next(self, node: Node, start: int, begin: int) -> bool:
        """Whether the text from `start` can follow `node`, whose children are tried."""
        text = self._text
        checker = self._checker
        end = _word_end(text, start)
        word = text[start:end]
        if node is self._root and checker.is_mod_command(word):
            self.mod = True
            return True
        literal = node.children.get(word)
        if literal is not None and literal.literal:
            return self._after(literal, end, begin)

        arguments = [
            child for child in node.arguments if word or checker.kind(child, text, start) == "rest"
        ]
        if not word and not arguments:
            self._note(
                Problem(
                    "there are two spaces in a row here",
                    start - 1,
                    start + 1,
                    "Minecraft allows one space between the parts of a command.",
                )
            )
            return False
        if node is self._root:
            self._note(checker.unknown_command(word, start, end, nested=start > 0))
            return False
        if not arguments:
            names = [child.name for child in node.literals]
            close = _close_to(word, names)
            self._note(
                Problem(
                    f"`{word}` cannot follow `{text[begin : start - 1]}`",
                    start,
                    end,
                    f"Did you mean `{close}`?"
                    if close is not None
                    else f"What can follow: {_listed(names, 'or', 16)}.",
                )
            )
            return False

        for argument in arguments:
            stop = self._measure(argument, start)
            if stop is None:
                continue
            value = text[start:stop]
            problem = None if UNKNOWN in value else checker.validate(argument, value, start)
            if problem is not None:
                self._note(
                    self._or_a_word(problem, node, word) if problem.start == start else problem
                )
                continue
            if self._after(argument, stop, begin):
                name = text[begin : _word_end(text, begin)]
                self.taken.append(Argument(argument, start, stop, name))
                return True
        return False

    def _or_a_word(self, problem: Problem, node: Node, word: str) -> Problem:
        """Add to a problem with a value that a fixed word could stand there instead."""
        names = [child.name for child in node.literals]
        if not names:
            return problem
        close = _close_to(word, names)
        if close is not None:
            return Problem(problem.message, problem.start, problem.end, f"Did you mean `{close}`?")
        one_of = "One of " if len(names) > 1 else ""
        also = f"{one_of}{_listed(names, 'or', 16)} can stand here instead."
        hint = also if problem.hint is None else f"{problem.hint} {also}"
        return Problem(problem.message, problem.start, problem.end, hint)

    def _measure(self, node: Node, start: int) -> int | None:
        """Where a value that starts at `start` ends, or `None` when a problem was noted."""
        text = self._text
        kind = self._checker.kind(node, text, start)
        if kind == "rest":
            return len(text)
        if kind == "word":
            return _word_end(text, start)
        if kind == "several":
            end = _word_end(text, start)
            for _ in range(_SEVERAL[node.parser or ""][0] - 1):
                if end == len(text):
                    break
                end = _word_end(text, end + 1)
            return end
        if kind == "particle":
            # The name, then as many options as the version says the particle has.
            end = _word_end(text, start)
            target = self._checker._target  # pyright: ignore[reportPrivateUsage]
            for option in target.particle_options(text[start:end]):
                if end == len(text):
                    break
                if option in ("block", "item"):
                    stop = self._balanced(end + 1)
                    if stop is None:
                        return None
                    end = stop
                else:
                    end = _word_end(text, end + 1)
            return end
        return self._balanced(start)

    def _balanced(self, start: int) -> int | None:
        """The next space that is outside brackets, braces and quotes."""
        text = self._text
        open_at: list[int] = []
        at = start
        while at < len(text):
            char = text[at]
            if char in _QUOTES:
                close = _closing_quote(text, at)
                if close is None:
                    self._note(Problem("this quote is never closed", at, at + 1, _CLOSE_HINT))
                    return None
                at = close + 1
                continue
            if char in "[{":
                open_at.append(at)
            elif char in "]}" and open_at:
                if text[open_at[-1]] != "[{"["]}".index(char)]:
                    break  # `{a:[1}`: the bracket that is open here is never closed
                open_at.pop()
            elif char == " " and not open_at:
                break
            at += 1
        if open_at:
            last = open_at[-1]
            self._note(Problem(f"this `{text[last]}` is never closed", last, last + 1, _CLOSE_HINT))
            return None
        return at


class _Suggest:
    """One command being typed, read as far as it goes for what can come at its end.

    It follows every way of reading the command, as `_Run` does, and at the
    end of each collects what could be written there.
    """

    def __init__(
        self,
        checker: CommandChecker,
        text: str,
        names: Mapping[str, Sequence[tuple[str, str | None]]],
    ) -> None:
        self._checker = checker
        self._text = text
        self._names = names
        self._root = checker._root  # pyright: ignore[reportPrivateUsage]
        self._target = checker._target  # pyright: ignore[reportPrivateUsage]
        self._mods = checker._mods  # pyright: ignore[reportPrivateUsage]
        self._run = _Run(checker, text)  # only measures values here
        self.found: dict[tuple[int, str], Suggestion] = {}

    def _offer(self, text: str, start: int, kind: str, detail: str | None = None) -> None:
        if text.startswith(self._text[start:]):
            self.found.setdefault((start, text), Suggestion(text, start, kind, detail))

    def after(self, node: Node, start: int) -> None:
        """Collect what can be written at the end, when the text from `start` follows `node`."""
        text = self._text
        checker = self._checker
        end = _word_end(text, start)
        word = text[start:end]
        if end == len(text):
            # The last word: it is the one being typed.
            if node is self._root:
                for name in sorted(child.name for child in node.literals):
                    self._offer(name, start, COMMAND)
                for name in sorted(self._mods):
                    mod = checker.mod_of(name)
                    detail = _MOD_COMMAND if mod is None else f"a command of the {mod} mod"
                    self._offer(name, start, COMMAND, detail)
            else:
                for child in node.literals:
                    self._offer(child.name, start, WORD)
        else:
            if node is self._root and checker.is_mod_command(word):
                return  # what follows the command of a mod is not known
            literal = node.children.get(word)
            if literal is not None and literal.literal:
                self.after(follow(literal, self._root), end + 1)
                return

        for argument in node.arguments:
            stop = self._run._measure(argument, start)  # pyright: ignore[reportPrivateUsage]
            if stop is None or stop >= len(text):
                self._value(argument, start)  # the value is still being typed
                continue
            value = text[start:stop]
            if not value:
                continue
            if UNKNOWN not in value and checker.validate(argument, value, start) is not None:
                continue
            self.after(follow(argument, self._root), stop + 1)

    def _value(self, node: Node, start: int) -> None:
        """Collect what a value can be that starts at `start` and runs to the end."""
        typed = self._text[start:]
        parser = node.parser or ""
        if parser in _SEVERAL:
            self._coordinates(parser, start)
            return
        if parser in _SELECTOR_KINDS and (not typed or typed.startswith("@")):
            self._selector(start)
            return
        if " " in typed:
            return
        words = self._target.words_of(parser)
        if parser == "brigadier:bool":
            words = ("false", "true")
        for word in words or ():
            self._offer(word, start, VALUE)
        for name, detail in self._names.get(parser, ()):
            self._offer(name, start, NAME, detail)

    def _coordinates(self, parser: str, start: int) -> None:
        """Offer `~ ~ ~` and the like for what is left of a position."""
        count = _SEVERAL[parser][0]
        pieces = _split_words(self._text[start:])
        offset, piece = pieces[-1]
        if piece or len(pieces) > count:
            return
        check = self._checker._coordinate  # pyright: ignore[reportPrivateUsage]
        if any(check(parser, earlier, start + at) for at, earlier in pieces[:-1]):
            return  # what stands before it is not the start of a position
        left = count - len(pieces) + 1
        if len(pieces) > 1:
            marks = ["^"] if pieces[0][1].startswith("^") else ["~"]
        else:
            marks = ["~", "^"] if parser in _LOCAL else ["~"]
        for mark in marks:
            whole = left == count == 3
            if mark == "~":
                detail = "the place the command runs at" if whole else None
            else:
                detail = "counted from where the command looks: left, up, forwards"
            self._offer(" ".join([mark] * left), start + offset, VALUE, detail)

    def _selector(self, start: int) -> None:
        """Offer the selectors, or inside the brackets of one its tests and their values."""
        target = self._target
        typed = self._text[start:]
        bracket = typed.find("[")
        if bracket == -1:
            for letter in target.selector_variables:
                self._offer(f"@{letter}", start, SELECTOR, _SELECTORS.get(letter))
            return
        if self._run._balanced(start) is not None:  # pyright: ignore[reportPrivateUsage]
            return  # the brackets are closed
        offset, piece = _split(typed[bracket + 1 :], ",")[-1]
        if any(char in piece for char in _QUOTES + "[{"):
            return  # inside quoted text, or inside the value of a test
        written = piece.lstrip(" ")
        at = start + bracket + 1 + offset + len(piece) - len(written)
        key, equals, value = written.partition("=")
        if not equals:
            for option in target.selector_options:
                self._offer(f"{option}=", at, TEST)
            return
        at += len(key) + 1
        # `gamemode=!creative`: the `!` is not part of the word.
        bare = value.lstrip(" ")
        if bare.startswith("!"):
            bare = bare[1:].lstrip(" ")
        at += len(value) - len(bare)
        for word in target.selector_values_of(key.strip()) or ():
            self._offer(word, at, VALUE)


def shown(text: str) -> str:
    """Text of a command for a message, with `${...}` where a value from the game stands."""
    return text.replace(UNKNOWN, _SHOWN_UNKNOWN)
