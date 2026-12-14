"""Checking the files of the Origins module: powers, origins and layers.

With the module switched on, a `json powers`, `json origins` or
`json origin_layers` declaration is read against the build of Origins the
project is for, the way Origins and Apoli read the file when the pack loads.

- A mistake that stops the game from loading the file is an error: a field
  with the wrong kind of value, a field that must be there and is not, a
  type that Origins and Apoli do not have, a sub-power that is not an
  object, and a command in `execute_command` that the game would refuse.
- A name in the pack's own namespace that names nothing the pack has is an
  error too: a power, an origin, or a function called from a command. In
  the game such a file loads, and the reference does nothing.
- A field that Origins does not read is a warning. The game loads the file
  and ignores the field, which is usually a misspelt name.

Types and names of other mods and namespaces are not known, and are not
checked. Nor are the files under `data/`, which are copied as they are.
"""

from __future__ import annotations

import difflib
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from beaconmc import checked
from beaconmc.commandcheck import CommandChecker
from beaconmc.diagnostics import Diagnostics
from beaconmc.jsontext import JsonValue, parse_json
from beaconmc.origins import FieldInfo, OriginsBuild, Registry, TypeInfo, find_type, owns_namespace
from beaconmc.origins import types_of as _types_of

# Fields that every power, action and condition has, besides those of its type.
_POWER_FIELDS = {
    "type": FieldInfo("string", "PowerTypes.DATA_TYPE", True),
    "name": FieldInfo("text", "SerializableDataTypes.TEXT", False),
    "description": FieldInfo("text", "SerializableDataTypes.TEXT", False),
    "hidden": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "loading_priority": FieldInfo("int", "JsonHelper.getInt", False),
}
_CONDITION_FIELDS = {
    "type": FieldInfo("string", "ConditionType.DATA_TYPE", True),
    "inverted": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
}
_ACTION_FIELDS = {"type": FieldInfo("string", "ActionType.DATA_TYPE", True)}
# Fabric's own field, which any file can have, and which Apoli leaves alone.
_LOAD_CONDITIONS = "fabric:load_conditions"
# Fields that no mod reads but that are not mistakes: `$schema` names a JSON
# schema for an editor.
_NOT_READ = frozenset({_LOAD_CONDITIONS, "$schema"})

# Read from `Origin.java` and `OriginLayer.java` of Origins 1.13.0-pre.4.
# `id` is set by Origins from the file's name, and `loading_priority` is read
# by the loader.
_ORIGIN_FIELDS = {
    "icon": FieldInfo("any", "SerializableDataTypes.UNCOUNTED_ITEM_STACK", False),
    "powers": FieldInfo("list:power", "ApoliDataTypes.POWER_REFERENCE.list()", False),
    "upgrades": FieldInfo("any", "OriginsDataTypes.UPGRADES", False),
    "impact": FieldInfo("impact", "OriginsDataTypes.IMPACT", False),
    "name": FieldInfo("text", "SerializableDataTypes.TEXT", False),
    "description": FieldInfo("text", "SerializableDataTypes.TEXT", False),
    "unchoosable": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "order": FieldInfo("int", "SerializableDataTypes.INT", False),
    "loading_priority": FieldInfo("int", "JsonHelper.getInt", False),
}
_LAYER_FIELDS = {
    "order": FieldInfo("int", "SerializableDataTypes.INT", False),
    "origins": FieldInfo("layer_origins", "OriginsDataTypes.ORIGINS_OR_CONDITIONED_ORIGINS", True),
    "replace_origins": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "replace": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "enabled": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "name": FieldInfo("text", "SerializableDataTypes.TEXT", False),
    "gui_title": FieldInfo("any", "OriginsDataTypes.GUI_TITLE", False),
    "missing_name": FieldInfo("text", "SerializableDataTypes.TEXT", False),
    "missing_description": FieldInfo("text", "SerializableDataTypes.TEXT", False),
    "allow_random": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "allow_random_unchoosable": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "exclude_random": FieldInfo("list:origin", "SerializableDataTypes.IDENTIFIERS", False),
    "replace_exclude_random": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "default_origin": FieldInfo("origin", "SerializableDataTypes.IDENTIFIER", False),
    "auto_choose": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "hidden": FieldInfo("bool", "SerializableDataTypes.BOOLEAN", False),
    "loading_priority": FieldInfo("int", "JsonHelper.getInt", False),
}
_CONDITIONED_ORIGIN_FIELDS = {
    "condition": FieldInfo("entity_condition", "EntityCondition.DATA_TYPE", False),
    "origins": FieldInfo("list:origin", "SerializableDataTypes.IDENTIFIERS", True),
}
_IMPACTS = ("none", "low", "medium", "high")

