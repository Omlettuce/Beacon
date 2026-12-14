"""The emitter: from the intermediate representation to the files of a datapack.

`build_pack` makes the pack in memory. `write_pack` puts it in the output
folder. The layout is fixed by `docs/output.md`.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from beaconmc.commands import function_text
from beaconmc.diagnostics import NOT_UTF8_HINT, NOT_UTF8_MESSAGE, Diagnostics, system_reason
from beaconmc.ir import GENERATED_FOLDER, Function, JsonFile, Program
from beaconmc.project import DATA_FOLDER, Project
from beaconmc.source import SourceFile, Span, decode_source
from beaconmc.target import Target

MANIFEST_NAME = ".beacon-manifest.json"
"""A file in the output folder that lists what the last build wrote there."""

_TAG_HINT = "Beacon adds its own functions to this tag, so it has to be able to read it."
_MANIFEST_NOTE = (
    "Written by beaconmc. It lists the files of the last build, so that the next build "
    "can remove the ones it no longer makes and leave every other file alone."
)


@dataclass(frozen=True)
class Pack:
    """A datapack in memory."""

    files: Mapping[str, bytes]
    """Every file, by its path inside the pack, with forward slashes."""


@dataclass(frozen=True)
class WriteSummary:
    """What writing a pack did to the output folder."""

    written: int
    """Files that are new or whose content changed."""
    unchanged: int
    removed: int
    """Files from an earlier build that this build no longer makes."""


def _json(value: Any) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


# --- building the pack in memory ---------------------------------------------


def build_pack(
    program: Program, project: Project, target: Target, diagnostics: Diagnostics
) -> Pack | None:
    """Make every file of the pack. The result is `None` when something was reported."""
    assert project.config is not None
    before = diagnostics.error_count
    namespace = program.namespace
    function_folder = f"{DATA_FOLDER}/{namespace}/{target.function_folder}"
    tag_folder = f"{DATA_FOLDER}/minecraft/{target.function_tag_folder}"

    files: dict[str, bytes] = {
        "pack.mcmeta": _json(
            {"pack": {"pack_format": target.pack_format, "description": project.config.description}}
        )
    }
    made_from: dict[str, Function | JsonFile] = {}
    for function in program.functions:
        name = f"{function_folder}/{function.id.path}.mcfunction"
        files[name] = function_text(function, namespace).encode("utf-8")
        made_from[name] = function
    for file in program.json_files:
        folder = target.json_folder(file.kind)
        name = f"{DATA_FOLDER}/{file.namespace or namespace}/{folder}/{file.path}.json"
        _check_json_folder(file, folder, name, target, diagnostics)
        other = made_from.get(name)
        if other is not None:
            # A folder with a slash in one file, and a source folder of that name in another.
            where = (
                "another `json` declaration"
                if other.span is None
                else f"the one on line {other.span.line} of `{other.span.file.name}`"
            )
            diagnostics.error(
                f"this becomes the file `{name}`, and so does {where}",
                file.span or SourceFile(name).start(),
                "Give one of them another name.",
            )
            continue
        files[name] = (file.text + "\n").encode("utf-8")
        made_from[name] = file

    # The functions each tag runs. Hand-written entries go in between: after
    # the compiler's own setup and reading of tracked data, before the user's blocks.
    setup = [] if program.setup is None else [str(program.setup)]
    track = [] if program.track is None else [str(program.track)]
    tags: dict[str, tuple[list[str], list[str]]] = {
        f"{tag_folder}/load.json": (setup, [str(entry) for entry in program.load]),
        f"{tag_folder}/tick.json": (track, [str(entry) for entry in program.tick]),
    }

    taken = {name.lower() for name in files}
    for name, path in _hand_written(project):
        try:
            data = path.read_bytes()
        except OSError as error:
            diagnostics.error(
                f"this file cannot be read: {system_reason(error)}",
                SourceFile(name).start(),
                "Check that no other program has it open and that you are allowed to read it.",
            )
            continue
        if name.startswith(f"{function_folder}/{GENERATED_FOLDER}/"):
            diagnostics.error(
                f"the folder `{GENERATED_FOLDER}` is kept for functions the compiler makes",
                SourceFile(name).start(),
                "Move this file to another folder.",
            )
        elif name in tags and any(tags[name]):
            first, last = tags.pop(name)
            merged = _merge_tag(name, data, first, last, diagnostics)
            if merged is not None:
                files[name] = merged
        elif name.lower() in taken:
            _report_collision(name, made_from, diagnostics)
        else:
            files[name] = data
            taken.add(name.lower())

    for name, (first, last) in tags.items():
        if first or last:
            files[name] = _json({"values": [*first, *last]})

    if diagnostics.error_count != before:
        return None
    return Pack(dict(sorted(files.items())))


def _hand_written(project: Project) -> list[tuple[str, Path]]:
    """Every file in the project's `data/` folder, with its path inside the pack."""
    folder = project.data_folder
    if folder is None:
        return []
    found = [
        (f"{DATA_FOLDER}/{path.relative_to(folder).as_posix()}", path)
        for path in folder.rglob("*")
        if path.is_file()
    ]
    return sorted(found)


