"""The language server: what an editor is told about the files open in it.

The server is driven here the way the loop in `lsp.py` drives it: one message
at a time, then `settle`. The last tests start the real command and talk to
it through its standard input and output.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from beaconmc import __version__
from beaconmc.lsp import (
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    SERVER_NOT_INITIALIZED,
    Message,
    read_message,
    uri_of,
)
from beaconmc.server import Server
from harness import write_project

TOML = 'namespace = "demo"\n'

MAIN = """\
import game.round as r

const int N = 3 * 2
int total = 0
entity int lives tracks deathCount

int twice(int x) {
    int doubled = x * 2
    return doubled
}

on load {
    total = twice(N)
    @s.lives = game.round.number
    r.start(total)
    /say ${total} of ${N}
}
"""

ROUND = """\
int number = 1

void start(int count) {
    number = count
}
"""

FILES = {"beacon.toml": TOML, "src/main.bcon": MAIN, "src/game/round.bcon": ROUND}


def position(text: str, needle: str, nth: int = 1, into: int = 0) -> dict[str, int]:
    """Where the nth `needle` is in some text, as the editor writes a position."""
    start = -1
    for _ in range(nth):
        start = text.index(needle, start + 1)
    offset = start + into
    return {
        "line": text.count("\n", 0, offset),
        "character": offset - (text.rfind("\n", 0, offset) + 1),
    }


def span(text: str, needle: str, nth: int = 1) -> dict[str, dict[str, int]]:
    """The range of the nth `needle` in some text."""
    return {
        "start": position(text, needle, nth),
        "end": position(text, needle, nth, len(needle)),
    }


class RefusedError(Exception):
    def __init__(self, error: Message) -> None:
        super().__init__(error["message"])
        self.code: int = error["code"]


class Editor:
    """What an editor does with the server, in a project folder."""

    def __init__(self, root: Path, encodings: list[str] | None = None, start: bool = True) -> None:
        self.root = root.resolve()  # as the server names files that are not open
        self.server = Server()
        self.texts: dict[str, str] = {}
        self._asked = 0
        self._ahead: list[Message] = []
        self.capabilities: Message = {}
        if start:
            general = {"positionEncodings": encodings} if encodings is not None else {}
            self.capabilities = self.ask("initialize", {"capabilities": {"general": general}})

    def uri(self, name: str) -> str:
        return name if ":" in name else uri_of(self.root / name)

    def ask(self, method: str, params: Any = None) -> Any:
        self._asked += 1
        message = {"jsonrpc": "2.0", "id": self._asked, "method": method, "params": params}
        *ahead, reply = self.server.handle(message)
        self._ahead += ahead
        assert reply["id"] == self._asked
        if "error" in reply:
            raise RefusedError(reply["error"])
        return reply["result"]

    def tell(self, method: str, params: Any = None) -> None:
        assert self.server.handle({"jsonrpc": "2.0", "method": method, "params": params}) == []

    def open(self, name: str, text: str | None = None, version: int = 1) -> None:
        if text is None:
            text = (self.root / name).read_text(encoding="utf-8")
        self.texts[name] = text
        document = {"uri": self.uri(name), "languageId": "beacon", "version": version, "text": text}
        self.tell("textDocument/didOpen", {"textDocument": document})

    def change(self, name: str, text: str, version: int = 2) -> None:
        self.texts[name] = text
        self.tell(
            "textDocument/didChange",
            {
                "textDocument": {"uri": self.uri(name), "version": version},
                "contentChanges": [{"text": text}],
            },
        )

    def close(self, name: str) -> None:
        del self.texts[name]
        self.tell("textDocument/didClose", {"textDocument": {"uri": self.uri(name)}})

    def settle(self) -> dict[str, list[Message]]:
        """Let the server check what changed. The result is the messages of each file it names."""
        sent = [*self._ahead, *self.server.settle()]
        self._ahead = []
        found: dict[str, list[Message]] = {}
        for message in sent:
            assert message["method"] == "textDocument/publishDiagnostics"
            found[message["params"]["uri"]] = message["params"]["diagnostics"]
        return found

    def at(self, name: str, needle: str, nth: int = 1, into: int = 0) -> Message:
        """A place in an open file, as a request names it."""
        return {
            "textDocument": {"uri": self.uri(name)},
            "position": position(self.texts[name], needle, nth, into),
        }

    def labels(self, name: str, needle: str, nth: int = 1, into: int = 0) -> list[str]:
        """What is offered at a place."""
        items = self.ask("textDocument/completion", self.at(name, needle, nth, into))
        return [item["label"] for item in items]


@pytest.fixture
def editor(tmp_path: Path) -> Editor:
    return Editor(write_project(tmp_path, FILES))


def first_lines(diagnostics: list[Message]) -> list[str]:
    return [item["message"].split("\n")[0] for item in diagnostics]


# --- starting and stopping ---------------------------------------------------


def test_the_server_says_what_it_can_do(editor: Editor) -> None:
    assert editor.capabilities == {
        "capabilities": {
            "positionEncoding": "utf-16",
            "textDocumentSync": {"openClose": True, "change": 1, "save": True},
            "definitionProvider": True,
            "hoverProvider": True,
            "completionProvider": {"triggerCharacters": [".", " ", "@", "[", ",", "="]},
        },
        "serverInfo": {"name": "beaconmc", "version": __version__},
    }


def test_nothing_is_answered_before_initialize(tmp_path: Path) -> None:
    editor = Editor(tmp_path, start=False)
    with pytest.raises(RefusedError) as refused:
        editor.ask("textDocument/hover", {})
    assert refused.value.code == SERVER_NOT_INITIALIZED
    assert editor.server.settle() == []


def test_a_request_the_server_does_not_know_is_refused(editor: Editor) -> None:
    with pytest.raises(
        RefusedError, match="beaconmc does not answer `textDocument/rename`"
    ) as refused:
        editor.ask("textDocument/rename", {})
    assert refused.value.code == METHOD_NOT_FOUND


def test_a_notification_the_server_does_not_know_is_ignored(editor: Editor) -> None:
    editor.tell("initialized", {})
    editor.tell("$/setTrace", {"value": "off"})
    editor.tell("workspace/didChangeConfiguration", {"settings": None})
    assert editor.server.handle({"jsonrpc": "2.0", "id": 9, "result": None}) == []
    assert editor.server.exit_code is None


def test_shutdown_then_exit_ends_with_0(editor: Editor) -> None:
    assert editor.ask("shutdown") is None
    with pytest.raises(RefusedError) as refused:
        editor.ask("textDocument/hover", {})
    assert refused.value.code == INVALID_REQUEST
    editor.tell("exit")
    assert editor.server.exit_code == 0


def test_exit_without_shutdown_ends_with_1(editor: Editor) -> None:
    editor.tell("exit")
    assert editor.server.exit_code == 1


# --- errors and warnings -----------------------------------------------------


def test_a_file_without_mistakes_is_told_so(editor: Editor) -> None:
    editor.open("src/main.bcon")
    assert editor.settle() == {editor.uri("src/main.bcon"): []}
    assert editor.settle() == {}  # nothing changed, so nothing is checked again


def test_a_mistake_is_reported_where_it_is(editor: Editor) -> None:
    text = MAIN.replace("twice(N)", "twise(N)")
    editor.open("src/main.bcon", text, version=4)
    message = {
        "jsonrpc": "2.0",
        "method": "textDocument/publishDiagnostics",
        "params": {
            "uri": editor.uri("src/main.bcon"),
            "version": 4,
            "diagnostics": [
                {
                    "range": span(text, "twise"),
                    "severity": 1,
                    "source": "beacon",
                    "message": (
                        "there is no function called `twise` here\nDid you mean `twise()`?"
                    ).replace("`twise()`?", "`twice()`?"),
                }
            ],
        },
    }
    assert editor.server.settle() == [message]


def test_the_text_in_the_editor_counts_not_the_file_on_disk(editor: Editor) -> None:
    editor.open("src/main.bcon")
    editor.settle()
    editor.change("src/main.bcon", MAIN.replace("twice(N)", "twise(N)"))
    found = editor.settle()
    assert first_lines(found[editor.uri("src/main.bcon")]) == [
        "there is no function called `twise` here"
    ]
    assert (editor.root / "src/main.bcon").read_text(encoding="utf-8") == MAIN
    editor.change("src/main.bcon", MAIN, version=3)
    assert editor.settle() == {editor.uri("src/main.bcon"): []}


def test_a_command_is_checked_as_a_build_checks_it(editor: Editor) -> None:
    text = MAIN.replace("/say ${total}", "/sey ${total}")
    editor.open("src/main.bcon", text)
    (diagnostic,) = editor.settle()[editor.uri("src/main.bcon")]
    assert diagnostic["message"].startswith("Minecraft 1.21.1 has no command `sey`\n")
    assert diagnostic["range"] == span(text, "sey")


def test_a_change_in_one_file_shows_in_another_that_is_not_open(editor: Editor) -> None:
    editor.open("src/game/round.bcon")
    assert editor.settle() == {editor.uri("src/game/round.bcon"): []}

    editor.change("src/game/round.bcon", ROUND.replace("void start", "void begin"))
    found = editor.settle()
    assert found[editor.uri("src/game/round.bcon")] == []
    (diagnostic,) = found[editor.uri("src/main.bcon")]
    assert diagnostic["message"].startswith("`src/game/round.bcon` has no function called `start`")
    assert diagnostic["range"] == span(MAIN, "r.start")

    # Put right again, the other file is told that its message is gone.
    editor.change("src/game/round.bcon", ROUND, version=3)
    assert editor.settle() == {
        editor.uri("src/game/round.bcon"): [],
        editor.uri("src/main.bcon"): [],
    }


def test_a_warning_is_a_warning(editor: Editor) -> None:
    text = MAIN.replace("    return doubled\n", "    return doubled\n    total = 1\n")
    editor.open("src/main.bcon", text)
    (diagnostic,) = editor.settle()[editor.uri("src/main.bcon")]
    assert diagnostic["severity"] == 2
    assert diagnostic["range"]["start"] == position(text, "total = 1")


def test_a_mistake_in_beacon_toml_is_reported_there(editor: Editor) -> None:
    editor.open("src/main.bcon")
    editor.open("beacon.toml", TOML + "outptu = 3\n")
    found = editor.settle()
    assert first_lines(found[editor.uri("beacon.toml")]) == [
        "`outptu` is not a setting Beacon knows"
    ]
    assert found[editor.uri("src/main.bcon")] == []


def test_mod_commands_in_the_editor_count_at_once(editor: Editor) -> None:
    text = MAIN.replace("/say ${total} of ${N}", "/power grant @s demo:tail")
    editor.open("src/main.bcon", text)
    assert first_lines(editor.settle()[editor.uri("src/main.bcon")]) == [
        "Minecraft 1.21.1 has no command `power`"
    ]
    editor.open("beacon.toml", TOML + 'mod_commands = ["power"]\n')
    assert editor.settle()[editor.uri("src/main.bcon")] == []


def test_a_project_is_checked_for_the_version_it_names(
    editor: Editor, another_version: str
) -> None:
    """The made-up version has one command, `hello`, so `say` is not one of its commands."""
    editor.open("src/main.bcon")
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    editor.open("beacon.toml", TOML + f'target = "{another_version}"\n')
    assert first_lines(editor.settle()[editor.uri("src/main.bcon")]) == [
        "Minecraft 9.9 has no command `say`"
    ]
    # Back to the version Beacon builds for when none is named, without saving.
    editor.change("beacon.toml", TOML + 'target = "1.21.1"\n')
    assert editor.settle()[editor.uri("src/main.bcon")] == []


def test_the_messages_follow_minecraft_1_20_1(editor: Editor) -> None:
    text = MAIN + "\nvoid kill_nearest() {\n    /kill @n\n}\n"
    editor.open("src/main.bcon", text)
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    editor.open("beacon.toml", TOML + 'target = "1.20.1"\n')
    # 1.20.1 has no `@n`, and cannot insert `${total}` into `/say`, which is
    # not text that shows a score.
    assert first_lines(editor.settle()[editor.uri("src/main.bcon")]) == [
        "Minecraft 1.20.1 cannot insert a value from the game here",
        "`@n` is not a selector",
    ]


def test_completion_follows_minecraft_1_20_1(editor: Editor) -> None:
    assert "random" in offered(editor, "/r")
    editor.open("beacon.toml", TOML + 'target = "1.20.1"\n')
    assert "random" not in offered(editor, "/r")
    assert "@n" not in offered(editor, "/kill @")


def test_a_version_beacon_has_no_data_for_is_reported_in_beacon_toml(editor: Editor) -> None:
    editor.open("src/main.bcon")
    toml = TOML + 'target = "1.20.4"\n'
    editor.open("beacon.toml", toml)
    found = editor.settle()
    (diagnostic,) = found[editor.uri("beacon.toml")]
    assert diagnostic["message"] == (
        "`1.20.4` is not a Minecraft version Beacon can build for\n"
        "Beacon can build for Minecraft 1.20.1 and 1.21.1. "
        'Write the version in full, as in `target = "1.21.1"`.'
    )
    assert diagnostic["range"] == span(toml, '"1.20.4"')
    assert found[editor.uri("src/main.bcon")] == []


def test_a_message_about_the_end_of_a_command_has_an_empty_range(editor: Editor) -> None:
    """The editor then marks the word next to that place."""
    text = MAIN.replace("/say ${total} of ${N}", "/scoreboard players set @s demo.vars")
    editor.open("src/main.bcon", text)
    (diagnostic,) = editor.settle()[editor.uri("src/main.bcon")]
    assert diagnostic["message"].startswith("this command is not finished\n")
    at_end = position(text, "demo.vars", into=len("demo.vars"))
    assert diagnostic["range"] == {"start": at_end, "end": at_end}


def test_characters_before_a_mistake_are_counted_as_the_editor_counts(tmp_path: Path) -> None:
    text = MAIN.replace("/say ${total} of ${N}", "/say 😀 ${missing}")
    start = position(text, "missing")
    for encodings, extra in ((None, 1), (["utf-32", "utf-16"], 0)):
        editor = Editor(write_project(tmp_path / str(extra), FILES), encodings)
        editor.open("src/main.bcon", text)
        (diagnostic,) = editor.settle()[editor.uri("src/main.bcon")]
        assert diagnostic["range"]["start"] == {
            "line": start["line"],
            "character": start["character"] + extra,
        }


def test_a_file_that_is_half_typed_is_checked_without_trouble(editor: Editor) -> None:
    editor.open("src/main.bcon")
    for cut in range(0, len(MAIN), 7):
        editor.change("src/main.bcon", MAIN[:cut], version=cut + 2)
        editor.settle()
    editor.change("src/main.bcon", MAIN, version=len(MAIN) + 9)
    assert editor.settle()[editor.uri("src/main.bcon")] == []


def test_windows_line_ends_do_not_move_a_message(editor: Editor) -> None:
    text = MAIN.replace("twice(N)", "twise(N)")
    editor.open("src/main.bcon", text.replace("\n", "\r\n"))
    (diagnostic,) = editor.settle()[editor.uri("src/main.bcon")]
    assert diagnostic["range"] == span(text, "twise")


# --- which files belong together ---------------------------------------------


def test_a_file_in_no_project_is_checked_on_its_own(tmp_path: Path) -> None:
    editor = Editor(tmp_path)
    text = "void f() {\n    /sey hi\n    g()\n}\n"
    (tmp_path / "alone.bcon").write_text(text, encoding="utf-8")
    editor.open("alone.bcon")
    assert first_lines(editor.settle()[editor.uri("alone.bcon")]) == [
        "Minecraft 1.21.1 has no command `sey`",
        "there is no function called `g` here",
    ]


def test_a_document_that_is_not_a_file_is_checked_on_its_own(tmp_path: Path) -> None:
    editor = Editor(tmp_path)
    editor.open("untitled:Untitled-1", "void f() {\n    g()\n}\n")
    assert first_lines(editor.settle()["untitled:Untitled-1"]) == [
        "there is no function called `g` here"
    ]
    request = editor.at("untitled:Untitled-1", "g()")
    assert editor.ask("textDocument/definition", request) is None


def test_a_source_file_outside_src_is_not_part_of_its_project(editor: Editor) -> None:
    (editor.root / "notes.bcon").write_text("void f() {\n    game.round.start(1)\n}\n", "utf-8")
    editor.open("notes.bcon")
    assert first_lines(editor.settle()[editor.uri("notes.bcon")]) == [
        "there is no file `src/game/round.bcon`"
    ]


def test_closing_a_file_takes_its_messages_back(tmp_path: Path) -> None:
    editor = Editor(tmp_path)
    editor.open("untitled:Untitled-1", "void f() {\n    g()\n}\n")
    assert len(editor.settle()["untitled:Untitled-1"]) == 1
    editor.close("untitled:Untitled-1")
    assert editor.settle() == {"untitled:Untitled-1": []}
    assert editor.settle() == {}


def test_closing_the_last_file_of_a_project_takes_all_its_messages_back(editor: Editor) -> None:
    editor.open("src/game/round.bcon", ROUND.replace("void start", "void begin"))
    assert len(editor.settle()[editor.uri("src/main.bcon")]) == 1
    editor.close("src/game/round.bcon")
    assert editor.settle() == {editor.uri("src/main.bcon"): []}


def test_a_closed_file_keeps_its_messages_under_the_address_of_its_path(editor: Editor) -> None:
    """While it was open the editor named it its own way. Both names are one file to the
    editor, so the old name is emptied before the new one is filled."""
    theirs = editor.uri("src/main.bcon").replace("/src/", "/./src/")
    (editor.root / "src/main.bcon").write_text(MAIN.replace("twice(N)", "twise(N)"), "utf-8")
    editor.open(theirs, MAIN.replace("twice(N)", "twise(N)"))
    editor.open("src/game/round.bcon")
    assert len(editor.settle()[theirs]) == 1

    editor.close(theirs)
    sent = [
        (message["params"]["uri"], len(message["params"]["diagnostics"]))
        for message in editor.server.settle()
    ]
    assert sent == [
        (theirs, 0),
        (editor.uri("src/game/round.bcon"), 0),
        (editor.uri("src/main.bcon"), 1),
    ]


def test_what_is_known_of_a_project_is_dropped_when_its_last_file_closes(editor: Editor) -> None:
    editor.open("src/main.bcon")
    assert editor.settle() == {editor.uri("src/main.bcon"): []}
    editor.close("src/main.bcon")
    assert editor.settle() == {}
    request = {
        "textDocument": {"uri": editor.uri("src/main.bcon")},
        "position": position(MAIN, "twice(N)"),
    }
    assert editor.ask("textDocument/definition", request) is None


def test_a_file_that_changes_on_disk_is_read_again(editor: Editor) -> None:
    editor.open("src/main.bcon")
    assert editor.settle() == {editor.uri("src/main.bcon"): []}
    path = editor.root / "src/game/round.bcon"
    path.write_text(ROUND.replace("void start", "void begin"), encoding="utf-8")
    assert editor.settle() == {}  # nobody said so yet
    changes = [{"uri": editor.uri("src/game/round.bcon"), "type": 2}]
    editor.tell("workspace/didChangeWatchedFiles", {"changes": changes})
    assert len(editor.settle()[editor.uri("src/main.bcon")]) == 1


def test_a_project_whose_beacon_toml_goes_away_is_no_project(editor: Editor) -> None:
    editor.open("src/main.bcon")
    editor.settle()
    (editor.root / "beacon.toml").unlink()
    editor.tell("workspace/didChangeWatchedFiles", {"changes": []})
    # On its own, the file cannot reach the other file any more.
    assert first_lines(editor.settle()[editor.uri("src/main.bcon")]) == [
        "there is no file `src/game/round.bcon`",  # the `import`
        "there is no file `src/game/round.bcon`",  # `game.round.number`
    ]


def test_a_new_file_that_is_only_in_the_editor_is_part_of_the_project(editor: Editor) -> None:
    editor.open("src/main.bcon", MAIN.replace("r.start(total)", "extra.more()"))
    assert len(editor.settle()[editor.uri("src/main.bcon")]) == 1
    editor.open("src/extra.bcon", "void more() {\n    /say more\n}\n")
    assert editor.settle() == {editor.uri("src/main.bcon"): [], editor.uri("src/extra.bcon"): []}


# --- go to definition --------------------------------------------------------


def definition(editor: Editor, name: str, needle: str, nth: int = 1, into: int = 0) -> Any:
    return editor.ask("textDocument/definition", editor.at(name, needle, nth, into))


def test_definition_of_a_function_in_the_same_file(editor: Editor) -> None:
    editor.open("src/main.bcon")
    assert definition(editor, "src/main.bcon", "twice(N)") == {
        "uri": editor.uri("src/main.bcon"),
        "range": span(MAIN, "twice"),
    }


def test_definition_at_the_end_of_a_name_counts(editor: Editor) -> None:
    editor.open("src/main.bcon")
    found = definition(editor, "src/main.bcon", "twice(N)", into=len("twice"))
    assert found["range"] == span(MAIN, "twice")


@pytest.mark.parametrize(
    ("needle", "nth", "declared", "declared_nth"),
    [
        ("N)", 1, "N", 1),  # a constant
        ("total = twice", 1, "total", 1),  # a top-level variable
        ("x * 2", 1, "x", 1),  # a parameter
        ("doubled", 2, "doubled", 1),  # a variable of the function
        ("@s.lives", 1, "lives", 1),  # a per-entity value
        ("total}", 1, "total", 1),  # inside a `${...}` of a command
    ],
)
def test_definition_of_each_kind_of_name(
    editor: Editor, needle: str, nth: int, declared: str, declared_nth: int
) -> None:
    editor.open("src/main.bcon")
    found = definition(editor, "src/main.bcon", needle, nth)
    assert found == {
        "uri": editor.uri("src/main.bcon"),
        "range": span(MAIN, declared, declared_nth),
    }


@pytest.mark.parametrize("needle", ["game.round.number", "r.start"])
def test_definition_in_another_file(editor: Editor, needle: str) -> None:
    editor.open("src/main.bcon")
    name = needle.rsplit(".", 1)[1]
    for into in (0, len(needle) - 1):
        assert definition(editor, "src/main.bcon", needle, into=into) == {
            "uri": editor.uri("src/game/round.bcon"),
            "range": span(ROUND, name),
        }


def test_definition_names_an_open_file_as_the_editor_named_it(editor: Editor) -> None:
    """The editor may write a file's address in a way of its own. It gets that one back."""
    theirs = editor.uri("src/game/round.bcon").replace("/src/", "/./src/")
    editor.open("src/main.bcon")
    editor.open(theirs, ROUND)
    assert definition(editor, "src/main.bcon", "r.start")["uri"] == theirs


