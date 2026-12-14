"""Collecting what a project declares, across all its files.

The result is one table of every top-level name: functions, variables,
constants and per-entity values, each under its full path. `game.round.number` is the name
`number` in `src/game/round.bcon`.

The powers, origins and layers of the Origins module have a table each. They
are never named where a value or a function can be, so a power and a
function can share a name.

Beside it are the short names each file gives to other files with `import`.
"""

from __future__ import annotations

import difflib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from beaconmc.diagnostics import Diagnostics
from beaconmc.project import SOURCE_FOLDER, SOURCE_SUFFIX, Module
from beaconmc.syntax import (
    ConstantDecl,
    EntityDecl,
    File,
    FunctionDecl,
    ImportDecl,
    LayerDecl,
    OriginDecl,
    PowerDecl,
    ResourceDecl,
    ToggleDecl,
    TopItem,
    VariableDecl,
)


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
    """A per-entity value and the file that declares it. A `resource` or a
    `toggle` line declares one too, at the top level or in a `power` block."""

    module: Module
    decl: EntityDecl | ResourceDecl | ToggleDecl

    @property
    def path(self) -> tuple[str, ...]:
        return (*self.module.path, self.decl.name)


@dataclass(frozen=True)
class ConstantSymbol:
    """A top-level constant and the file that declares it."""

    module: Module
    decl: ConstantDecl

    @property
    def path(self) -> tuple[str, ...]:
        return (*self.module.path, self.decl.name)


@dataclass(frozen=True)
class BlockSymbol:
    """A power, origin or layer of the Origins module and the file that declares it."""

    module: Module
    decl: PowerDecl | OriginDecl | LayerDecl | ResourceDecl | ToggleDecl
    """A `resource` or `toggle` line at the top level of a file is a power."""

    @property
    def path(self) -> tuple[str, ...]:
        return (*self.module.path, self.decl.name)

    @property
    def word(self) -> str:
        """`power`, `origin` or `layer`."""
        match self.decl:
            case PowerDecl() | ResourceDecl() | ToggleDecl():
                return "power"
            case OriginDecl():
                return "origin"
            case LayerDecl():
                return "layer"


type Symbol = FunctionSymbol | VariableSymbol | EntitySymbol | ConstantSymbol


def kind_of(symbol: Symbol) -> str:
    """What a symbol is, in the words used in messages."""
    match symbol:
        case FunctionSymbol():
            return "a function"
        case VariableSymbol():
            return "a variable"
        case EntitySymbol(decl=ResourceDecl()):
            return "a resource"
        case EntitySymbol(decl=ToggleDecl()):
            return "a toggle"
        case EntitySymbol():
            return "a per-entity value"
        case ConstantSymbol():
            return "a constant"


@dataclass(frozen=True)
class Declarations:
    symbols: Mapping[tuple[str, ...], Symbol]
    """Every top-level name of the project, by its full path."""
    modules: Mapping[tuple[str, ...], Module]
    """Every source file, by its path."""
    imports: Mapping[tuple[str, ...], Mapping[str, tuple[str, ...] | None]] = field(
        default_factory=dict[tuple[str, ...], Mapping[str, tuple[str, ...] | None]]
    )
    """For each source file, the short names it gives to files with `import`:
    the name, then the path of the file it stands for. `None` is an import
    whose file was not found, which was reported."""
    blocks: Mapping[str, Mapping[tuple[str, ...], BlockSymbol]] = field(
        default_factory=dict[str, Mapping[tuple[str, ...], BlockSymbol]]
    )
    """Every power, origin and layer of the Origins module, by `power`,
    `origin` or `layer`, then by full path."""

    @property
    def powers(self) -> Mapping[tuple[str, ...], BlockSymbol]:
        return self.blocks.get("power", {})

    def imported(self, module: Module, name: str) -> tuple[str, ...] | None:
        """The path of the file a short name stands for in a file.

        `()` is an import that was reported, and `None` is a name that is not
        an import at all.
        """
        names = self.imports.get(module.path, {})
        if name not in names:
            return None
        return names[name] or ()

    def short_name(self, module: Module, path: tuple[str, ...]) -> str | None:
        """The name a file has given to another file with `import`, when it has."""
        for name, found in self.imports.get(module.path, {}).items():
            if found == path:
                return name
        return None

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
    blocks: dict[str, dict[tuple[str, ...], BlockSymbol]] = {
        "power": {},
        "origin": {},
        "layer": {},
    }
    for module, file in files:
        items: list[TopItem] = []
        for item in file.items:
            items.append(item)
            if isinstance(item, PowerDecl):
                # The resources and toggles of a power are names of the file.
                items.extend(
                    part for part in item.items if isinstance(part, ResourceDecl | ToggleDecl)
                )
        top = set(map(id, file.items))
        for item in items:
            symbol: Symbol
            if isinstance(item, PowerDecl | OriginDecl | LayerDecl) or (
                isinstance(item, ResourceDecl | ToggleDecl) and id(item) in top
            ):
                block = BlockSymbol(module, item)
                first_block = blocks[block.word].setdefault(block.path, block)
                if first_block is not block:
                    article = "an" if block.word == "origin" else "a"
                    diagnostics.error(
                        f"there is already {article} {block.word} called `{item.name}` "
                        "in this file",
                        item.name_span,
                        f"The first one is on line {first_block.decl.name_span.line}. "
                        "Give one of them another name.",
                    )
                    continue
            match item:
                case PowerDecl() | OriginDecl() | LayerDecl():
                    continue
                case FunctionDecl():
                    symbol = FunctionSymbol(module, item)
                case VariableDecl():
                    symbol = VariableSymbol(module, item)
                case EntityDecl() | ResourceDecl() | ToggleDecl():
                    symbol = EntitySymbol(module, item)
                case ConstantDecl():
                    symbol = ConstantSymbol(module, item)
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
    modules = {module.path: module for module, _ in files}
    imports = {module.path: _imports(module, file, modules, diagnostics) for module, file in files}
    return Declarations(symbols, modules, imports, blocks)


