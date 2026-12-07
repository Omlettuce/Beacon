"""Loading a project: `beacon.toml` and the `.bcon` files under `src/`."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from beaconmc.diagnostics import BOM_HINT, BOM_MESSAGE, Diagnostics
from beaconmc.naming import PATH_NAME_RULE, is_path_name, suggest_path_name
from beaconmc.source import SourceFile, Span, decode_source

CONFIG_NAME = "beacon.toml"
SOURCE_FOLDER = "src"
DATA_FOLDER = "data"
SOURCE_SUFFIX = ".bcon"
DEFAULT_OUTPUT = "build"

_SETTINGS = ("namespace", "description", "output")


@dataclass(frozen=True)
class Config:
    """The settings in `beacon.toml`."""

    namespace: str
    description: str
    output: Path
    """The folder the pack is written to, as an absolute path."""
    output_span: Span
    """Where `output` is set, or the start of the file when it is left out."""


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


def load_project(root: Path, diagnostics: Diagnostics) -> Project:
    """Read `beacon.toml` and every source file of the project in `root`."""
    root = root.resolve()
    config_path = root / CONFIG_NAME
    if not config_path.is_file():
        raise NoProjectError(f"there is no {CONFIG_NAME} in {root}")

    config_file, bad_at = decode_source(CONFIG_NAME, config_path.read_bytes())
    config: Config | None = None
    if bad_at is not None:
        _not_utf8(config_file, bad_at, diagnostics)
    else:
        config = _read_config(root, config_file, diagnostics)

    data_folder = root / DATA_FOLDER
    return Project(
        root=root,
        config_file=config_file,
        config=config,
        modules=_find_modules(root, diagnostics),
        data_folder=data_folder if data_folder.is_dir() else None,
    )


def _not_utf8(file: SourceFile, bad_at: int, diagnostics: Diagnostics) -> None:
    diagnostics.error(
        "this file is not valid UTF-8",
        file.span(bad_at, bad_at + 1),
        "Save it with the encoding UTF-8.",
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
        diagnostics.error(f"{CONFIG_NAME} cannot be read: {message}", span)
        return None

    for key in data:
        if key not in _SETTINGS:
            diagnostics.error(
                f"`{key}` is not a setting Beacon knows",
                _setting_spans(file, key)[0],
                "The settings are `namespace`, `description` and `output`.",
            )

    namespace = _read_namespace(data, file, diagnostics)
    description = _read_text(data, "description", "", file, diagnostics)
    output = _read_output(root, data, file, diagnostics)
    if namespace is None or description is None or output is None:
        return None
    return Config(namespace, description, output[0], output[1])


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


# --- source files ----------------------------------------------------------


def _find_modules(root: Path, diagnostics: Diagnostics) -> tuple[Module, ...]:
    source_folder = root / SOURCE_FOLDER
    if not source_folder.is_dir():
        return ()

    found: list[tuple[tuple[str, ...], Path]] = []
    for path in source_folder.rglob("*"):
        if path.suffix.lower() == SOURCE_SUFFIX and path.is_file():
            parts = path.relative_to(source_folder).parts
            found.append(((*parts[:-1], path.name[: -len(SOURCE_SUFFIX)]), path))
    found.sort()

    modules: list[Module] = []
    bad_folders: set[tuple[str, ...]] = set()
    for parts, path in found:
        name = path.relative_to(root).as_posix()
        source, bad_at = decode_source(name, path.read_bytes())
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
    """Report a file or folder name that cannot be part of a function name."""
    why = "File and folder names become part of a Minecraft function name, so they must"
    if path.suffix != SOURCE_SUFFIX:
        diagnostics.error(
            f"the file extension `{path.suffix}` must be lowercase",
            source.start(),
            f"Rename the file to `{path.name[: -len(SOURCE_SUFFIX)]}{SOURCE_SUFFIX}`.",
        )
    for depth, folder in enumerate(parts[:-1], start=1):
        if not is_path_name(folder) and parts[:depth] not in bad_folders:
            bad_folders.add(parts[:depth])
            suggestion = suggest_path_name(folder)
            diagnostics.error(
                f"the folder name `{folder}` is not allowed",
                source.start(),
                f"{why} {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )
    if not is_path_name(parts[-1]):
        suggestion = suggest_path_name(parts[-1])
        diagnostics.error(
            f"the file name `{parts[-1]}{SOURCE_SUFFIX}` is not allowed",
            source.start(),
            f"{why} {PATH_NAME_RULE}."
            + (f" Try `{suggestion}{SOURCE_SUFFIX}`." if suggestion is not None else ""),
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
