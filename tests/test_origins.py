"""The Origins module: switching it on, its settings, and the build of Origins it follows.

The checks of the files it knows, powers, origins and layers, are in
`test_origins_files.py`.
"""

from pathlib import Path

import pytest

from beaconmc import origins
from beaconmc.cli import main
from beaconmc.compiler import build_project, compile_project
from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.origins import OriginsError, build_for, build_key, load_build, read_build
from beaconmc.project import Project, load_project
from beaconmc.scaffold import LAYER_NAME, create_project
from harness import write_project

TOML = 'namespace = "demo"\n'
WITH_ORIGINS = TOML + 'modules = ["origins"]\n'
BUILD = "1.13.0-pre.4"


def load(root: Path) -> tuple[Project, Diagnostics]:
    diagnostics = Diagnostics()
    return load_project(root, diagnostics), diagnostics


def shown(root: Path) -> str:
    _, diagnostics = load(root)
    return render_all(diagnostics.in_order())


# --- the data of a build -------------------------------------------------------


def test_the_build_beacon_comes_with() -> None:
    build = load_build(BUILD)
    assert build.version == BUILD
    assert build.apoli == "2.12.0-pre.4"
    assert build.minecraft == ("1.21.1",)
    assert build.commands == ("origin", "power", "resource")
    assert build.default_namespace == "apoli"
    assert build.namespace_aliases == (("origins", "apoli"),)
    assert build.folder("power") == "powers"
    assert build.folder("origin") == "origins"
    assert build.folder("layer") == "origin_layers"
    assert origins.available_builds() == (BUILD,)


def test_the_build_for_a_version_of_minecraft() -> None:
    found = build_for("1.21.1")
    assert found is not None and found.version == BUILD
    assert build_for("1.20.1") is None


def test_builds_sort_in_the_order_of_release() -> None:
    written = [
        "1.13.0",
        "1.13.0-pre.4",
        "1.12.10",
        "1.13.0-alpha.12",
        "1.13.0-pre.10",
        "1.13.0-rc.1",
    ]
    assert sorted(written, key=build_key) == [
        "1.12.10",
        "1.13.0-alpha.12",
        "1.13.0-pre.4",
        "1.13.0-pre.10",
        "1.13.0-rc.1",
        "1.13.0",
    ]


@pytest.mark.parametrize("version", ["", "1.13.0-", "1.13.0-snapshot.1", "one"])
def test_a_build_that_is_not_one(version: str) -> None:
    with pytest.raises(OriginsError):
        build_key(version)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('version = "2.0"\napoli = "x"\n', "needs `version`, `apoli`"),
        (
            'version = "2.1"\napoli = "x"\nminecraft = ["1.21.1"]\ncommands = []\n'
            'default_namespace = "a"\nnamespace_aliases = {}\n'
            '[folders]\npower = "p"\norigin = "o"\nlayer = "l"\n',
            "says build '2.1', but is named '2.0'",
        ),
        (
            'version = "2.0"\napoli = "x"\nminecraft = "1.21.1"\ncommands = []\n'
            'default_namespace = "a"\nnamespace_aliases = {}\n'
            '[folders]\npower = "p"\norigin = "o"\nlayer = "l"\n',
            "`minecraft` must be a list of words",
        ),
        ("version = ", "2.0.toml"),
    ],
)
def test_a_data_file_with_a_mistake(text: str, message: str) -> None:
    with pytest.raises(OriginsError, match=message):
        read_build(text, "2.0.toml", "2.0")


# --- switching the module on ---------------------------------------------------------


def test_a_project_has_no_module_unless_it_says_so(tmp_path: Path) -> None:
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": TOML}))
    assert project.config is not None
    assert project.config.modules == ()
    assert project.config.origins is None
    assert not diagnostics.in_order()


def test_modules_switches_origins_on(tmp_path: Path) -> None:
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": WITH_ORIGINS}))
    assert not diagnostics.in_order()
    assert project.config is not None
    assert project.config.modules == ("origins",)
    settings = project.config.origins
    assert settings is not None
    assert settings.version is None
    assert (settings.span.line, settings.span.column) == (2, 12)


@pytest.mark.parametrize("value", ['"origins"', "[1]", "true"])
def test_modules_that_are_not_a_list_of_names(tmp_path: Path, value: str) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML + f"modules = {value}\n"})
    assert shown(root) == (
        "beacon.toml:2:11: error: `modules` must be a list of module names in quotes\n"
        f"    2 | modules = {value}\n"
        f"      |           {'^' * len(value)}\n"
        '  hint: For example: `modules = ["origins"]`.\n'
    )


