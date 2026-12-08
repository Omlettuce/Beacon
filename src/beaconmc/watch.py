"""Watch mode: build again whenever a file of the project changes.

The files are looked at a few times a second. That needs nothing outside
Python's standard library, and it works the same on every system and on
network drives.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

from beaconmc.project import CONFIG_NAME, DATA_FOLDER, SOURCE_FOLDER

POLL_SECONDS = 0.25
"""How long to wait between two looks at the files."""

WATCHED = (CONFIG_NAME, f"{SOURCE_FOLDER}/", f"{DATA_FOLDER}/")
"""What is watched: everything a build reads."""

type Fingerprint = dict[str, tuple[int, int]]
"""The time of the last change and the size of each file, by its path inside the project."""


def wait() -> None:
    """Wait before looking at the files again."""
    time.sleep(POLL_SECONDS)


def _inputs(root: Path) -> Iterator[Path]:
    yield root / CONFIG_NAME
    for name in (SOURCE_FOLDER, DATA_FOLDER):
        yield from (root / name).rglob("*")


def fingerprint(root: Path) -> Fingerprint:
    """The state of every file a build of the project reads."""
    found: Fingerprint = {}
    try:
        for path in _inputs(root):
            try:
                status = path.stat()
            except OSError:  # removed between being listed and being looked at
                continue
            if not path.is_dir():
                name = path.relative_to(root).as_posix()
                found[name] = (status.st_mtime_ns, status.st_size)
    except OSError:  # a folder went away while it was being listed
        pass
    return found


def changes(before: Fingerprint, after: Fingerprint) -> list[str]:
    """The files that were added, removed or changed, in alphabetical order."""
    return sorted(
        name for name in before.keys() | after.keys() if before.get(name) != after.get(name)
    )


def watch(
    root: Path,
    rebuild: Callable[[Sequence[str]], None],
    pause: Callable[[], None] | None = None,
) -> None:
    """Build the project, then build it again after every change to its files.

    `rebuild` is called with the files that changed, and first of all with
    none. `pause` waits between two looks at the files (`wait` when it is
    left out). This runs until `pause` raises, which is what Ctrl+C does.
    """
    seen = fingerprint(root)
    rebuild(())
    while True:
        (pause or wait)()
        now = fingerprint(root)
        if now == seen:
            continue
        # A save may still be going on. Wait until the files stop changing.
        while True:
            (pause or wait)()
            later = fingerprint(root)
            if later == now:
                break
            now = later
        changed = changes(seen, now)
        seen = now
        rebuild(changed)