def test_definition_of_an_import_is_the_file(editor: Editor) -> None:
    editor.open("src/main.bcon")
    start = {"line": 0, "character": 0}
    for needle in ("game.round as r", "r\n"):
        assert definition(editor, "src/main.bcon", needle) == {
            "uri": editor.uri("src/game/round.bcon"),
            "range": {"start": start, "end": start},
        }


@pytest.mark.parametrize("needle", ["const int", "on load", "= 0", "/say", "of $"])
def test_definition_of_what_is_not_a_name(editor: Editor, needle: str) -> None:
    editor.open("src/main.bcon")
    assert definition(editor, "src/main.bcon", needle) is None


def test_definition_in_a_file_that_is_not_open(editor: Editor) -> None:
    request = {
        "textDocument": {"uri": editor.uri("src/main.bcon")},
        "position": {"line": 0, "character": 0},
    }
    assert editor.ask("textDocument/definition", request) is None
    assert editor.ask("textDocument/hover", request) is None
    assert editor.ask("textDocument/completion", request) == []
    editor.open("src/main.bcon")
    request["position"] = {"line": "x"}  # type: ignore[dict-item]
    assert editor.ask("textDocument/definition", request) is None


def test_an_answer_is_about_the_text_as_it_is_now(editor: Editor) -> None:
    """A question that comes straight after a change is answered for the changed text."""
    editor.open("src/main.bcon")
    editor.settle()
    text = "\n\n" + MAIN
    editor.change("src/main.bcon", text)
    assert definition(editor, "src/main.bcon", "twice(N)")["range"] == span(text, "twice")
    assert editor.settle() == {editor.uri("src/main.bcon"): []}  # sent ahead of the answer


