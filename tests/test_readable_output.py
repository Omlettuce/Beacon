"""A person can find their way around the built pack, and it does not change without a reason.

Two promises of `docs/output.md` are tested here over whole packs:

- Every function the compiler makes starts with a comment that names the
  source line it came from.
- The names in the pack only depend on the source. Building again gives the
  same files, and code added elsewhere does not rename what was there.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest

from beaconmc import maths
from beaconmc.compiler import compile_project
from beaconmc.diagnostics import render_all
from beaconmc.emit import MANIFEST_NAME
from beaconmc.lower import DIMENSION_COMMENT, RESTART_COMMENT
from harness import CASES, EXAMPLES, read_tree, write_project
from test_cases import BUILDABLE_EXAMPLES

PROJECTS = sorted(
    [path for path in (CASES / "projects").iterdir() if (path / "expected").is_dir()]
    + [EXAMPLES / name for name in BUILDABLE_EXAMPLES],
    key=lambda path: path.name,
)

SETUP_COMMENT = "# Setup: runs first on load. It creates the objectives and the starting values."
TRACK_COMMENT = "# Tracking: runs first every tick. It reads the per-entity values that track data."
HEADER = re.compile(r"# (src/[a-z0-9_/]+\.bcon):([0-9]+)  (.+)")

# A generated function with no header of its own says what it is instead.
MACRO_TEXT = "command with inserted values"
# Other lines that insert a value from the game: what on the line holds the `${...}`.
OTHER_MACRO_TEXTS = {
    f"{what} with inserted values" for what in ("header", "test", "move", "selector")
}
DESCRIBED = (
    "the body of ",
    "the test that repeats ",
    "the right-hand side of ",
    "the `tp` for ",
    "the `data` command for ",
    "the test in a `when`: ",
    "the code after ",
    "the stop for ",
    "the start for ",
    "the restart of ",
)


def _built(project: Path) -> Mapping[str, bytes]:
    result = compile_project(project)
    assert result.pack is not None, render_all(result.diagnostics)
    return result.pack.files


def _functions(pack: Mapping[str, bytes]) -> dict[str, list[str]]:
    """The lines of every function file in a pack."""
    return {
        name: data.decode("utf-8").splitlines()
        for name, data in pack.items()
        if name.endswith(".mcfunction")
    }


# --- 4.2.1: a comment at the top of each generated function ---------------------


@pytest.mark.parametrize("project", PROJECTS, ids=lambda path: path.name)
def test_every_generated_function_starts_by_naming_its_source_line(project: Path) -> None:
    checked = 0
    for name, lines in _functions(_built(project)).items():
        if (project / name).is_file():
            continue  # written by hand in the project's `data/` folder, and copied
        first = lines[0]
        name = name.replace("/functions/", "/function/", 1)  # the folder's name before 1.21
        if name.endswith("/function/_beacon/setup.mcfunction"):
            assert first == SETUP_COMMENT
            continue
        if name.endswith("/function/_beacon/track.mcfunction"):
            assert first == TRACK_COMMENT
            continue
        if name.endswith("/function/_beacon/restart.mcfunction"):
            assert first == f"# {RESTART_COMMENT}"
            continue
        if name.endswith("/function/_beacon/changed_dimension.mcfunction"):
            assert first == f"# {DIMENSION_COMMENT}"
            continue
        if f"/function/_beacon/{maths.FOLDER}/" in name:
            # A maths function that is part of Beacon is not made from a line
            # of the source. Its first line says which function it is.
            built_in = maths.FUNCTIONS[Path(name).stem]
            assert first == f"# {built_in.comment}"
            continue

        found = HEADER.fullmatch(first)
        assert found is not None, f"{name} starts with: {first}"
        file, line, text = found[1], int(found[2]), found[3]
        source = (project / file).read_text(encoding="utf-8").splitlines()
        assert 1 <= line <= len(source), f"{name}: {file} has no line {line}"
        written = source[line - 1]

        if text == MACRO_TEXT:
            assert written.lstrip().startswith("/"), f"{name}: {file}:{line} is not a command"
        elif text in OTHER_MACRO_TEXTS:
            assert "${" in written, f"{name}: {file}:{line} inserts nothing"
        else:
            for described in DESCRIBED:
                text = text.removeprefix(described)
            assert text.strip("`") in written, f"{name}: `{text}` is not on {file}:{line}"
        checked += 1

    sources = list((project / "src").rglob("*.bcon"))
    assert checked > 0 or not sources


def test_a_comment_is_the_only_line_that_does_not_run() -> None:
    """Nothing else is added for the reader: no blank lines, no comments further down."""
    for project in PROJECTS:
        for name, lines in _functions(_built(project)).items():
            if (project / name).is_file():
                continue
            assert all(line and not line.startswith("#") for line in lines[1:]), name


# --- 4.2.2: names that stay the same ----------------------------------------------


@pytest.mark.parametrize("seed", ["1", "2"])
@pytest.mark.parametrize(
    "project",
    [EXAMPLES / "multifile", CASES / "projects" / "several_files"],
    ids=lambda path: path.name,
)
def test_the_pack_is_the_same_whatever_order_python_gives_its_sets(
    project: Path, seed: str, tmp_path: Path
) -> None:
    """Python orders a set of names differently from one run to the next.

    `PYTHONHASHSEED` picks the order, so each seed stands for another run of
    `beaconmc build`. Every one must write the pack this process builds.
    """
    root = tmp_path / "project"
    shutil.copytree(project, root, ignore=shutil.ignore_patterns("build", "expected"))
    done = subprocess.run(
        [sys.executable, "-m", "beaconmc", "build", str(root)],
        env={**os.environ, "PYTHONHASHSEED": seed},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr

    # The copy says where its pack goes: an example builds into `build/<namespace>`.
    here = compile_project(root)
    assert here.pack is not None and here.project.config is not None
    written = read_tree(here.project.config.output)
    del written[MANIFEST_NAME]
    assert written == dict(here.pack.files) == dict(_built(project))


BEFORE = """\
int total = 0
entity int lives