# What a kind of value is called in a message, after "must be".
_WANTED = {
    "bool": "`true` or `false`",
    "int": "a whole number",
    "number": "a number",
    "string": "text in quotes",
    "id": "a name in quotes, such as `minecraft:stone`",
    "power": "the name of a power in quotes, such as `mypack:main/glide`",
    "origin": "the name of an origin in quotes, such as `mypack:main/fox`",
    "impact": "a number from 0 to 3, or `none`, `low`, `medium` or `high`",
}
_FOUND = {
    "object": "a group of entries in `{ }`",
    "array": "a list in `[ ]`",
    "string": "text",
    "number": "a number",
    "bool": "`true` or `false`",
    "null": "`null`",
}
# The kinds of JSON value each kind of field takes, as Minecraft's `JsonOps`
# reads them for Calio: a number is taken for `true` or `false` and the other
# way round, and a number is taken as text, but `true` and `false` are not.
_TAKES = {
    "bool": {"bool", "number"},
    "int": {"number", "bool"},
    "number": {"number", "bool"},
    "string": {"string", "number"},
    "id": {"string", "number"},
    "power": {"string", "number"},
    "origin": {"string", "number"},
    "impact": {"string", "number"},
}
_FUNCTION = re.compile(r"(?:^|\s)function\s+(?P<name>[a-z0-9_.-]+:[a-z0-9_./-]+)")


@dataclass(frozen=True)
class Known:
    """The names the pack has in its own namespace, that a file can refer to."""

    namespace: str
    functions: frozenset[str]
    powers: frozenset[str]
    """Every power, and every sub-power of a `multiple` power declared with `json`."""
    hand_written_powers: frozenset[str]
    """Powers from files under `data/`, which are not read: any sub-power of one is taken."""
    origins: frozenset[str]
    layers: frozenset[str] = frozenset()

    def missing(self, kind: str, name: str, build: OriginsBuild) -> str | None:
        """The hint for a power, origin or layer of the pack's own namespace that the
        pack does not have, or `None` when it has it or the name is another's."""
        if not name.startswith(f"{self.namespace}:"):
            return None
        match kind:
            case "power":
                if name in self.powers or any(
                    name.startswith(f"{power}_") for power in self.hand_written_powers
                ):
                    return None
                choices = self.powers
            case "origin":
                choices = self.origins
            case _:
                choices = self.layers
        if name in choices:
            return None
        close = _close(name, choices)
        folder = build.folder(kind)
        return (
            f"Did you mean `{close}`?"
            if close is not None
            else f"A `json {folder} <name>` in `src/<file>.bcon` is `"
            f"{self.namespace}:<file>/<name>`."
        )


def check_names(
    names: Iterable[tuple[str, checked.Reference]],
    build: OriginsBuild,
    known: Known,
    diagnostics: Diagnostics,
) -> None:
    """Report each full name of the pack's own namespace, outside a JSON file,
    that is not a power, origin or layer of the pack."""
    for kind, reference in names:
        assert reference.full is not None
        hint = known.missing(kind, reference.full, build)
        if hint is not None:
            diagnostics.error(
                f"the pack has no {kind} called `{reference.full}`", reference.span, hint
            )


def check_files(
    files: Sequence[checked.JsonFile],
    build: OriginsBuild,
    known: Known,
    commands: CommandChecker | None,
    diagnostics: Diagnostics,
) -> None:
    """Check every power, origin and layer file of a project against a build of Origins."""
    kinds = {build.folder("power"): "power", build.folder("origin"): "origin"}
    kinds[build.folder("layer")] = "layer"
    for file in files:
        kind = kinds.get(file.folder)
        if kind is not None and file.check:
            _File(file, build, known, commands, diagnostics).check(kind)