def _source_name(path: tuple[str, ...]) -> str:
    return f"{SOURCE_FOLDER}/{'/'.join(path)}{SOURCE_SUFFIX}"


def _another_name(item: ImportDecl) -> str:
    """An `import` line with a name that is unlikely to be taken, for a hint."""
    name = "_".join(item.parts[-2:]) if len(item.parts) > 1 else f"{item.dotted}_file"
    return f"`import {item.dotted} as {name}`"


def _imports(
    module: Module,
    file: File,
    modules: Mapping[tuple[str, ...], Module],
    diagnostics: Diagnostics,
) -> dict[str, tuple[str, ...] | None]:
    """The short names one file gives to other files, with every mistake reported."""
    found: dict[str, tuple[str, ...] | None] = {}
    lines: dict[str, int] = {}
    for item in file.items:
        if not isinstance(item, ImportDecl):
            continue
        name = item.name
        if item.parts not in modules:
            _report_missing(item, modules, diagnostics)
            # The name is kept, so that a path that starts with it is not
            # reported as well. A name that means something without the
            # import keeps that meaning.
            if name not in found and _top_level(name, modules) is None:
                found[name] = None
            continue
        if item.parts == (name,):
            diagnostics.warning(
                f"`import {item.dotted}` changes nothing",
                item.span,
                f"`{_source_name(item.parts)}` is written `{name}` already. An `import` "
                "gives a short name to a file in a folder, as in `import game.players`, "
                f"or another name, as in `import {item.dotted} as other`.",
            )
            continue

        first = found.get(name)
        if first == item.parts:
            diagnostics.error(
                f"`{item.dotted}` is already imported as `{name}`",
                item.span,
                f"The first one is on line {lines[name]}. Remove this line.",
            )
            continue
        if first is not None:
            diagnostics.error(
                f"`{name}` is already the name of an imported file",
                item.name_span,
                f"`{name}` stands for `{_source_name(first)}`, imported on line {lines[name]}. "
                + (
                    "Choose another name after `as`."
                    if item.renamed
                    else f"Give this one another name, as in {_another_name(item)}."
                ),
            )
            continue
        taken = _top_level(name, modules)
        if taken is not None:
            diagnostics.error(
                f"`{name}` already stands for {taken}",
                item.name_span,
                f"A path that starts with `{name}` can only mean one thing. "
                + (
                    "Choose another name after `as`."
                    if item.renamed
                    else f"Give the import another name, as in {_another_name(item)}."
                ),
            )
            continue
        found[name] = item.parts
        lines[name] = item.span.line
    return found


def _top_level(name: str, modules: Mapping[tuple[str, ...], Module]) -> str | None:
    """What a name stands for at the start of a path: a file or a folder directly in `src/`."""
    if (name,) in modules:
        return f"the file `{_source_name((name,))}`"
    if any(path[0] == name for path in modules):
        return f"the folder `{SOURCE_FOLDER}/{name}/`"
    return None


def _report_missing(
    item: ImportDecl, modules: Mapping[tuple[str, ...], Module], diagnostics: Diagnostics
) -> None:
    parts = item.parts
    inside = sorted(path for path in modules if path[: len(parts)] == parts)
    if inside:
        folder = f"{SOURCE_FOLDER}/{'/'.join(parts)}/"
        diagnostics.error(
            f"`{folder}` is a folder, and `import` takes a file",
            item.path_span,
            f"Import a file that is in it, as in `import {'.'.join(inside[0])}`.",
        )
        return
    hint = (
        "An `import` names a file by its path from "
        f"`{SOURCE_FOLDER}/`: `import game.players` is `{SOURCE_FOLDER}/game/players.bcon`."
    )
    ending = [path for path in sorted(modules) if path[-len(parts) :] == parts]
    dotted = {".".join(path) for path in modules}
    close = difflib.get_close_matches(item.dotted, sorted(dotted), n=1, cutoff=0.75)
    renamed = f" as {item.name}" if item.renamed else ""
    if len(ending) == 1:
        hint = (
            f"A path starts at `{SOURCE_FOLDER}/`, so this is written "
            f"`import {'.'.join(ending[0])}{renamed}`."
        )
    elif close:
        hint = f"Did you mean `import {close[0]}{renamed}`?"
    diagnostics.error(f"there is no file `{_source_name(parts)}`", item.path_span, hint)
