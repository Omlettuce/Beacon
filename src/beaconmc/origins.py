"""The Origins module: what Beacon knows about the Origins mod.

A project switches the module on with `modules = ["origins"]` in
`beacon.toml`, and can give it settings in a table of its own, `[origins]`.
`project.py` reads those lines; this module says which build of Origins they
come to.

Everything the module knows about one build of Origins is in a data file
under `targets/origins/`, named after the build, as the data of a Minecraft
version is in `targets/`. Nothing about a build is written into the code.
"""

from __future__ import annotations

import json
import re
import tomllib
from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from typing import Any, cast

from beaconmc.diagnostics import Diagnostics
from beaconmc.source import Span

NAME = "origins"
"""The module's name in `modules`, and the name of its table in `beacon.toml`."""

TITLE = "Origins"
"""The mod's name in a message."""

SETTINGS: dict[str, dict[str, str]] = {
    "power": {
        "name": "text",
        "description": "text",
        "hidden": "flag",
        "loading_priority": "int",
    },
    "origin": {
        "name": "text",
        "description": "text",
        "icon": "item",
        "impact": "impact",
        "order": "int",
        "powers": "powers",
        "choosable": "layers",
    },
    "layer": {
        "name": "text",
        "order": "int",
        "origins": "origins",
        "hidden": "flag",
    },
}
"""The lines of settings of each block, each with what it takes: `text`, a
whole number (`int`), nothing (`flag`, which sets `true`), an item (`item`),
an impact, or a list of powers, origins or layers. Each is the field of the
same name in the block's file, but `choosable in`, which puts the origin in
layers. Any other field is written in `json { ... }`."""

POWER_SETTINGS = SETTINGS["power"]

NOT_SUB_POWERS = frozenset({*POWER_SETTINGS, "type", "condition"})
"""The entries of a `multiple` power that Apoli reads as the power's own,
so that a sub-power cannot have one of these names."""

IMPACTS = ("none", "low", "medium", "high")
"""How much an origin changes the game, as `impact` names it: 0 to 3."""

_SUFFIX = ".toml"
_BUILD = re.compile(r"(?P<numbers>\d+(?:\.\d+)*)(?:-(?P<stage>[a-z]+)\.(?P<step>\d+))?")
# A pre-release comes before the release it leads to.
_STAGES = {"alpha": 0, "beta": 1, "pre": 2, "rc": 3}


LIFE_SUB_POWERS = {"start": "start", "stop": "stop", "stop_death": "stop"}
"""The sub-powers of a power with `on start` or `on stop`, and which of the
two each runs. The build's data says which events each is made of."""


def toggle_names(name: str) -> tuple[str, str]:
    """The sub-powers a toggle is made of: the key that flips it, and what sets the
    value it starts at when the power is gained. At the top level of a file,
    where the toggle is a power of its own, they are `key` and `gained`."""
    return (name, f"{name}_gained") if name else ("key", "gained")


@dataclass(frozen=True)
class OriginsBuild:
    """One build of Origins, as far as checking a pack for it goes."""

    version: str
    """The build of Origins: `1.13.0-pre.4`."""
    apoli: str
    """The build of Apoli it comes with, which has the power types."""
    minecraft: tuple[str, ...]
    """The Minecraft versions it runs on."""
    commands: tuple[str, ...]
    """The commands it adds to the game."""
    default_namespace: str
    """The namespace of a type written without one: `apoli`."""
    namespace_aliases: tuple[tuple[str, str], ...]
    """A namespace that stands for another where a type is not its own:
    `origins` for `apoli`."""
    folders: tuple[tuple[str, str], ...]
    """The folder under `data/<namespace>/` of each kind of file: `power`,
    `origin` and `layer`."""
    events: tuple[tuple[str, EventInfo], ...] = ()
    """What each `on` event of a `power` block builds."""
    keys: tuple[tuple[str, str], ...] = ()
    """The key of `on key primary` and of `on key secondary`."""
    types: tuple[tuple[str, str], ...] = ()
    """The types a built power uses around Beacon's functions: `multiple`,
    `execute_command`, `and`, `actor_action` and `target_action`."""
    tests: tuple[tuple[str, str], ...] = ()
    """The command of each test, `power` and `origin`, with `<targets>` for
    the selector, and `layer`, the layer of an `origin` test without `in`."""
    resources: tuple[tuple[str, str], ...] = ()
    """The commands that read and change a resource: `get`, `set`, `change` and
    `operation`, with `<target>`, `<resource>`, `<value>`, `<operation>` and
    `<score>` where those go."""
    life: tuple[tuple[str, tuple[str, ...]], ...] = ()
    """The events each sub-power of `LIFE_SUB_POWERS` is made of, all of one type."""

    def folder(self, kind: str) -> str:
        return dict(self.folders)[kind]

    def type(self, role: str) -> str:
        return dict(self.types)[role]


