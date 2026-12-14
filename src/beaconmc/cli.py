"""The `beaconmc` command."""

from __future__ import annotations

import argparse
import io
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

from beaconmc import __version__
from beaconmc.compiler import BuildResult, build_project
from beaconmc.diagnostics import render_all
from beaconmc.lsp import serve
from beaconmc.project import CONFIG_NAME, DEFAULT_OUTPUT, NoProjectError, target_hint
from beaconmc.scaffold import GITIGNORE_NAME, MODULES, InitError, create_project
from beaconmc.server import Server
from beaconmc.target import Target, available_targets, load_target
from beaconmc.watch import WATCHED, watch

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

    project_help = "the project folder (default: the current folder)"
    target_help = (
        f"the Minecraft version to build for, such as 1.21.1 (default: `target` in {CONFIG_NAME})"
    )
    build = commands.add_parser(
        "build",
        help="build a project into a datapack",
        description=f"Build the project in a folder that has a {CONFIG_NAME}.",
    )
    build.add_argument("path", nargs="?", default=".", help=project_help)
    build.add_argument("--target", metavar="VERSION", help=target_help)

    watch_parser = commands.add_parser(
        "watch",
        help="build a project again whenever one of its files changes",
        description=(
            f"Build the project in a folder that has a {CONFIG_NAME}, then build it again "
            f"each time something in {_listed(WATCHED)} changes. Ctrl+C stops it."
        ),
    )
    watch_parser.add_argument("path", nargs="?", default=".", help=project_help)
    watch_parser.add_argument("--target", metavar="VERSION", help=target_help)

    init = commands.add_parser(
        "init",
        help="start a new project",
        description=(
            f"Start a project: write a {CONFIG_NAME}, a first source file and a "
            f"{GITIGNORE_NAME}. A file that is already there is left as it is."
        ),
    )
    init.add_argument(
        "path",
        nargs="?",
        default=".",
        help="the folder for the project, made if it is not there (default: the current folder)",
    )
    init.add_argument(
        "--namespace",
        metavar="NAME",
        help="the namespace of the pack (default: made from the name of the folder)",
    )
    init.add_argument(
        "--module",
        action="append",
        choices=MODULES,
        default=[],
        help=(
            "switch on a module of Beacon, with a first file that uses it: "
            "`origins` for the Origins mod. Can be given more than once"
        ),
    )

    commands.add_parser(
        "lsp",
        help="start the language server, for an editor",
        description=(
            "Start the language server. An editor runs this command itself and talks to it "
            "over standard input and output, to show mistakes while a file is typed, to jump "
            "to where a name is declared and to complete names. It is not for use by hand."
        ),
    )

    arguments = parser.parse_args(argv)
    if arguments.command == "lsp":
        _lsp()
    path = Path(arguments.path)
    if arguments.command == "init":
        return _init(path, arguments.namespace, arguments.path, tuple(arguments.module))
    target: Target | None = None
    if arguments.target is not None:
        if arguments.target not in available_targets():
            _fail(
                f"`{arguments.target}` is not a Minecraft version Beacon can build for",
                target_hint(),
            )
            return EXIT_USAGE
        target = load_target(arguments.target)
    if arguments.command == "watch":
        return _watch(_project_folder(path), target)
    return _build(_project_folder(path), target)


def _lsp() -> NoReturn:
    """Run the language server until the editor ends it, and end the process with it."""
    code = serve(Server(), sys.stdin.buffer, sys.stdout.buffer)
    # The thread that reads the editor's messages is still waiting for the
    # next one, and Python cannot shut down in the usual way while a thread
    # holds its input. Everything has been sent, so the process ends here.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)


def _project_folder(path: Path) -> Path:
    """The folder a command works on. The path of its `beacon.toml` names it too."""
    return path.parent if path.is_file() and path.name == CONFIG_NAME else path


def _fail(message: str, hint: str | None = None) -> None:
    """Print a message that is about the command itself, not about a place in a file."""
    print(f"beaconmc: error: {message}", file=sys.stderr)
    if hint is not None:
        print(f"  hint: {hint}", file=sys.stderr)


def _build(root: Path, target: Target | None = None) -> int:
    """Build a project. With a target, for that version and not the one `beacon.toml` names."""
    try:
        result = build_project(root, target)
    except NoProjectError as error:
        _fail(str(error), "`beaconmc init` starts a new project in a folder.")
        return EXIT_USAGE
    except OSError as error:
        _fail(str(error))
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


def _watch(root: Path, target: Target | None = None) -> int:
    def rebuild(changed: Sequence[str]) -> None:
        if changed:
            shown = ", ".join(changed[:3])
            more = f" and {len(changed) - 3} more" if len(changed) > 3 else ""
            print(f"\nChanged: {shown}{more}", flush=True)
        _build(root, target)
        if not changed:
            print(f"Watching {_listed(WATCHED)} for changes. Press Ctrl+C to stop.")
        # The messages go to one stream and the summary to the other. Keep them in order.
        sys.stderr.flush()
        sys.stdout.flush()

    if not (root / CONFIG_NAME).is_file():
        return _build(root, target)  # says that there is no project here
    try:
        watch(root, rebuild)
    except KeyboardInterrupt:
        print("\nStopped watching.")
    return EXIT_OK


def _init(root: Path, namespace: str | None, written: str, modules: tuple[str, ...]) -> int:
    try:
        project = create_project(root, namespace, modules)
    except InitError as error:
        _fail(str(error))
        return EXIT_USAGE
    except OSError as error:
        _fail(str(error))
        return EXIT_BUILD_FAILED

    shown = _shown(root.resolve())
    place = "this folder" if shown == "." else shown
    print(f"Started the project `{project.namespace}` in {place}.")
    for name in project.created:
        print(f"  wrote {name}")
    for name in project.kept:
        print(f"  kept  {name}, which was already there")
    if GITIGNORE_NAME in project.kept and not _ignores_output(root / GITIGNORE_NAME):
        print(f"  Add `{DEFAULT_OUTPUT}/` to {GITIGNORE_NAME} to keep the built pack out of git.")
    where = "" if written == "." else f' "{written}"' if " " in written else f" {written}"
    print(f"Build it with `beaconmc build{where}`.")
    return EXIT_OK


def _ignores_output(gitignore: Path) -> bool:
    """Whether a `.gitignore` that was already there names the default output folder."""
    try:
        lines = gitignore.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return True  # it cannot be read, so there is nothing useful to say about it
    return any(line.strip().strip("/") == DEFAULT_OUTPUT for line in lines)


def _listed(names: Sequence[str]) -> str:
    """Names as a sentence lists them: `a, b and c`."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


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
