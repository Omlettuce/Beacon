"""Loading a project: `beacon.toml` and the `.bcon` files under `src/`."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, cast

from beaconmc import origins
from beaconmc.diagnostics import (
    BOM_HINT,
    BOM_MESSAGE,
    NOT_UTF8_HINT,
    NOT_UTF8_MESSAGE,
    Diagnostics,
    system_reason,
)
from beaconmc.naming import PATH_NAME_RULE, RESERVED_WORDS, is_path_name, suggest_path_name
from beaconmc.origins import OriginsSettings
from beaconmc.source import BOM, SourceFile, Span, decode_source, text_source
from beaconmc.target import DEFAULT_TARGET, available_targets

CONFIG_NAME = "beacon.toml"
SOURCE_FOLDER = "src"
DATA_FOLDER = "data"
SOURCE_SUFFIX = ".bcon"
DEFAULT_OUTPUT = "build"

_MODULES = (origins.NAME,)
"""The modules of Beacon a project can switch on with `modules`."""
_SETTINGS = ("namespace", "description", "output", "target", "mod_commands", "modules", *_MODULES)
_SETTINGS_HINT = (
    "The settings are `namespace`, `description`, `output`, `target`, `mod_commands` "
    "and `modules`, and a table such as `[origins]` for a module."
)
_COMMAND_NAME = re.compile(r"[^\s/]+")


@dataclass(frozen=True)
class Config:
    """The settings in `beacon.toml`."""

    namespace: str
    description: str
    output: Path
    """The folder the pack is written to, as an absolute path."""
    output_span: Span
    """Where `output` is set, or the start of the file when it is left out."""
    mod_commands: tuple[str, ...] = ()
    """Commands that a mod adds. A raw command that starts with one of these
    words is not checked against Minecraft's own commands."""
    target: str = DEFAULT_TARGET
    """The Minecraft version the pack is built for. It is one that has a data file."""
    target_span: Span | None = None
    """Where `target` is set, or `None` when it is left out."""
    modules: tuple[str, ...] = ()
    """The modules of Beacon that are switched on, each once, as `modules` lists them."""
    origins: OriginsSettings | None = None
    """The settings of the Origins module, or `None` when it is not switched on."""


@dataclass(frozen=True)
class Module:
    """One `.bcon` file. Its place under `src/` is its path."""

    path: tuple[str, ...]
    source: SourceFile

    @property
    def dotted(self) -> str:
        """The path as Beacon code writes it: `tail.anim`."""
        return ".".join(self.path)

    @property
    def slashed(self) -> str:
        """The path as a Minecraft function name writes it: `tail/anim`."""
        return "/".join(self.path)


@dataclass(frozen=True)
class Project:
    root: Path
    config_file: SourceFile
    config: Config | None
    """`None` when `beacon.toml` has a mistake that leaves nothing to build with."""
    modules: tuple[Module, ...]
    """Every source file, in alphabetical order of path."""
    data_folder: Path | None
    """The project's hand-written `data/` folder, when it has one."""


class NoProjectError(Exception):
    """The folder has no `beacon.toml`."""


def load_project(
    root: Path, diagnostics: Diagnostics, unsaved: Mapping[Path, str] | None = None
) -> Project:
    """Read `beacon.toml` and every source file of the project in `root`.

    `unsaved` is for an editor: the text it holds for files that are open in
    it, by their full path. That text is read in place of the file on disk.
    A source file under `src/` that is only in the editor so far counts too.
    """
    root = root.resolve()
    unsaved = unsaved or {}
    config_path = root / CONFIG_NAME
    if not config_path.is_file() and config_path not in unsaved:
        raise NoProjectError(f"there is no {CONFIG_NAME} in {root}")

    config: Config | None = None
    try:
        config_file, bad_at = _read_source(config_path, CONFIG_NAME, unsaved)
    except OSError as error:
        config_file = SourceFile(CONFIG_NAME)
        _unreadable(config_file, error, diagnostics)
    else:
        if bad_at is not None:
            _not_utf8(config_file, bad_at, diagnostics)
        else:
            config = _read_config(root, config_file, diagnostics)

    data_folder = root / DATA_FOLDER
    return Project(
        root=root,
        config_file=config_file,
        config=config,
        modules=_find_modules(root, diagnostics, unsaved),
        data_folder=data_folder if data_folder.is_dir() else None,
    )


