"""Checking for an editor: everything a build reports, with nothing written.

`check_project` and `check_source` are what the language server calls. They
also say what each name in a file stands for, which the analysis records as
`Use`s.
"""

from pathlib import Path

import pytest

from beaconmc.analysis import Use, analyse
from beaconmc.compiler import CheckResult, check_project, check_source, compile_project
from beaconmc.declarations import collect
from beaconmc.diagnostics import Severity, render_all
from beaconmc.project import NoProjectError
from beaconmc.source import text_source
from harness import parse_sources, read_tree, write_project

TOML = 'namespace = "demo"\n'

MAIN = """\
import game.round as r

const int N = 3 * 2
const string WHO = "@a"
int total = 0
entity int lives

int twice(int x) {
    int doubled = x * 2
    const int HALF = N / 2
    return doubled + HALF
}

on load {
    total = twice(N)
    @s.lives = game.round.number
    r.start(total)
    for (int i = 0; i < 3; i += 1) {
        total += i
    }
    const for (int k = 0; k < 2; k += 1) {
        /say ${k} of ${N} to ${WHO}, ${total}
    }
}
"""

ROUND = """\
int number = 1

void start(int count) {
    number = count
}
"""

SOURCES = {"main": MAIN, "game/round": ROUND}
FILES = {"beacon.toml": TOML, "src/main.bcon": MAIN, "src/game/round.bcon": ROUND}


# --- what a name stands for --------------------------------------------------


def uses_of(sources: dict[str, str]) -> list[Use]:
    files, diagnostics = parse_sources(sources)
    uses: list[Use] = []
    analyse(files, collect(files, diagnostics), diagnostics, None, uses)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    return uses


def written(use: Use) -> str:
    return use.span.file.text[use.span.start : use.span.end]


def place(use: Use) -> tuple[str, int, int]:
    """Where a name is declared: the file, the line and the column."""
    assert use.declared is not None
    return use.declared.file.name, use.declared.line, use.declared.column


def find(uses: list[Use], text: str, line: int) -> Use:
    """The use that is written as `text` on a line of `src/main.bcon`."""
    found = [
        use
        for use in uses
        if written(use) == text and use.span.line == line and use.span.file.name == "src/main.bcon"
    ]
    # A name in a body that `const for` copies is recorded once for each copy.
    assert len(set(found)) == 1, f"{len(set(found))} uses of `{text}` on line {line}"
    return found[0]


@pytest.mark.parametrize(
    ("text", "line", "kind", "shown", "declared"),
    [
        ("twice", 15, "a function", "int twice(int x)", ("src/main.bcon", 8, 5)),
        ("N", 15, "a constant", "const int N = 6", ("src/main.bcon", 3, 11)),
        ("total", 15, "a variable", "int total", ("src/main.bcon", 5, 5)),
        ("x", 9, "a parameter", "int x", ("src/main.bcon", 8, 15)),
        ("doubled", 11, "a variable", "int doubled", ("src/main.bcon", 9, 9)),
        ("HALF", 11, "a constant", "const int HALF = 3", ("src/main.bcon", 10, 15)),
        ("N", 10, "a constant", "const int N = 6", ("src/main.bcon", 3, 11)),
        ("@s.lives", 16, "a per-entity value", "entity int lives", ("src/main.bcon", 6, 12)),
        ("game.round.number", 16, "a variable", "int number", ("src/game/round.bcon", 1, 5)),
        ("r.start", 17, "a function", "void start(int count)", ("src/game/round.bcon", 3, 6)),
        ("i", 19, "a variable", "int i", ("src/main.bcon", 18, 14)),
        ("WHO", 22, "a constant", 'const string WHO = "@a"', ("src/main.bcon", 4, 14)),
        ("total", 22, "a variable", "int total", ("src/main.bcon", 5, 5)),
    ],
)
def test_a_name_is_recorded_with_what_it_stands_for(
    text: str, line: int, kind: str, shown: str, declared: tuple[str, int, int]
) -> None:
    use = find(uses_of(SOURCES), text, line)
    assert (use.kind, use.shown) == (kind, shown)
    assert place(use) == declared


