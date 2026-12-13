"""Tests that compare the compiler's work with files kept in `tests/cases/` and `examples/`.

`tests/cases/errors/<name>.bcon` is one source file with mistakes in it. It is
built as `src/main.bcon` of a project whose namespace is `test`, and the
messages are compared with `<name>.txt`.

`tests/cases/projects/<name>/` is a whole project. With an `expected/` folder
it must build, and the pack is compared with that folder. With an
`expected.txt` it must fail, and the messages are compared with that file.

Run `pytest --update-snapshots` to rewrite the expected side.
"""

from pathlib import Path

import pytest

from beaconmc.compiler import compile_project
from beaconmc.diagnostics import render_all
from harness import CASES, EXAMPLES, check_pack, check_text, write_project

ERROR_FILES = sorted((CASES / "errors").glob("*.bcon"))
PROJECTS = sorted(path for path in (CASES / "projects").iterdir() if path.is_dir())

# The examples the compiler can build so far, which is all of them. One that
# is added before the compiler can build it is left out of this list, and
# then only has to fail with messages that point into its source.
BUILDABLE_EXAMPLES = [
    "cooldown",
    "countdown",
    "hello",
    "kill_counter",
    "maths",
    "mixed",
    "multifile",
    "raycast",
    "sway",
    "tail",
]
OTHER_EXAMPLES = sorted(
    path.name
    for path in EXAMPLES.iterdir()
    if path.is_dir() and path.name not in BUILDABLE_EXAMPLES
)


def _name(path: Path) -> str:
    return path.stem


@pytest.mark.parametrize("source", ERROR_FILES, ids=_name)
def test_error_file(source: Path, tmp_path: Path, update_snapshots: bool) -> None:
    files = {"beacon.toml": 'namespace = "test"\n', "src/main.bcon": source.read_bytes()}
    result = compile_project(write_project(tmp_path, files))
    assert result.pack is None
    assert result.errors > 0
    check_text(render_all(result.diagnostics), source.with_suffix(".txt"), update=update_snapshots)


@pytest.mark.parametrize("project", PROJECTS, ids=_name)
def test_project(project: Path, update_snapshots: bool) -> None:
    result = compile_project(project)
    messages = render_all(result.diagnostics)
    expected_messages = project / "expected.txt"
    expected_pack = project / "expected"
    if update_snapshots and not expected_messages.exists() and not expected_pack.exists():
        # A new case: which kind it is follows from whether it builds.
        (expected_messages.touch if result.pack is None else expected_pack.mkdir)()

    if expected_messages.exists():
        assert result.pack is None, "this project was expected to fail, and it built"
        check_text(messages, expected_messages, update=update_snapshots)
    else:
        assert result.pack is not None, messages
        check_pack(result.pack.files, expected_pack, update=update_snapshots)


@pytest.mark.parametrize("name", BUILDABLE_EXAMPLES)
def test_example_builds_to_its_expected_pack(name: str, update_snapshots: bool) -> None:
    result = compile_project(EXAMPLES / name)
    assert result.pack is not None, render_all(result.diagnostics)
    assert result.diagnostics == ()
    check_pack(result.pack.files, EXAMPLES / name / "expected", update=update_snapshots)


@pytest.mark.parametrize("name", OTHER_EXAMPLES)
def test_example_that_cannot_be_built_yet_fails_cleanly(name: str) -> None:
    """The parser must get through real programs it cannot build, and say so with positions."""
    result = compile_project(EXAMPLES / name)
    assert result.pack is None
    assert result.errors > 0
    for diagnostic in result.diagnostics:
        assert diagnostic.span.file.name.startswith("src/")
        assert diagnostic.span.line >= 1
