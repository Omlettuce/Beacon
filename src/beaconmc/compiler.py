"""The whole pipeline, from a project folder to a datapack.

source -> lexer -> parser -> syntax tree -> declarations
       -> analysis -> checked tree -> call-graph check
       -> lowering -> intermediate representation -> commands -> emitter -> files
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from beaconmc import checked, origins
from beaconmc.analysis import Use, analyse
from beaconmc.callgraph import check_recursion
from beaconmc.commandcheck import CommandChecker
from beaconmc.commands import check_target
from beaconmc.declarations import Declarations, FunctionSymbol, collect
from beaconmc.diagnostics import Diagnostic, Diagnostics, Severity
from beaconmc.emit import Pack, WriteSummary, build_pack, write_pack
from beaconmc.lower import lower, piece_id
from beaconmc.originscheck import check_files, check_names, known_names
from beaconmc.originsfiles import block_files
from beaconmc.parser import parse
from beaconmc.project import SOURCE_FOLDER, SOURCE_SUFFIX, Config, Module, Project, load_project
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


def module_commands(config: Config, target: Target) -> dict[str, str]:
    """The commands the modules that `config` switches on let through, each
    with the name of its mod."""
    if config.origins is None:
        return {}
    return dict.fromkeys(origins.commands_for(config.origins, target.version), origins.TITLE)


def command_checker(config: Config | None, target: Target) -> CommandChecker | None:
    """What checks the raw commands of a project, or `None` when they are not checked.

    Without the settings of `beacon.toml` the commands a mod adds are not
    known, so raw commands are left for the build after it is put right. A
    version without a list of commands has none to check against.
    """
    if config is None or target.commands is None:
        return None
    return CommandChecker(target, config.mod_commands, module_commands(config, target))


def _no_module(program: checked.Program, in_project: bool, diagnostics: Diagnostics) -> None:
    """Report each block of the Origins module, which is not switched on."""
    blocks = [
        *(("a `power` block", power.span) for power in program.powers),
        *(("an `origin` block", origin.span) for origin in program.origins),
        *(("a `layer` block", layer.span) for layer in program.layers),
        *(
            (
                f"a `{'resource' if isinstance(line, checked.ResourcePower) else 'toggle'}` line",
                line.span,
            )
            for line in program.lone_powers
        ),
        *((f"a `{word}` test", span) for word, span in program.module_tests),
    ]
    for what, span in sorted(blocks, key=lambda block: (block[1].file.name, block[1].start)):
        diagnostics.error(
            f"{what} needs the Origins module",
            span,
            'Add the line `modules = ["origins"]` to `beacon.toml`.'
            if in_project
            else "A file on its own has no `beacon.toml` to switch the module on. Open the "
            "folder of the project.",
        )


def with_blocks(
    program: checked.Program, build: origins.OriginsBuild, namespace: str, diagnostics: Diagnostics
) -> checked.Program:
    """The program with the JSON files of its `power`, `origin` and `layer` blocks added."""
    if not (program.powers or program.origins or program.layers or program.lone_powers):
        return program
    made = block_files(
        build,
        namespace,
        program,
        lambda unit, number: str(piece_id(namespace, unit, number)),
        diagnostics,
    )
    return replace(program, json_files=(*program.json_files, *made))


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
    config = project.config
    build = None
    if config is not None and config.origins is not None:
        build = origins.resolve_build(config.origins, target.version, diagnostics)
    files = [(module, parse(module.source, diagnostics)) for module in project.modules]
    declarations = collect(files, diagnostics)
    commands = command_checker(config, target)
    program = analyse(files, declarations, diagnostics, commands, uses)
    if build is None or config is None:
        _no_module(program, project.config is not None, diagnostics)
    else:
        program = with_blocks(program, build, config.namespace, diagnostics)
        functions = [
            f"{config.namespace}:{'/'.join(path)}"
            for path, symbol in declarations.symbols.items()
            if isinstance(symbol, FunctionSymbol)
        ]
        blocks = {id(body.unit): body.block for body in program.bodies}
        functions += (
            str(piece_id(config.namespace, item.unit, run[0]))
            for power in program.powers
            for item in power.items
            if isinstance(item, checked.PowerEvent)
            for run in checked.code_runs(blocks.get(id(item.unit), checked.Block(())))
            if not isinstance(run, checked.ActionLine)
        )
        known = known_names(
            config.namespace,
            program.json_files,
            build,
            functions,
            project.data_folder,
            target.function_folder,
        )
        check_files(program.json_files, build, known, commands, diagnostics)
        check_names(program.full_names, build, known, diagnostics)
    check_recursion(program, diagnostics)
    if not files:
        diagnostics.warning(
            f"this project has no `{SOURCE_SUFFIX}` files in `{SOURCE_FOLDER}/`",
            project.config_file.start(),
        )
    if diagnostics.has_errors or project.config is None:
        return project, None, files, declarations, target
    lowered = lower(project.config.namespace, program, build, target)
    check_target(
        lowered, target, project.config.target_span or project.config_file.start(), diagnostics
    )
    if diagnostics.has_errors:
        return project, None, files, declarations, target
    pack = build_pack(lowered, project, target, diagnostics)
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
    program = analyse(files, declarations, diagnostics, commands, uses)
    _no_module(program, False, diagnostics)
    check_recursion(program, diagnostics)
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
