"""Helpers shared by the tests.

Two kinds of test compare the compiler's work with files kept in the repo:

- A snapshot test builds a project and compares the datapack with an
  `expected/` folder, byte for byte.
- An error test builds a project that has mistakes in it and compares the
  messages, as they would be printed, with a text file.

Run `pytest --update-snapshots` to rewrite the expected side from what the
compiler produces now. Read the diff before committing it.
"""

from __future__ import annotations

import difflib
from collections.abc import Mapping
from pathlib import Path

import pytest

from beaconmc import checked, origins
from beaconmc.analysis import analyse
from beaconmc.callgraph import check_recursion
from beaconmc.compiler import with_blocks
from beaconmc.declarations import collect
from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.ir import Program
from beaconmc.lower import lower
from beaconmc.parser import parse
from beaconmc.project import Module, load_project
from beaconmc.source import SourceFile
from beaconmc.syntax import File
from beaconmc.target import DEFAULT_TARGET

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"
CASES = Path(__file__).resolve().parent / "cases"


def _shown(path: Path) -> str:
    """A path as a failure message names it: relative to the repo when it is inside it."""
    try:
        return path.relative_to(REPO).as_posix()
    except ValueError:
        return path.as_posix()


def read_tree(folder: Path) -> dict[str, bytes]:
    """Every file under a folder, by its path relative to the folder with forward slashes."""
    if not folder.is_dir():
        return {}
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def write_tree(folder: Path, files: Mapping[str, bytes]) -> None:
    """Make a folder hold exactly these files."""
    for name in read_tree(folder).keys() - files.keys():
        (folder / name).unlink()
    for name, data in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for path in sorted(folder.rglob("*"), reverse=True):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()


def write_project(root: Path, files: Mapping[str, str | bytes]) -> Path:
    """Create a project folder for a test. Text is written as UTF-8 exactly as given."""
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
    return root


def _diff(name: str, expected: bytes, actual: bytes) -> str:
    try:
        expected_text = expected.decode("utf-8")
        actual_text = actual.decode("utf-8")
    except UnicodeDecodeError:
        return f"{name}: the files differ and are not text"
    if expected_text.replace("\r\n", "\n") == actual_text.replace("\r\n", "\n"):
        return f"{name}: the files differ only in their line ends (CRLF against LF)"
    lines = difflib.unified_diff(
        expected_text.splitlines(keepends=True),
        actual_text.splitlines(keepends=True),
        fromfile=f"expected/{name}",
        tofile=f"built/{name}",
    )
    return "".join(line if line.endswith("\n") else line + "\n" for line in lines).rstrip("\n")


def check_pack(actual: Mapping[str, bytes], expected_folder: Path, *, update: bool) -> None:
    """Fail unless the built files are exactly the files in the expected folder."""
    if update:
        write_tree(expected_folder, actual)
        return
    expected = read_tree(expected_folder)
    problems: list[str] = []
    problems += [f"{name}: expected, but not built" for name in sorted(expected.keys() - actual)]
    problems += [f"{name}: built, but not expected" for name in sorted(actual.keys() - expected)]
    for name in sorted(expected.keys() & actual.keys()):
        if expected[name] != actual[name]:
            problems.append(_diff(name, expected[name], actual[name]))
    if problems:
        where = _shown(expected_folder)
        pytest.fail(f"the built pack differs from {where}\n\n" + "\n\n".join(problems), False)


def check_text(actual: str, expected_file: Path, *, update: bool) -> None:
    """Fail unless the text is exactly the content of the expected file."""
    if update:
        expected_file.write_bytes(actual.encode("utf-8"))
        return
    if not expected_file.is_file():
        pytest.fail(f"{_shown(expected_file)} does not exist", False)
    expected = expected_file.read_bytes().decode("utf-8").replace("\r\n", "\n")
    if expected != actual:
        diff = difflib.unified_diff(
            expected.splitlines(keepends=True),
            actual.splitlines(keepends=True),
            fromfile=_shown(expected_file),
            tofile="reported",
        )
        pytest.fail("".join(diff), False)


# --- running the first stages of the compiler --------------------------------


def parse_sources(sources: Mapping[str, str]) -> tuple[list[tuple[Module, File]], Diagnostics]:
    """Parse source files given by their place under `src/`, as in `{"game/round": "..."}`."""
    diagnostics = Diagnostics()
    files: list[tuple[Module, File]] = []
    for path in sorted(tuple(name.split("/")) for name in sources):
        name = "/".join(path)
        source = SourceFile(f"src/{name}.bcon", sources[name])
        files.append((Module(path, source), parse(source, diagnostics)))
    return files, diagnostics


def analyse_sources(sources: Mapping[str, str]) -> tuple[checked.Program, Diagnostics]:
    """Parse and check source files, and look for functions that call themselves."""
    files, diagnostics = parse_sources(sources)
    program = analyse(files, collect(files, diagnostics), diagnostics)
    check_recursion(program, diagnostics)
    return program, diagnostics


def checked_sources(sources: Mapping[str, str]) -> checked.Program:
    """The checked tree of source files that have nothing wrong with them."""
    program, diagnostics = analyse_sources(sources)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    return program


def lower_sources(sources: Mapping[str, str], namespace: str = "demo") -> Program:
    """The intermediate representation of source files that have nothing wrong with them."""
    return lower(namespace, checked_sources(sources))


def lower_project(root: Path) -> Program:
    """The intermediate representation of a project folder that has nothing wrong with it."""
    diagnostics = Diagnostics()
    project = load_project(root, diagnostics)
    assert project.config is not None
    files = [(module, parse(module.source, diagnostics)) for module in project.modules]
    program = analyse(files, collect(files, diagnostics), diagnostics)
    build = None
    if project.config.origins is not None:
        # With the Origins module, the file of each power, as a build adds it.
        build = origins.resolve_build(project.config.origins, DEFAULT_TARGET, diagnostics)
        assert build is not None
        program = with_blocks(program, build, project.config.namespace, diagnostics)
    check_recursion(program, diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    return lower(project.config.namespace, program, build)
