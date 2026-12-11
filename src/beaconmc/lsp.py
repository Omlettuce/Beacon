"""The wire format of the Language Server Protocol, written with the standard library.

An editor and a language server send each other JSON messages. Before each
message comes a header that gives its length in bytes, then an empty line:

    Content-Length: 44\\r\\n
    \\r\\n
    {"jsonrpc":"2.0","id":1,"method":"shutdown"}

This module reads and writes those messages, runs the loop that passes them
to the server, and converts between what the protocol and the compiler mean
by a place in a file. What the server answers is in `server.py`.

The protocol is version 3.17:
https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/
"""

from __future__ import annotations

import json
import queue
import re
import sys
import threading
import traceback
import urllib.parse
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any, Protocol, cast

from beaconmc.source import SourceFile, Span

type Message = dict[str, Any]
"""One JSON message: a request, an answer or a notification."""

UTF16 = "utf-16"
UTF32 = "utf-32"

# The error codes of JSON-RPC and of the protocol that the server uses.
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INTERNAL_ERROR = -32603
SERVER_NOT_INITIALIZED = -32002


class ProtocolError(Exception):
    """What came in is not a message of the protocol. The stream cannot be read further."""


# --- messages ----------------------------------------------------------------


def read_message(stream: IO[bytes]) -> Message | None:
    """The next message from the editor, or `None` when the stream has ended."""
    length: int | None = None
    while True:
        line = stream.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        name, _, value = line.decode("ascii", errors="replace").partition(":")
        if name.strip().lower() == "content-length":
            try:
                length = int(value.strip())
            except ValueError:
                raise ProtocolError(
                    f"the Content-Length header is not a number: {value!r}"
                ) from None
    if length is None or length < 0:
        raise ProtocolError("a message came without a Content-Length header")

    body = b""
    while len(body) < length:
        more = stream.read(length - len(body))
        if not more:
            return None
        body += more
    try:
        message: Any = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProtocolError(f"a message is not JSON: {error}") from None
    if not isinstance(message, dict):
        raise ProtocolError("a message is not a JSON object")
    return cast(Message, message)


