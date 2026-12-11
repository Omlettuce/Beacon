"""The wire format of the language server: messages, the loop, places and file names."""

import io
import json
import os
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from beaconmc.lsp import (
    INTERNAL_ERROR,
    UTF16,
    UTF32,
    Message,
    ProtocolError,
    answer,
    choose_encoding,
    get,
    notification,
    path_of,
    read_message,
    refusal,
    serve,
    to_offset,
    to_position,
    to_range,
    units,
    uri_of,
    write_message,
)
from beaconmc.source import SourceFile


def framed(*messages: object) -> bytes:
    """Messages as an editor sends them."""
    sent = b""
    for message in messages:
        body = json.dumps(message).encode("utf-8")
        sent += b"Content-Length: %d\r\n\r\n" % len(body) + body
    return sent


def unframed(data: bytes) -> list[Message]:
    """The messages in what the server wrote."""
    stream = io.BytesIO(data)
    found: list[Message] = []
    while (message := read_message(stream)) is not None:
        found.append(message)
    return found


# --- reading -----------------------------------------------------------------


def test_a_message_is_read() -> None:
    stream = io.BytesIO(framed({"jsonrpc": "2.0", "id": 1, "method": "shutdown"}))
    assert read_message(stream) == {"jsonrpc": "2.0", "id": 1, "method": "shutdown"}
    assert read_message(stream) is None


def test_messages_are_read_one_after_the_other() -> None:
    stream = io.BytesIO(framed({"id": 1}, {"id": 2}, {"id": 3}))
    assert [read_message(stream) for _ in range(4)] == [{"id": 1}, {"id": 2}, {"id": 3}, None]


def test_other_headers_and_other_capitals_are_fine() -> None:
    body = b'{"id":7}'
    data = (
        b"Content-Type: application/vscode-jsonrpc; charset=utf-8\r\n"
        b"content-length: %d\r\n\r\n" % len(body)
    ) + body
    assert read_message(io.BytesIO(data)) == {"id": 7}


def test_the_length_counts_bytes_not_characters() -> None:
    message = {"text": "héllo ✓ 😀"}
    assert read_message(io.BytesIO(framed(message))) == message


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"Content-Length: 10\r\n",
        b"Content-Length: 10\r\n\r\n{",
        b'Content-Length: 9\r\n\r\n{"id":1',
    ],
)
def test_a_stream_that_ends_early_gives_no_message(data: bytes) -> None:
    assert read_message(io.BytesIO(data)) is None


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b'\r\n{"id":1}', "a message came without a Content-Length header"),
        (b"Content-Type: x\r\n\r\n{}", "a message came without a Content-Length header"),
        (
            b"Content-Length: ten\r\n\r\n{}",
            "the Content-Length header is not a number: ' ten\\r\\n'",
        ),
        (b"Content-Length: -1\r\n\r\n", "a message came without a Content-Length header"),
        (b"Content-Length: 5\r\n\r\n{oops", "a message is not JSON: "),
        (b"Content-Length: 2\r\n\r\n\xff\xfe", "a message is not JSON: "),
        (b"Content-Length: 2\r\n\r\n[]", "a message is not a JSON object"),
    ],
)
def test_what_is_not_a_message(data: bytes, message: str) -> None:
    with pytest.raises(ProtocolError) as raised:
        read_message(io.BytesIO(data))
    assert str(raised.value).startswith(message)


# --- writing -----------------------------------------------------------------


def test_a_message_is_written_with_its_length_in_bytes() -> None:
    stream = io.BytesIO()
    write_message(stream, {"jsonrpc": "2.0", "id": 1, "result": "é"})
    body = '{"jsonrpc":"2.0","id":1,"result":"é"}'.encode()
    assert stream.getvalue() == b"Content-Length: %d\r\n\r\n" % len(body) + body
    assert len(body) == len('{"jsonrpc":"2.0","id":1,"result":"e"}') + 1


def test_what_is_written_can_be_read() -> None:
    stream = io.BytesIO()
    messages = [answer(1, {"a": [1, 2]}), refusal(2, -32601, "no"), notification("x/y", None)]
    for message in messages:
        write_message(stream, message)
    assert unframed(stream.getvalue()) == messages


def test_the_three_kinds_of_message() -> None:
    assert answer(3, None) == {"jsonrpc": "2.0", "id": 3, "result": None}
    assert refusal("a", -32601, "unknown") == {
        "jsonrpc": "2.0",
        "id": "a",
        "error": {"code": -32601, "message": "unknown"},
    }
    assert notification("exit", {}) == {"jsonrpc": "2.0", "method": "exit", "params": {}}


def test_get_follows_keys_and_gives_none_where_one_is_missing() -> None:
    message = {"params": {"textDocument": {"uri": "file:///a"}, "list": [1]}}
    assert get(message, "params", "textDocument", "uri") == "file:///a"
    assert get(message, "params", "position", "line") is None
    assert get(message, "params", "list", "first") is None
    assert get(None, "params") is None
    assert get(message) is message


