"""Collecting what a project declares, across all its files.

For the walking skeleton (milestone 2) that is the table of functions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from beaconmc.diagnostics import Diagnostics
from beaconmc.project import Module
from beaconmc.syntax import File, FunctionDecl


@dataclass(frozen=True)
class FunctionSymbol:
    """A function and the file that declares it."""

    module: Module
    decl: FunctionDecl

    @property
    def path(self) -> tuple[str, ...]:
        """The full path: the file's path, then the function's name."""
        return (*self.module.path, self.decl.name)

    @property
    def dotted(self) -> str:
        """The path as Beacon code writes it: `tail.anim.swing`."""
        return ".".join(self.path)


@dataclass(frozen=True)
class Declarations:
    functions: Mapping[tuple[str, ...], FunctionSymbol]
    """Every function of the project, by its full path."""


def collect(files: Sequence[tuple[Module, File]], diagnostics: Diagnostics) -> Declarations:
    """Build the table of functions, reporting any path that is declared twice.

    The first declaration of a path is the one that stays in the table.
    """
    functions: dict[tuple[str, ...], FunctionSymbol] = {}
    for module, file in files:
        for item in file.items:
            if not isinstance(item, FunctionDecl):
                continue
            symbol = FunctionSymbol(module, item)
            first = functions.get(symbol.path)
            if first is None:
                functions[symbol.path] = symbol
                continue
            where = f"line {first.decl.name_span.line}"
            if first.module is not module:
                where += f" of {first.module.source.name}"
            diagnostics.error(
                f"there is already a function called `{item.name}` in this file",
                item.name_span,
                f"The first one is on {where}. Give one of them another name.",
            )
    return Declarations(functions)