def _read_source(
    path: Path, name: str, unsaved: Mapping[Path, str]
) -> tuple[SourceFile, int | None]:
    """A file as a `SourceFile`: from the editor when it is open there, else from disk.

    The second result is where the file stops being UTF-8, as `decode_source`
    gives it. Text from an editor is always readable.
    """
    text = unsaved.get(path)
    if text is None:
        return decode_source(name, path.read_bytes())
    return text_source(name, text, _starts_with_bom(path)), None


def _starts_with_bom(path: Path) -> bool:
    """Whether the file on disk starts with a byte-order mark. An editor hides it."""
    try:
        with path.open("rb") as file:
            return file.read(3) == BOM.encode("utf-8")
    except OSError:
        return False


def _not_utf8(file: SourceFile, bad_at: int, diagnostics: Diagnostics) -> None:
    diagnostics.error(NOT_UTF8_MESSAGE, file.span(bad_at, bad_at + 1), NOT_UTF8_HINT)


def _unreadable(file: SourceFile, error: OSError, diagnostics: Diagnostics) -> None:
    diagnostics.error(
        f"this file cannot be read: {system_reason(error)}",
        file.start(),
        "Check that no other program has it open and that you are allowed to read it.",
    )


# --- beacon.toml -----------------------------------------------------------


def _setting_spans(file: SourceFile, key: str) -> tuple[Span, Span]:
    """Where a setting's name and its value are written in `beacon.toml`.

    `tomllib` does not say where a key was found, so the text is searched for
    a line that sets it. Both spans are the start of the file when no such
    line is found.
    """
    quoted = re.escape(key)
    line = re.search(
        rf"^[ \t]*(?P<key>{quoted}|\"{quoted}\"|'{quoted}')[ \t]*=[ \t]*(?P<value>.*?)[ \t]*$",
        file.text,
        re.MULTILINE,
    )
    if line is not None:
        value = file.span(line.start("value"), max(line.end("value"), line.start("value") + 1))
        return file.span(line.start("key"), line.end("key")), value
    table = re.search(rf"^[ \t]*\[+[ \t]*(?P<key>{quoted})\b", file.text, re.MULTILINE)
    if table is not None:
        span = file.span(table.start("key"), table.end("key"))
        return span, span
    return file.start(), file.start()


def _toml_error(error: tomllib.TOMLDecodeError, file: SourceFile) -> tuple[str, Span]:
    """The message and place of a TOML syntax error.

    Python 3.14 gives the position as attributes. Before that it is only in
    the text of the message.
    """
    message = str(error)
    at_end = " (at end of document)"
    place = re.search(r" \(at line (\d+), column (\d+)\)$", message)
    if place is not None:
        offset = file.offset(int(place[1]), int(place[2]))
        message = message[: place.start()]
    elif message.endswith(at_end):
        offset = len(file.text)
        message = message.removesuffix(at_end)
    else:
        offset = 0
    return message, file.span(offset, offset + 1)


def _read_config(root: Path, file: SourceFile, diagnostics: Diagnostics) -> Config | None:
    if file.has_bom:
        diagnostics.error(BOM_MESSAGE, file.start(), BOM_HINT)
    try:
        data: dict[str, Any] = tomllib.loads(file.text)
    except tomllib.TOMLDecodeError as error:
        message, span = _toml_error(error, file)
        diagnostics.error(
            f"{CONFIG_NAME} cannot be read: {message}",
            span,
            'Each setting has a line to itself, with its value in quotes: `namespace = "mypack"`.',
        )
        return None

    for key in data:
        if key not in _SETTINGS:
            diagnostics.error(
                f"`{key}` is not a setting Beacon knows",
                _setting_spans(file, key)[0],
                _SETTINGS_HINT,
            )

    namespace = _read_namespace(data, file, diagnostics)
    description = _read_text(data, "description", "", file, diagnostics)
    output = _read_output(root, data, file, diagnostics)
    target = _read_target(data, file, diagnostics)
    mod_commands = _read_mod_commands(data, file, diagnostics)
    modules = _read_modules(data, file, diagnostics)
    origins_settings = _read_origins(data, modules, file, diagnostics)
    if (
        namespace is None
        or description is None
        or output is None
        or target is None
        or mod_commands is None
        or modules is None
        or origins_settings is False
    ):
        return None
    return Config(
        namespace,
        description,
        output[0],
        output[1],
        mod_commands,
        *target,
        tuple(modules),
        origins_settings,
    )


