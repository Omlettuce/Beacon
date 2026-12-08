"""The whole pipeline, from a project folder to a datapack.

source -> lexer -> parser -> syntax tree -> declarations
       -> analysis -> checked tree -> call-graph check
       -> lowering -> intermediate representation -> commands -> emitter -> files
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from beaconmc.analysis import analyse
from beaconmc.callgraph import check_recursion
from beaconmc.declarations import collect
from beaconmc.diagnostics import Diagnostic, Diagnostics, Severity
from beaconmc.emit import Pack, WriteSummary, build_pack, write_pack
from beaconmc.lower import lower
from beaconmc.parser import parse
from beaconmc.project import SOURCE_FOLDER, SOURCE_SUFFIX, Project, load_project
from beaconmc.target import Target, load_target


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


def _compile(
    root: Path, target: Target | None, diagnostics: Diagnostics
) -> tuple[Project, Pack | None]:
    project = load_project(root, diagnostics)
    files = [(module, parse(module.source, diagnostics)) for module in project.modules]
    declarations = collect(files, diagnostics)
    checked = analyse(files, declarations, diagnostics)
    check_recursion(checked, diagnostics)
    if not files:
        diagnostics.warning(
            f"this project has no `{SOURCE_SUFFIX}` files in `{SOURCE_FOLDER}/`",
            project.config_file.start(),
        )
    if diagnostics.has_errors or project.config is None:
        return project, None
    program = lower(project.config.namespace, checked)
    return project, build_pack(program, project, target or load_target(), diagnostics)


def compile_project(root: Path, target: Target | None = None) -> BuildResult:
    """Compile the project in a folder, without writing anything to disk.

    Raises `NoProjectError` when the folder has no `beacon.toml`.
    """
    diagnostics = Diagnostics()
    project, pack = _compile(root, target, diagnostics)
    return BuildResult(project, diagnostics.in_order(), pack)


def build_project(root: Path, target: Target | None = None) -> BuildResult:
    """Compile the project in a folder and write the pack to its output folder.

    Nothing is written when there are errors. Raises `NoProjectError` when
    the folder has no `beacon.toml`.
    """
    diagnostics = Diagnostics()
    project, pack = _compile(root, target, diagnostics)
    written: WriteSummary | None = None
    if pack is not None and project.config is not None:
        config = project.config
        written = write_pack(pack, config.output, config.output_span, diagnostics)
        if written is None:
            pack = None
    return BuildResult(project, diagnostics.in_order(), pack, written)