def _merge_tag(
    name: str, data: bytes, first: Sequence[str], last: Sequence[str], diagnostics: Diagnostics
) -> bytes | None:
    """Join a hand-written function tag with the entries the compiler has for the same tag."""
    file, bad_at = decode_source(name, data)
    if bad_at is not None:
        diagnostics.error(NOT_UTF8_MESSAGE, file.span(bad_at, bad_at + 1), NOT_UTF8_HINT)
        return None
    try:
        tag: Any = json.loads(file.text)
    except json.JSONDecodeError as error:
        offset = file.offset(error.lineno, error.colno)
        diagnostics.error(
            f"this function tag is not valid JSON: {error.msg}",
            file.span(offset, offset + 1),
            _TAG_HINT,
        )
        return None
    match tag:
        case {"values": list()}:
            values: list[Any] = tag["values"]
            return _json({**tag, "values": [*first, *values, *last]})
        case _:
            diagnostics.error(
                "a function tag must be an object with a list called `values`",
                file.start(),
                _TAG_HINT,
            )
            return None


def _check_json_folder(
    file: JsonFile, folder: str, name: str, target: Target, diagnostics: Diagnostics
) -> None:
    """Report a JSON file whose folder the game will not read it from."""
    span = file.kind_span or SourceFile(name).start()
    if folder == target.function_folder:
        diagnostics.error(
            f"a JSON file cannot go in the folder `{file.kind}`",
            span,
            "Minecraft reads only `.mcfunction` files from that folder. A function is "
            "written as a Beacon function, as in `void start() { ... }`.",
        )
        return
    newer = target.renamed_folder(file.kind)
    if newer is not None:
        diagnostics.warning(
            f"Minecraft {target.version} does not read the folder `{file.kind}`",
            span,
            f"Since Minecraft 1.21 that folder is called `{newer}`. Write `json {newer} ...`, "
            "or the game will not find this file.",
        )


def _report_collision(
    name: str, made_from: Mapping[str, Function | JsonFile], diagnostics: Diagnostics
) -> None:
    for made, source in made_from.items():
        if made.lower() != name.lower():
            continue
        if isinstance(source, JsonFile):
            diagnostics.error(
                f"this becomes the file `{made}`, "
                f"but the project's own `{DATA_FOLDER}/` folder has that file too",
                source.span or SourceFile(name).start(),
                # A file in another namespace is one a module writes for a line of
                # the source, such as `choosable in`, and has no name to change.
                "Rename one of them, or delete the hand-written file."
                if source.namespace is None
                else "Move what the hand-written file holds into the source, and delete it.",
            )
        else:
            diagnostics.error(
                f"this becomes the function `{source.id}`, "
                f"but the project's own file `{name}` is that function too",
                source.span or SourceFile(name).start(),
                "Rename one of them, or delete the hand-written file.",
            )
        return
    # Everything else the compiler makes is merged or is outside `data/`, so
    # the other file is a hand-written one whose name differs in capitals.
    diagnostics.error(
        "another file of the project has this name, apart from capital letters",
        SourceFile(name).start(),
        "Rename one of them. Windows and macOS cannot keep two such files in one folder.",
    )


