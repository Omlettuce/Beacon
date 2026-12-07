"""The function table, lowering, and the text dump of the intermediate representation."""

from pathlib import Path

from beaconmc.declarations import collect
from beaconmc.diagnostics import Diagnostics
from beaconmc.ir import dump
from beaconmc.lower import lower
from beaconmc.parser import parse
from beaconmc.project import Module, load_project
from beaconmc.syntax import File
from harness import CASES, EXAMPLES


def parse_project(root: Path) -> tuple[str, list[tuple[Module, File]], Diagnostics]:
    diagnostics = Diagnostics()
    project = load_project(root, diagnostics)
    assert project.config is not None
    files = [(module, parse(module.source, diagnostics)) for module in project.modules]
    return project.config.namespace, files, diagnostics


def test_function_table_has_every_function_by_its_full_path() -> None:
    _, files, diagnostics = parse_project(CASES / "projects" / "several_files")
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


def test_a_repeated_function_keeps_the_first_declaration() -> None:
    diagnostics = Diagnostics()
    project = load_project(EXAMPLES / "hello", diagnostics)
    (module,) = project.modules
    twice = module.source.text + "\nvoid report() {\n}\n"
    source = type(module.source)(module.source.name, twice)
    file = parse(source, diagnostics)
    declarations = collect([(Module(module.path, source), file)], diagnostics)
    assert [item.message for item in diagnostics.in_order()] == [
        "there is already a function called `report` in this file"
    ]
    assert declarations.functions["main", "report"].decl.name_span.line == 18


def test_hello_as_intermediate_representation() -> None:
    namespace, files, diagnostics = parse_project(EXAMPLES / "hello")
    assert len(diagnostics) == 0
    assert dump(lower(namespace, files)) == (
        "program hello\n"
        "\n"
        "function hello:_beacon/main/load-0\n"
        "  from src/main.bcon:7  on load\n"
        "  raw scoreboard objectives add hello_ticks dummy\n"
        "  raw scoreboard players set #ticks hello_ticks 0\n"
        '  raw tellraw @a {"text":"Hello from Beacon","color":"gold"}\n'
        "\n"
        "function hello:_beacon/main/tick-0\n"
        "  from src/main.bcon:13  on tick\n"
        "  raw scoreboard players add #ticks hello_ticks 1\n"
        "\n"
        "function hello:main/report\n"
        "  from src/main.bcon:18  void report()\n"
        '  raw tellraw @a ["Ticks since load: ",'
        '{"score":{"name":"#ticks","objective":"hello_ticks"}}]\n'
        "\n"
        "tag load\n"
        "  hello:_beacon/main/load-0\n"
        "\n"
        "tag tick\n"
        "  hello:_beacon/main/tick-0\n"
    )


def test_names_and_tag_order_across_files() -> None:
    namespace, files, _ = parse_project(CASES / "projects" / "several_files")
    program = lower(namespace, files)
    assert [str(function.id) for function in program.functions] == [
        "demo:abilities/dash/start",
        "demo:_beacon/abilities/dash/tick-0",
        "demo:_beacon/abilities/deep/blink/load-0",
        "demo:abilities/deep/blink/go",
        "demo:_beacon/main/load-0",
        "demo:main/start",
        "demo:_beacon/main/tick-0",
        "demo:_beacon/main/load-1",
        "demo:main/nothing",
        "demo:_beacon/zeta/tick-0",
        "demo:_beacon/zeta/tick-1",
    ]
    # Top to bottom within a file, then file by file in alphabetical order of path.
    assert [str(entry) for entry in program.load] == [
        "demo:_beacon/abilities/deep/blink/load-0",
        "demo:_beacon/main/load-0",
        "demo:_beacon/main/load-1",
    ]
    assert [str(entry) for entry in program.tick] == [
        "demo:_beacon/abilities/dash/tick-0",
        "demo:_beacon/main/tick-0",
        "demo:_beacon/zeta/tick-0",
        "demo:_beacon/zeta/tick-1",
    ]


def test_a_project_without_entry_blocks_has_empty_tags() -> None:
    diagnostics = Diagnostics()
    source = type(load_project(EXAMPLES / "hello", diagnostics).modules[0].source)(
        "src/lib.bcon", "void only() {\n}\n"
    )
    program = lower("demo", [(Module(("lib",), source), parse(source, diagnostics))])
    assert dump(program) == (
        "program demo\n"
        "\n"
        "function demo:lib/only\n"
        "  from src/lib.bcon:1  void only()\n"
        "\n"
        "tag load\n"
        "  (nothing)\n"
        "\n"
        "tag tick\n"
        "  (nothing)\n"
    )