@dataclass(frozen=True)
class EventInfo:
    """What an `on` event of a `power` block builds."""

    type: str
    """The type of its sub-power: `apoli:action_over_time`."""
    action: str
    """The field that takes the action that runs the block."""
    every: str | None = None
    """The field that `every` fills in."""
    cooldown: str | None = None
    """The field that `cooldown` fills in."""
    key: str | None = None
    """The field that `primary` or `secondary` fills in, after `on key`."""
    runs_as: str | None = None
    """For an event between two entities, the one that runs the block:
    `actor` or `target`. `None` for an event of one entity."""


@dataclass(frozen=True)
class OriginsSettings:
    """What `beacon.toml` says about the Origins module, which it switches on."""

    span: Span
    """Where `origins` is named in `modules`."""
    version: str | None = None
    """The build named by `version` under `[origins]`. It is one Beacon has data
    for. `None` when it is left out, and then the build goes with the target."""
    version_span: Span | None = None


class OriginsError(Exception):
    """The data file of a build is wrong. Not a mistake in the user's project."""


def build_key(version: str) -> tuple[tuple[int, ...], int, int]:
    """A build as something that sorts in the order of release.

    `1.13.0-alpha.12` comes before `1.13.0-pre.4`, which comes before `1.13.0`.
    """
    found = _BUILD.fullmatch(version)
    if found is None or (found["stage"] is not None and found["stage"] not in _STAGES):
        raise OriginsError(f"`{version}` is not a build of Origins")
    numbers = tuple(int(part) for part in found["numbers"].split("."))
    if found["stage"] is None:
        return numbers, len(_STAGES), 0
    return numbers, _STAGES[found["stage"]], int(found["step"])


def _folder() -> Traversable:
    return files("beaconmc") / "targets" / "origins"


def available_builds() -> tuple[str, ...]:
    """The builds that have a data file, oldest first."""
    names = (entry.name for entry in _folder().iterdir() if entry.is_file())
    builds = [name.removesuffix(_SUFFIX) for name in names if name.endswith(_SUFFIX)]
    return tuple(sorted(builds, key=build_key))


_loaded: dict[str, OriginsBuild] = {}


def load_build(version: str) -> OriginsBuild:
    """The data of a build. It is read once and then kept."""
    if version not in _loaded:
        if version not in available_builds():
            known = ", ".join(available_builds())
            raise OriginsError(f"no data for Origins {version}; the known builds are: {known}")
        file = _folder() / (version + _SUFFIX)
        _loaded[version] = read_build(file.read_text(encoding="utf-8"), file.name, version)
    return _loaded[version]


