"""Which names a variable, a parameter or a per-entity value may have.

The names of files, folders, functions and namespaces are tested in
`test_project.py`.
"""

import pytest

from beaconmc.naming import (
    RESERVED_WORDS,
    is_folder_name,
    is_value_name,
    reserved_word_use,
    suggest_value_name,
)


@pytest.mark.parametrize("name", ["x", "swingLeft", "Speed", "a1", "hit_count_"])
def test_names_a_value_may_have(name: str) -> None:
    assert is_value_name(name)
    assert suggest_value_name(name) is None


@pytest.mark.parametrize(
    ("name", "suggestion"),
    [
        ("_count", "count"),
        ("9lives", "lives"),
        ("__x1", "x1"),
        ("_", None),
        ("_9", None),
        ("_if", None),  # `if` is a reserved word
        ("my-name", None),
        ("", None),
    ],
)
def test_names_a_value_may_not_have(name: str, suggestion: str | None) -> None:
    assert not is_value_name(name)
    assert suggest_value_name(name) == suggestion


@pytest.mark.parametrize("word", sorted(RESERVED_WORDS))
def test_every_reserved_word_says_what_it_is_for(word: str) -> None:
    use = reserved_word_use(word)
    assert use.startswith(f"`{word}` ")
    assert use.endswith(".")
    assert "has a meaning of its own" not in use  # the wording for a word nobody described


def test_what_some_reserved_words_are_for() -> None:
    assert reserved_word_use("while") == "`while` starts a loop."
    assert reserved_word_use("at") == "`at` starts a block, as Minecraft's `execute at` does."
    assert reserved_word_use("biome") == (
        "`biome` starts a Minecraft test, as `execute if biome` does."
    )
    assert reserved_word_use("data") == (
        "`data` starts a Minecraft test, as `execute if data` does, and follows `tracks`."
    )


@pytest.mark.parametrize(
    "folder",
    [
        "predicate",
        "loot_table",
        "tags/block",
        "tags/worldgen/biome",
        "powers",
        "noise-settings.v2",
        "3d",
    ],
)
def test_folders_a_json_file_may_go_in(folder: str) -> None:
    assert is_folder_name(folder)


@pytest.mark.parametrize(
    "folder",
    ["", "Predicate", "tags/", "/tags", "tags//block", "tags\\block", "my folder", "tags:block"],
)
def test_folders_a_json_file_may_not_go_in(folder: str) -> None:
    assert not is_folder_name(folder)
