"""The whole pipeline, from a project folder to a datapack.

source -> lexer -> parser -> syntax tree -> declarations
       -> analysis -> checked tree -> call-graph check
       -> lowering -> intermediate representation -> commands -> emitter -> files
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from beaconmc.analysis import Use, analyse
from beaconmc.callgraph import check_recursion
from beaconmc.commandcheck import CommandChecker
from beaconmc.commands import check_target
from beaconmc.declarations import Declarations, collect
from beaconmc.diagnostics import Diagnostic, Diagnostics, Severity
from beaconmc.emit import Pack, WriteSummary, build_pack, write_pack
from beaconmc.lower import lower
from beaconmc.parser import parse
from beaconmc.project import SOURCE_FOLDER, SOURCE_SUFFIX, Module, Project, load_project
from beaconmc.source import SourceFile
from beaconmc.syntax import File
from beaconmc.target import DEFAULT_TARGET, Target, load_target


@dataclass(frozen=True)
class BuildResult:
    project: Project
    diagnostics: tuple[Diagnostic, ...]
    """Every error and warning, in the order to show them."""
    pack: Pack | None
    """The datapack, or `None` when there were errors."""
    written: WriteSummary | None = None
    """What was done to the output folder, when the pack was written to it."""

    @property
    def errors(self) -> int:
        return sum(1 for item in self.diagnostics if item.severity is Severity.ERROR)

    @property
    def warnings(self) -> int:
        return sum(1 for item in self.diagnostics if item.severity is Severity.WARNING)


@dataclass(frozen=True)
class CheckResult:
    """What an editor needs of a project, or of one file on its own, after it was checked."""

    project: Project | None
    """`None` for a file that was checked on its own."""
    diagnostics: tuple[Diagnostic, ...]
    """Every error and warning a build would give, in the order to show them."""
    files: tuple[tuple[Module, File], ...]
    """Every source file with its syntax tree, in alphabetical order of path."""
    declarations: Declarations
    uses: tuple[Use, ...]
    """Every name that was found, with what it stands for."""
    target: Target
    """The Minecraft version it was checked for: the project's, or the usual
    one for a file on its own."""


def _compile(
    root: Path,
    target: Target | None,
    diagnostics: Diagnostics,
    unsaved: Mapping[Path, str] | None = None,
    uses: list[Use] | None = None,
) -> tuple[Project, Pack | None, list[tuple[Module, File]], Declarations, Target]:
    project = load_project(root, diagnostics, unsaved)
    # The version to build for: the one that was asked for, as `--target`
    # does, or else the one `beacon.toml` names. While that file has a
    # mistake, the usual version stands in, so that the rest is still checked.
    if target is None:
        target = load_target(DEFAULT_TARGET if project.config is None else project.config.target)
    files = [(module, parse(module.source, diagnostics)) for module in project.modules]
    declarations = collect(files, diagnostics)
    # Without the settings of `beacon.toml` the commands a mod adds are not
    # known, so raw commands are left for the build after it is put right.
    commands: CommandChecker | None = None
    if project.config is not None and target.commands is not None:
        commands = CommandChecker(target, project.config.mod_commands)
    checked = analyse(files, declarations, diagnostics, commands, uses)
    check_recursion(checked, diagnostics)
    if not files:
        diagnostics.warning(
            f"this project has no `{SOURCE_SUFFIX}` files in `{SOURCE_FOLDER}/`",
            project.config_file.start(),
        )
    if diagnostics.has_errors or project.config is None:
        return project, None, files, declarations, target
    program = lower(project.config.namespace, checked)
    check_target(
        program, target, project.config.target_span or project.config_file.start(), diagnostics
    )
    if diagnostics.has_errors:
        return project, None, files, declarations, target
    pack = build_pack(program, project, target, diagnostics)
    return project, pack, files, declarations, target


def compile_project(root: Path, target: Target | None = None) -> BuildResult:
    """Compile the project in a folder, without writing anything to disk.

    Raises `NoProjectError` when the folder has no `beacon.toml`.
    """
    diagnostics = Diagnostics()
    project, pack, _, _, _ = _compile(root, target, diagnostics)
    return BuildResult(project, diagnostics.in_order(), pack)


def check_project(
    root: Path, unsaved: Mapping[Path, str] | None = None, target: Target | None = None
) -> CheckResult:
    """Check the project in a folder as a build would, for an editor.

    `unsaved` is the text the editor holds for files that are open in it, by
    their full path. It is read in place of those files on disk. Everything a
    build reports is reported, and nothing is written.

    Raises `NoProjectError` when the folder has no `beacon.toml`.
    """
    diagnostics = Diagnostics()
    uses: list[Use] = []
    project, _, files, declarations, target = _compile(root, target, diagnostics, unsaved, uses)
    return CheckResult(
        project, diagnostics.in_order(), tuple(files), declarations, tuple(uses), target
    )


def check_source(source: SourceFile, target: Target | None = None) -> CheckResult:
    """Check one source file that is in no project, as the only file of one.

    The file is `main`, there is no `beacon.toml`, and so no command of a mod
    is known.
    """
    diagnostics = Diagnostics()
    uses: list[Use] = []
    target = target or load_target()
    files = [(Module(("main",), source), parse(source, diagnostics))]
    declarations = collect(files, diagnostics)
    commands = CommandChecker(target) if target.commands is not None else None
    check_recursion(analyse(files, declarations, diagnostics, commands, uses), diagnostics)
    return CheckResult(
        None, diagnostics.in_order(), tuple(files), declarations, tuple(uses), target
    )


def build_project(root: Path, target: Target | None = None) -> BuildResult:
    """Compile the project in a folder and write the pack to its output folder.

    Nothing is written when there are errors. Raises `NoProjectError` when
    the folder has no `beacon.toml`.
    """
    diagnostics = Diagnostics()
    project, pack, _, _, _ = _compile(root, target, diagnostics)
    written: WriteSummary | None = None
    if pack is not None and project.config is not None:
        config = project.config
        written = write_pack(pack, config.output, config.output_span, diagnostics)
        if written is None:
            pack = None
    return BuildResult(project, diagnostics.in_order(), pack, written)
