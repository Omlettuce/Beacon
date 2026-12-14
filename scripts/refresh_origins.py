"""Read the types of powers, actions and conditions of a build of Origins from its source.

    python scripts/refresh_origins.py 1.13.0-pre.4

`src/beaconmc/targets/origins/<build>.toml` names the commits of Origins,
Apoli and Calio that the build was made from, under `[source]`. This script
downloads the source of those commits from GitHub, reads it, and writes
`targets/origins/<build>.types.json`: every type of power, action and
condition the build registers, with the fields each one reads. The Origins
module checks `json powers` files against it.

Origins, Apoli and Calio are MIT, and their copyright notices are kept with
the file, in `targets/origins/LICENSES.txt`. The source is Java, read here
with regular expressions and a count of brackets, so the result is the
fields as the code writes them: a field the code adds in a way this script
does not follow leaves its type "open", and then any field is accepted
there. The script prints how many types are open.

Only the standard library is used, and nothing is run from what is fetched.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tomllib
import urllib.request
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

ARCHIVE = "https://codeload.github.com/apace100/{repository}/zip/{commit}"
REPOSITORIES = {"origins": "origins-fabric", "apoli": "apoli", "calio": "calio"}
FOLDER = Path(__file__).resolve().parent.parent / "src" / "beaconmc" / "targets" / "origins"
JAVA = "src/main/java/io/github/apace100/"

# The registries: the kind of type, and the files that register types of it.
REGISTRIES = {
    "power": ("apoli/power/type/PowerTypes.java", "origins/power/type/OriginsPowerTypes.java"),
    "entity_action": ("apoli/action/type/EntityActionTypes.java",),
    "bientity_action": ("apoli/action/type/BiEntityActionTypes.java",),
    "block_action": ("apoli/action/type/BlockActionTypes.java",),
    "item_action": ("apoli/action/type/ItemActionTypes.java",),
    "entity_condition": ("apoli/condition/type/EntityConditionTypes.java",),
    "bientity_condition": ("apoli/condition/type/BiEntityConditionTypes.java",),
    "biome_condition": ("apoli/condition/type/BiomeConditionTypes.java",),
    "block_condition": ("apoli/condition/type/BlockConditionTypes.java",),
    "damage_condition": ("apoli/condition/type/DamageConditionTypes.java",),
    "fluid_condition": ("apoli/condition/type/FluidConditionTypes.java",),
    "item_condition": ("apoli/condition/type/ItemConditionTypes.java",),
}

# What a field's type is called in the code, and the kind of JSON value it
# takes as the Origins module checks it. Anything else is "any": only the
# name of the field is checked.
KINDS = {
    "SerializableDataTypes.BOOLEAN": "bool",
    "SerializableDataTypes.INT": "int",
    "SerializableDataTypes.POSITIVE_INT": "int",
    "SerializableDataTypes.NON_NEGATIVE_INT": "int",
    "SerializableDataTypes.LONG": "int",
    "SerializableDataTypes.FLOAT": "number",
    "SerializableDataTypes.POSITIVE_FLOAT": "number",
    "SerializableDataTypes.NON_NEGATIVE_FLOAT": "number",
    "SerializableDataTypes.DOUBLE": "number",
    "SerializableDataTypes.POSITIVE_DOUBLE": "number",
    "SerializableDataTypes.NON_NEGATIVE_DOUBLE": "number",
    "ApoliDataTypes.NORMALIZED_FLOAT": "number",
    "SerializableDataTypes.STRING": "string",
    "SerializableDataTypes.IDENTIFIER": "id",
    "SerializableDataTypes.IDENTIFIERS": "list:id",
    "SerializableDataTypes.STRINGS": "list:string",
    "SerializableDataTypes.TEXT": "text",
    "ApoliDataTypes.POWER_REFERENCE": "power",
    "ApoliDataTypes.RESOURCE_REFERENCE": "power",
    "EntityAction.DATA_TYPE": "entity_action",
    "BiEntityAction.DATA_TYPE": "bientity_action",
    "BlockAction.DATA_TYPE": "block_action",
    "ItemAction.DATA_TYPE": "item_action",
    "EntityCondition.DATA_TYPE": "entity_condition",
    "BiEntityCondition.DATA_TYPE": "bientity_condition",
    "BiomeCondition.DATA_TYPE": "biome_condition",
    "BlockCondition.DATA_TYPE": "block_condition",
    "DamageCondition.DATA_TYPE": "damage_condition",
    "FluidCondition.DATA_TYPE": "fluid_condition",
    "ItemCondition.DATA_TYPE": "item_condition",
}

_ADD = re.compile(r"\.(add|addSupplied|addFunctionedDefault)\(\s*\"([a-z0-9_]+)\"\s*,")
_REGISTER = re.compile(r"\bregister\((.*)\);\s*$", re.MULTILINE)
_CONSTANT = re.compile(r"public static final \w+(?:<[^=]*>)?\s+(\w+)\s*=\s*register\(")
_IDENTIFIER = re.compile(r"\b(Apoli|Origins)\.identifier\(\"([a-z0-9_/]+)\"\)")
_PATH_ALIAS = re.compile(r"addPathAlias\(\"([a-z0-9_]+)\",\s*(\w+)\.id\(\)\.getPath\(\)\)")
_CALL = re.compile(r"(?:\b([A-Z]\w*)\.)?\b([a-z]\w*)\(")
_COPY = re.compile(r"\b([A-Z]\w*)\.DATA_FACTORY\.getSerializableData\(\)\.copy\(\)")


@dataclass
class Field:
    name: str
    kind: str
    java: str
    required: bool

    def as_json(self) -> dict[str, Any]:
        found: dict[str, Any] = {"kind": self.kind, "java": self.java}
        if self.required:
            found["required"] = True
        return found


@dataclass
class TypeInfo:
    fields: dict[str, Field] = field(default_factory=dict[str, Field])
    open: bool = False

    def merge(self, other: TypeInfo) -> None:
        for name, found in other.fields.items():
            self.fields.setdefault(name, found)
        self.open = self.open or other.open


class Source:
    """The Java files of Origins and Apoli, by the name of their class."""

    def __init__(self, files: dict[str, str]) -> None:
        self.files = files
        self.classes: dict[str, str] = {}
        for name, text in files.items():
            if name.endswith(".java"):
                self.classes.setdefault(name.rsplit("/", 1)[-1].removesuffix(".java"), text)
        self._fields: dict[tuple[str, str], TypeInfo] = {}

    def file(self, short: str) -> str:
        for name, text in self.files.items():
            if name.endswith(short):
                return text
        raise KeyError(short)

    def factory(self, cls: str, depth: int = 0) -> TypeInfo:
        """The fields of the `DATA_FACTORY` of a class."""
        key = (cls, "DATA_FACTORY")
        if key not in self._fields:
            text = self.classes.get(cls)
            found = TypeInfo(open=True)
            if text is not None:
                body = _statement(text, "DATA_FACTORY =")
                if body is not None:
                    found = self.fields_in(body, cls, depth)
            self._fields[key] = found
        return self._fields[key]

    def method(self, cls: str, name: str) -> tuple[str, str] | None:
        """The body of a static method, in the class or one it extends, with its class."""
        seen: set[str] = set()
        current: str | None = cls
        while current is not None and current not in seen:
            seen.add(current)
            text = self.classes.get(current)
            if text is None:
                return None
            found = re.search(rf"\bstatic\b[^;{{=]*?\b{re.escape(name)}\(", text)
            if found is not None:
                start = text.find("{", found.end())
                end = _closing(text, start)
                if start >= 0 and end is not None:
                    return text[start : end + 1], current
            parent = re.search(r"\bclass \w+(?:<[^{]*?>)?\s+extends\s+(\w+)", text)
            current = parent[1] if parent is not None else None
        return None

    def fields_in(self, text: str, cls: str, depth: int = 0) -> TypeInfo:
        """The fields that a piece of code adds, following the methods it calls."""
        found = TypeInfo()
        for name, kind, java, required in _adds(text):
            found.fields.setdefault(name, Field(name, kind, java, required))
        for copied in _COPY.finditer(text):
            found.merge(self.factory(copied[1], depth + 1))
        if depth > 6:
            return found
        for call in _CALL.finditer(text):
            owner, name = call[1] or cls, call[2]
            # The helpers that add fields: `createConditionedDataFactory`,
            # `addRequiredModifiersField` and the like.
            helper = name.startswith("create") and "DataFactory" in name
            if not helper and not (name.startswith("add") and "Field" in name):
                continue
            body = self.method(owner, name)
            if body is None:
                found.open = True
                continue
            found.merge(self.fields_in(body[0], body[1], depth + 1))
        return found


def _closing(text: str, start: int) -> int | None:
    """Where the bracket that opens at `start` closes, outside text in quotes."""
    if start < 0:
        return None
    pairs = {"(": ")", "{": "}", "[": "]"}
    stack: list[str] = []
    at = start
    while at < len(text):
        char = text[at]
        if char == '"':
            at = text.find('"', at + 1)
            while at > 0 and text[at - 1] == "\\":
                at = text.find('"', at + 1)
            if at < 0:
                return None
        elif char in pairs:
            stack.append(pairs[char])
        elif char in ")}]":
            if not stack or stack.pop() != char:
                return None
            if not stack:
                return at
        at += 1
    return None


def _statement(text: str, start: str) -> str | None:
    """The text of the statement that starts with `start`, to its `;` outside brackets."""
    at = text.find(start)
    if at < 0:
        return None
    depth = 0
    for index in range(at, len(text)):
        char = text[index]
        if char in "({[":
            depth += 1
        elif char in ")}]":
            depth -= 1
        elif char == ";" and depth == 0:
            return text[at:index]
    return None


def _arguments(text: str, start: int) -> list[str]:
    """The arguments of the call whose `(` is at `start`, split at the top level."""
    end = _closing(text, start)
    if end is None:
        return []
    inside = text[start + 1 : end]
    parts: list[str] = []
    depth = 0
    current = ""
    for char in inside:
        if char in "({[":
            depth += 1
        elif char in ")}]":
            depth -= 1
        if char == "," and depth == 0:
            parts.append(current.strip())
            current = ""
        else:
            current += char
    if current.strip():
        parts.append(current.strip())
    return parts


def kind_of(java: str) -> str:
    """The kind of JSON value a field's type takes."""
    written = re.sub(r"\s+", "", java)
    written = written.removesuffix(".optional()")
    listed = written.endswith(".list()")
    written = written.removesuffix(".list()")
    bounded = re.fullmatch(
        r"SerializableDataType\.boundNumber\((SerializableDataTypes\.\w+),.*\)", written
    )
    kind = KINDS.get(bounded[1] if bounded is not None else written, "any")
    if listed:
        return f"list:{kind}" if not kind.startswith("list:") else "any"
    return kind