# --- what a name is ----------------------------------------------------------


def hover(editor: Editor, name: str, needle: str, nth: int = 1, into: int = 0) -> Any:
    return editor.ask("textDocument/hover", editor.at(name, needle, nth, into))


def shown(result: Any) -> str:
    assert result["contents"]["kind"] == "markdown"
    text: str = result["contents"]["value"]
    return text


@pytest.mark.parametrize(
    ("needle", "nth", "text"),
    [
        ("twice(N)", 1, "```beacon\nint twice(int x)\n```\nA function, declared on line 7."),
        ("N)", 1, "```beacon\nconst int N = 6\n```\nA constant, declared on line 3."),
        ("total = twice", 1, "```beacon\nint total\n```\nA variable, declared on line 4."),
        ("x * 2", 1, "```beacon\nint x\n```\nA parameter, declared on line 7."),
        ("doubled", 2, "```beacon\nint doubled\n```\nA variable, declared on line 8."),
        (
            "@s.lives",
            1,
            "```beacon\nentity int lives tracks deathCount\n```\n"
            "A per-entity value, declared on line 5.",
        ),
        (
            "game.round.number",
            1,
            "```beacon\nint number\n```\nA variable, declared in `src/game/round.bcon`, on line 1.",
        ),
        (
            "r.start",
            1,
            "```beacon\nvoid start(int count)\n```\n"
            "A function, declared in `src/game/round.bcon`, on line 3.",
        ),
    ],
)
def test_hover_on_a_name_that_is_used(editor: Editor, needle: str, nth: int, text: str) -> None:
    editor.open("src/main.bcon")
    assert shown(hover(editor, "src/main.bcon", needle, nth)) == text


