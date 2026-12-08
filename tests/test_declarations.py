"""The table of everything that is declared at the top level of the files."""

from beaconmc.declarations import (
    EntitySymbol,
    FunctionSymbol,
    VariableSymbol,
    collect,
    kind_of,
)
from beaconmc.diagnostics import Diagnostics
from beaconmc.parser import parse
from beaconmc.project import load_project
from harness import CASES, parse_sources


def test_function_table_has_every_function_by_its_full_path() -> None:
    diagnostics = Diagnostics()
    project = load_project(CASES / "projects" / "several_files", diagnostics)
    files = [(module, parse(module.source, diagnostics)) for module in project.modules]
    declarations = collect(files, diagnostics)
    assert len(diagnostics) == 0
    assert list(declarations.functions) == [
        ("abilities", "dash", "start"),
        ("abilities", "deep", "blink", "go"),
        ("main", "start"),
        ("main", "nothing"),
    ]
    symbol = declarations.functions["abilities", "deep", "blink", "go"]
    assert symbol.dotted == "abilities.deep.blink.go"
    assert symbol.module.source.name == "src/abilities/deep/blink.bcon"
    assert symbol.decl.name == "go"


def test_functions_variables_and_per_entity_values_share_one_table() -> None:
    source = "int steps = 0\nentity int cooldown\n\nvoid go() {\n}\n\non load {\n}\n"
    files, diagnostics = parse_sources({"main": source})
    declarations = collect(files, diagnostics)
    assert len(diagnostics) == 0
    assert list(declarations.symbols) == [("main", "steps"), ("main", "cooldown"), ("main", "go")]
    steps, cooldown, go = declarations.symbols.values()
    assert isinstance(steps, VariableSymbol)
    assert isinstance(cooldown, EntitySymbol)
    assert isinstance(go, FunctionSymbol)
    assert [kind_of(symbol) for symbol in (steps, cooldown, go)] == [
        "a variable",
        "a per-entity value",
        "a function",
    ]
    assert list(declarations.functions) == [("main", "go")]
    assert list(declarations.modules) == [("main",)]


def test_a_repeated_name_keeps_the_first_declaration() -> None:
    source = "void report() {\n}\n\nint report = 0\n\nvoid report() {\n}\n"
    files, diagnostics = parse_sources({"main": source})
    declarations = collect(files, diagnostics)
    assert [(item.message, item.span.line, item.hint) for item in diagnostics.in_order()] == [
        (
            "there is already a function called `report` in this file",
            4,
            "The first one is on line 1. Give one of them another name.",
        ),
        (
            "there is already a function called `report` in this file",
            6,
            "The first one is on line 1. Give one of them another name.",
        ),
    ]
    first = declarations.symbols["main", "report"]
    assert isinstance(first, FunctionSymbol)
    assert first.decl.name_span.line == 1


def test_the_same_name_in_two_files_is_not_a_clash() -> None:
    sources = {"game/mobs": "void reset() {\n}\n", "game/players": "void reset() {\n}\n"}
    files, diagnostics = parse_sources(sources)
    declarations = collect(files, diagnostics)
    assert len(diagnostics) == 0
    assert list(declarations.symbols) == [("game", "mobs", "reset"), ("game", "players", "reset")]
    assert [symbol.module.dotted for symbol in declarations.named("reset")] == [
        "game.mobs",
        "game.players",
    ]
    assert declarations.named("missing") == []
