"""Watch mode: seeing that a file of the project changed."""

from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from beaconmc.watch import changes, fingerprint, watch
from harness import write_project

TOML = 'namespace = "demo"\n'
MAIN = "on load {\n    /say loaded\n}\n"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return write_project(tmp_path / "project", {"beacon.toml": TOML, "src/main.bcon": MAIN})


def script(*steps: Callable[[], object] | None) -> Callable[[], None]:
    """A stand-in for waiting: each wait runs the next step, and the last one is Ctrl+C."""
    remaining = list(steps)

    def pause() -> None:
        if not remaining:
            raise KeyboardInterrupt
        step = remaining.pop(0)
        if step is not None:
            step()

    return pause


def run(project: Path, *steps: Callable[[], object] | None) -> list[list[str]]:
    """Watch a project while the steps happen. The result is what each build was told changed."""
    builds: list[list[str]] = []

    def rebuild(changed: Sequence[str]) -> None:
        builds.append(list(changed))

    with pytest.raises(KeyboardInterrupt):
        watch(project, rebuild, script(*steps))
    return builds


def test_fingerprint_covers_everything_a_build_reads(project: Path) -> None:
    write_project(
        project,
        {
            "data/demo/function/by_hand.mcfunction": "say hi\n",
            "src/game/round.bcon": "",
            "build/pack.mcmeta": "{}",
            "notes.txt": "",
        },
    )
    assert sorted(fingerprint(project)) == [
        "beacon.toml",
        "data/demo/function/by_hand.mcfunction",
        "src/game/round.bcon",
        "src/main.bcon",
    ]


def test_fingerprint_of_a_folder_that_is_not_there(tmp_path: Path) -> None:
    assert fingerprint(tmp_path / "nothing") == {}


def test_changes_are_added_removed_and_changed_files() -> None:
    before = {"a": (1, 1), "b": (1, 1), "c": (1, 1)}
    after = {"b": (2, 1), "c": (1, 1), "d": (1, 1)}
    assert changes(before, after) == ["a", "b", "d"]


def test_the_project_is_built_once_at_the_start(project: Path) -> None:
    assert run(project, None, None) == [[]]


def test_a_changed_file_builds_again(project: Path) -> None:
    builds = run(
        project,
        lambda: write_project(project, {"src/main.bcon": MAIN + "# more\n"}),
        None,  # nothing else changes, so the save is over
        None,
    )
    assert builds == [[], ["src/main.bcon"]]


def test_new_and_removed_files_build_again(project: Path) -> None:
    builds = run(
        project,
        lambda: write_project(project, {"src/extra.bcon": "", "data/demo/tags/x.json": "{}"}),
        None,
        (project / "src" / "extra.bcon").unlink,
        None,
        lambda: write_project(project, {"beacon.toml": TOML + 'description = "x"\n'}),
        None,
    )
    assert builds == [
        [],
        ["data/demo/tags/x.json", "src/extra.bcon"],
        ["src/extra.bcon"],
        ["beacon.toml"],
    ]


def test_a_save_that_is_still_going_on_is_waited_for(project: Path) -> None:
    builds = run(
        project,
        lambda: write_project(project, {"src/main.bcon": MAIN + "# one\n"}),
        lambda: write_project(project, {"src/main.bcon": MAIN + "# one, two\n"}),
        lambda: write_project(project, {"src/other.bcon": ""}),
        None,
    )
    assert builds == [[], ["src/main.bcon", "src/other.bcon"]]


def test_files_outside_the_inputs_do_not_build_again(project: Path) -> None:
    builds = run(
        project,
        lambda: write_project(project, {"build/pack.mcmeta": "{}", "notes.txt": "hello"}),
        None,
    )
    assert builds == [[]]