def test_a_name_in_a_body_that_is_copied_is_recorded_for_each_copy() -> None:
    """The counter of a `const for` has another value in each copy of the body."""
    found = [use for use in uses_of(SOURCES) if written(use) == "k" and use.span.line == 22]
    assert [use.shown for use in found] == ["const int k = 0", "const int k = 1"]
    assert {place(use) for use in found} == {("src/main.bcon", 21, 20)}
    assert {use.span for use in found} == {found[0].span}


def test_a_use_in_another_file_is_recorded_in_that_file() -> None:
    uses = [use for use in uses_of(SOURCES) if use.span.file.name == "src/game/round.bcon"]
    assert [(written(use), use.kind, use.span.line) for use in uses] == [
        ("number", "a variable", 4),
        ("count", "a parameter", 4),
    ]


def test_a_name_that_is_part_of_beacon_is_recorded_with_no_declaration() -> None:
    source = (
        "on load {\n"
        "    float s = sin(30.0)\n"
        "    vec3 p = @s.position\n"
        "    s = @s.position.y + float(2)\n"
        "}\n"
    )
    found = [
        (written(use), use.span.line, use.kind, use.shown)
        for use in uses_of({"main": source})
        if use.declared is None
    ]
    assert found == [
        ("sin", 2, "a function that is part of Beacon", "float sin(float degrees)"),
        ("@s.position", 3, "a value that every entity has", "vec3 position"),
        ("@s.position.y", 4, "a value that every entity has", "vec3 position"),
        ("float", 4, "a function that is part of Beacon", "float float(int n)"),
    ]


def test_a_name_that_stands_for_nothing_is_not_recorded() -> None:
    files, diagnostics = parse_sources({"main": "on load {\n    total = missing(1)\n}\n"})
    uses: list[Use] = []
    analyse(files, collect(files, diagnostics), diagnostics, None, uses)
    assert len(diagnostics) > 0
    assert uses == []


def test_nothing_is_recorded_unless_it_is_asked_for() -> None:
    files, diagnostics = parse_sources(SOURCES)
    analyse(files, collect(files, diagnostics), diagnostics)
    assert len(diagnostics) == 0


# --- a project ---------------------------------------------------------------


def lines(result: CheckResult) -> list[str]:
    return [
        f"{item.span.file.name}:{item.span.line}:{item.span.column}: {item.message}"
        for item in result.diagnostics
    ]


def test_a_project_is_checked_and_nothing_is_written(tmp_path: Path) -> None:
    root = write_project(tmp_path, FILES)
    before = read_tree(root)
    result = check_project(root)
    assert result.diagnostics == ()
    assert result.project is not None
    assert result.project.root == root.resolve()
    assert [module.path for module, _ in result.files] == [("game", "round"), ("main",)]
    assert [file.source for _, file in result.files] == [m.source for m, _ in result.files]
    assert ("main", "twice") in result.declarations.symbols
    assert len(result.uses) > 10
    assert read_tree(root) == before


def test_a_check_reports_what_a_build_reports(tmp_path: Path) -> None:
    broken = MAIN.replace("twice(N)", "twise(N)").replace("/say ${k}", "/sey ${k}")
    root = write_project(tmp_path, {**FILES, "src/main.bcon": broken})
    result = check_project(root)
    assert render_all(result.diagnostics) == render_all(compile_project(root).diagnostics)
    assert lines(result) == [
        "src/main.bcon:15:13: there is no function called `twise` here",
        "src/main.bcon:22:10: Minecraft 1.21.1 has no command `sey`, in the copy where `k` is 0",
    ]


def test_a_check_goes_as_far_as_a_build_does(tmp_path: Path) -> None:
    """Some mistakes are only found once the pack is put together."""
    files = {
        "beacon.toml": TOML,
        "src/main.bcon": "on load {\n    /say hi\n}\n",
        "data/minecraft/tags/function/load.json": "{not json",
    }
    root = write_project(tmp_path, files)
    result = check_project(root)
    assert render_all(result.diagnostics) == render_all(compile_project(root).diagnostics)
    (found,) = result.diagnostics
    assert found.severity is Severity.ERROR
    assert found.message.startswith("this function tag is not valid JSON")
    assert found.span.file.name == "data/minecraft/tags/function/load.json"


