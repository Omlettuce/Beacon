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

from beaconmc.commandtree import CommandTreeError, Node, read_tree

DEFAULT_TARGET = "1.21.1"

_SUFFIX = ".toml"
_COMMANDS_SUFFIX = ".commands.json"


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
    commands: Node | None = None
    """Every command of this version, as a tree. `None` when the version has
    no list of commands, and then raw commands are not checked."""
    selector_variables: tuple[str, ...] = ()
    """The letters a selector can have after its `@`."""
    selector_options: tuple[str, ...] = ()
    """What a selector can test between its brackets: `type`, `distance` and so on."""
    words: tuple[tuple[str, tuple[str, ...]], ...] = ()
    """Values that are one word from a fixed list: the parser the command
    tree names for the value, then the words."""

    def words_of(self, parser: str) -> tuple[str, ...] | None:
        """The words a value read by this parser can be, when it is one of a fixed list."""
        return dict(self.words).get(parser)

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


_loaded: dict[str, Target] = {}


def load_target(version: str = DEFAULT_TARGET) -> Target:
    """The data of a version. It is read once and then kept."""
    if version not in _loaded:
        _loaded[version] = _load(version)
    return _loaded[version]


def _load(version: str) -> Target:
    if version not in available_targets():
        known = ", ".join(available_targets())
        raise TargetError(f"no data for Minecraft {version}; the known versions are: {known}")
    file = _folder() / (version + _SUFFIX)
    commands: Node | None = None
    tree = _folder() / (version + _COMMANDS_SUFFIX)
    if tree.is_file():
        try:
            commands = read_tree(tree.read_text(encoding="utf-8"), tree.name)
        except CommandTreeError as error:
            raise TargetError(str(error)) from error
    return read_target(file.read_text(encoding="utf-8"), file.name, version, commands)


def read_target(text: str, name: str, version: str, commands: Node | None = None) -> Target:
    """Read the text of a data file. `name` is the file's name, for a message about it.

    `commands` is the version's command tree, which is kept in a file of its own.
    """
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise TargetError(f"{name}: {error}") from error
    return _parse(data, name, version, commands)


def _parse(data: dict[str, Any], name: str, version: str, commands: Node | None) -> Target:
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
                commands,
                _words(data.get("selectors", {}), "variables", "[selectors]", name),
                _words(data.get("selectors", {}), "options", "[selectors]", name),
                _word_lists(data, name),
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


def _words(table: Any, key: str, where: str, name: str) -> tuple[str, ...]:
    """An optional list of words in a table of a data file."""
    if not isinstance(table, dict):
        raise TargetError(f"{name}: `{where}` must be a table")
    found: Any = cast(dict[Any, Any], table).get(key, [])
    if not isinstance(found, list) or not all(
        isinstance(word, str) for word in cast(list[Any], found)
    ):
        raise TargetError(f"{name}: `{key}` under `{where}` must be a list of words")
    return tuple(cast(list[str], found))


def _word_lists(data: dict[str, Any], name: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """The optional table `[words]` of a data file, in alphabetical order of parser."""
    table: Any = data.get("words", {})
    if not isinstance(table, dict):
        raise TargetError(f"{name}: `[words]` must be a table")
    return tuple(
        (str(parser), _words(table, str(parser), "[words]", name))
        for parser in sorted(cast(dict[Any, Any], table), key=str)
    )