def test_a_module_beacon_does_not_have(tmp_path: Path) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML + 'modules = ["origins", "pehkui"]\n'})
    assert shown(root) == (
        "beacon.toml:2:23: error: Beacon has no module called `pehkui`\n"
        '    2 | modules = ["origins", "pehkui"]\n'
        "      |                       ^^^^^^^^\n"
        "  hint: Beacon has one module so far: `origins`, for the Origins mod.\n"
    )


def test_a_module_written_with_capitals(tmp_path: Path) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML + 'modules = ["Origins"]\n'})
    assert shown(root).startswith(
        "beacon.toml:2:12: error: Beacon has no module called `Origins`\n"
    )
    assert shown(root).endswith("  hint: Did you mean `origins`?\n")


def test_a_module_listed_twice(tmp_path: Path) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML + "modules = ['origins', 'origins']\n"})
    project, diagnostics = load(root)
    assert project.config is not None and project.config.modules == ("origins",)
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:2:12: warning: `origins` is listed twice in `modules`\n"
        "    2 | modules = ['origins', 'origins']\n"
        "      |            ^^^^^^^^^\n"
        "  hint: A module is switched on once. Remove one of the two.\n"
    )


def test_settings_for_a_module_that_is_not_switched_on(tmp_path: Path) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML + f'\n[origins]\nversion = "{BUILD}"\n'})
    assert shown(root) == (
        "beacon.toml:3:2: error: `[origins]` gives settings for the Origins module, "
        "which is not switched on\n"
        "    3 | [origins]\n"
        "      |  ^^^^^^^\n"
        '  hint: Switch it on with `modules = ["origins"]`, or remove the table.\n'
    )


# --- the settings of the module ------------------------------------------------------


def test_version_names_the_build(tmp_path: Path) -> None:
    toml = WITH_ORIGINS + f'\n[origins]\nversion = "{BUILD}"\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert not diagnostics.in_order()
    assert project.config is not None and project.config.origins is not None
    assert project.config.origins.version == BUILD
    span = project.config.origins.version_span
    assert span is not None and (span.line, span.column) == (5, 11)


def test_an_empty_table_of_settings(tmp_path: Path) -> None:
    project, diagnostics = load(
        write_project(tmp_path, {"beacon.toml": WITH_ORIGINS + "\n[origins]\n"})
    )
    assert not diagnostics.in_order()
    assert project.config is not None and project.config.origins is not None
    assert project.config.origins.version is None


def test_a_build_beacon_has_no_data_for(tmp_path: Path) -> None:
    toml = WITH_ORIGINS + '\n[origins]\nversion = "1.10.0"\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:5:11: error: Beacon has no data for Origins `1.10.0`\n"
        '    5 | version = "1.10.0"\n'
        "      |           ^^^^^^^^\n"
        f"  hint: Beacon knows Origins {BUILD} for Minecraft 1.21.1. Leave `version` out "
        "to take the build that goes with `target`.\n"
    )


def test_a_version_that_is_not_text(tmp_path: Path) -> None:
    toml = WITH_ORIGINS + "\n[origins]\nversion = 1.13\n"
    assert shown(write_project(tmp_path, {"beacon.toml": toml})) == (
        "beacon.toml:5:11: error: `version` must be a build of Origins in quotes\n"
        "    5 | version = 1.13\n"
        "      |           ^^^^\n"
        f'  hint: For example: `version = "{BUILD}"`.\n'
    )


def test_a_setting_the_module_does_not_have(tmp_path: Path) -> None:
    toml = WITH_ORIGINS + "\n[origins]\nstrict = true\n"
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:5:10: error: `strict` is not a setting of the Origins module\n"
        "    5 | strict = true\n"
        "      |          ^^^^\n"
        "  hint: The Origins module has one setting so far, `version`: "
        "the build of Origins the pack is for.\n"
    )


def test_origins_that_is_not_a_table(tmp_path: Path) -> None:
    toml = WITH_ORIGINS + 'origins = "1.13"\n'
    assert shown(write_project(tmp_path, {"beacon.toml": toml})) == (
        "beacon.toml:3:11: error: `origins` must be a table of settings for the Origins module\n"
        '    3 | origins = "1.13"\n'
        "      |           ^^^^^^\n"
        "  hint: Write the settings below a line `[origins]`, one to a line, "
        f'such as `version = "{BUILD}"`.\n'
    )


# --- the build and the version of Minecraft ------------------------------------------