def _read_text(
    data: dict[str, Any], key: str, default: str, file: SourceFile, diagnostics: Diagnostics
) -> str | None:
    """A setting that is text. `None` means it was given and is not text."""
    value = data.get(key, default)
    if isinstance(value, str):
        return value
    diagnostics.error(
        f"`{key}` must be text in quotes",
        _setting_spans(file, key)[1],
        f'For example: `{key} = "..."`.',
    )
    return None


def _read_namespace(data: dict[str, Any], file: SourceFile, diagnostics: Diagnostics) -> str | None:
    if "namespace" not in data:
        diagnostics.error(
            f"{CONFIG_NAME} does not set `namespace`",
            file.start(),
            'Add a line such as `namespace = "mypack"`. '
            "Every function in the pack is named `<namespace>:...`.",
        )
        return None
    namespace = _read_text(data, "namespace", "", file, diagnostics)
    if namespace is None:
        return None
    span = _setting_spans(file, "namespace")[1]
    if not is_path_name(namespace):
        suggestion = suggest_path_name(namespace)
        diagnostics.error(
            f"`{namespace}` cannot be a namespace",
            span,
            f"A namespace must {PATH_NAME_RULE}."
            + (f" Try `{suggestion}`." if suggestion is not None else ""),
        )
        return None
    if namespace == "minecraft":
        diagnostics.error(
            "the namespace `minecraft` belongs to the game",
            span,
            "Choose a name of your own, such as the name of the pack.",
        )
        return None
    return namespace


def _read_output(
    root: Path, data: dict[str, Any], file: SourceFile, diagnostics: Diagnostics
) -> tuple[Path, Span] | None:
    text = _read_text(data, "output", DEFAULT_OUTPUT, file, diagnostics)
    if text is None:
        return None
    span = _setting_spans(file, "output")[1] if "output" in data else file.start()
    hint = f'Give the pack a folder of its own, such as `output = "{DEFAULT_OUTPUT}"`.'
    if not text.strip():
        diagnostics.error("`output` is empty", span, hint)
        return None
    output = (root / text).resolve()
    if output == root or output in root.parents:
        diagnostics.error(
            "the output folder cannot be the project folder or a folder around it", span, hint
        )
        return None
    for name in (SOURCE_FOLDER, DATA_FOLDER):
        folder = root / name
        if output == folder or folder in output.parents:
            diagnostics.error(f"the output folder cannot be inside `{name}/`", span, hint)
            return None
    return output, span


def versions_listed(versions: tuple[str, ...]) -> str:
    """Versions as a sentence lists them: `1.21.1, 1.21.4 and 1.21.5`."""
    if len(versions) < 2:
        return "".join(versions)
    return f"{', '.join(versions[:-1])} and {versions[-1]}"


def target_hint() -> str:
    """What to write for `target`: the versions Beacon has data for."""
    versions = available_targets()
    only = " only" if len(versions) == 1 else ""
    return f"Beacon can build for Minecraft {versions_listed(versions)}{only}."


def _read_target(
    data: dict[str, Any], file: SourceFile, diagnostics: Diagnostics
) -> tuple[str, Span | None] | None:
    """The version to build for, with where it is set. `None` means it is set wrongly."""
    if "target" not in data:
        return DEFAULT_TARGET, None
    span = _setting_spans(file, "target")[1]
    example = f'`target = "{DEFAULT_TARGET}"`'
    found: Any = data["target"]
    if not isinstance(found, str):
        diagnostics.error(
            "`target` must be a Minecraft version in quotes",
            span,
            f"For example: {example}. Without the quotes, `1.21` is the number 1.21.",
        )
        return None
    if found not in available_targets():
        diagnostics.error(
            f"`{found}` is not a Minecraft version Beacon can build for",
            span,
            f"{target_hint()} Write the version in full, as in {example}.",
        )
        return None
    return found, span


def _read_mod_commands(
    data: dict[str, Any], file: SourceFile, diagnostics: Diagnostics
) -> tuple[str, ...] | None:
    """The commands a mod adds. `None` means the setting was given and is wrong."""
    found: Any = data.get("mod_commands", [])
    span = _setting_spans(file, "mod_commands")[1]
    example = '`mod_commands = ["scale", "carry"]`'
    if not isinstance(found, list) or not all(
        isinstance(name, str) for name in cast(list[Any], found)
    ):
        diagnostics.error(
            "`mod_commands` must be a list of command names in quotes",
            span,
            f"For example: {example}.",
        )
        return None
    names = cast(list[str], found)
    for name in names:
        if _COMMAND_NAME.fullmatch(name) is None:
            diagnostics.error(
                f"`{name}` cannot be the name of a command",
                span,
                f"Name each command by its first word alone, without the slash, as in {example}.",
            )
            return None
    return tuple(names)


