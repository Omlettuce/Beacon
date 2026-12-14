"""The Visual Studio Code extension in `editors/vscode/` keeps up with the compiler.

The grammar is a list of patterns written by hand. Nothing in the compiler
reads it, so a word added to the language could be left out of it without
anything failing. These tests are what fails.

What colour each piece of source gets is tested by the extension's own tests,
which need Node.js: `npm test` in `editors/vscode/`. So is the code that
starts the language server. Here the parts of the extension are checked
against each other and against the compiler.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, cast

import pytest

from beaconmc.naming import (
    MODIFIER_WORDS,
    POWER_EVENTS,
    RESERVED_WORDS,
    SETTINGS_WORDS,
    TEST_WORDS,
)
from beaconmc.origins import IMPACTS, SETTINGS
from beaconmc.project import CONFIG_NAME, DATA_FOLDER, SOURCE_SUFFIX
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
    """The words a pattern names one by one, as in `\\b(if|else|while)\\b`.

    A word starts with a letter and may have digits and `_` after it, as
    `vec3` and `loading_priority` have.
    """
    return {
        word
        for group in re.findall(r"\(((?:\?:)?[a-z][a-z0-9_|]*)\)", pattern)
        for word in group.removeprefix("?:").split("|")
    } | set(re.findall(r"\\b([a-z][a-z0-9_]*)\\b", pattern))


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


# The words of the Origins module are not reserved, so the test above does
# not ask for them. These do.


def test_the_events_are_the_ones_the_compiler_knows() -> None:
    begin = cast(str, _grammar()["repository"]["entry-block"]["begin"])
    assert _words(begin) == {"on", "load"} | set(POWER_EVENTS)


def test_what_limits_an_event_is_coloured() -> None:
    rule = _grammar()["repository"]["entry-block"]
    known = {found for pattern in _patterns(rule) for found in _words(pattern)}
    options = set[str]().union(*POWER_EVENTS.values())
    assert options | {"primary", "secondary", "when"} <= known


def test_the_blocks_of_the_module_are_the_ones_the_compiler_knows() -> None:
    match = cast(str, _grammar()["repository"]["module-block"]["match"])
    assert _words(match) == SETTINGS_WORDS == set(SETTINGS)


def test_the_settings_are_the_ones_the_module_knows() -> None:
    rule = _grammar()["repository"]["setting"]
    known = {found for pattern in _patterns(rule) for found in _words(pattern)}
    settings = set[str]().union(*SETTINGS.values())
    assert known == settings | {"in"} | set(IMPACTS)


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


# --- the language server -----------------------------------------------------


def _code(name: str) -> str:
    return (EXTENSION / name).read_text(encoding="utf-8")


def _packed(name: str) -> bool:
    """Whether a file goes into the packaged extension, by `.vscodeignore`."""
    ignored = [
        line.strip()
        for line in _code(".vscodeignore").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    return not any(
        Path(name).match(pattern) or name.startswith(pattern.removesuffix("**"))
        for pattern in ignored
    )


def test_the_code_the_extension_runs_is_in_the_package() -> None:
    manifest = _manifest()
    files = [manifest["main"], manifest["browser"]]
    # What those files load from the extension's own folder.
    for file in list(files):
        for found in re.findall(r'require\("(\./[^"]+)"\)', _code(file)):
            files.append(found + ".js")
    assert len(files) > 2
    for file in files:
        name = file.removeprefix("./")
        assert (EXTENSION / name).is_file(), name
        assert _packed(name), f"`.vscodeignore` leaves {name} out"
    assert not _packed("tests/program.test.js")
    assert not _packed("beacon-language-0.2.0.vsix")


def test_the_libraries_the_extension_needs_are_in_the_package() -> None:
    """`vsce` packs what `dependencies` lists, unless `.vscodeignore` leaves it out."""
    assert list(_manifest()["dependencies"]) == ["vscode-languageclient"]
    assert _packed("node_modules/vscode-languageclient/package.json")


def test_the_extension_asks_for_the_editor_its_client_library_needs() -> None:
    manifest = _manifest()
    lock = _load(EXTENSION / "package-lock.json")
    library = lock["packages"]["node_modules/vscode-languageclient"]
    assert library["version"] == manifest["dependencies"]["vscode-languageclient"]
    assert manifest["engines"]["vscode"] == library["engines"]["vscode"]


def test_the_server_is_started_with_the_command_the_compiler_has() -> None:
    client = _code("lib/client.js")
    program = _code("lib/program.js")
    assert 'args: ["lsp"]' in client
    assert 'const PROGRAM = "beaconmc";' in program
    # A `beaconmc` from before the language server is told apart by this.
    assert '["lsp", "--help"]' in program
    assert "error.code === 2" in program


def test_the_settings_the_code_reads_are_the_settings_the_extension_declares() -> None:
    properties = _manifest()["contributes"]["configuration"]["properties"]
    client = _code("lib/client.js")
    assert 'const SETTINGS = "beacon.server";' in client
    read = {f"beacon.server.{key}" for key in re.findall(r'settings\.get\("(\w+)"', client)}
    assert read == set(properties) == {"beacon.server.enabled", "beacon.server.path"}
    # A folder that is not trusted must not choose the program that is run.
    capabilities = _manifest()["capabilities"]["untrustedWorkspaces"]
    assert capabilities["restrictedConfigurations"] == ["beacon.server.path"]
    assert properties["beacon.server.path"]["scope"] == "machine-overridable"


def test_the_command_the_extension_declares_is_the_one_its_code_registers() -> None:
    contributes = _manifest()["contributes"]
    [command] = contributes["commands"]
    assert f'registerCommand("{command["command"]}"' in _code("extension.js")
    assert command["title"] in _code("lib/client.js"), "a message names the command by its title"
    # In a browser there is no server to restart.
    assert contributes["menus"]["commandPalette"] == [
        {"command": command["command"], "when": "!isWeb"}
    ]


def test_the_server_is_sent_the_files_of_the_language_and_the_settings_file() -> None:
    [language] = _manifest()["contributes"]["languages"]
    client = _code("lib/client.js")
    assert f'{{ scheme: "file", language: "{language["id"]}" }}' in client
    assert f'{{ scheme: "file", pattern: "**/{CONFIG_NAME}" }}' in client
    assert f'"**/*{SOURCE_SUFFIX}", "**/{CONFIG_NAME}", "**/{DATA_FOLDER}/**"' in client
    assert _manifest()["activationEvents"] == [f"workspaceContains:**/{CONFIG_NAME}"]


def test_the_page_of_the_extension_names_its_settings_and_its_command() -> None:
    page = _code("README.md")
    contributes = _manifest()["contributes"]
    for setting in contributes["configuration"]["properties"]:
        assert f"`{setting}`" in page, setting
    assert contributes["commands"][0]["title"] in page
    assert "pip install beaconmc" in page