on tick {
    as @a {
        if (@s.lives > 3) {
            @s.lives = 3
            /say capped
        }
    }
}

void count(int n) {
    while (n > 0) {
        total += n
        n -= 1
    }
    if (total > 10) {
        /say big
        total = 0
    }
    /say counted to ${total}
}
"""

ADDED_ABOVE_COUNT = """\
int newer = 5
entity int score

void before(int n) {
    while (n < newer) {
        n += 1
        /say before
    }
}

"""

ADDED_AT_THE_END = """
void after() {
    if (total == 0) {
        /say after
        total = newer
    }
    as @a {
        @s.score += 1
        /say ${@s.score}
    }
}

on tick {
    count(3)
    after()
}

on load {
    before(1)
    extra.more()
}
"""

# The same file with something new in every place that leaves the old code where it was.
COUNT = "void count(int n) {"
AFTER = BEFORE.replace(COUNT, ADDED_ABOVE_COUNT + COUNT) + ADDED_AT_THE_END

EXTRA = """\
int total = 0

void more() {
    if (total < 3) {
        total += 1
        /say more
    }
}
"""


def _commands(pack: Mapping[str, bytes]) -> dict[str, list[str]]:
    """Every function without its first line, which holds a line number."""
    return {name: lines[1:] for name, lines in _functions(pack).items()}


def test_code_added_elsewhere_does_not_rename_what_was_there(tmp_path: Path) -> None:
    config = 'namespace = "demo"\n'
    before = _commands(
        _built(write_project(tmp_path / "a", {"beacon.toml": config, "src/main.bcon": BEFORE}))
    )
    after = _commands(
        _built(
            write_project(
                tmp_path / "b",
                {"beacon.toml": config, "src/main.bcon": AFTER, "src/extra.bcon": EXTRA},
            )
        )
    )
    setup = "data/demo/function/_beacon/setup.mcfunction"

    assert len(after) > len(before) > 5
    for name, commands in before.items():
        assert name in after, f"{name} was renamed"
        if name == setup:
            assert set(commands) <= set(after[name]), "a setup line was changed"
        else:
            assert after[name] == commands, f"{name} holds other commands now"
