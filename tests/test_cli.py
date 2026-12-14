"""The `beaconmc` command."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import beaconmc
from beaconmc.cli import main
from harness import write_project

TOML = 'namespace = "demo"\n'
MAIN = "on load {\n    /say loaded\n}\n"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return write_project(tmp_path / "project", {"beacon.toml": TOML, "src/main.bcon": MAIN})


def test_build_a_given_folder(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", str(project)]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out.startswith("Built `demo` into ")
    assert captured.out.endswith(": 3 files (3 written, 0 unchanged).\n")
    assert (project / "build" / "pack.mcmeta").is_file()


def test_build_the_current_folder(
    project: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(project)
    assert main(["build"]) == 0
    assert capsys.readouterr().out == "Built `demo` into build: 3 files (3 written, 0 unchanged).\n"
    assert main(["build"]) == 0
    assert capsys.readouterr().out == "Built `demo` into build: 3 files (0 written, 3 unchanged).\n"


def test_build_accepts_the_path_of_beacon_toml(project: Path) -> None:
    assert main(["build", str(project / "beacon.toml")]) == 0
    assert (project / "build" / "pack.mcmeta").is_file()


def test_removed_files_are_counted(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", str(project)]) == 0
    write_project(project, {"src/main.bcon": "void hi() {\n}\n"})
    capsys.readouterr()
    assert main(["build", str(project)]) == 0
    assert capsys.readouterr().out.endswith(": 2 files (1 written, 1 unchanged, 2 removed).\n")


def test_errors_are_printed_and_the_exit_code_is_1(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_project(project, {"src/main.bcon": "on load {\n    say hi\n}\n\n}\n"})
    assert main(["build", str(project)]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "src/main.bcon:2:9: error: expected `=` or `(` after `say`, not `hi`\n"
        "    2 |     say hi\n"
        "      |         ^^\n"
        "  hint: To store a value write `say = ...`, and to call a function write `say()`. "
        "A command starts with `/`.\n"
        "\n"
        "src/main.bcon:5:1: error: this `}` does not close anything\n"
        "    5 | }\n"
        "      | ^\n"
        "  hint: Remove it, or check that the block above it did not end too early.\n"
        "\n"
        "Build failed: 2 errors.\n"
    )
    assert not (project / "build").exists()


def test_a_warning_does_not_fail_the_build(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    project = write_project(tmp_path, {"beacon.toml": TOML})
    assert main(["build", str(project)]) == 0
    captured = capsys.readouterr()
    assert "warning: this project has no `.bcon` files in `src/`" in captured.err
    assert captured.out.endswith(": 1 file (1 written, 0 unchanged), with 1 warning.\n")


def test_a_folder_without_beacon_toml(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", str(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("beaconmc: error: there is no beacon.toml in ")
    assert captured.err.endswith("  hint: `beaconmc init` starts a new project in a folder.\n")


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"beaconmc {beaconmc.__version__}\n"


@pytest.mark.parametrize(
    "arguments",
    [[], ["frobnicate"], ["build", "a", "b"], ["watch", "a", "b"], ["init", "a", "b"]],
)
def test_wrong_usage_exits_with_2(arguments: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(arguments)
    assert exit_info.value.code == 2
    assert "usage: beaconmc" in capsys.readouterr().err


def test_run_as_a_module(project: Path) -> None:
    """`python -m beaconmc` is the same command, with the exit code passed on."""
    run = subprocess.run(
        [sys.executable, "-m", "beaconmc", "build", str(project)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.startswith("Built `demo` into ")
    version = subprocess.run(
        [sys.executable, "-m", "beaconmc", "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (version.returncode, version.stdout) == (0, f"beaconmc {beaconmc.__version__}\n")


# --- init --------------------------------------------------------------------


def test_init_starts_a_project_that_builds(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["init", "sky_wars"]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == (
        "Started the project `sky_wars` in sky_wars.\n"
        "  wrote beacon.toml\n"
        "  wrote src/main.bcon\n"
        "  wrote .gitignore\n"
        "Build it with `beaconmc build sky_wars`.\n"
    )
    assert main(["build", "sky_wars"]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == (
        "Built `sky_wars` into sky_wars/build: 4 files (4 written, 0 unchanged).\n"
    )


def test_init_in_the_current_folder_with_a_namespace(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["init", "--namespace", "demo"]) == 0
    assert capsys.readouterr().out == (
        "Started the project `demo` in this folder.\n"
        "  wrote beacon.toml\n"
        "  wrote src/main.bcon\n"
        "  wrote .gitignore\n"
        "Build it with `beaconmc build`.\n"
    )


def test_init_says_which_files_it_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    write_project(tmp_path / "my pack", {".gitignore": "*.log\n", "src/main.bcon": ""})
    monkeypatch.chdir(tmp_path)
    assert main(["init", "my pack"]) == 0
    assert capsys.readouterr().out == (
        "Started the project `my_pack` in my pack.\n"
        "  wrote beacon.toml\n"
        "  kept  .gitignore, which was already there\n"
        "  Add `build/` to .gitignore to keep the built pack out of git.\n"
        'Build it with `beaconmc build "my pack"`.\n'
    )


def test_init_says_nothing_about_a_gitignore_that_names_the_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_project(tmp_path, {".gitignore": "/build/\n"})
    assert main(["init", str(tmp_path), "--namespace", "demo"]) == 0
    assert "Add `build/`" not in capsys.readouterr().out


def test_init_refuses_a_folder_that_is_a_project(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["init", str(project)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("beaconmc: error: there is already a beacon.toml in ")
    assert (project / "beacon.toml").read_bytes() == TOML.encode()


def test_init_refuses_a_namespace_that_is_not_allowed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["init", str(tmp_path / "pack"), "--namespace", "My Pack"]) == 2
    assert capsys.readouterr().err == (
        "beaconmc: error: `My Pack` cannot be a namespace. A namespace must use `a-z`, `0-9` "
        "and `_`, and start with a letter. Try `my_pack`\n"
    )
    assert not (tmp_path / "pack").exists()


# --- watch -------------------------------------------------------------------


def test_watch_builds_again_and_keeps_going_after_a_failed_build(
    project: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    steps = [
        lambda: write_project(project, {"src/main.bcon": "on load {\n    say hi\n}\n"}),
        None,  # the save is over: this build fails
        lambda: write_project(project, {"src/main.bcon": MAIN + "\nvoid hi() {\n}\n"}),
        None,  # this one works again
    ]

    def wait() -> None:
        if not steps:
            raise KeyboardInterrupt  # what Ctrl+C does
        step = steps.pop(0)
        if step is not None:
            step()

    monkeypatch.setattr("beaconmc.watch.wait", wait)
    monkeypatch.chdir(project)
    assert main(["watch"]) == 0
    captured = capsys.readouterr()
    assert captured.out == (
        "Built `demo` into build: 3 files (3 written, 0 unchanged).\n"
        "Watching beacon.toml, src/ and data/ for changes. Press Ctrl+C to stop.\n"
        "\nChanged: src/main.bcon\n"
        "\nChanged: src/main.bcon\n"
        "Built `demo` into build: 4 files (1 written, 3 unchanged).\n"
        "\nStopped watching.\n"
    )
    assert captured.err.startswith("src/main.bcon:2:9: error: expected `=` or `(` after `say`")
    assert captured.err.endswith("Build failed: 1 error.\n")


def test_watch_needs_a_project(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["watch", str(tmp_path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("beaconmc: error: there is no beacon.toml in ")


def test_the_help_names_the_language_server(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    assert exit_info.value.code == 0
    assert "lsp       start the language server, for an editor" in capsys.readouterr().out

    with pytest.raises(SystemExit) as exit_info:
        main(["lsp", "--help"])
    assert exit_info.value.code == 0
    assert "An editor runs this command itself" in capsys.readouterr().out


def test_the_language_server_takes_no_folder(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["lsp", "some/folder"])
    assert exit_info.value.code == 2
    assert "usage: beaconmc" in capsys.readouterr().err


# --- the version to build for ------------------------------------------------


def pack_format(project: Path) -> int:
    """The pack format the last build wrote into `pack.mcmeta`."""
    text = (project / "build" / "pack.mcmeta").read_text(encoding="utf-8")
    found: int = json.loads(text)["pack"]["pack_format"]
    return found


def test_a_project_is_built_for_the_version_beacon_toml_names(
    project: Path, another_version: str, capsys: pytest.CaptureFixture[str]
) -> None:
    hello = "on load {\n    /hello world\n}\n"
    write_project(
        project,
        {"beacon.toml": TOML + f'target = "{another_version}"\n', "src/main.bcon": hello},
    )
    assert main(["build", str(project)]) == 0, capsys.readouterr().err
    assert pack_format(project) == 99


def test_target_on_the_command_line_wins_over_beacon_toml(
    project: Path, another_version: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # `say` is a command of 1.21.1, and the made-up version only has `hello`.
    assert main(["build", str(project)]) == 0
    assert pack_format(project) == 48
    capsys.readouterr()

    assert main(["build", str(project), "--target", another_version]) == 1
    assert "error: Minecraft 9.9 has no command `say`" in capsys.readouterr().err

    write_project(project, {"beacon.toml": TOML + f'target = "{another_version}"\n'})
    assert main(["build", "--target", "1.21.1", str(project)]) == 0
    assert pack_format(project) == 48


def test_build_for_minecraft_1_20_1(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["build", str(project)]) == 0
    assert (project / "build" / "data" / "demo" / "function").is_dir()
    assert main(["build", str(project), "--target", "1.20.1"]) == 0
    assert capsys.readouterr().err == ""
    assert pack_format(project) == 15
    # The folders of 1.20.1, and nothing left over from the build for 1.21.1.
    assert (project / "build" / "data" / "demo" / "functions").is_dir()
    assert (project / "build" / "data" / "minecraft" / "tags" / "functions").is_dir()
    assert not (project / "build" / "data" / "demo" / "function").exists()
    assert not (project / "build" / "data" / "minecraft" / "tags" / "function").exists()


@pytest.mark.parametrize("command", ["build", "watch"])
@pytest.mark.parametrize("version", ["1.8", "1.21", "latest"])
def test_a_target_on_the_command_line_that_beacon_has_no_data_for(
    command: str, version: str, project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([command, str(project), "--target", version]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"beaconmc: error: `{version}` is not a Minecraft version Beacon can build for\n"
        "  hint: Beacon can build for Minecraft 1.20.1 and 1.21.1.\n"
    )
    assert not (project / "build").exists()


def test_watch_builds_for_the_target_on_the_command_line(
    project: Path,
    another_version: str,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def wait() -> None:
        raise KeyboardInterrupt  # what Ctrl+C does

    monkeypatch.setattr("beaconmc.watch.wait", wait)
    assert main(["watch", str(project), "--target", another_version]) == 0
    assert "error: Minecraft 9.9 has no command `say`" in capsys.readouterr().err


@pytest.mark.parametrize("command", ["build", "watch"])
def test_the_help_names_the_target(command: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main([command, "--help"])
    assert exit_info.value.code == 0
    shown = " ".join(capsys.readouterr().out.split())
    assert "--target VERSION" in shown
    assert "the Minecraft version to build for, such as 1.21.1" in shown


@pytest.mark.parametrize("command", ["init", "lsp"])
def test_only_a_build_takes_a_target(command: str, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main([command, "--target", "1.21.1"])
    assert exit_info.value.code == 2
    assert "usage: beaconmc" in capsys.readouterr().err
