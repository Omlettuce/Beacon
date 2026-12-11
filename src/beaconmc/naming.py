"""The rules for names, from sections 2.3 and 2.4 of `docs/language.md`."""

from __future__ import annotations

import re

_PATH_NAME = re.compile(r"[a-z][a-z0-9_]*")
_VALUE_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

_FOLDER_NAME = re.compile(r"[a-z0-9_.-]+(/[a-z0-9_.-]+)*")

PATH_NAME_RULE = "use `a-z`, `0-9` and `_`, and start with a letter"
VALUE_NAME_RULE = "use letters, digits and `_`, and start with a letter"

TYPE_WORDS = frozenset({"int", "bool", "string"})

# The words that start a context block or a move. They are Minecraft's `execute` modifiers.
MODIFIER_WORDS = frozenset(
    {"as", "at", "positioned", "rotated", "facing", "anchored", "in", "align", "on"}
)

# The words that start a Minecraft test. They are what can follow `execute if`.
TEST_WORDS = frozenset(
    {"entity", "block", "blocks", "predicate", "biome", "data", "dimension", "loaded", "items"}
)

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
    "bool": "is a type",
    "string": "is the type of text, which only a constant can hold",
    "void": "starts a function that gives no value",
    "true": "is a value",
    "false": "is a value",
    "const": "starts a constant, a `const for` or a `const if`",
    "entity": "declares a per-entity value and starts a Minecraft test",
    "tracks": "ties a per-entity value to a scoreboard criterion",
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


# A value that tracks one of these cannot be written to: Minecraft itself keeps it.
READ_ONLY_CRITERIA = frozenset({"health", "xp", "level", "food", "air", "armor"})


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