def _entry_span(file: SourceFile, value: Span, entry: str) -> Span:
    """Where an entry of a list is written inside the value of a setting.

    The value's span when the entry is not found there in quotes.
    """
    text = file.text[value.start : value.end]
    found = re.search(rf"([\"']){re.escape(entry)}\1", text)
    if found is None:
        return value
    return file.span(value.start + found.start(), value.start + found.end())


def _read_modules(
    data: dict[str, Any], file: SourceFile, diagnostics: Diagnostics
) -> dict[str, Span] | None:
    """The modules that are switched on, each with where it is named.

    `None` means the setting is not a list of names in quotes. A name Beacon
    does not have is reported and left out.
    """
    found: Any = data.get("modules", [])
    span = _setting_spans(file, "modules")[1]
    example = f'`modules = ["{origins.NAME}"]`'
    if not isinstance(found, list) or not all(
        isinstance(name, str) for name in cast(list[Any], found)
    ):
        diagnostics.error(
            "`modules` must be a list of module names in quotes",
            span,
            f"For example: {example}.",
        )
        return None
    modules: dict[str, Span] = {}
    for name in cast(list[str], found):
        at = _entry_span(file, span, name)
        if name not in _MODULES:
            close = name.strip().lower()
            diagnostics.error(
                f"Beacon has no module called `{name}`",
                at,
                f"Did you mean `{close}`?"
                if close in _MODULES
                else f"Beacon has one module so far: `{origins.NAME}`, for the Origins mod.",
            )
        elif name in modules:
            diagnostics.warning(
                f"`{name}` is listed twice in `modules`",
                at,
                "A module is switched on once. Remove one of the two.",
            )
        else:
            modules[name] = at
    return modules


def _table_setting_spans(file: SourceFile, table: str, key: str) -> Span:
    """Where the value of a setting in a table of `beacon.toml` is written.

    The table is looked for as a line `[table]`, and the setting below it,
    before the next table. Without such a line, where the table is named.
    """
    header = re.search(
        rf"^[ \t]*\[[ \t]*{re.escape(table)}[ \t]*\][ \t]*(#.*)?$", file.text, re.MULTILINE
    )
    if header is not None:
        following = re.compile(r"^[ \t]*\[", re.MULTILINE).search(file.text, header.end())
        stop = len(file.text) if following is None else following.start()
        line = re.compile(
            rf"^[ \t]*{re.escape(key)}[ \t]*=[ \t]*(?P<value>.*?)[ \t]*$", re.MULTILINE
        ).search(file.text, header.end(), stop)
        if line is not None:
            return file.span(line.start("value"), max(line.end("value"), line.start("value") + 1))
    return _setting_spans(file, table)[0]


def _read_origins(
    data: dict[str, Any],
    modules: dict[str, Span] | None,
    file: SourceFile,
    diagnostics: Diagnostics,
) -> OriginsSettings | Literal[False] | None:
    """The settings of the Origins module.

    `None` when the module is not switched on, and `False` when its table has
    a mistake that leaves nothing to build with.
    """
    table: Any = data.get(origins.NAME)
    switched_on = modules is not None and origins.NAME in modules
    if table is not None and modules is not None and not switched_on:
        diagnostics.error(
            "`[origins]` gives settings for the Origins module, which is not switched on",
            _setting_spans(file, origins.NAME)[0],
            f'Switch it on with `modules = ["{origins.NAME}"]`, or remove the table.',
        )
    if not switched_on:
        return None
    assert modules is not None
    settings = OriginsSettings(modules[origins.NAME])
    if table is None:
        return settings
    if not isinstance(table, dict):
        diagnostics.error(
            "`origins` must be a table of settings for the Origins module",
            _setting_spans(file, origins.NAME)[1],
            "Write the settings below a line `[origins]`, one to a line, "
            'such as `version = "1.13.0-pre.4"`.',
        )
        return False
    ok = True
    entries = cast(dict[str, Any], table)
    for key in entries:
        if key != "version":
            ok = False
            diagnostics.error(
                f"`{key}` is not a setting of the Origins module",
                _table_setting_spans(file, origins.NAME, key),
                "The Origins module has one setting so far, `version`: "
                "the build of Origins the pack is for.",
            )
    if "version" not in entries:
        return settings if ok else False
    version: Any = entries["version"]
    span = _table_setting_spans(file, origins.NAME, "version")
    builds = origins.available_builds()
    if not isinstance(version, str):
        diagnostics.error(
            "`version` must be a build of Origins in quotes",
            span,
            f'For example: `version = "{builds[-1]}"`.',
        )
        return False
    if version not in builds:
        diagnostics.error(
            f"Beacon has no data for Origins `{version}`",
            span,
            f"Beacon knows {origins.builds_listed()}. Leave `version` out to take "
            "the build that goes with `target`.",
        )
        return False
    return OriginsSettings(settings.span, version, span) if ok else False