def read_build(text: str, name: str, version: str) -> OriginsBuild:
    """Read the text of a data file. `name` is the file's name, for a message about it."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise OriginsError(f"{name}: {error}") from error
    match data:
        case {
            "version": str(stated),
            "apoli": str(apoli),
            "default_namespace": str(default_namespace),
            "namespace_aliases": dict(),
            "folders": {"power": str(), "origin": str(), "layer": str()} as folders,
        }:
            if stated != version:
                raise OriginsError(f"{name}: says build {stated!r}, but is named {version!r}")
            try:
                build_key(stated)
            except OriginsError as error:
                raise OriginsError(f"{name}: {error}") from error
            pairs = cast(dict[str, Any], folders).items()
            aliased = cast(dict[str, Any], data["namespace_aliases"]).items()
            if not all(isinstance(value, str) for _, value in [*pairs, *aliased]):
                raise OriginsError(
                    f"{name}: every entry under `[folders]` and `namespace_aliases` must be text"
                )
            return OriginsBuild(
                stated,
                apoli,
                _words(data, "minecraft", name),
                _words(data, "commands", name),
                default_namespace,
                tuple(sorted((key, cast(str, value)) for key, value in aliased)),
                tuple(sorted((key, cast(str, value)) for key, value in pairs)),
                _events(data, name),
                _texts(data, "keys", name),
                _texts(data, "types", name),
                _texts(data, "tests", name),
                _texts(data, "resources", name),
                _life(data, name),
            )
        case _:
            raise OriginsError(
                f"{name}: needs `version`, `apoli`, `default_namespace`, `namespace_aliases`, "
                "and `power`, `origin` and `layer` under `[folders]`"
            )


def _texts(data: dict[str, Any], key: str, name: str) -> tuple[tuple[str, str], ...]:
    """A table of text by name, which may be left out."""
    found: Any = data.get(key, {})
    if not isinstance(found, dict) or not all(
        isinstance(value, str) for value in cast(dict[str, Any], found).values()
    ):
        raise OriginsError(f"{name}: every entry under `[{key}]` must be text")
    return tuple(sorted(cast(dict[str, str], found).items()))


def _life(data: dict[str, Any], name: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """The events of the sub-powers of `on start` and `on stop`, which may be left out."""
    found: Any = data.get("life", {})
    if not isinstance(found, dict):
        raise OriginsError(f"{name}: `[life]` must be a table")
    table = cast(dict[str, Any], found)
    if table and set(table) != set(LIFE_SUB_POWERS):
        raise OriginsError(f"{name}: `[life]` must have {', '.join(LIFE_SUB_POWERS)}")
    return tuple((key, _words(table, key, name)) for key in table)


def _events(data: dict[str, Any], name: str) -> tuple[tuple[str, EventInfo], ...]:
    """What each event of a `power` block builds, which may be left out."""
    found: Any = data.get("events", {})
    if not isinstance(found, dict):
        raise OriginsError(f"{name}: `[events]` must be a table")
    events: list[tuple[str, EventInfo]] = []
    for word, entry in cast(dict[str, Any], found).items():
        if not isinstance(entry, dict) or not all(
            isinstance(value, str) for value in cast(dict[str, Any], entry).values()
        ):
            raise OriginsError(f"{name}: the event `{word}` must be a table of text")
        fields = cast(dict[str, str], entry)
        if set(fields) - {"type", "action", "every", "cooldown", "key", "runs_as"} or not (
            "type" in fields and "action" in fields
        ):
            raise OriginsError(
                f"{name}: the event `{word}` needs `type` and `action`, and can have "
                "`every`, `cooldown`, `key` and `runs_as`"
            )
        events.append((word, EventInfo(**fields)))
    return tuple(events)


def _words(data: dict[str, Any], key: str, name: str) -> tuple[str, ...]:
    found: Any = data.get(key)
    if not isinstance(found, list) or not all(
        isinstance(word, str) for word in cast(list[Any], found)
    ):
        raise OriginsError(f"{name}: `{key}` must be a list of words")
    return tuple(cast(list[str], found))


def builds_listed() -> str:
    """The builds Beacon has data for, with the versions of Minecraft each runs on."""
    return "; ".join(
        f"Origins {build} for Minecraft {', '.join(load_build(build).minecraft)}"
        for build in available_builds()
    )


def build_for(minecraft: str) -> OriginsBuild | None:
    """The newest build that runs on a version of Minecraft, if there is one."""
    for version in reversed(available_builds()):
        build = load_build(version)
        if minecraft in build.minecraft:
            return build
    return None


def resolve_build(
    settings: OriginsSettings, minecraft: str, diagnostics: Diagnostics
) -> OriginsBuild | None:
    """The build a project is checked against, for the version it is built for.

    An error is reported, and the result is `None`, when the build that
    `version` names does not run on that version, or when Beacon has no build
    that does.
    """
    if settings.version is not None:
        build = load_build(settings.version)
        if minecraft in build.minecraft:
            return build
        diagnostics.error(
            f"Origins {build.version} does not run on Minecraft {minecraft}",
            settings.version_span or settings.span,
            f"It runs on Minecraft {', '.join(build.minecraft)}. "
            "Leave `version` out to take the build that goes with the version "
            "the pack is built for.",
        )
        return None
    build = build_for(minecraft)
    if build is None:
        diagnostics.error(
            f"Beacon has no build of Origins for Minecraft {minecraft}",
            settings.span,
            f"Beacon knows {builds_listed()}.",
        )
    return build


def commands_for(settings: OriginsSettings, minecraft: str) -> tuple[str, ...]:
    """The commands the module lets through, also while its build cannot be found.

    Without a build, which `resolve_build` reports, they are the commands of
    every build Beacon knows, so that a raw command is not wrongly refused.
    """
    version = settings.version
    if version is not None and minecraft in load_build(version).minecraft:
        return load_build(version).commands
    build = build_for(minecraft) if version is None else None
    if build is not None:
        return build.commands
    return every_command()


def every_command() -> tuple[str, ...]:
    """The commands that any build of Origins adds, in alphabetical order."""
    return tuple(
        sorted({word for version in available_builds() for word in load_build(version).commands})
    )


# --- the types of powers, actions and conditions ------------------------------------


@dataclass(frozen=True)
class FieldInfo:
    """A field of a type, as Apoli reads it."""

    kind: str
    """The kind of JSON value it takes, as `originscheck.py` checks it: `bool`,
    `int`, `number`, `string`, `id`, `text`, `power`, a kind of action or
    condition such as `entity_action`, `list:` before one of those, or `any`."""
    java: str
    """Its type as Apoli's code names it, for hover and for messages."""
    required: bool


