"""Collecting what a project declares, across all its files.

The result is one table of every top-level name: functions, variables and
per-entity values, each under its full path. `game.round.number` is the name
`number` in `src/game/round.bcon`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from beaconmc.diagnostics import Diagnostics
from beaconmc.project import Module
from beaconmc.syntax import EntityDecl, File, FunctionDecl, VariableDecl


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
class VariableSymbol:
    """A top-level variable and the file that declares it."""

    module: Module
    decl: VariableDecl

    @property
    def path(self) -> tuple[str, ...]:
        return (*self.module.path, self.decl.name)


@dataclass(frozen=True)
class EntitySymbol:
    """A per-entity value and the file that declares it."""

    module: Module
    decl: EntityDecl

    @property
    def path(self) -> tuple[str, ...]:
        return (*self.module.path, self.decl.name)


type Symbol = FunctionSymbol | VariableSymbol | EntitySymbol


def kind_of(symbol: Symbol) -> str:
    """What a symbol is, in the words used in messages."""
    match symbol:
        case FunctionSymbol():
            return "a function"
        case VariableSymbol():
            return "a variable"
        case EntitySymbol():
            return "a per-entity value"


@dataclass(frozen=True)
class Declarations:
    symbols: Mapping[tuple[str, ...], Symbol]
    """Every top-level name of the project, by its full path."""
    modules: Mapping[tuple[str, ...], Module]
    """Every source file, by its path."""

    @property
    def functions(self) -> Mapping[tuple[str, ...], FunctionSymbol]:
        """Every function of the project, by its full path."""
        return {
            path: symbol
            for path, symbol in self.symbols.items()
            if isinstance(symbol, FunctionSymbol)
        }

    def named(self, name: str) -> list[Symbol]:
        """Every top-level thing with this name, in any file."""
        return [symbol for path, symbol in self.symbols.items() if path[-1] == name]


def collect(files: Sequence[tuple[Module, File]], diagnostics: Diagnostics) -> Declarations:
    """Build the table, reporting any name that is declared twice in one file.

    The first declaration of a name is the one that stays in the table.
    """
    symbols: dict[tuple[str, ...], Symbol] = {}
    for module, file in files:
        for item in file.items:
            symbol: Symbol
            match item:
                case FunctionDecl():
                    symbol = FunctionSymbol(module, item)
                case VariableDecl():
                    symbol = VariableSymbol(module, item)
                case EntityDecl():
                    symbol = EntitySymbol(module, item)
                case _:
                    continue
            first = symbols.get(symbol.path)
            if first is None:
                symbols[symbol.path] = symbol
                continue
            diagnostics.error(
                f"there is already {kind_of(first)} called `{item.name}` in this file",
                item.name_span,
                f"The first one is on line {first.decl.name_span.line}. "
                "Give one of them another name.",
            )
    return Declarations(symbols, {module.path: module for module, _ in files})