# --- the loop ----------------------------------------------------------------


class Recorder:
    """A server that writes down what the loop does with it."""

    def __init__(self) -> None:
        self.exit_code: int | None = None
        self.seen: list[str] = []
        self.settled = threading.Event()
        self.slow: set[str] = set()
        self.broken: set[str] = set()

    def handle(self, message: Message) -> list[Message]:
        method = str(message.get("method"))
        self.seen.append(method)
        if method in self.slow:
            time.sleep(0.3)
        if method in self.broken:
            raise RuntimeError("a mistake in the server")
        if method == "exit":
            self.exit_code = 0
            return []
        return [answer(message["id"], method)] if "id" in message else []

    def settle(self) -> list[Message]:
        self.seen.append("settle")
        self.settled.set()
        if "settle" in self.broken:
            raise RuntimeError("a mistake while checking")
        return [notification("settled", None)]


class Pipes:
    """An editor's end of two pipes, with the loop running on a thread of its own."""

    def __init__(self, handler: Recorder) -> None:
        to_server, self._send = os.pipe()
        self._receive, from_server = os.pipe()
        self.handler = handler
        self.logged: list[str] = []
        self.code: int | None = None
        self._reader = os.fdopen(to_server, "rb")
        self._writer = os.fdopen(from_server, "wb")
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        self.code = serve(self.handler, self._reader, self._writer, self.logged.append)
        self._writer.close()

    def send(self, *messages: object) -> None:
        self.send_bytes(framed(*messages))

    def send_bytes(self, data: bytes) -> None:
        os.write(self._send, data)

    def hang_up(self) -> None:
        os.close(self._send)

    def finish(self) -> list[Message]:
        """Wait for the loop to end. The result is everything it sent."""
        self._thread.join(timeout=10)
        assert not self._thread.is_alive(), "the loop did not end"
        with os.fdopen(self._receive, "rb") as received:
            return unframed(received.read())


def request(number: int, method: str) -> Message:
    return {"jsonrpc": "2.0", "id": number, "method": method}


def test_the_loop_answers_and_ends_with_the_servers_exit_code() -> None:
    pipes = Pipes(Recorder())
    pipes.send(request(1, "first"))
    assert pipes.handler.settled.wait(timeout=10)
    pipes.send({"jsonrpc": "2.0", "method": "exit"})
    sent = pipes.finish()
    assert pipes.code == 0
    assert sent == [answer(1, "first"), notification("settled", None)]
    assert pipes.handler.seen == ["first", "settle", "exit"]
    pipes.hang_up()


def test_the_work_is_put_off_while_messages_are_waiting() -> None:
    """Three changes that arrive together are checked once, after the last."""
    handler = Recorder()
    handler.slow = {"change-1", "change-2"}
    pipes = Pipes(handler)
    pipes.send(
        {"jsonrpc": "2.0", "method": "change-1"},
        {"jsonrpc": "2.0", "method": "change-2"},
        {"jsonrpc": "2.0", "method": "change-3"},
    )
    assert handler.settled.wait(timeout=10)
    pipes.send({"jsonrpc": "2.0", "method": "exit"})
    pipes.finish()
    assert handler.seen == ["change-1", "change-2", "change-3", "settle", "exit"]
    pipes.hang_up()


def test_a_stream_that_ends_without_exit_ends_the_loop_with_1() -> None:
    pipes = Pipes(Recorder())
    pipes.send(request(1, "first"))
    assert pipes.handler.settled.wait(timeout=10)
    pipes.hang_up()
    assert pipes.finish()[0] == answer(1, "first")
    assert pipes.code == 1


def test_what_is_not_a_message_ends_the_loop_and_is_logged() -> None:
    pipes = Pipes(Recorder())
    pipes.send_bytes(b"hello\r\n\r\n")
    assert pipes.finish() == []
    assert pipes.code == 1
    assert pipes.logged == ["beaconmc lsp: a message came without a Content-Length header"]
    pipes.hang_up()


def test_a_mistake_in_the_server_is_answered_and_the_loop_goes_on() -> None:
    handler = Recorder()
    handler.broken = {"bad", "bad-note"}
    pipes = Pipes(handler)
    pipes.send(request(1, "bad"), {"jsonrpc": "2.0", "method": "bad-note"}, request(2, "good"))
    pipes.send({"jsonrpc": "2.0", "method": "exit"})
    sent = [message for message in pipes.finish() if "id" in message]
    assert sent == [
        refusal(1, INTERNAL_ERROR, "beaconmc ran into a problem"),
        answer(2, "good"),
    ]
    assert pipes.code == 0
    assert len(pipes.logged) == 2
    assert all("RuntimeError: a mistake in the server" in text for text in pipes.logged)
    pipes.hang_up()