def test_hover_marks_the_whole_name(editor: Editor) -> None:
    editor.open("src/main.bcon")
    found = hover(editor, "src/main.bcon", "game.round.number", into=6)
    assert found["range"] == span(MAIN, "game.round.number")


@pytest.mark.parametrize(
    ("needle", "text"),
    [
        ("N = 3", "```beacon\nconst int N = 3 * 2\n```\nA constant."),
        ("total = 0", "```beacon\nint total\n```\nA variable."),
        ("lives tracks", "```beacon\nentity int lives tracks deathCount\n```\nA per-entity value."),
        ("twice(int", "```beacon\nint twice(int x)\n```\nA function."),
        ("x)", "```beacon\nint x\n```\nA parameter."),
        ("doubled =", "```beacon\nint doubled\n```\nA variable."),
    ],
)
def test_hover_on_a_name_where_it_is_declared(editor: Editor, needle: str, text: str) -> None:
    editor.open("src/main.bcon")
    assert shown(hover(editor, "src/main.bcon", needle)) == text


def test_hover_on_a_value_that_tracks_data(editor: Editor) -> None:
    text = MAIN.replace(
        "entity int lives tracks deathCount\n",
        "entity int lives tracks deathCount\nentity float hp tracks data Health for @a\n",
    ).replace("    /say ${total} of ${N}\n", "    /say ${@s.hp}\n")
    editor.open("src/main.bcon", text)
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    declared = "```beacon\nentity float hp tracks data Health for @a\n```\n"
    assert shown(hover(editor, "src/main.bcon", "hp tracks")) == declared + "A per-entity value."
    assert shown(hover(editor, "src/main.bcon", "@s.hp", into=3)) == (
        declared + "A per-entity value, declared on line 6."
    )


def test_hover_on_an_import(editor: Editor) -> None:
    editor.open("src/main.bcon")
    assert shown(hover(editor, "src/main.bcon", "game.round as r")) == (
        "```beacon\nimport game.round\n```\n"
        "The file `src/game/round.bcon`, which this file calls `r`."
    )
    editor.change("src/main.bcon", MAIN.replace(" as r", "").replace("r.start", "round.start"))
    assert shown(hover(editor, "src/main.bcon", "game.round\n")) == (
        "```beacon\nimport game.round\n```\nThe file `src/game/round.bcon`."
    )