def _adds(text: str) -> Iterator[tuple[str, str, str, bool]]:
    for found in _ADD.finditer(text):
        arguments = _arguments(text, found.start() + 1 + len(found[1]))
        if len(arguments) < 2:
            continue
        java = re.sub(r"\s+", "", arguments[1])
        required = found[1] == "add" and len(arguments) == 2
        yield found[2], kind_of(java), java, required


def _meta_category(kind: str) -> dict[str, str]:
    """What the parameters of a meta type stand for, in a registry of `kind`."""
    subject = kind.rsplit("_", 1)[0]  # `entity` of `entity_action`
    return {
        "actionDataType": f"{subject}_action",
        "conditionDataType": f"{subject}_condition",
    }


def read_registry(
    source: Source, kind: str, text: str
) -> tuple[dict[str, TypeInfo], dict[str, str]]:
    """The types a registry file registers, by their full id, and its aliases of paths."""
    types: dict[str, TypeInfo] = {}
    ids_by_constant: dict[str, str] = {}
    for line in text.splitlines():
        constant = _CONSTANT.search(line)
        registered = _REGISTER.search(line)
        if constant is None or registered is None:
            continue
        call = registered[1]
        meta = re.match(r"(\w+MetaActionType|\w+MetaConditionType)\.createConfiguration\(", call)
        if meta is not None:
            body = source.method(meta[1], "createConfiguration")
            identifier = _IDENTIFIER.search(body[0]) if body is not None else None
            if body is None or identifier is None:
                continue
            info = source.fields_in(body[0], meta[1])
            for found in info.fields.values():
                parameter = _meta_category(kind).get(found.java.removesuffix(".optional()"))
                if parameter is not None:
                    found.kind = parameter
                elif found.java.removesuffix(".optional()").removesuffix(".list()") in (
                    "actionDataType",
                    "conditionDataType",
                ):
                    base = found.java.removesuffix(".optional()").removesuffix(".list()")
                    found.kind = "list:" + _meta_category(kind)[base]
        else:
            identifier = _IDENTIFIER.search(call)
            if identifier is None:
                by_id = re.search(r"\b([A-Z]\w*)\.ID\b", call)
                text_of = source.classes.get(by_id[1], "") if by_id is not None else ""
                identifier = _IDENTIFIER.search(text_of)
            if identifier is None:
                continue
            factory = re.search(r"\b([A-Z]\w*)\.DATA_FACTORY\b", call)
            if factory is not None:
                info = TypeInfo()
                info.merge(source.factory(factory[1]))
            elif re.search(r"\.(conditionedSimple|conditionedOf)\(", call):
                info = TypeInfo()
                info.fields["condition"] = Field(
                    "condition", "entity_condition", "EntityCondition.DATA_TYPE", False
                )
            elif re.search(r"\.simple\(", call):
                info = TypeInfo()
            else:
                # A helper of a class of its own, such as
                # `ValueModifyingPowerType.createModifyingConfiguration`.
                helper = re.match(r"([A-Z]\w*)\.(\w+)\(", call)
                body = source.method(helper[1], helper[2]) if helper is not None else None
                info = TypeInfo(open=True) if body is None else source.fields_in(*body)
        namespace = "apoli" if identifier[1] == "Apoli" else "origins"
        full = f"{namespace}:{identifier[2]}"
        types[full] = info
        ids_by_constant[constant[1]] = full
    aliases = {
        alias: ids_by_constant[constant].split(":", 1)[1]
        for alias, constant in _PATH_ALIAS.findall(text)
        if constant in ids_by_constant
    }
    return types, aliases