def test_a_mistake_while_checking_is_logged_and_the_loop_goes_on() -> None:
    handler = Recorder()
    handler.broken = {"settle"}
    pipes = Pipes(handler)
    pipes.send(request(1, "first"))
    assert handler.settled.wait(timeout=10)
    pipes.send(request(2, "second"), {"jsonrpc": "2.0", "method": "exit"})
    sent = pipes.finish()
    assert [message["id"] for message in sent] == [1, 2]
    assert pipes.code == 0
    assert "RuntimeError: a mistake while checking" in pipes.logged[0]
    pipes.hang_up()


class Broken(io.BytesIO):
    """A stream to an editor that has gone away."""

    def write(self, data: Any, /) -> int:
        raise BrokenPipeError("the editor is gone")


def test_an_editor_that_is_gone_ends_the_loop_with_1() -> None:
    logged: list[str] = []
    reader = io.BytesIO(framed(request(1, "first"), request(2, "second")))
    handler = Recorder()
    assert serve(handler, reader, Broken(), logged.append) == 1
    assert handler.seen[0] == "first"
    assert logged == []


# --- places in a file --------------------------------------------------------

EMOJI = SourceFile("src/main.bcon", "/say 😀 hi\nint x = 1\n\nlast")


def test_utf16_counts_a_character_outside_the_basic_plane_twice() -> None:
    assert units("abc", UTF16) == 3
    assert units("é✓", UTF16) == 2
    assert units("😀", UTF16) == 2
    assert units("a😀b", UTF16) == 4
    assert units("a😀b", UTF32) == 3


def test_an_offset_becomes_a_line_and_a_character_from_0() -> None:
    assert to_position(EMOJI, 0, UTF16) == {"line": 0, "character": 0}
    assert to_position(EMOJI, EMOJI.text.index("hi"), UTF16) == {"line": 0, "character": 8}
    assert to_position(EMOJI, EMOJI.text.index("hi"), UTF32) == {"line": 0, "character": 7}
    assert to_position(EMOJI, EMOJI.text.index("x"), UTF16) == {"line": 1, "character": 4}
    assert to_position(EMOJI, len(EMOJI.text), UTF16) == {"line": 3, "character": 4}


def test_a_span_becomes_a_range() -> None:
    start = EMOJI.text.index("hi")
    assert to_range(EMOJI.span(start, start + 2), UTF16) == {
        "start": {"line": 0, "character": 8},
        "end": {"line": 0, "character": 10},
    }
    assert to_range(EMOJI.span(start), UTF16)["end"] == {"line": 0, "character": 8}


@pytest.mark.parametrize("encoding", [UTF16, UTF32])
def test_a_position_becomes_the_offset_it_came_from(encoding: str) -> None:
    for offset in range(len(EMOJI.text) + 1):
        assert to_offset(EMOJI, to_position(EMOJI, offset, encoding), encoding) == offset


def test_a_position_inside_a_character_is_the_end_of_that_character() -> None:
    assert to_offset(EMOJI, {"line": 0, "character": 6}, UTF16) == EMOJI.text.index("😀") + 1


def test_a_position_past_the_end_is_the_end() -> None:
    assert to_offset(EMOJI, {"line": 1, "character": 99}, UTF16) == EMOJI.text.index("\n\nlast")
    assert to_offset(EMOJI, {"line": 2, "character": 5}, UTF16) == EMOJI.text.index("last") - 1
    assert to_offset(EMOJI, {"line": 99, "character": 0}, UTF16) == len(EMOJI.text)


@pytest.mark.parametrize(
    "position",
    [None, {}, {"line": 0}, {"line": "0", "character": 0}, {"line": -1, "character": 0}, [0, 0]],
)
def test_what_is_not_a_position(position: Any) -> None:
    assert to_offset(EMOJI, position, UTF16) is None


def test_utf32_is_taken_when_the_editor_offers_it() -> None:
    assert choose_encoding(["utf-8", "utf-32", "utf-16"]) == UTF32
    assert choose_encoding(["utf-16"]) == UTF16
    assert choose_encoding(["utf-8"]) == UTF16
    assert choose_encoding(None) == UTF16
    assert choose_encoding("utf-32") == UTF16


# --- names of files ----------------------------------------------------------


def test_a_file_address_and_its_path_go_both_ways(tmp_path: Path) -> None:
    path = tmp_path / "my pack" / "src" / "main.bcon"
    assert uri_of(path).startswith("file:///")
    assert "my%20pack/src/main.bcon" in uri_of(path)
    assert path_of(uri_of(path)) == path.resolve()


def test_an_address_as_visual_studio_code_writes_it(tmp_path: Path) -> None:
    """It writes the drive in lowercase and the colon after it as `%3A`."""
    written = uri_of(tmp_path / "a.bcon")
    if written[9:10] == ":":  # a Windows path: `file:///C:/...`
        written = "file:///" + written[8].lower() + "%3A" + written[10:]
    assert path_of(written) == (tmp_path / "a.bcon").resolve()


@pytest.mark.parametrize("uri", ["untitled:Untitled-1", "git:/src/main.bcon", "", "file://"])
def test_an_address_that_is_not_a_file(uri: str) -> None:
    assert path_of(uri) is None
