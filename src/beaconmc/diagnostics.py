"""Errors and warnings, and how they are shown in a terminal."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import Enum

from beaconmc.source import Span

BOM_MESSAGE = "this file starts with a byte-order mark, which Minecraft and Beacon do not accept"
BOM_HINT = (
    'Save it as plain "UTF-8", not "UTF-8 with BOM". '
    "In Windows PowerShell, `Set-Content -Encoding utf8` adds the mark."
)


NOT_UTF8_MESSAGE = "this file is not valid UTF-8"
NOT_UTF8_HINT = "Save it with the encoding UTF-8."


def system_reason(error: OSError) -> str:
    """Why the system refused to read or write a file, in the system's own words."""
    return error.strerror or type(error).__name__


class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Diagnostic:
    """One message for the user. It always points at a place in a file."""

    severity: Severity
    message: str
    span: Span
    hint: str | None = None


class Diagnostics:
    """Collects the messages of one build.

    The same message at the same place is kept once. The body of a
    `const for` is checked once for each copy, and would otherwise say the
    same thing each time.
    """

    def __init__(self) -> None:
        self._items: list[Diagnostic] = []
        self._seen: set[Diagnostic] = set()
        self._errors = 0

    def _add(self, item: Diagnostic) -> None:
        if item in self._seen:
            return
        self._seen.add(item)
        self._items.append(item)
        if item.severity is Severity.ERROR:
            self._errors += 1

    def error(self, message: str, span: Span, hint: str | None = None) -> None:
        self._add(Diagnostic(Severity.ERROR, message, span, hint))

    def warning(self, message: str, span: Span, hint: str | None = None) -> None:
        self._add(Diagnostic(Severity.WARNING, message, span, hint))

    @property
    def has_errors(self) -> bool:
        return self._errors > 0

    @property
    def error_count(self) -> int:
        """How many errors there are so far."""
        return self._errors

    def __len__(self) -> int:
        return len(self._items)

    def in_order(self) -> tuple[Diagnostic, ...]:
        """Every message, by file name and then by position in the file.

        Messages at the same place keep the order they were reported in.
        """
        return tuple(sorted(self._items, key=lambda item: (item.span.file.name, item.span.start)))


_GUTTER = 5


def render(diagnostic: Diagnostic) -> str:
    """The message as text for a terminal, without a line end at the end.

        src/main.bcon:7:8: error: expected `{` after `on load`
            7 | on load
              |        ^
          hint: the opening brace goes on the same line

    The source line is left out when it is blank, which is the case for a
    message about a file as a whole.
    """
    span = diagnostic.span
    line, column = span.file.position(span.start)
    lines = [f"{span.file.name}:{line}:{column}: {diagnostic.severity.value}: {diagnostic.message}"]

    text = span.file.line_text(line)
    if text.strip():
        # A tab in the source line is kept in the padding so the marker lines up.
        padding = "".join("\t" if char == "\t" else " " for char in text[: column - 1])
        width = max(1, min(span.end - span.start, len(text) - (column - 1)))
        lines.append(f"{line:>{_GUTTER}} | {text}")
        lines.append(f"{'':>{_GUTTER}} | {padding}{'^' * width}")

    if diagnostic.hint is not None:
        lines.append(f"  hint: {diagnostic.hint}")
    return "\n".join(lines)


def render_all(diagnostics: Iterable[Diagnostic]) -> str:
    """Every message, separated by a blank line, ending with a line end if there are any."""
    rendered = [render(diagnostic) for diagnostic in diagnostics]
    return "\n\n".join(rendered) + "\n" if rendered else ""
