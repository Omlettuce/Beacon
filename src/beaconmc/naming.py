"""The rules for names, from sections 2.3 and 2.4 of `docs/language.md`."""

from __future__ import annotations

import re

_PATH_NAME = re.compile(r"[a-z][a-z0-9_]*")

PATH_NAME_RULE = "use `a-z`, `0-9` and `_`, and start with a letter"

# Every reserved word. The compiler does not act on all of them yet, but none
# of them can be used as a name.
RESERVED_WORDS = frozenset(
    {
        # types and values
        "int", "bool", "void", "true", "false",
        # declarations
        "const", "entity", "tracks",
        # control
        "if", "else", "while", "for", "break", "continue", "return",
        # block headers, which are Minecraft's `execute` modifiers
        "as", "at", "positioned", "rotated", "facing", "anchored", "in", "align", "on",
        # Minecraft tests (`entity` is also a declaration word)
        "block", "blocks", "predicate", "biome", "data", "dimension", "loaded", "items",
        # kept for later
        "recursive", "import",
    }
)  # fmt: skip


def is_path_name(name: str) -> bool:
    """Whether a name may be a file, a folder, a function or a namespace.

    These names end up inside a Minecraft function name, which is lowercase.
    """
    return _PATH_NAME.fullmatch(name) is not None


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
