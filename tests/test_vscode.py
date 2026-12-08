"""The Visual Studio Code extension in `editors/vscode/` keeps up with the compiler.

The grammar is a list of patterns written by hand. Nothing in the compiler
reads it, so a word added to the language could be left out of it without
anything failing. These tests are what fails.

What colour each piece of source gets is tested by the extension's own tests,
which need Node.js: `npm test` in `editors/vscode/`.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast

import pytest

from beaconmc.naming import MODIFIER_WORDS, RESERVED_WORDS, TEST_WORDS
from beaconmc.project import SOURCE_SUFFIX
from harness import REPO

EXTENSION = REPO / "editors" / "vscode"

# The extension is not part of the Python package, so a copy of the tests
# unpacked from the source archive on PyPI has no `editors/` beside it.
pytestmark = pytest.mark.skipif(
    not EXTENSION.is_dir(), reason="the VS Code extension is only in the repository"
)

type Json = dict[str, Any]


def _load(path: Path) -> Json:
    return cast(Json, json.loads(path.read_text(encoding="utf-8")))


def _manifest() -> Json:
    return _load(EXTENSION / "package.json")


def _grammar() -> Json:
    return _load(EXTENSION / "syntaxes" / "beacon.tmLanguage.json")


def _rules(node: object) -> Iterator[Json]:
    """Every rule in a grammar, however deep."""
    if isinstance(node, dict):
        rule = cast(Json, node)
        yield rule
        for value in rule.values():
            yield from _rules(value)
    elif isinstance(node, list):
        for item in cast(list[object], node):
            yield from _rules(item)


def _patterns(node: object) -> list[str]:
    """Every pattern a rule and the rules inside it match text with."""
    return [
        cast(str, rule[key]) for rule in _rules(node) for key in ("match", "begin") if key in rule
    ]


def _words(pattern: str) -> set[str]:
    """The words a pattern names one by one, as in `\\b(if|else|while)\\b`."""
    return {
        word
        for group in re.findall(r"\(((?:\?:)?[a-z|]+)\)", pattern)
        for word in group.removeprefix("?:").split("|")
    } | set(re.findall(r"\\b([a-z]+)\\b", pattern))


def test_the_extension_is_for_beacon_source_files() -> None:
    contributes = _manifest()["contributes"]
    [language] = contributes["languages"]
    [grammar] = contributes["grammars"]

    assert language["extensions"] == [SOURCE_SUFFIX]
    assert grammar["language"] == language["id"]
    assert grammar["scopeName"] == _grammar()["scopeName"]
    for file in (language["configuration"], grammar["path"]):
        assert (EXTENSION / file).is_file(), file


def test_comments_are_switched_with_the_comment_character() -> None:
    configuration = _load(EXTENSION / "language-configuration.json")
    assert configuration["comments"] == {"lineComment": "#"}


@pytest.mark.parametrize("word", sorted(RESERVED_WORDS))
def test_the_grammar_knows_every_reserved_word(word: str) -> None:
    known = {found for pattern in _patterns(_grammar()) for found in _words(pattern)}
    assert word in known, f"`{word}` is reserved, and no rule of the grammar names it"


@pytest.mark.parametrize(
    ("rule", "words"),
    [
        ("context-header", MODIFIER_WORDS),
        ("move", MODIFIER_WORDS),
        ("test", TEST_WORDS),
    ],
)
def test_a_rule_starts_with_the_same_words_as_the_compiler(
    rule: str, words: frozenset[str]
) -> None:
    begin = cast(str, _grammar()["repository"][rule]["begin"])
    assert _words(begin) == words


def test_the_words_inside_a_header_are_the_modifiers_and_the_two_tests() -> None:
    inside = cast(str, _grammar()["repository"]["modifier-words"]["match"])
    assert _words(inside) == MODIFIER_WORDS | {"if", "unless"}


def test_every_rule_the_grammar_refers_to_exists() -> None:
    grammar = _grammar()
    defined = set(grammar["repository"])
    used = {
        cast(str, rule["include"]).removeprefix("#")
        for rule in _rules(grammar)
        if "include" in rule
    }

    assert used - defined == set()
    assert defined - used == set(), "a rule nothing refers to is never applied"


def test_the_grammar_has_tests_of_its_own() -> None:
    script = cast(str, _manifest()["scripts"]["test"])
    tests = sorted((EXTENSION / "tests").glob(f"*{SOURCE_SUFFIX}"))
    scope = _grammar()["scopeName"]

    assert "tests/*" + SOURCE_SUFFIX in script
    assert tests
    for file in tests:
        first = file.read_text(encoding="utf-8").splitlines()[0]
        assert first.startswith(f'# SYNTAX TEST "{scope}" '), file.name


def test_the_extension_carries_the_same_licence() -> None:
    assert (EXTENSION / "LICENSE").read_bytes() == (REPO / "LICENSE").read_bytes()
