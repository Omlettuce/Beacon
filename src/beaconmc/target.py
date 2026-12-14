"""What the compiler knows about one Minecraft version.

Each version is described by a data file in the `targets` folder next to this
module. Nothing about a version is written into the compiler's code.

The same folder has the capability table, `features.toml`: what a built pack
needs from the game, and the first version that has each. `Target.has` reads
it, and `commands.py` says which line of a function needs what.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from typing import Any, cast

from beaconmc.commandtree import CommandTreeError, Node, read_tree

DEFAULT_TARGET = "1.21.1"

PARTICLE_OPTIONS = ("decimal", "integer", "block", "item")
"""What an option of a particle can be, in a version that reads them as words:
a number, a whole number, a block or an item."""

_SUFFIX = ".toml"
_COMMANDS_SUFFIX = ".commands.json"
_FEATURES_NAME = "features.toml"
_VERSION = re.compile(r"\d+(\.\d+)*")


def version_key(version: str) -> tuple[int, ...]:
    """A version as something that sorts in the order of release: `1.21.1` is `(1, 21, 1)`.

    `1.20` comes before `1.20.2`, and the versions named after their year,
    such as `26.1`, come after all of `1.x`.
    """
    if _VERSION.fullmatch(version) is None:
        raise TargetError(f"`{version}` is not a version: it must be numbers with dots between")
    return tuple(int(part) for part in version.split("."))


@dataclass(frozen=True)
class Feature:
    """Something a built pack needs from the game: one row of the capability table."""

    key: str
    """What the compiler calls it: `macros`."""
    since: str
    """The first release of Minecraft that has it."""
    what: str
    """Its name in a message, after "does not have"."""
    used_for: str
    """What in a Beacon program needs it."""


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
    selector_values: tuple[tuple[str, tuple[str, ...]], ...] = ()
    """Tests of a selector whose value is one word from a fixed list: the
    test, then the words."""
    words: tuple[tuple[str, tuple[str, ...]], ...] = ()
    """Values that are one word from a fixed list: the parser the command
    tree names for the value, then the words."""
    particles: tuple[tuple[str, tuple[str, ...]], ...] | None = None
    """For a version that reads the options of a particle as separate words
    after its name, as versions before 1.20.5 do: each particle that has
    options, with what each option is (one of `PARTICLE_OPTIONS`). `None` for
    a version that reads a particle and its options as one piece."""

    def has(self, feature: Feature) -> bool:
        """Whether this version has a feature of the capability table."""
        return version_key(self.version) >= version_key(feature.since)

    def selector_values_of(self, option: str) -> tuple[str, ...] | None:
        """The words the value of a selector's test can be, when it is one of a fixed list."""
        return dict(self.selector_values).get(option)

    def words_of(self, parser: str) -> tuple[str, ...] | None:
        """The words a value read by this parser can be, when it is one of a fixed list."""
        return dict(self.words).get(parser)

    def particle_options(self, particle: str) -> tuple[str, ...]:
        """What follows the name of a particle in a version that reads its options as words.

        The name may start with `minecraft:`. A particle that is not listed has no options.
        """
        return dict(self.particles or ()).get(particle.removeprefix("minecraft:"), ())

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
    """The versions that have a data file, oldest first."""
    names = (entry.name for entry in _folder().iterdir() if entry.is_file())
    versions = (
        name.removesuffix(_SUFFIX)
        for name in names
        if name.endswith(_SUFFIX) and name != _FEATURES_NAME
    )
    return tuple(sorted(versions, key=_sort_key))


def _sort_key(version: str) -> tuple[tuple[int, ...], str]:
    """Versions in the order of release. A file with another kind of name goes last."""
    if _VERSION.fullmatch(version) is None:
        return ((), version)
    return (version_key(version), version)


# --- the capability table ----------------------------------------------------

_features: dict[str, Feature] = {}


def features() -> dict[str, Feature]:
    """The capability table, by the name the compiler has for each feature.

    It is read once and then kept.
    """
    if not _features:
        file = _folder() / _FEATURES_NAME
        _features.update(read_features(file.read_text(encoding="utf-8"), file.name))
    return _features


def feature(key: str) -> Feature:
    """One row of the capability table."""
    found = features().get(key)
    if found is None:
        raise TargetError(f"{_FEATURES_NAME}: there is no feature called `{key}`")
    return found


def read_features(text: str, name: str) -> dict[str, Feature]:
    """Read the text of a capability table. `name` is the file's name, for a message about it."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise TargetError(f"{name}: {error}") from error
    found: dict[str, Feature] = {}
    for key, row in data.items():
        match row:
            case {"since": str(since), "what": str(what), "used_for": str(used_for)}:
                try:
                    version_key(since)
                except TargetError as error:
                    raise TargetError(f"{name}: `[{key}]`: {error}") from error
                found[key] = Feature(key, since, what, used_for)
            case _:
                raise TargetError(
                    f"{name}: `[{key}]` needs `since`, `what` and `used_for`, each as text"
                )
    return found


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
            try:
                version_key(stated)
            except TargetError as error:
                raise TargetError(f"{name}: {error}") from error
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
                _word_lists(data.get("selectors", {}), "values", name, "[selectors.values]"),
                _word_lists(data, "words", name),
                _particles(data, name),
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


def _particles(data: dict[str, Any], name: str) -> tuple[tuple[str, tuple[str, ...]], ...] | None:
    """The optional table `[particles]` of a data file."""
    if "particles" not in data:
        return None
    found = _word_lists(data, "particles", name)
    for particle, options in found:
        for option in options:
            if option not in PARTICLE_OPTIONS:
                raise TargetError(
                    f"{name}: `{option}` under `[particles]`, for `{particle}`, is not one of "
                    + ", ".join(f"`{known}`" for known in PARTICLE_OPTIONS)
                )
    return found


def _word_lists(
    data: Any, key: str, name: str, where: str | None = None
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """An optional table of lists of words in a data file, in alphabetical order of its names.

    `[words]` is one, with a list for each parser.
    """
    where = where or f"[{key}]"
    table: Any = cast(dict[Any, Any], data).get(key, {}) if isinstance(data, dict) else {}
    if not isinstance(table, dict):
        raise TargetError(f"{name}: `{where}` must be a table")
    return tuple(
        (str(entry), _words(table, str(entry), where, name))
        for entry in sorted(cast(dict[Any, Any], table), key=str)
    )
