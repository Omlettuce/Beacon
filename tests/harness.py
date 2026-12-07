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