def test_hover_on_a_constant_of_a_const_for(editor: Editor) -> None:
    """The body is built once for each value, so no one value is shown for it."""
    text = MAIN.replace(
        "    r.start(total)\n",
        "    const for (int i = 0; i < N; i += 1) {\n"
        "        const int twice_i = i * 2\n"
        "        const int same = N + 1\n"
        "        /say step ${i} ${twice_i} ${same}\n"
        "    }\n",
    )
    editor.open("src/main.bcon", text)
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    assert shown(hover(editor, "src/main.bcon", "i = 0")) == (
        "```beacon\nconst int i\n```\nA constant."
    )
    assert shown(hover(editor, "src/main.bcon", "${i}", into=2)) == (
        "```beacon\nconst int i\n```\nA constant, declared on line 15."
    )
    assert shown(hover(editor, "src/main.bcon", "${twice_i}", into=2)) == (
        "```beacon\nconst int twice_i = i * 2\n```\nA constant, declared on line 16."
    )
    assert shown(hover(editor, "src/main.bcon", "${same}", into=2)) == (
        "```beacon\nconst int same = 7\n```\nA constant, declared on line 17."
    )
    found = definition(editor, "src/main.bcon", "${i}", into=2)
    assert found["range"]["start"] == position(text, "i = 0")


def test_hover_on_a_name_that_is_part_of_beacon(editor: Editor) -> None:
    """Nothing declares it, so no line is named and there is nowhere to jump to."""
    text = VECTORS.replace(
        "CURSOR", "speed = sin(home_y) + floor(@s.yaw)\n    @s.position.y = 70.5"
    )
    editor.open("src/main.bcon", text)
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    assert shown(hover(editor, "src/main.bcon", "sin(")) == (
        "```beacon\nfloat sin(float degrees)\n```\nA function that is part of Beacon."
    )
    assert shown(hover(editor, "src/main.bcon", "floor(")) == (
        "```beacon\nint floor(float x)\n```\nA function that is part of Beacon."
    )
    assert shown(hover(editor, "src/main.bcon", "@s.position\n")) == (
        "```beacon\nvec3 position\n```\nA value that every entity has."
    )
    found = hover(editor, "src/main.bcon", "@s.position.y", into=12)
    assert shown(found) == "```beacon\nvec3 position\n```\nA value that every entity has."
    assert found["range"] == span(text, "@s.position.y")
    # A per-entity value that the file declares under such a name is the one meant.
    assert shown(hover(editor, "src/main.bcon", "@s.yaw")) == (
        "```beacon\nentity float yaw\n```\nA per-entity value, declared on line 5."
    )
    assert definition(editor, "src/main.bcon", "sin(") is None
    assert definition(editor, "src/main.bcon", "@s.position.y") is None


def test_hover_on_a_function_of_the_file_with_the_name_of_one_of_beacon(editor: Editor) -> None:
    text = VECTORS.replace("CURSOR", "speed = abs(home_y)") + (
        "\nfloat abs(float x) {\n    return x\n}\n"
    )
    editor.open("src/main.bcon", text)
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    assert shown(hover(editor, "src/main.bcon", "abs(home_y)")) == (
        "```beacon\nfloat abs(float x)\n```\nA function, declared on line 13."
    )


@pytest.mark.parametrize("needle", ["const int", "on load", "= 0", "/say", "of $"])
def test_hover_on_what_is_not_a_name(editor: Editor, needle: str) -> None:
    editor.open("src/main.bcon")
    assert hover(editor, "src/main.bcon", needle) is None


# --- completion --------------------------------------------------------------

COMPLETE = """\
import game.round as r

const int N = 3
int total = 0
entity int lives

int twice(int x) {
    int doubled = x * 2
    if (doubled > 4) {
        int inner = 1
        total = inner
    }
    for (int i = 0; i < 3; i += 1) {
        total += i
    }
    CURSOR
    int later = 0
    return doubled
}

void other(int y) {
    total = y
}
"""


VECTORS = """\
vec3 home = vec3(0.0, 64.0, 0.0)
const vec3 UP = vec3(0.0, 1.0, 0.0)
float speed = 0.0
entity vec3 push
entity float yaw

void move(vec3 by, float home_y) {
    vec3 here = @s.position
    float push = 1.0
    CURSOR
}
"""


def offered(editor: Editor, text: str, back: int = 0, source: str = COMPLETE) -> list[str]:
    """What is offered in `COMPLETE` with some text in place of `CURSOR`.

    The cursor is at the end of that text, or `back` characters before it.
    """
    written = source.replace("CURSOR", text)
    if "src/main.bcon" in editor.texts:
        editor.change("src/main.bcon", written)
    else:
        editor.open("src/main.bcon", written)
    offset = source.index("CURSOR") + len(text) - back
    place = {
        "textDocument": {"uri": editor.uri("src/main.bcon")},
        "position": {
            "line": written.count("\n", 0, offset),
            "character": offset - (written.rfind("\n", 0, offset) + 1),
        },
    }
    return [item["label"] for item in editor.ask("textDocument/completion", place)]


def test_completion_offers_what_can_be_named_at_the_place(editor: Editor) -> None:
    labels = offered(editor, "tot")
    # Nearest first: the function's own names, then the file's, then other
    # files, then the functions that are part of Beacon, then words.
    assert labels[:9] == ["doubled", "x", "N", "total", "twice", "other", "r", "game", "main"]
    built_in = ["floor", "round", "ceil", "abs", "min", "max", "clamp", "lerp"]
    built_in += ["sqrt", "sin", "cos", "atan2", "random", "dot", "cross", "length", "normalize"]
    assert labels[9:26] == built_in
    assert labels[26:] == sorted(labels[26:])
    words = {"if", "while", "const", "int", "float", "vec3", "return", "as", "at", "entity"}
    assert words <= set(labels[26:])
    assert "recursive" not in labels


def test_completion_says_what_a_function_of_beacon_takes(editor: Editor) -> None:
    offered(editor, "tot")
    request = editor.at("src/main.bcon", "    tot\n", into=7)
    items = editor.ask("textDocument/completion", request)
    [item] = [item for item in items if item["label"] == "round"]
    assert (item["kind"], item["detail"]) == (3, "int round(float x)")


def test_completion_leaves_out_what_cannot_be_named_there(editor: Editor) -> None:
    labels = offered(editor, "tot")
    assert "inner" not in labels  # its block has ended
    assert "i" not in labels  # the loop has ended
    assert "later" not in labels  # declared further down
    assert "y" not in labels  # a parameter of another function
    assert "lives" not in labels  # a per-entity value needs a selector


def test_completion_inside_a_block_and_a_loop(editor: Editor) -> None:
    offered(editor, "tot")
    in_block = editor.labels("src/main.bcon", "total = inner", into=len("total = "))
    assert in_block[:3] == ["inner", "doubled", "x"]
    in_loop = editor.labels("src/main.bcon", "total += i", into=len("total += "))
    assert in_loop[:3] == ["i", "doubled", "x"]
    assert "i" in editor.labels("src/main.bcon", "i < 3")
    # Where a variable is being declared, it is not there yet.
    assert "inner" not in editor.labels("src/main.bcon", "inner = 1")
    assert "i" not in editor.labels("src/main.bcon", "int i = 0")


def test_completion_in_another_function(editor: Editor) -> None:
    offered(editor, "tot")
    labels = editor.labels("src/main.bcon", "total = y", into=len("total = "))
    assert labels[:2] == ["y", "N"]
    assert "x" not in labels and "doubled" not in labels


def test_completion_in_a_block_that_is_not_closed_yet(editor: Editor) -> None:
    """The usual state of the function someone is typing."""
    text = COMPLETE.replace("CURSOR", "total = 1") + "\nvoid third(int z) {\n    int w = 1\n    "
    editor.open("src/main.bcon", text)
    place = {
        "textDocument": {"uri": editor.uri("src/main.bcon")},
        "position": {"line": text.count("\n"), "character": 4},
    }
    labels = [item["label"] for item in editor.ask("textDocument/completion", place)]
    assert labels[:3] == ["w", "z", "N"]
    assert "y" not in labels