def test_a_check_reads_the_text_of_the_editor(tmp_path: Path) -> None:
    root = write_project(tmp_path, FILES)
    unsaved = {(root / "src/game/round.bcon").resolve(): ROUND.replace("void start", "void begin")}
    result = check_project(root, unsaved)
    assert lines(result) == [
        "src/main.bcon:17:5: `src/game/round.bcon` has no function called `start`"
    ]
    assert check_project(root).diagnostics == ()


def test_a_check_uses_the_settings_the_editor_holds(tmp_path: Path) -> None:
    source = "on load {\n    /power grant @s demo:tail\n}\n"
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    assert lines(check_project(root)) == [
        "src/main.bcon:2:6: Minecraft 1.21.1 has no command `power`"
    ]
    unsaved = {(root / "beacon.toml").resolve(): TOML + 'mod_commands = ["power"]\n'}
    assert check_project(root, unsaved).diagnostics == ()


def test_a_project_with_a_broken_beacon_toml_is_still_checked(tmp_path: Path) -> None:
    broken = MAIN.replace("twice(N)", "twise(N)")
    root = write_project(
        tmp_path, {**FILES, "beacon.toml": "namespace = 3\n", "src/main.bcon": broken}
    )
    result = check_project(root)
    assert [item.span.file.name for item in result.diagnostics] == ["beacon.toml", "src/main.bcon"]
    assert result.project is not None and result.project.config is None


def test_a_folder_that_is_no_project_cannot_be_checked(tmp_path: Path) -> None:
    with pytest.raises(NoProjectError):
        check_project(tmp_path)


# --- one file on its own -----------------------------------------------------


def test_a_file_on_its_own_is_checked_as_the_only_file_of_a_project() -> None:
    text = "int total = 0\n\nvoid f() {\n    total = g()\n    /sey hi\n    f()\n}\n"
    result = check_source(text_source("notes.bcon", text))
    assert result.project is None
    assert lines(result) == [
        "notes.bcon:4:13: there is no function called `g` here",
        "notes.bcon:5:6: Minecraft 1.21.1 has no command `sey`",
        "notes.bcon:6:5: `f` calls itself",
    ]
    assert [module.path for module, _ in result.files] == [("main",)]
    assert ("main", "f") in result.declarations.symbols
    assert [(written(use), use.kind) for use in result.uses] == [
        ("total", "a variable"),
        ("f", "a function"),
    ]


def test_a_file_on_its_own_knows_no_command_of_a_mod() -> None:
    result = check_source(text_source("a.bcon", "void f() {\n    /power grant @s a:b\n}\n"))
    assert lines(result) == ["a.bcon:2:6: Minecraft 1.21.1 has no command `power`"]


def test_a_file_on_its_own_cannot_reach_another_file() -> None:
    result = check_source(text_source("a.bcon", "import game.round\n"))
    assert lines(result) == ["a.bcon:1:8: there is no file `src/game/round.bcon`"]


# --- the version a check is for -----------------------------------------------


def test_a_check_is_for_the_version_the_project_names(tmp_path: Path, another_version: str) -> None:
    main = "void go() {\n    /say hi\n}\n"
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": main})
    usual = check_project(root)
    assert usual.target.version == "1.21.1"
    assert usual.diagnostics == ()

    # The made-up version has one command, `hello`.
    toml = TOML + f'target = "{another_version}"\n'
    other = check_project(root, {root.resolve() / "beacon.toml": toml})
    assert other.target.version == another_version
    assert [item.message for item in other.diagnostics] == ["Minecraft 9.9 has no command `say`"]


def test_a_check_with_a_wrong_target_goes_on_with_the_usual_version(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML + 'target = "1.8"\n', "src/main.bcon": "void go() {\n}\n"}
    result = check_project(write_project(tmp_path, files))
    assert result.target.version == "1.21.1"
    assert [item.message for item in result.diagnostics] == [
        "`1.8` is not a Minecraft version Beacon can build for"
    ]


def test_a_file_on_its_own_is_checked_for_the_usual_version() -> None:
    result = check_source(text_source("lonely.bcon", "void go() {\n    /say hi\n}\n"))
    assert result.target.version == "1.21.1"
