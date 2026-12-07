"""The `beaconmc` command."""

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
        "src/main.bcon:2:5: error: expected a command, not `say`\n"
        "    2 |     say hi\n"
        "      |     ^^^\n"
        "  hint: A command starts with `/` and has a line to itself.\n"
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


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"beaconmc {beaconmc.__version__}\n"


@pytest.mark.parametrize("arguments", [[], ["frobnicate"], ["build", "a", "b"]])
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