def test_completion_names_each_thing_with_its_declaration(editor: Editor) -> None:
    offered(editor, "tot")
    request = editor.at("src/main.bcon", "    tot\n", into=7)
    found = {
        item["label"]: (item["kind"], item.get("detail"))
        for item in editor.ask("textDocument/completion", request)
    }
    assert found["doubled"] == (6, "int doubled")
    assert found["x"] == (6, "int x")
    assert found["N"] == (21, "const int N = 3")
    assert found["total"] == (6, "int total")
    assert found["twice"] == (3, "int twice(int x)")
    assert found["r"] == (9, "src/game/round.bcon")
    assert found["game"] == (9, "src/game")
    assert found["main"] == (9, "src/main")
    assert found["while"] == (14, None)


def test_completion_after_a_path(editor: Editor) -> None:
    assert offered(editor, "total = game.") == ["round"]
    assert offered(editor, "total = game.round.") == ["number", "start"]
    assert offered(editor, "total = game.round.nu") == ["number", "start"]
    assert offered(editor, "r.") == ["number", "start"]
    assert offered(editor, "nowhere.") == []


def test_completion_after_a_selector(editor: Editor) -> None:
    # The values the file declares, then what every entity has.
    after = ["lives", "position", "yaw", "pitch", "direction", "scale", "translation"]
    after += ["r", "game", "main"]
    assert offered(editor, "@s.") == after
    assert offered(editor, "@e[tag=a,limit=1].li") == after
    assert offered(editor, "@s.main.") == ["lives"]
    assert offered(editor, "@s.game.round.") == []


def test_completion_says_what_every_entity_has(editor: Editor) -> None:
    offered(editor, "@s.", source=VECTORS)
    place = {
        "textDocument": {"uri": editor.uri("src/main.bcon")},
        "position": {"line": 9, "character": 7},
    }
    found = {
        item["label"]: (item["kind"], item.get("detail"))
        for item in editor.ask("textDocument/completion", place)
    }
    assert found["position"] == (5, "vec3 position")
    assert found["pitch"] == (5, "float pitch")
    assert found["direction"] == (5, "vec3 direction")
    assert found["scale"] == (5, "vec3 scale")
    assert found["translation"] == (5, "vec3 translation")
    # A value the file declares under one of those names is the one that is meant.
    assert found["yaw"] == (5, "entity float yaw")
    every = ["position", "pitch", "direction", "scale", "translation"]
    assert list(found) == ["push", "yaw", *every, "game", "main"]


def test_completion_after_a_vector_offers_its_parts(editor: Editor) -> None:
    parts = ["x", "y", "z"]
    for name in ("home.", "UP.", "by.", "here.", "here.x", "main.home."):
        assert offered(editor, f"speed = {name}", source=VECTORS) == parts, name
    for name in ("@s.push.", "@s.position.", "@s.direction.y", "@s.main.push."):
        assert offered(editor, f"speed = {name}", source=VECTORS) == parts, name
    # A `float` has no parts, and neither has a value that hides a vector.
    for name in ("speed.", "home_y.", "push.", "@s.yaw.", "@s.pitch.", "@s.speed."):
        assert offered(editor, f"speed = {name}", source=VECTORS) == [], name

    offered(editor, "speed = home.", source=VECTORS)
    place = {
        "textDocument": {"uri": editor.uri("src/main.bcon")},
        "position": {"line": 9, "character": 17},
    }
    found = editor.ask("textDocument/completion", place)
    assert found[0] == {"label": "x", "kind": 5, "detail": "float x"}


def test_completion_of_names_in_a_command_is_only_inside_an_insertion(editor: Editor) -> None:
    assert offered(editor, "/say hello tot") == []
    assert offered(editor, "/say hello \\\n        tot") == []
    assert "total" in offered(editor, "/say ${tot} left", back=len("} left"))
    assert offered(editor, "/say ${total} left") == []
    assert "total" in offered(editor, "/say a \\\n        ${tot")
    assert offered(editor, "/say ${total} \\\n        left") == []


# --- completion in a raw command ----------------------------------------------


def items(editor: Editor, text: str, back: int = 0, trigger: str | None = None) -> list[Message]:
    """What is offered in `COMPLETE` with some text in place of `CURSOR`, as the server sends it.

    The cursor is at the end of that text, or `back` characters before it.
    With `trigger`, the editor asks because that character was typed.
    """
    written = COMPLETE.replace("CURSOR", text)
    if "src/main.bcon" in editor.texts:
        editor.change("src/main.bcon", written)
    else:
        editor.open("src/main.bcon", written)
    offset = COMPLETE.index("CURSOR") + len(text) - back
    place: Message = {
        "textDocument": {"uri": editor.uri("src/main.bcon")},
        "position": {
            "line": written.count("\n", 0, offset),
            "character": offset - (written.rfind("\n", 0, offset) + 1),
        },
    }
    if trigger is not None:
        place["context"] = {"triggerKind": 2, "triggerCharacter": trigger}
    found: list[Message] = editor.ask("textDocument/completion", place)
    return found


def edits(editor: Editor, text: str, back: int = 0) -> list[tuple[str, int, int]]:
    """Each thing offered in a command: its text, and the columns on the line it goes between."""
    found: list[tuple[str, int, int]] = []
    for item in items(editor, text, back):
        edit = item["textEdit"]
        assert edit["range"]["start"]["line"] == edit["range"]["end"]["line"]
        assert edit["newText"] == item["label"]
        found.append(
            (item["label"], edit["range"]["start"]["character"], edit["range"]["end"]["character"])
        )
    return found


def test_completion_in_a_command_offers_the_commands_of_the_version(editor: Editor) -> None:
    labels = offered(editor, "/")
    assert len(labels) == 83
    assert labels == sorted(labels)
    assert {"say", "scoreboard", "execute", "tellraw"} <= set(labels)
    assert offered(editor, "/sc") == ["schedule", "scoreboard"]
    assert offered(editor, "/scoreboard ") == ["objectives", "players"]
    assert offered(editor, "/scoreboard players s") == ["set"]
    assert offered(editor, "/execute as @a at @s run gamemode s") == ["spectator", "survival"]


def test_completion_in_a_command_takes_the_place_of_what_is_typed(editor: Editor) -> None:
    # The line is indented by four spaces, and the slash is at column 4.
    assert edits(editor, "/sc") == [("schedule", 5, 7), ("scoreboard", 5, 7)]
    assert edits(editor, "/scoreboard ") == [("objectives", 16, 16), ("players", 16, 16)]
    assert edits(editor, "/kill @e[type=zombie, so") == [("sort=", 26, 28)]
    assert edits(editor, "/kill @") == [
        ("@a", 10, 11),
        ("@e", 10, 11),
        ("@n", 10, 11),
        ("@p", 10, 11),
        ("@r", 10, 11),
        ("@s", 10, 11),
    ]
    # Only what is before the cursor is replaced.
    assert edits(editor, "/scoreboard players", back=len("ayers")) == [("players", 16, 18)]