def read_types(source: Source) -> dict[str, Any]:
    """The whole data file: every registry, its types and their fields, and the aliases."""
    result: dict[str, Any] = {}
    for kind, names in REGISTRIES.items():
        types: dict[str, Any] = {}
        aliases: dict[str, str] = {}
        for name in names:
            found, found_aliases = read_registry(source, kind, source.file(name))
            for full, info in sorted(found.items()):
                entry: dict[str, Any] = {
                    "fields": {name: info.fields[name].as_json() for name in sorted(info.fields)}
                }
                if info.open:
                    entry["open"] = True
                types[full] = entry
            aliases.update(found_aliases)
        result[kind] = {"types": types, "path_aliases": dict(sorted(aliases.items()))}
    return result


def fetch(repository: str, commit: str) -> dict[str, str]:
    """The Java files of a commit of a repository, by their path below `src/main/java/...`."""
    url = ARCHIVE.format(repository=repository, commit=commit)
    print(f"fetching {url}")
    with urllib.request.urlopen(url, timeout=120) as response:
        data = cast(bytes, response.read())
    files: dict[str, str] = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            at = name.find(JAVA)
            if at >= 0 and name.endswith(".java"):
                files[name[at + len(JAVA) :]] = archive.read(name).decode("utf-8", "replace")
            elif name.rsplit("/", 1)[-1].startswith("LICENSE") and name.count("/") == 1:
                files[f"LICENSE:{repository}"] = archive.read(name).decode("utf-8", "replace")
    return files