def known_names(
    namespace: str,
    files: Iterable[checked.JsonFile],
    build: OriginsBuild,
    functions: Iterable[str],
    data_folder: Path | None,
    function_folder: str,
) -> Known:
    """The functions, powers and origins of a pack, by their full names."""
    powers: set[str] = set()
    origins: set[str] = set()
    layers: set[str] = set()
    for file in files:
        name = file.id(namespace)
        if file.folder == build.folder("power"):
            powers.add(name)
            value = parse_json(file.text)
            if _is_multiple(value, build):
                powers.update(
                    f"{name}_{key}" for key, _, _, entry in value.entries if entry.kind == "object"
                )
        elif file.folder == build.folder("origin"):
            origins.add(name)
        elif file.folder == build.folder("layer"):
            layers.add(name)
    hand_powers = _hand_written(data_folder, namespace, build.folder("power"), ".json")
    origins |= _hand_written(data_folder, namespace, build.folder("origin"), ".json")
    layers |= _hand_written(data_folder, namespace, build.folder("layer"), ".json")
    every_function = set(functions) | _hand_written(
        data_folder, namespace, function_folder, ".mcfunction"
    )
    return Known(
        namespace,
        frozenset(every_function),
        frozenset(powers | hand_powers),
        frozenset(hand_powers),
        frozenset(origins),
        frozenset(layers),
    )


def _hand_written(data_folder: Path | None, namespace: str, folder: str, suffix: str) -> set[str]:
    """The names of the files of one kind under `data/<namespace>/<folder>/`."""
    if data_folder is None:
        return set()
    root = data_folder / namespace / folder
    if not root.is_dir():
        return set()
    return {
        f"{namespace}:{path.relative_to(root).as_posix().removesuffix(suffix)}"
        for path in root.rglob(f"*{suffix}")
        if path.is_file()
    }


def _is_multiple(value: JsonValue, build: OriginsBuild) -> bool:
    if value.kind != "object":
        return False
    for key, _, _, entry in value.entries:
        if key == "type" and entry.kind == "string":
            found = find_type(build, _types_of(build)["power"], entry.text)
            return found is not None and found.id == f"{build.default_namespace}:multiple"
    return False


def _listed(words: Iterable[str], most: int = 8) -> str:
    shown = [f"`{word}`" for word in words]
    if len(shown) > most:
        return f"{', '.join(shown[:most])} and {len(shown) - most} more"
    if len(shown) < 2:
        return "".join(shown)
    return f"{', '.join(shown[:-1])} and {shown[-1]}"


def _close(word: str, choices: Iterable[str]) -> str | None:
    found = difflib.get_close_matches(word, list(choices), n=1, cutoff=0.75)
    return found[0] if found else None


def _words(kind: str) -> str:
    """A kind of type in a sentence: `entity action`, `bi-entity condition`."""
    return kind.replace("bientity", "bi-entity").replace("_", " ")


def _a(words: str) -> str:
    """Words after `a` or `an`, whichever goes with them."""
    return f"an {words}" if words.lstrip("`")[0] in "aeiou" else f"a {words}"