def test_completion_in_a_command_says_what_kind_of_thing_each_is(editor: Editor) -> None:
    def first(text: str) -> tuple[int, str | None]:
        item = items(editor, text)[0]
        return item["kind"], item.get("detail")

    assert first("/sa") == (14, None)
    assert first("/scoreboard pl") == (14, None)
    assert first("/gamemode c") == (12, None)
    assert first("/kill @s") == (12, "the entity that runs the command")
    assert first("/kill @e[lim") == (5, None)
    assert first("/setblock ") == (12, "the place the command runs at")
    assert first("/function demo:main/tw") == (3, "int twice(int x)")


def test_completion_in_a_command_on_a_continued_line(editor: Editor) -> None:
    assert offered(editor, "/execute as @a \\\n        run sa") == [
        "save-all",
        "save-off",
        "save-on",
        "say",
    ]
    assert edits(editor, "/scoreboard \\\n        pl") == [("players", 8, 10)]
    # The space before the backslash is the one between the two words.
    assert offered(editor, "/scoreboard \\\n        ") == ["objectives", "players"]
    assert offered(editor, "/scoreboard\\\n        ") == []
    # A word that is cut in two by the end of a line is not completed.
    assert offered(editor, "/scoreboard pl\\\n        ay") == []


def test_completion_in_a_command_reads_an_insertion_as_a_value(editor: Editor) -> None:
    assert offered(editor, "/execute if score @s a matches ${total} ru") == ["run"]
    assert offered(editor, "/kill @e[tag=t_${total},so") == ["sort="]
    # After the insertion, on the same word: what is typed of it is not one stretch.
    assert offered(editor, "/gamemode ${total}s") == []
    assert offered(editor, "/tellraw @a \\${total} ") == []
    # Inside the insertion it is Beacon's names that are offered, as before.
    assert "total" in offered(editor, "/gamemode ${tot")


def test_completion_in_a_command_offers_the_functions_of_the_project(editor: Editor) -> None:
    # File by file, in the order of their paths.
    assert offered(editor, "/function ") == [
        "demo:game/round/start",
        "demo:main/twice",
        "demo:main/other",
    ]
    assert offered(editor, "/schedule function demo:game/") == ["demo:game/round/start"]
    found = {item["label"]: item for item in items(editor, "/function demo:g")}
    assert found["demo:game/round/start"]["detail"] == "void start(int count)"
    assert found["demo:game/round/start"]["kind"] == 3


def test_completion_in_a_command_knows_the_commands_of_mods(editor: Editor) -> None:
    assert offered(editor, "/pow") == []
    editor.open("beacon.toml", TOML + 'mod_commands = ["power", "origin"]\n')
    (item,) = items(editor, "/pow")
    assert (item["label"], item["kind"], item["detail"]) == (
        "power",
        14,
        "a command of a mod, from `mod_commands`",
    )
    assert offered(editor, "/execute as @a run o") == ["op", "origin"]
    # What follows the command of a mod is not known.
    assert offered(editor, "/power ") == []
    assert offered(editor, "/power grant @s ") == []


def test_completion_in_a_command_knows_the_commands_of_a_module(editor: Editor) -> None:
    editor.open("beacon.toml", TOML + 'modules = ["origins"]\n')
    (item,) = items(editor, "/pow")
    assert (item["label"], item["detail"]) == ("power", "a command of the Origins mod")
    assert offered(editor, "/res") == ["resource"]


def test_a_power_is_checked_in_the_editor(editor: Editor) -> None:
    text = 'json powers p { "type": "origins:cooldown" }\n'
    editor.open("beacon.toml", TOML + 'modules = ["origins"]\n')
    editor.open("src/main.bcon", text)
    assert first_lines(editor.settle()[editor.uri("src/main.bcon")]) == [
        "an `origins:cooldown` power needs `cooldown`"
    ]


POWER = """\
power smoke {
    name "Smoke"
    on tick every 20 {
        int puffs = 3
        CURSOR
    }
}
"""


def test_hover_on_a_power_and_completion_inside_its_on_block(editor: Editor) -> None:
    editor.open("beacon.toml", TOML + 'modules = ["origins"]\n')
    assert "puffs" in offered(editor, "pu", source=POWER)
    editor.change("src/main.bcon", POWER.replace("CURSOR", "/say ${puffs}"))
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    assert shown(hover(editor, "src/main.bcon", "smoke")) == "```beacon\npower smoke\n```\nA power."


ORIGIN = """\
power smoke {
    json eyes { "type": "origins:night_vision" }
}

origin fox {
    powers smoke, smoke.eyes, origins:no_shield
    choosable in extra
}

layer extra {
    origins fox
}
"""


def test_hover_on_an_origin_a_layer_and_the_names_in_their_lines(editor: Editor) -> None:
    editor.open("beacon.toml", TOML + 'modules = ["origins"]\n')
    editor.open("src/main.bcon", ORIGIN)
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    assert shown(hover(editor, "src/main.bcon", "fox")) == "```beacon\norigin fox\n```\nAn origin."
    assert shown(hover(editor, "src/main.bcon", "extra {")) == (
        "```beacon\nlayer extra\n```\nA layer."
    )
    assert shown(hover(editor, "src/main.bcon", "smoke,")) == (
        "```beacon\npower smoke\n```\nA power, declared on line 1."
    )
    assert shown(hover(editor, "src/main.bcon", "smoke.eyes")) == (
        "```beacon\npower smoke.eyes\n```\nA sub-power, declared on line 1."
    )
    assert shown(hover(editor, "src/main.bcon", "extra\n")) == (
        "```beacon\nlayer extra\n```\nA layer, declared on line 10."
    )
    assert shown(hover(editor, "src/main.bcon", "fox\n}")) == (
        "```beacon\norigin fox\n```\nAn origin, declared on line 5."
    )


RESOURCES = """\
resource mana 0..100 = 100 shown

power smoke {
    toggle lit   key secondary
}

origin fox {
    powers mana, smoke
}

void cast() {
    @s.mana -= 10
    @s.lit = false
}
"""


def test_hover_on_a_resource_and_a_toggle(editor: Editor) -> None:
    editor.open("beacon.toml", TOML + 'modules = ["origins"]\n')
    editor.open("src/main.bcon", RESOURCES)
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    line = "```beacon\nresource mana 0..100 = 100 shown\n```\nA resource"
    assert shown(hover(editor, "src/main.bcon", "mana 0")) == f"{line}."
    assert shown(hover(editor, "src/main.bcon", "mana,")) == f"{line}, declared on line 1."
    assert shown(hover(editor, "src/main.bcon", "@s.mana")) == f"{line}, declared on line 1."
    # The line is shown with one space between its words.
    assert shown(hover(editor, "src/main.bcon", "@s.lit")) == (
        "```beacon\ntoggle lit key secondary\n```\nA toggle, declared on line 4."
    )


def test_hover_on_a_condition_of_a_when(editor: Editor) -> None:
    editor.open("beacon.toml", TOML + 'modules = ["origins"]\n')
    editor.open(
        "src/main.bcon",
        "int count = 0\n\npower smoke {\n"
        "    on tick when (sneaking && health < 6 && count < 3) {\n        /say hi\n    }\n}\n",
    )
    assert editor.settle()[editor.uri("src/main.bcon")] == []
    assert shown(hover(editor, "src/main.bcon", "sneaking")) == (
        "```beacon\nsneaking\n```\nA condition of Origins."
    )
    assert shown(hover(editor, "src/main.bcon", "health")) == (
        "```beacon\nhealth\n```\nA condition of Origins."
    )
    # A part that Origins cannot test is checked as Beacon code.
    assert shown(hover(editor, "src/main.bcon", "count <")) == (
        "```beacon\nint count\n```\nA variable, declared on line 1."
    )