@dataclass(frozen=True)
class TypeInfo:
    """A type of power, action or condition, and the fields it reads."""

    id: str
    """In full: `apoli:action_over_time`."""
    fields: dict[str, FieldInfo]
    open: bool
    """Whether the fields could not all be read from the source. Then a field
    that is not listed is not reported."""


@dataclass(frozen=True)
class Registry:
    """The types of one kind, such as every entity action."""

    kind: str
    """`power`, `entity_action`, `block_condition` and so on."""
    types: dict[str, TypeInfo]
    path_aliases: dict[str, str]
    """Another name for a type, such as `and` for `all_of`."""


def types_of(build: OriginsBuild) -> dict[str, Registry]:
    """The types the build registers, by their kind. They are read once and then kept."""
    if build.version not in _types:
        file = _folder() / f"{build.version}.types.json"
        data: Any = json.loads(file.read_text(encoding="utf-8"))
        registries: dict[str, Registry] = {}
        for kind, registry in cast(dict[str, Any], data).items():
            types = {
                full: TypeInfo(
                    full,
                    {
                        name: FieldInfo(
                            str(info["kind"]), str(info["java"]), bool(info.get("required"))
                        )
                        for name, info in cast(dict[str, Any], entry["fields"]).items()
                    },
                    bool(entry.get("open")),
                )
                for full, entry in cast(dict[str, Any], registry["types"]).items()
            }
            aliases = {str(key): str(value) for key, value in registry["path_aliases"].items()}
            registries[kind] = Registry(kind, types, aliases)
        _types[build.version] = registries
    return _types[build.version]


_types: dict[str, dict[str, Registry]] = {}


def condition_words(build: OriginsBuild) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    """The entity conditions a `when` names by a word, by their name without the
    default namespace: those without fields, with their full name, and those
    with no fields but `comparison` and `compare_to`, with their full name and
    the kind of their number, `int` or `number`."""
    alone: dict[str, str] = {}
    numbers: dict[str, tuple[str, str]] = {}
    for full, info in types_of(build)["entity_condition"].types.items():
        namespace, _, word = full.partition(":")
        if namespace != build.default_namespace or info.open:
            continue
        if not info.fields:
            alone[word] = full
        elif set(info.fields) == {"comparison", "compare_to"}:
            numbers[word] = (full, info.fields["compare_to"].kind)
    return alone, numbers


def find_type(build: OriginsBuild, registry: Registry, written: str) -> TypeInfo | None:
    """The type that a `type` field names, as Apoli finds it, or `None`.

    A type without a namespace is in the build's default namespace. One that
    is not registered as it is written is tried with the aliases of its
    namespace and of its path: `origins:and` is `apoli:all_of`.
    """
    namespace, _, path = written.rpartition(":")
    namespace = namespace or build.default_namespace
    namespaces = [namespace]
    alias = dict(build.namespace_aliases).get(namespace)
    if alias is not None:
        namespaces.append(alias)
    paths = [path]
    if path in registry.path_aliases:
        paths.append(registry.path_aliases[path])
    for each_path in paths:
        for each_namespace in namespaces:
            found = registry.types.get(f"{each_namespace}:{each_path}")
            if found is not None:
                return found
    return None


def owns_namespace(build: OriginsBuild, written: str) -> bool:
    """Whether a type is in a namespace of Origins or Apoli, so that the build knows all of them.

    A type of another mod, such as `extraorigins:...`, is not known, and is not checked.
    """
    namespace, _, _ = written.rpartition(":")
    namespace = namespace or build.default_namespace
    return namespace == build.default_namespace or namespace in dict(build.namespace_aliases)
