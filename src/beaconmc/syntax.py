"""The syntax tree: what the parser makes of one source file.

This is the tree for the walking skeleton (milestone 2): `void` functions
without parameters, `on load` and `on tick` blocks, and command statements.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from beaconmc.source import SourceFile, Span


@dataclass(frozen=True)
class Command:
    """A raw Minecraft command: a line that starts with `/`."""

    text: str
    """The command as it goes into the pack, without the slash."""
    span: Span


# The kinds of statement. Milestone 3 adds the rest.
type Statement = Command


@dataclass(frozen=True)
class Block:
    statements: tuple[Statement, ...]
    span: Span
    """From the opening brace to the closing brace."""


@dataclass(frozen=True)
class FunctionDecl:
    """`void name() { ... }`"""

    name: str
    name_span: Span
    body: Block
    span: Span
    """The header, from `void` to the closing parenthesis."""

    @property
    def header(self) -> str:
        """The header in its standard spelling, for comments in the built pack."""
        return f"void {self.name}()"


class EntryKind(Enum):
    LOAD = "load"
    TICK = "tick"


@dataclass(frozen=True)
class EntryBlock:
    """`on load { ... }` or `on tick { ... }`"""

    kind: EntryKind
    body: Block
    span: Span
    """The header: `on load` or `on tick`."""

    @property
    def header(self) -> str:
        """The header in its standard spelling, for comments in the built pack."""
        return f"on {self.kind.value}"


type TopItem = FunctionDecl | EntryBlock


@dataclass(frozen=True)
class File:
    source: SourceFile
    items: tuple[TopItem, ...]
