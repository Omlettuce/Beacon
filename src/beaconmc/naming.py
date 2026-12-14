"""The rules for names, from sections 2.3 and 2.4 of `docs/language.md`."""

from __future__ import annotations

import re
from collections.abc import Iterable

_PATH_NAME = re.compile(r"[a-z][a-z0-9_]*")
_VALUE_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

_FOLDER_NAME = re.compile(r"[a-z0-9_.-]+(/[a-z0-9_.-]+)*")

PATH_NAME_RULE = "use `a-z`, `0-9` and `_`, and start with a letter"
VALUE_NAME_RULE = "use letters, digits and `_`, and start with a letter"

TYPE_WORDS = frozenset({"int", "float", "bool", "string", "vec3"})

# The words that start a context block or a move. They are Minecraft's `execute` modifiers.
MODIFIER_WORDS = frozenset(
    {"as", "at", "positioned", "rotated", "facing", "anchored", "in", "align", "on"}
)

# The words that start a Minecraft test. They are what can follow `execute if`.
TEST_WORDS = frozenset(
    {"entity", "block", "blocks", "predicate", "biome", "data", "dimension", "loaded", "items"}
)

# The words that start a block of settings at the top level of a file, for
# the Origins module. They are not reserved: they mean this only as the first
# word of a line outside every block.
SETTINGS_WORDS = frozenset({"power", "origin", "layer"})

# The events of a `power` block, in the order the messages list them, each
# with the words that can limit it. What each one builds is in the data of
# the Origins build.
POWER_EVENTS: dict[str, frozenset[str]] = {
    "tick": frozenset({"every"}),
    "gained": frozenset(),
    "lost": frozenset(),
    "added": frozenset(),
    "removed": frozenset(),
    "respawned": frozenset(),
    "chosen": frozenset(),
    "key": frozenset({"cooldown"}),
    "hurt": frozenset({"cooldown"}),
    "kill": frozenset({"cooldown"}),
    "hit": frozenset({"cooldown"}),
    "land": frozenset(),
    "wake": frozenset(),
    "death": frozenset(),
    "start": frozenset(),
    "stop": frozenset(),
}

# Every reserved word. None of them can be used as a name.
RESERVED_WORDS = (
    TYPE_WORDS
    | MODIFIER_WORDS
    | TEST_WORDS  # `entity` is also a declaration word
    | frozenset(
        {
            # values
            "void", "true", "false",
            # declarations
            "const", "tracks", "import",
            # control
            "if", "else", "while", "for", "break", "continue", "return",
            # kept for later
            "recursive",
        }
    )
)  # fmt: skip

_WORD_USES = {
    "int": "is a type",
    "float": "is a type",
    "bool": "is a type",
    "string": "is the type of text, which only a constant can hold",
    "vec3": "is the type of three numbers kept together, such as a position",
    "void": "starts a function that gives no value",
    "true": "is a value",
    "false": "is a value",
    "const": "starts a constant, a `const for` or a `const if`",
    "entity": "declares a per-entity value and starts a Minecraft test",
    "tracks": "ties a per-entity value to a scoreboard criterion or to the data of an entity",
    "data": "starts a Minecraft test, as `execute if data` does, and follows `tracks`",
    "if": "starts an `if` statement",
    "else": "follows the block of an `if`",
    "while": "starts a loop",
    "for": "starts a loop",
    "break": "leaves a loop",
    "continue": "skips to the next repeat of a loop",
    "return": "leaves a function",
    "on": "starts an `on load` or `on tick` block, and a block as Minecraft's `execute on` does",
    "recursive": "is kept for a later version of Beacon",
    "import": "gives this file a short name for another file",
}


def reserved_word_use(word: str) -> str:
    """What a reserved word is for, as a sentence for a hint: "`while` starts a loop."."""
    use = _WORD_USES.get(word)
    if use is None and word in MODIFIER_WORDS:
        use = f"starts a block, as Minecraft's `execute {word}` does"
    if use is None and word in TEST_WORDS:
        use = f"starts a Minecraft test, as `execute if {word}` does"
    return f"`{word}` {use or 'has a meaning of its own in Beacon'}."