class _File:
    def __init__(
        self,
        file: checked.JsonFile,
        build: OriginsBuild,
        known: Known,
        commands: CommandChecker | None,
        diagnostics: Diagnostics,
    ) -> None:
        self._file = file
        self._build = build
        self._known = known
        self._commands = commands
        self._diagnostics = diagnostics
        self._types = _types_of(build)

    def check(self, kind: str) -> None:
        value = parse_json(self._file.text)
        what = {"power": "a power", "origin": "an origin", "layer": "a layer"}[kind]
        if value.kind != "object":
            self._error(
                f"{what} file must be a group of entries in `{{ }}`",
                value,
                "Write the whole file between braces.",
            )
            return
        if kind == "power":
            self._power(value, top=True)
        elif kind == "origin":
            self._fields(value, _ORIGIN_FIELDS, "an origin", open_=False)
        else:
            self._fields(value, _LAYER_FIELDS, "a layer", open_=False)

    # --- reporting --------------------------------------------------------

    def _error(self, message: str, at: JsonValue | tuple[int, int], hint: str | None) -> None:
        start, end = (at.start, at.end) if isinstance(at, JsonValue) else at
        self._diagnostics.error(message, self._file.span_of(start, end), hint)

    def _warning(self, message: str, at: tuple[int, int], hint: str | None) -> None:
        self._diagnostics.warning(message, self._file.span_of(*at), hint)

    # --- powers, actions and conditions -------------------------------------------

    def _power(self, value: JsonValue, top: bool) -> None:
        found = self._typed(value, "power", "a power" if top else "a sub-power")
        if found is None:
            self._fields(value, _POWER_FIELDS, "a power", open_=True, only_types=True)
            return
        fields = {**_POWER_FIELDS, **found.fields}
        multiple = found.id == f"{self._build.default_namespace}:multiple"
        if multiple and top:
            self._sub_powers(value)
            fields = {**fields, "condition": FieldInfo("entity_condition", "", False)}
        self._fields(
            value,
            fields,
            _a(f"`{_written_type(value)}` power"),
            open_=found.open or multiple,
            type_info=found,
        )

    def _sub_powers(self, value: JsonValue) -> None:
        for key, start, end, entry in value.entries:
            if key in _POWER_FIELDS or key == "condition" or key in _NOT_READ:
                continue
            if re.fullmatch(r"[a-z0-9/._-]+", key) is None:
                self._error(
                    f"`{key}` cannot be the name of a sub-power",
                    (start, end),
                    "Apoli makes the sub-power's name from it, so it may only hold "
                    "`a-z`, `0-9`, `_`, `-`, `.` and `/`.",
                )
            elif entry.kind != "object":
                self._error(
                    f"the sub-power `{key}` must be a group of entries in `{{ }}`",
                    entry,
                    "Every entry of a `multiple` power besides `name`, `description`, "
                    "`hidden`, `condition` and `loading_priority` is a sub-power, "
                    "with a `type` of its own.",
                )
            else:
                self._power(entry, top=False)

    def _typed(self, value: JsonValue, kind: str, what: str) -> TypeInfo | None:
        """The type an object names in its `type`, after reporting what is wrong with it."""
        registry: Registry = self._types[kind]
        written = next((entry for key, _, _, entry in value.entries if key == "type"), None)
        if written is None:
            self._error(
                f"{what} needs a `type`",
                (value.start, value.start + 1),
                f'For example: `"type": "origins:{_example(kind)}"`.',
            )
            return None
        if written.kind != "string":
            self._error(
                f"the `type` of {what} must be text in quotes",
                written,
                f'For example: `"type": "origins:{_example(kind)}"`.',
            )
            return None
        found = find_type(self._build, registry, written.text)
        if found is None and owns_namespace(self._build, written.text):
            path = written.text.rpartition(":")[2]
            paths = {full.rpartition(":")[2] for full in registry.types} | set(
                registry.path_aliases
            )
            close = _close(path, paths)
            namespace = written.text.rpartition(":")[0]
            version = self._build.version
            self._error(
                f"`{written.text}` is not a type of {_words(kind)} in Origins {version}",
                written,
                f"Did you mean `{namespace + ':' if namespace else ''}{close}`?"
                if close is not None
                else f"The Origins documentation lists every type of {_words(kind)}.",
            )
        return found

    def _fields(
        self,
        value: JsonValue,
        fields: dict[str, FieldInfo],
        what: str,
        open_: bool,
        type_info: TypeInfo | None = None,
        only_types: bool = False,
    ) -> None:
        """Check the entries of an object against the fields it can have."""
        written = {key for key, _, _, _ in value.entries}
        for key, start, end, entry in value.entries:
            info = fields.get(key)
            if info is None:
                if open_ or key in _NOT_READ:
                    continue
                close = _close(key, fields)
                self._warning(
                    f"Origins does not read `{key}` in {what}",
                    (start, end),
                    f"Did you mean `{close}`?"
                    if close is not None
                    else f"The fields it reads are {_listed(sorted(fields))}.",
                )
                continue
            if only_types and key != "type":
                continue
            if key != "type":
                self._value(entry, info.kind, key)
        if only_types:
            return
        for key, info in fields.items():
            if info.required and key not in written and key != "type":
                at = next((entry for k, _, _, entry in value.entries if k == "type"), None)
                self._error(
                    f"{what} needs `{key}`",
                    at if at is not None else (value.start, value.start + 1),
                    "The game does not load the file without it.",
                )
        if type_info is not None and type_info.id.endswith(":execute_command"):
            command = next((entry for key, _, _, entry in value.entries if key == "command"), None)
            if command is not None and command.kind == "string":
                self._command(command)

    def _value(self, value: JsonValue, kind: str, name: str) -> None:
        """Check one value against the kind of value its field takes."""
        if kind == "any" or kind == "text":
            return
        if kind.startswith("list:"):
            element = kind.removeprefix("list:")
            for item in value.items if value.kind == "array" else (value,):
                self._value(item, element, name)
            return
        if kind == "layer_origins":
            for item in value.items if value.kind == "array" else (value,):
                if item.kind == "object":
                    self._fields(item, _CONDITIONED_ORIGIN_FIELDS, "a group of origins", False)
                else:
                    self._value(item, "origin", name)
            return
        if kind.endswith(("_action", "_condition")):
            if value.kind != "object":
                self._error(
                    f"`{name}` must be {_a(_words(kind))}: a group of entries in `{{ }}` "
                    "with a `type`",
                    value,
                    f"Here it is {_FOUND[value.kind]}.",
                )
                return
            found = self._typed(value, kind, _a(_words(kind)))
            common = _ACTION_FIELDS if kind.endswith("_action") else _CONDITION_FIELDS
            if found is None:
                self._fields(value, common, _a(_words(kind)), open_=True, only_types=True)
                return
            self._fields(
                value,
                {**common, **found.fields},
                _a(f"`{_written_type(value)}` {_words(kind)}"),
                open_=found.open,
                type_info=found,
            )
            return
        takes = _TAKES.get(kind)
        if takes is not None and value.kind not in takes:
            self._error(
                f"`{name}` must be {_WANTED[kind]}",
                value,
                f"Here it is {_FOUND[value.kind]}.",
            )
            return
        if kind == "impact" and value.kind == "string" and value.text.lower() not in _IMPACTS:
            self._error(f"`{name}` must be {_WANTED[kind]}", value, None)
        elif kind in ("power", "origin") and value.kind == "string":
            self._reference(value, kind)

    def _reference(self, value: JsonValue, kind: str) -> None:
        """Report a power or an origin of the pack's own namespace that the pack does not have."""
        hint = self._known.missing(kind, value.text, self._build)
        if hint is not None:
            self._error(f"the pack has no {kind} called `{value.text}`", value, hint)

    def _command(self, value: JsonValue) -> None:
        """Check the command of an `execute_command` action, and a function it calls."""
        command = value.text
        raw = self._file.text[value.start + 1 : value.end - 1]
        # Without escapes in it, each character of the command is where it is
        # written, one after the opening quote. Otherwise only the whole text is known.
        exact = raw == command

        def at(start: int, end: int) -> tuple[int, int] | JsonValue:
            return (value.start + 1 + start, value.start + 1 + end) if exact else value

        skip = 1 if command.startswith("/") else 0
        if self._commands is not None:
            problem = self._commands.check(command[skip:])
            if problem is not None:
                self._error(
                    problem.message, at(problem.start + skip, problem.end + skip), problem.hint
                )
                return
        for called in _FUNCTION.finditer(command):
            name = called["name"]
            if not name.startswith(f"{self._known.namespace}:") or name in self._known.functions:
                continue
            close = _close(name, self._known.functions)
            self._error(
                f"the pack has no function called `{name}`",
                at(called.start("name"), called.end("name")),
                f"Did you mean `{close}`?"
                if close is not None
                else "A function `<name>` in `src/<file>.bcon` is "
                f"`{self._known.namespace}:<file>/<name>`.",
            )


def _written_type(value: JsonValue) -> str:
    """The `type` of an object as it is written, for messages."""
    return next((entry.text for key, _, _, entry in value.entries if key == "type"), "")


def _example(kind: str) -> str:
    """A type of the kind, for a hint."""
    return {
        "power": "action_over_time",
        "entity_action": "execute_command",
        "entity_condition": "sneaking",
    }.get(kind, "and")
