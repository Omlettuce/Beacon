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


# --- import ----------------------------------------------------------------------

FILES = {
    "game/players": "int count = 0\n",
    "game/rounds": "int number = 0\n",
    "arena/players": "int count = 0\n",
    "settings": "int speed = 0\n",
}


def imports_of(main: str) -> tuple[dict[str, tuple[str, ...] | None], list[str]]:
    """The short names `src/main.bcon` gives with these lines, and what is reported."""
    files, diagnostics = parse_sources({**FILES, "main": main})
    declarations = collect(files, diagnostics)
    messages = [item.message for item in diagnostics.in_order()]
    return dict(declarations.imports[("main",)]), messages


def test_an_import_gives_a_file_a_short_name() -> None:
    found, messages = imports_of(
        "import game.players\nimport game.rounds as r\nimport settings as cfg\n"
    )
    assert messages == []
    assert found == {
        "players": ("game", "players"),
        "r": ("game", "rounds"),
        "cfg": ("settings",),
    }


def test_imports_belong_to_the_file_they_stand_in() -> None:
    files, diagnostics = parse_sources(
        {**FILES, "main": "import game.players\n", "other": "import game.rounds as players\n"}
    )
    declarations = collect(files, diagnostics)
    assert len(diagnostics) == 0
    main, other = (module for module, _ in files if module.path in {("main",), ("other",)})
    assert declarations.imported(main, "players") == ("game", "players")
    assert declarations.imported(other, "players") == ("game", "rounds")
    assert declarations.imported(main, "rounds") is None
    assert declarations.short_name(main, ("game", "players")) == "players"
    assert declarations.short_name(main, ("game", "rounds")) is None
    # A file with no imports of its own.
    players = next(module for module, _ in files if module.path == ("game", "players"))
    assert declarations.imported(players, "players") is None


def test_a_file_may_import_itself_under_another_name() -> None:
    found, messages = imports_of("import main as me\n")
    assert messages == []
    assert found == {"me": ("main",)}


def test_an_import_of_a_file_that_does_not_exist() -> None:
    found, messages = imports_of("import game.playrs\nimport nowhere.far.away as n\n")
    assert messages == [
        "there is no file `src/game/playrs.bcon`",
        "there is no file `src/nowhere/far/away.bcon`",
    ]
    # The names are kept, so that a path that starts with one is not reported again.
    assert found == {"playrs": None, "n": None}


def test_the_hint_for_a_missing_file_names_the_file_that_was_meant() -> None:
    files, diagnostics = parse_sources(
        {**FILES, "main": "import game.playrs as p\nimport rounds\nimport zzz\n"}
    )
    collect(files, diagnostics)
    assert [item.hint for item in diagnostics.in_order()] == [
        "Did you mean `import game.players as p`?",
        "A path starts at `src/`, so this is written `import game.rounds`.",
        "An `import` names a file by its path from `src/`: "
        "`import game.players` is `src/game/players.bcon`.",
    ]


def test_a_folder_cannot_be_imported() -> None:
    found, messages = imports_of("import game\nimport game as g\n")
    assert messages == ["`src/game/` is a folder, and `import` takes a file"] * 2
    # `game` keeps its meaning as a folder, and `g` is kept as a name that was reported.
    assert found == {"g": None}


def test_a_short_name_is_given_once() -> None:
    found, messages = imports_of(
        "import game.players\n"
        "import arena.players\n"
        "import game.rounds as players\n"
        "import game.players\n"
        "import arena.players as other\n"
    )
    assert messages == [
        "`players` is already the name of an imported file",
        "`players` is already the name of an imported file",
        "`game.players` is already imported as `players`",
    ]
    assert found == {"players": ("game", "players"), "other": ("arena", "players")}


def test_a_short_name_cannot_be_a_file_or_folder_at_the_top_of_src() -> None:
    found, messages = imports_of(
        "import game.rounds as settings\n"
        "import game.rounds as arena\n"
        "import game.rounds as main\n"
        "import game.rounds as fine\n"
    )
    assert messages == [
        "`settings` already stands for the file `src/settings.bcon`",
        "`arena` already stands for the folder `src/arena/`",
        "`main` already stands for the file `src/main.bcon`",
    ]
    assert found == {"fine": ("game", "rounds")}


def test_importing_a_top_level_file_under_its_own_name_is_only_a_warning() -> None:
    files, diagnostics = parse_sources({**FILES, "main": "import settings\nimport main\n"})
    declarations = collect(files, diagnostics)
    assert diagnostics.error_count == 0
    assert [item.message for item in diagnostics.in_order()] == [
        "`import settings` changes nothing",
        "`import main` changes nothing",
    ]
    assert declarations.imports[("main",)] == {}


def test_a_later_import_takes_the_name_of_one_that_failed() -> None:
    found, messages = imports_of("import game.playrs as p\nimport game.players as p\n")
    assert messages == ["there is no file `src/game/playrs.bcon`"]
    assert found == {"p": ("game", "players")}