def write_message(stream: IO[bytes], message: Message) -> None:
    """Send one message to the editor."""
    body = json.dumps(message, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    stream.write(b"Content-Length: %d\r\n\r\n" % len(body))
    stream.write(body)
    stream.flush()


def answer(request_id: Any, result: Any) -> Message:
    """The answer to a request."""
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def refusal(request_id: Any, code: int, message: str) -> Message:
    """The answer to a request that cannot be answered."""
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def notification(method: str, params: Any) -> Message:
    """A message that expects no answer."""
    return {"jsonrpc": "2.0", "method": method, "params": params}


def get(value: Any, *keys: str) -> Any:
    """What is under a chain of keys in a message, or `None` when a step is missing."""
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = cast(dict[str, Any], value).get(key)
    return value


# --- the loop ----------------------------------------------------------------


class Handler(Protocol):
    """What the loop needs of a server."""

    exit_code: int | None
    """Set once the editor has told the server to stop."""

    def handle(self, message: Message) -> list[Message]:
        """Take one message from the editor. The result is what to send back."""
        ...

    def settle(self) -> list[Message]:
        """Do the work that was put off while messages were waiting."""
        ...


def serve(
    handler: Handler,
    reader: IO[bytes],
    writer: IO[bytes],
    log: Callable[[str], None] | None = None,
) -> int:
    """Pass messages between an editor and a server until the editor ends it.

    Messages are read on a thread of their own, so that the loop can see
    whether more are waiting. While they are, the server only takes them in.
    It checks the files once nothing is waiting, so changes that arrive
    together are checked once, after the last of them.

    The result is the exit code: 0 after a `shutdown` and an `exit`, as the
    protocol asks, and 1 when the stream ended or broke without them.
    """
    if log is None:
        log = _log
    incoming: queue.Queue[Message | ProtocolError | None] = queue.Queue()

    def read_all() -> None:
        while True:
            try:
                message = read_message(reader)
            except ProtocolError as error:
                incoming.put(error)
                return
            except (OSError, ValueError):
                message = None  # the stream was closed under the thread
            incoming.put(message)
            if message is None:
                return

    threading.Thread(target=read_all, name="beaconmc-lsp-reader", daemon=True).start()

    while True:
        message = incoming.get()
        if message is None:
            return 1
        if isinstance(message, ProtocolError):
            log(f"beaconmc lsp: {message}")
            return 1
        try:
            replies = handler.handle(message)
        except Exception:  # a mistake in the server must not end the session
            log(traceback.format_exc())
            replies = []
            if "id" in message and "method" in message:
                replies = [refusal(message["id"], INTERNAL_ERROR, "beaconmc ran into a problem")]
        if handler.exit_code is not None:
            return handler.exit_code
        if incoming.empty():
            try:
                replies += handler.settle()
            except Exception:
                log(traceback.format_exc())
        try:
            for reply in replies:
                write_message(writer, reply)
        except OSError:
            return 1  # the editor is gone


def _log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


# --- places in a file --------------------------------------------------------


def units(text: str, encoding: str) -> int:
    """How long text is as the protocol counts it.

    The compiler counts characters. The protocol counts UTF-16 code units
    unless the editor offers something else, so a character outside the
    Basic Multilingual Plane, such as an emoji, counts as two.
    """
    if encoding == UTF32:
        return len(text)
    return sum(2 if ord(char) > 0xFFFF else 1 for char in text)


def to_position(file: SourceFile, offset: int, encoding: str) -> dict[str, int]:
    """An offset into a file as the protocol writes a position: both parts counted from 0."""
    line, column = file.position(offset)
    return {"line": line - 1, "character": units(file.line_text(line)[: column - 1], encoding)}


def to_range(span: Span, encoding: str) -> dict[str, dict[str, int]]:
    """A span as the protocol writes a range."""
    return {
        "start": to_position(span.file, span.start, encoding),
        "end": to_position(span.file, max(span.end, span.start), encoding),
    }


def to_offset(file: SourceFile, position: Any, encoding: str) -> int | None:
    """The offset into a file of a position from the editor, or `None` when it is not one.

    A position past the end of its line is the end of the line, and one past
    the last line is the end of the file, as the protocol says.
    """
    line = get(position, "line")
    character = get(position, "character")
    if not isinstance(line, int) or not isinstance(character, int) or line < 0 or character < 0:
        return None
    if line > file.text.count("\n"):
        return len(file.text)
    text = file.line_text(line + 1)
    column = 0
    counted = 0
    while column < len(text) and counted < character:
        counted += units(text[column], encoding)
        column += 1
    return file.offset(line + 1, column + 1)


def choose_encoding(offered: Any) -> str:
    """How positions are counted in this session, from what the editor offers.

    UTF-32 is what the compiler counts in, so it is taken when it is
    offered. UTF-16 is what every editor must understand.
    """
    if isinstance(offered, list) and UTF32 in cast(list[Any], offered):
        return UTF32
    return UTF16


# --- names of files ----------------------------------------------------------

_DRIVE = re.compile(r"/[A-Za-z]:")


def path_of(uri: str) -> Path | None:
    """The file a `file:` address names, as a full path. `None` for any other address."""
    parts = urllib.parse.urlsplit(uri)
    if parts.scheme != "file":
        return None
    path = urllib.parse.unquote(parts.path)
    if parts.netloc and parts.netloc != "localhost":
        path = f"//{parts.netloc}{path}"  # a shared folder: `file://server/share/file`
    elif _DRIVE.match(path):
        path = path[1:]  # `/c:/Users/...` is `c:/Users/...`
    if not path:
        return None
    try:
        return Path(path).resolve()
    except (OSError, ValueError):
        return None


def uri_of(path: Path) -> str:
    """The `file:` address of a full path."""
    return path.as_uri()
