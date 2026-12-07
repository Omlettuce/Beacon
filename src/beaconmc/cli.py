"""The `beaconmc` command."""

from __future__ import annotations

import argparse
import io
import sys
from collections.abc import Sequence
from pathlib import Path

from beaconmc import __version__
from beaconmc.compiler import BuildResult, build_project
from beaconmc.diagnostics import render_all
from beaconmc.project import CONFIG_NAME, NoProjectError

EXIT_OK = 0
EXIT_BUILD_FAILED = 1
EXIT_USAGE = 2


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command. The result is the exit code."""
    # A character the terminal cannot show must not stop a message from being printed.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")

    parser = argparse.ArgumentParser(
        prog="beaconmc",
        description="Build Minecraft datapacks from Beacon source files.",
    )
    parser.add_argument("--version", action="version", version=f"beaconmc {__version__}")
    commands = parser.add_subparsers(dest="command", metavar="<command>", required=True)
    build = commands.add_parser(
        "build",
        help="build a project into a datapack",
        description=f"Build the project in a folder that has a {CONFIG_NAME}.",
    )
    build.add_argument(
        "path",
        nargs="?",
        default=".",
        help="the project folder (default: the current folder)",
    )

    arguments = parser.parse_args(argv)
    return _build(Path(arguments.path))


def _build(root: Path) -> int:
    if root.is_file() and root.name == CONFIG_NAME:
        root = root.parent
    try:
        result = build_project(root)
    except NoProjectError as error:
        print(f"beaconmc: error: {error}", file=sys.stderr)
        return EXIT_USAGE
    except OSError as error:
        print(f"beaconmc: error: {error}", file=sys.stderr)
        return EXIT_BUILD_FAILED

    if result.diagnostics:
        print(render_all(result.diagnostics), file=sys.stderr)
    if result.pack is None or result.written is None or result.project.config is None:
        print(f"Build failed: {_counts(result)}.", file=sys.stderr)
        return EXIT_BUILD_FAILED

    written = result.written
    details = [f"{written.written} written", f"{written.unchanged} unchanged"]
    if written.removed:
        details.append(f"{written.removed} removed")
    warnings = f", with {_plural(result.warnings, 'warning')}" if result.warnings else ""
    print(
        f"Built `{result.project.config.namespace}` into {_shown(result.project.config.output)}: "
        f"{_plural(len(result.pack.files), 'file')} ({', '.join(details)}){warnings}."
    )
    return EXIT_OK


def _plural(count: int, word: str) -> str:
    return f"{count} {word}" if count == 1 else f"{count} {word}s"


def _counts(result: BuildResult) -> str:
    parts = [_plural(result.errors, "error")]
    if result.warnings:
        parts.append(_plural(result.warnings, "warning"))
    return " and ".join(parts)


def _shown(path: Path) -> str:
    """A path as the summary line names it: relative to the current folder when it is inside it."""
    try:
        return path.relative_to(Path.cwd()).as_posix()
    except ValueError:
        return str(path)


if __name__ == "__main__":
    sys.exit(main())
