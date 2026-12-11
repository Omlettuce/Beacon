"""What the compiler knows about one Minecraft version.

Each version is described by a data file in the `targets` folder next to this
module. Nothing about a version is written into the compiler's code.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from typing import Any, cast

DEFAULT_TARGET = "1.21.1"

_SUFFIX = ".toml"


@dataclass(frozen=True)
class Target:
    """One Minecraft version, as far as building a datapack for it goes."""

    version: str
    pack_format: int
    function_folder: str
    function_tag_folder: str
    json_folders: tuple[tuple[str, str], ...] = ()
    """Kinds of JSON file whose folder has another name in this version: the
    name a `json` declaration uses, then the folder."""
    old_folders: tuple[tuple[str, str], ...] = ()
    """Folder names this version no longer reads, each with the name it has now."""

    def json_folder(self, kind: str) -> str:
        """The folder under `data/<namespace>/` for a kind of JSON file."""
        return dict(self.json_folders).get(kind, kind)

    def renamed_folder(self, folder: str) -> str | None:
        """What a folder is called now, when this version no longer reads it under that name."""
        return dict(self.old_folders).get(folder)


class TargetError(Exception):
    """A target is unknown, or its data file is wrong. Not a mistake in the user's project."""


def _folder() -> Traversable:
    return files("beaconmc") / "targets"


def available_targets() -> tuple[str, ...]:
    """The versions that have a data file."""
    names = (entry.name for entry in _folder().iterdir() if entry.is_file())
    return tuple(sorted(name.removesuffix(_SUFFIX) for name in names if name.endswith(_SUFFIX)))


def load_target(version: str = DEFAULT_TARGET) -> Target:
    """Read the data file of a version."""
    if version not in available_targets():
        known = ", ".join(available_targets())
        raise TargetError(f"no data for Minecraft {version}; the known versions are: {known}")
    file = _folder() / (version + _SUFFIX)
    return read_target(file.read_text(encoding="utf-8"), file.name, version)


def read_target(text: str, name: str, version: str) -> Target:
    """Read the text of a data file. `name` is the file's name, for a message about it."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise TargetError(f"{name}: {error}") from error
    return _parse(data, name, version)


def _parse(data: dict[str, Any], name: str, version: str) -> Target:
    match data:
        case {
            "version": str(stated),
            "pack_format": int(pack_format),
            "folders": {"function": str(function), "function_tag": str(function_tag)},
        } if not isinstance(pack_format, bool):
            if stated != version:
                raise TargetError(f"{name}: says version {stated!r}, but is named {version!r}")
            return Target(
                stated,
                pack_format,
                function,
                function_tag,
                _names(data, "json_folders", name),
                _names(data, "old_folders", name),
            )
        case _:
            raise TargetError(
                f"{name}: needs `version`, `pack_format`, "
                "and `function` and `function_tag` under `[folders]`"
            )


def _names(data: dict[str, Any], table: str, name: str) -> tuple[tuple[str, str], ...]:
    """An optional table of folder names in a data file, as pairs in alphabetical order."""
    found: Any = data.get(table, {})
    if not isinstance(found, dict):
        raise TargetError(f"{name}: `[{table}]` must be a table of folder names")
    pairs: list[tuple[str, str]] = []
    for key, value in cast(dict[Any, Any], found).items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise TargetError(f"{name}: every entry under `[{table}]` must be text")
        pairs.append((key, value))
    return tuple(sorted(pairs))