# The functions that are part of Beacon, with the header each would have if it
# were declared. Apart from `float` and `vec3`, which are types, their names
# are not reserved: a function a file declares under one of these names is
# the one that a call in that file means. `abs`, `min`, `max` and `clamp`
# give an `int` when every argument is one, and `lerp` takes two vectors too.
# `random` gives a `float` when either number is one.
BUILT_IN_FUNCTIONS = {
    "floor": "int floor(float x)",
    "round": "int round(float x)",
    "ceil": "int ceil(float x)",
    "float": "float float(int n)",
    "abs": "float abs(float x)",
    "min": "float min(float a, float b)",
    "max": "float max(float a, float b)",
    "clamp": "float clamp(float x, float low, float high)",
    "lerp": "float lerp(float a, float b, float t)",
    "sqrt": "float sqrt(float x)",
    "sin": "float sin(float degrees)",
    "cos": "float cos(float degrees)",
    "atan2": "float atan2(float y, float x)",
    "random": "int random(int low, int high)",
    "vec3": "vec3 vec3(float x, float y, float z)",
    "dot": "float dot(vec3 a, vec3 b)",
    "cross": "vec3 cross(vec3 a, vec3 b)",
    "length": "float length(vec3 v)",
    "normalize": "vec3 normalize(vec3 v)",
}

# What every entity has, read and set after a selector as a per-entity value
# is: `@s.position`. The last two are the size and the offset of a display
# entity. A per-entity value that a file declares under one of these names
# is the one that the name means in that file.
ENTITY_FACTS = {
    "position": "vec3 position",
    "yaw": "float yaw",
    "pitch": "float pitch",
    "direction": "vec3 direction",
    "scale": "vec3 scale",
    "translation": "vec3 translation",
}

VECTOR_PARTS = ("x", "y", "z")
"""The names of the three parts of a `vec3`, in order."""

# A value that tracks one of these cannot be written to: Minecraft itself keeps it.
READ_ONLY_CRITERIA = frozenset({"health", "xp", "level", "food", "air", "armor"})


def listed(words: Iterable[str], last: str = "and") -> str:
    """Words in backticks, as a sentence lists them: `a`, `b` and `c`."""
    shown = [f"`{word}`" for word in words]
    if len(shown) < 2:
        return "".join(shown)
    return f"{', '.join(shown[:-1])} {last} {shown[-1]}"


def is_path_name(name: str) -> bool:
    """Whether a name may be a file, a folder, a function or a namespace.

    These names end up inside a Minecraft function name, which is lowercase.
    """
    return _PATH_NAME.fullmatch(name) is not None


def is_folder_name(name: str) -> bool:
    """Whether text may be the folder of a JSON file: `predicate`, `tags/block`."""
    return _FOLDER_NAME.fullmatch(name) is not None


def is_value_name(name: str) -> bool:
    """Whether a name may be a variable, a parameter or a per-entity value."""
    return _VALUE_NAME.fullmatch(name) is not None


def suggest_path_name(name: str) -> str | None:
    """An allowed name close to one that is not allowed: `swingLeft` gives `swing_left`.

    The result is `None` when nothing sensible comes out.
    """
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    words = re.sub(r"[^A-Za-z0-9]+", "_", words).lower()
    words = words.lstrip("0123456789_").rstrip("_")
    if words != name and is_path_name(words) and words not in RESERVED_WORDS:
        return words
    return None


def suggest_value_name(name: str) -> str | None:
    """An allowed variable name close to one that is not allowed: `_count` gives `count`."""
    words = name.lstrip("0123456789_")
    if words != name and is_value_name(words) and words not in RESERVED_WORDS:
        return words
    return None
