"""Source files and positions inside them."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from functools import cached_property

BOM = "﻿"


@dataclass(frozen=True, eq=False)
class SourceFile:
    """A file the compiler read, or a file it needs to point at in a message.

    `name` is the path shown to the user: relative to the project folder, with
    forward slashes, such as `src/tail/anim.bcon`.

    `text` always uses `\\n` line ends and never starts with a byte-order mark.
    `has_bom` records that the file on disk did start with one. A file that is
    only pointed at, such as a hand-written binary file, has empty text.
    """

    name: str
    text: str = ""
    has_bom: bool = False

    @cached_property
    def _line_starts(self) -> tuple[int, ...]:
        starts = [0]
        found = self.text.find("\n")
        while found != -1:
            starts.append(found + 1)
            found = self.text.find("\n", found + 1)
        return tuple(starts)

    def position(self, offset: int) -> tuple[int, int]:
        """The line and column of an offset into `text`, both counted from 1."""
        offset = max(0, min(offset, len(self.text)))
        line = bisect_right(self._line_starts, offset)
        return line, offset - self._line_starts[line - 1] + 1

    def offset(self, line: int, column: int) -> int:
        """The offset into `text` of a line and column, both counted from 1."""
        starts = self._line_starts
        line = max(1, min(line, len(starts)))
        return max(0, min(starts[line - 1] + column - 1, len(self.text)))

    def line_text(self, line: int) -> str:
        """The text of a line, counted from 1, without its line end."""
        starts = self._line_starts
        if not 1 <= line <= len(starts):
            return ""
        start = starts[line - 1]
        end = starts[line] - 1 if line < len(starts) else len(self.text)
        return self.text[start:end]

    def span(self, start: int, end: int | None = None) -> Span:
        """The span from `start` up to, but not including, `end`."""
        return Span(self, start, start if end is None else end)

    def start(self) -> Span:
        """The very start of the file, for a message about the file as a whole."""
        return Span(self, 0, 0)


@dataclass(frozen=True)
class Span:
    """A stretch of one source file, from `start` up to, but not including, `end`."""

    file: SourceFile
    start: int
    end: int

    @property
    def line(self) -> int:
        return self.file.position(self.start)[0]

    @property
    def column(self) -> int:
        return self.file.position(self.start)[1]

    def to(self, other: Span) -> Span:
        """The span that starts where this one starts and ends where `other` ends."""
        return Span(self.file, self.start, max(self.end, other.end))


def _clean(text: str) -> tuple[str, bool]:
    """Remove a byte-order mark and make every line end `\\n`."""
    has_bom = text.startswith(BOM)
    if has_bom:
        text = text[len(BOM) :]
    return text.replace("\r\n", "\n").replace("\r", "\n"), has_bom


def text_source(name: str, text: str, has_bom: bool = False) -> SourceFile:
    """A `SourceFile` from text that is not read from disk, such as what an editor holds.

    `has_bom` says that the file on disk starts with a byte-order mark, which
    an editor does not show in the text.
    """
    cleaned, found = _clean(text)
    return SourceFile(name, cleaned, has_bom or found)


def decode_source(name: str, data: bytes) -> tuple[SourceFile, int | None]:
    """Turn the bytes of a file into a `SourceFile`.

    The file must be UTF-8. When it is not, the second result is the offset
    into the text of the first byte that could not be read, and that byte and
    any like it appear in the text as the replacement character.
    """
    bad_at: int | None = None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        text = data.decode("utf-8", errors="replace")
        bad_at = len(_clean(data[: error.start].decode("utf-8", errors="replace"))[0])
    text, has_bom = _clean(text)
    return SourceFile(name, text, has_bom), bad_at