def test_completion_in_a_command_is_for_the_version_the_project_names(
    editor: Editor, another_version: str
) -> None:
    """The made-up version has one command, `hello`, with `world` after it, and only `@s`."""
    editor.open("beacon.toml", TOML + f'target = "{another_version}"\n')
    assert offered(editor, "/") == ["hello"]
    assert offered(editor, "/hello ") == ["world"]
    assert offered(editor, "/sc") == []
    editor.change("beacon.toml", TOML)
    assert offered(editor, "/sc") == ["schedule", "scoreboard"]


def test_a_character_that_only_matters_in_a_command_asks_nothing_elsewhere(
    editor: Editor,
) -> None:
    for trigger in (" ", "@", "[", ",", "="):
        assert items(editor, f"total = 1{trigger}", trigger=trigger) == []
        assert items(editor, "/say ${total" + trigger, trigger=trigger) == []
    assert [item["label"] for item in items(editor, "/scoreboard ", trigger=" ")] == [
        "objectives",
        "players",
    ]
    assert len(items(editor, "/kill @", trigger="@")) == 6
    assert len(items(editor, "/kill @e[", trigger="[")) == 21
    assert len(items(editor, "/kill @e[tag=a,", trigger=",")) == 21
    assert len(items(editor, "/kill @e[sort=", trigger="=")) == 4
    # A dot asks everywhere, as it did.
    assert [item["label"] for item in items(editor, "r.", trigger=".")] == ["number", "start"]


def test_a_space_outside_a_command_does_not_make_the_server_check(editor: Editor) -> None:
    items(editor, "total = 1")
    editor.settle()
    written = COMPLETE.replace("CURSOR", "total = twice( ")
    editor.change("src/main.bcon", written)
    place = editor.at("src/main.bcon", "twice( ", into=len("twice( "))
    place["context"] = {"triggerKind": 2, "triggerCharacter": " "}
    assert editor.ask("textDocument/completion", place) == []
    # Nothing was sent ahead of the answer: the mistake is reported once the editor is quiet.
    assert first_lines(editor.settle()[editor.uri("src/main.bcon")]) != []


def test_completion_in_a_command_of_a_file_on_its_own(tmp_path: Path) -> None:
    editor = Editor(tmp_path)
    editor.open("untitled:Untitled-1", "void f() {\n    /scoreboard \n    /function \n}\n")
    place: Message = {
        "textDocument": {"uri": "untitled:Untitled-1"},
        "position": {"line": 1, "character": 16},
    }
    labels = [item["label"] for item in editor.ask("textDocument/completion", place)]
    assert labels == ["objectives", "players"]
    # It is in no project, so its functions have no names in the game yet.
    place["position"] = {"line": 2, "character": 14}
    assert editor.ask("textDocument/completion", place) == []


def test_completion_before_the_slash_of_a_command_offers_nothing(editor: Editor) -> None:
    assert offered(editor, "/say hi", back=len("/say hi")) == []


def test_completion_in_a_comment_offers_nothing(editor: Editor) -> None:
    assert offered(editor, "# tot") == []


def test_completion_at_the_top_of_a_file(editor: Editor) -> None:
    offered(editor, "tot")
    labels = editor.labels("src/main.bcon", "import", into=0)
    assert labels[:4] == ["N", "total", "twice", "other"]
    assert "doubled" not in labels and "x" not in labels


def test_completion_in_a_file_with_a_mistake_still_offers_names(editor: Editor) -> None:
    labels = offered(editor, "total = twice(")
    assert labels[:5] == ["doubled", "x", "N", "total", "twice"]


def test_completion_in_a_file_on_its_own(tmp_path: Path) -> None:
    editor = Editor(tmp_path)
    editor.open("untitled:Untitled-1", "int total = 0\n\nvoid f(int a) {\n    \n}\n")
    place = {
        "textDocument": {"uri": "untitled:Untitled-1"},
        "position": {"line": 3, "character": 4},
    }
    labels = [item["label"] for item in editor.ask("textDocument/completion", place)]
    assert labels[:4] == ["a", "total", "f", "main"]


# --- the real command --------------------------------------------------------


class Process:
    """`beaconmc lsp`, started as an editor starts it."""

    def __init__(self) -> None:
        self._process = subprocess.Popen(
            [sys.executable, "-m", "beaconmc", "lsp"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert self._process.stdin is not None
        assert self._process.stdout is not None
        assert self._process.stderr is not None
        self._stdin = self._process.stdin
        self._stdout = self._process.stdout
        self._stderr = self._process.stderr

    def send(self, message: Message) -> None:
        body = json.dumps(message).encode("utf-8")
        self._stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self._stdin.flush()

    def read(self) -> Message:
        message = read_message(self._stdout)
        assert message is not None
        return message

    def end(self, *, hang_up: bool = False) -> tuple[int, str]:
        """Wait for the process to end. The result is its exit code and what it logged."""
        if hang_up:
            self._stdin.close()
        try:
            code = self._process.wait(timeout=30)
        finally:
            self._process.kill()
        logged = self._stderr.read().decode("utf-8", errors="replace")
        for stream in (self._stdin, self._stdout, self._stderr):
            stream.close()
        return code, logged


def test_the_command_serves_an_editor(tmp_path: Path) -> None:
    root = write_project(tmp_path, FILES)
    uri = uri_of(root / "src/main.bcon")
    text = MAIN.replace("twice(N)", "twise(N)")
    process = Process()
    process.send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert process.read()["result"]["serverInfo"] == {"name": "beaconmc", "version": __version__}
    process.send({"jsonrpc": "2.0", "method": "initialized", "params": {}})
    document = {"uri": uri, "languageId": "beacon", "version": 1, "text": text}
    process.send(
        {"jsonrpc": "2.0", "method": "textDocument/didOpen", "params": {"textDocument": document}}
    )
    published = process.read()
    assert published["method"] == "textDocument/publishDiagnostics"
    assert published["params"]["uri"] == uri
    assert first_lines(published["params"]["diagnostics"]) == [
        "there is no function called `twise` here"
    ]
    request = {"textDocument": {"uri": uri}, "position": position(text, "N)")}
    process.send({"jsonrpc": "2.0", "id": 2, "method": "textDocument/hover", "params": request})
    assert "const int N = 6" in process.read()["result"]["contents"]["value"]
    process.send({"jsonrpc": "2.0", "id": 3, "method": "shutdown"})
    assert process.read() == {"jsonrpc": "2.0", "id": 3, "result": None}
    process.send({"jsonrpc": "2.0", "method": "exit"})
    assert process.end() == (0, "")


def test_the_command_ends_with_1_when_the_editor_just_goes_away() -> None:
    process = Process()
    process.send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    process.read()
    assert process.end(hang_up=True) == (1, "")


def test_the_command_ends_with_1_on_exit_without_shutdown() -> None:
    process = Process()
    process.send({"jsonrpc": "2.0", "method": "exit"})
    assert process.end() == (1, "")