# --- writing the pack to disk ------------------------------------------------


def write_pack(
    pack: Pack, output: Path, output_span: Span, diagnostics: Diagnostics
) -> WriteSummary | None:
    """Make the output folder hold this pack.

    Files left by an earlier build that this pack does not have are removed.
    A file that Beacon did not write is never changed or removed: when one is
    in the way, that is reported and nothing is written. A file or folder the
    system refuses to write is reported too, at the `output` setting.
    """
    try:
        return _write(pack, output, output_span, diagnostics)
    except OSError as error:
        name = f" (`{error.filename}`)" if error.filename else ""
        diagnostics.error(
            f"the pack could not be written to the output folder: {system_reason(error)}{name}",
            output_span,
            "Check that no other program has the folder open and that you are allowed to "
            "write there. Part of the pack may have been written.",
        )
        return None


def _write(
    pack: Pack, output: Path, output_span: Span, diagnostics: Diagnostics
) -> WriteSummary | None:
    hint = (
        "Beacon only replaces files it wrote itself. Empty the folder if it holds an old "
        "build, or choose another `output` folder."
    )
    if output.exists() and not output.is_dir():
        diagnostics.error("the output folder is a file, not a folder", output_span, hint)
        return None

    ours = _read_manifest(output)
    foreign = [
        name
        for name, data in pack.files.items()
        if name not in ours and (output / name).exists() and not _holds(output / name, data)
    ]
    if foreign:
        shown = ", ".join(f"`{name}`" for name in foreign[:3])
        more = f" and {len(foreign) - 3} more" if len(foreign) > 3 else ""
        diagnostics.error(
            f"the output folder already has files that Beacon did not write: {shown}{more}",
            output_span,
            hint,
        )
        return None

    written = unchanged = removed = 0
    for name, data in pack.files.items():
        path = output / name
        if _holds(path, data):
            unchanged += 1
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            written += 1

    for name in sorted(ours - pack.files.keys()):
        path = output / name
        if path.is_file():
            path.unlink()
            removed += 1
            _remove_empty_folders(path.parent, output)

    manifest = {"note": _MANIFEST_NOTE, "files": sorted(pack.files)}
    (output / MANIFEST_NAME).write_bytes(_json(manifest))
    return WriteSummary(written, unchanged, removed)


def _holds(path: Path, data: bytes) -> bool:
    """Whether a file exists with exactly this content."""
    return path.is_file() and path.stat().st_size == len(data) and path.read_bytes() == data


def _read_manifest(output: Path) -> set[str]:
    """The files the last build wrote. Empty when there is no manifest that can be read.

    A path that could point outside the output folder is dropped, so a
    damaged manifest can never make a build delete something elsewhere.
    """
    try:
        manifest: Any = json.loads((output / MANIFEST_NAME).read_bytes())
    except (OSError, ValueError):
        return set()
    match manifest:
        case {"files": list()}:
            entries: list[Any] = manifest["files"]
            return {entry for entry in entries if isinstance(entry, str) and _is_safe(entry)}
        case _:
            return set()


def _is_safe(name: str) -> bool:
    path = PurePosixPath(name)
    return (
        name != ""
        and "\\" not in name
        and ":" not in name
        and not path.is_absolute()
        and ".." not in path.parts
    )


def _remove_empty_folders(folder: Path, output: Path) -> None:
    """Remove a folder that has become empty, and the folders above it, up to the output folder."""
    while folder != output and output in folder.parents:
        try:
            folder.rmdir()
        except OSError:  # not empty
            return
        folder = folder.parent