# --- source files ----------------------------------------------------------


def _find_modules(
    root: Path, diagnostics: Diagnostics, unsaved: Mapping[Path, str]
) -> tuple[Module, ...]:
    source_folder = root / SOURCE_FOLDER
    paths: set[Path] = set()
    if source_folder.is_dir():
        paths.update(path for path in source_folder.rglob("*") if path.is_file())
    # A file that is only in the editor so far is part of the project too.
    paths.update(path for path in unsaved if source_folder in path.parents)

    found: list[tuple[tuple[str, ...], Path]] = []
    for path in paths:
        if path.suffix.lower() == SOURCE_SUFFIX:
            parts = path.relative_to(source_folder).parts
            found.append(((*parts[:-1], path.name[: -len(SOURCE_SUFFIX)]), path))
    found.sort()

    modules: list[Module] = []
    bad_folders: set[tuple[str, ...]] = set()
    for parts, path in found:
        name = path.relative_to(root).as_posix()
        try:
            source, bad_at = _read_source(path, name, unsaved)
        except OSError as error:
            _unreadable(SourceFile(name), error, diagnostics)
            continue
        if bad_at is not None:
            _not_utf8(source, bad_at, diagnostics)
            continue
        _check_names(parts, path, source, bad_folders, diagnostics)
        modules.append(Module(parts, source))

    _check_file_beside_folder(modules, diagnostics)
    return tuple(modules)


def _check_names(
    parts: tuple[str, ...],
    path: Path,
    source: SourceFile,
    bad_folders: set[tuple[str, ...]],
    diagnostics: Diagnostics,
) -> None:
    """Report a file or folder name that cannot be part of a function name or of a path."""
    why = "File and folder names become part of a Minecraft function name, so they must"
    reached = (
        f"Beacon code reaches this file as `{'.'.join(parts)}`, "
        "and a reserved word cannot be part of a path."
    )
    if path.suffix != SOURCE_SUFFIX:
        diagnostics.error(
            f"the file extension `{path.suffix}` must be lowercase",
            source.start(),
            f"Rename the file to `{path.name[: -len(SOURCE_SUFFIX)]}{SOURCE_SUFFIX}`.",
        )
    for depth, folder in enumerate(parts[:-1], start=1):
        if parts[:depth] in bad_folders:
            continue
        if not is_path_name(folder):
            bad_folders.add(parts[:depth])
            suggestion = suggest_path_name(folder)
            diagnostics.error(
                f"the folder name `{folder}` is not allowed",
                source.start(),
                f"{why} {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )
        elif folder in RESERVED_WORDS:
            bad_folders.add(parts[:depth])
            diagnostics.error(
                f"`{folder}` is a reserved word and cannot be the name of a folder",
                source.start(),
                f"Rename the folder `{SOURCE_FOLDER}/{'/'.join(parts[:depth])}/`. {reached}",
            )
    name = parts[-1]
    if not is_path_name(name):
        suggestion = suggest_path_name(name)
        diagnostics.error(
            f"the file name `{name}{SOURCE_SUFFIX}` is not allowed",
            source.start(),
            f"{why} {PATH_NAME_RULE}."
            + (f" Try `{suggestion}{SOURCE_SUFFIX}`." if suggestion is not None else ""),
        )
    elif name in RESERVED_WORDS:
        diagnostics.error(
            f"`{name}` is a reserved word and cannot be the name of a file",
            source.start(),
            f"Rename `{name}{SOURCE_SUFFIX}`. {reached}",
        )


def _check_file_beside_folder(modules: list[Module], diagnostics: Diagnostics) -> None:
    """Report `src/game.bcon` next to a folder `src/game/` that has source files in it."""
    for module in modules:
        depth = len(module.path)
        if any(len(m.path) > depth and m.path[:depth] == module.path for m in modules):
            folder = f"{SOURCE_FOLDER}/{module.slashed}/"
            diagnostics.error(
                f"`{module.source.name}` and the folder `{folder}` have the same name",
                module.source.start(),
                f"Rename one of them. Both would be `{module.dotted}` in Beacon code.",
            )