def refresh(build: str) -> int:
    data_file = FOLDER / f"{build}.toml"
    if not data_file.is_file():
        print(f"there is no {data_file.name} in {FOLDER}", file=sys.stderr)
        return 1
    data: Any = tomllib.loads(data_file.read_text(encoding="utf-8"))
    commits: Any = data.get("source")
    if not isinstance(commits, dict) or set(cast(dict[str, Any], commits)) != set(REPOSITORIES):
        print(f"{data_file.name} needs `origins`, `apoli` and `calio` under `[source]`")
        return 1
    files: dict[str, str] = {}
    for key, repository in REPOSITORIES.items():
        files.update(fetch(repository, str(cast(dict[str, Any], commits)[key])))
    types = read_types(Source(files))
    output = FOLDER / f"{build}.types.json"
    text = json.dumps(types, indent=1, sort_keys=True) + "\n"
    output.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {output.name}")
    for kind, registry in types.items():
        entries = cast(dict[str, Any], registry["types"])
        opened = sum(1 for entry in entries.values() if entry.get("open"))
        print(f"  {kind}: {len(entries)} types, {opened} open")
    licences = "\n\n".join(
        f"--- {name.removeprefix('LICENSE:')} ---\n\n{text.strip()}"
        for name, text in sorted(files.items())
        if name.startswith("LICENSE:")
    )
    (FOLDER / "LICENSES.txt").write_text(
        "The files in this folder are read from the source of Origins, Apoli and Calio,\n"
        "which are under these licences.\n\n" + licences + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("build", help="the build of Origins, such as 1.13.0-pre.4")
    return refresh(parser.parse_args().build)


if __name__ == "__main__":
    sys.exit(main())
