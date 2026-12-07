"""What the compiler knows about one Minecraft version.

Each version is described by a data file in the `targets` folder next to this
module. Nothing about a version is written into the compiler's code.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from typing import Any

DEFAULT_TARGET = "1.21.1"

_SUFFIX = ".toml"


@dataclass(frozen=True)
class Target:
    """One Minecraft version, as far as building a datapack for it goes."""

    version: str
    pack_format: int
    function_folder: str
    function_tag_folder: str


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
    try:
        data = tomllib.loads(file.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise TargetError(f"{file.name}: {error}") from error
    return _parse(data, file.name, version)


def _parse(data: dict[str, Any], name: str, version: str) -> Target:
    match data:
        case {
            "version": str(stated),
            "pack_format": int(pack_format),
            "folders": {"function": str(function), "function_tag": str(function_tag)},
        } if not isinstance(pack_format, bool):
            if stated != version:
                raise TargetError(f"{name}: says version {stated!r}, but is named {version!r}")
            return Target(stated, pack_format, function, function_tag)
        case _:
            raise TargetError(
                f"{name}: needs `version`, `pack_format`, "
                "and `function` and `function_tag` under `[folders]`"
            )