def test_no_build_of_origins_for_the_target(tmp_path: Path, another_version: str) -> None:
    toml = WITH_ORIGINS + f'target = "{another_version}"\n'
    files = {"beacon.toml": toml, "src/main.bcon": "void go() {\n}\n"}
    result = compile_project(write_project(tmp_path, files))
    assert render_all(result.diagnostics) == (
        f"beacon.toml:2:12: error: Beacon has no build of Origins for Minecraft {another_version}\n"
        '    2 | modules = ["origins"]\n'
        "      |            ^^^^^^^^^\n"
        f"  hint: Beacon knows Origins {BUILD} for Minecraft 1.21.1.\n"
    )
    assert result.pack is None


def test_a_build_that_does_not_run_on_the_target(tmp_path: Path, another_version: str) -> None:
    toml = WITH_ORIGINS + f'target = "{another_version}"\n\n[origins]\nversion = "{BUILD}"\n'
    files = {"beacon.toml": toml, "src/main.bcon": "void go() {\n}\n"}
    result = compile_project(write_project(tmp_path, files))
    assert render_all(result.diagnostics) == (
        f"beacon.toml:6:11: error: Origins {BUILD} does not run on Minecraft {another_version}\n"
        f'    6 | version = "{BUILD}"\n'
        "      |           ^^^^^^^^^^^^^^\n"
        "  hint: It runs on Minecraft 1.21.1. Leave `version` out to take the build that "
        "goes with the version the pack is built for.\n"
    )


# --- the commands of Origins ---------------------------------------------------------


def test_the_module_lets_the_commands_of_origins_through(tmp_path: Path) -> None:
    source = (
        "void grant() {\n"
        "    /power grant @s demo:main/glide\n"
        "    /execute as @a run resource set @s demo:main/bar 3\n"
        "    /origin set @s origins:origin demo:main/fox\n"
        "}\n"
    )
    files = {"beacon.toml": WITH_ORIGINS, "src/main.bcon": source}
    result = compile_project(write_project(tmp_path, files))
    assert result.diagnostics == ()
    assert result.pack is not None
    lines = result.pack.files["data/demo/function/main/grant.mcfunction"].decode().splitlines()
    assert "power grant @s demo:main/glide" in lines


def test_without_the_module_the_commands_of_origins_are_refused(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/main.bcon": "void grant() {\n    /power list @s\n}\n"}
    result = compile_project(write_project(tmp_path, files))
    assert render_all(result.diagnostics).endswith(
        "  hint: `power` is a command of the Origins mod. Switch on Beacon's module for it "
        'in beacon.toml: `modules = ["origins"]`.\n'
    )


# --- starting a project --------------------------------------------------------------


def test_init_with_the_origins_module(tmp_path: Path) -> None:
    root = tmp_path / "glow"
    made = create_project(root, modules=("origins",))
    assert made.created == ("beacon.toml", "src/main.bcon", LAYER_NAME, ".gitignore")
    assert 'modules = ["origins"]\n' in (root / "beacon.toml").read_text(encoding="utf-8")
    assert (root / LAYER_NAME).read_text(encoding="utf-8") == (
        '{\n  "replace": false,\n  "origins": ["glow:main/spark"]\n}\n'
    )
    built = build_project(root)
    assert built.diagnostics == (), render_all(built.diagnostics)
    assert built.pack is not None
    files = built.pack.files
    assert "data/glow/powers/main/sparks.json" in files
    assert "data/glow/origins/main/spark.json" in files
    assert "data/origins/origin_layers/origin.json" in files
    assert "data/glow/function/main/sparks.mcfunction" in files
    assert b'"command": "function glow:main/sparks"' in files["data/glow/powers/main/sparks.json"]


def test_init_writes_no_layer_where_there_are_source_files(tmp_path: Path) -> None:
    root = write_project(tmp_path, {"src/game.bcon": "void go() {\n}\n"})
    made = create_project(root, "demo", ("origins",))
    assert made.created == ("beacon.toml", ".gitignore")


def test_init_without_a_module_switches_none_on(tmp_path: Path) -> None:
    create_project(tmp_path, "demo")
    assert "modules" not in (tmp_path / "beacon.toml").read_text(encoding="utf-8")
    assert not (tmp_path / LAYER_NAME).exists()


def test_the_command_line_takes_a_module(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["init", "glow", "--module", "origins"]) == 0
    out = capsys.readouterr().out
    assert f"  wrote {LAYER_NAME}\n" in out
    assert main(["build", "glow"]) == 0


def test_the_command_line_refuses_a_module_beacon_does_not_have(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as stopped:
        main(["init", "glow", "--module", "pehkui"])
    assert stopped.value.code == 2
    assert "invalid choice: 'pehkui'" in capsys.readouterr().err
