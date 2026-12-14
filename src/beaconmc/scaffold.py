"""Starting a new project: the files that `beaconmc init` writes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from beaconmc import origins
from beaconmc.naming import PATH_NAME_RULE, is_path_name, suggest_path_name
from beaconmc.project import (
    CONFIG_NAME,
    DATA_FOLDER,
    DEFAULT_OUTPUT,
    SOURCE_FOLDER,
    SOURCE_SUFFIX,
)
from beaconmc.target import DEFAULT_TARGET

MAIN_NAME = f"{SOURCE_FOLDER}/main{SOURCE_SUFFIX}"
GITIGNORE_NAME = ".gitignore"
LAYER_NAME = f"{DATA_FOLDER}/origins/origin_layers/origin.json"
"""The hand-written file that puts the first origin on the choice screen."""

MODULES = (origins.NAME,)
"""The modules `--module` can switch on."""

_CONFIG = """\
# Settings for Beacon. `beaconmc build` reads this file.

# Every function in the pack is named `<namespace>:...`.
namespace = "{namespace}"

# The text Minecraft shows for the pack.
description = "{namespace}, built with Beacon"

# The folder the datapack is written to. To build straight into a world, give
# the path of a folder inside its `datapacks` folder instead, for example
# "C:/Users/you/AppData/Roaming/.minecraft/saves/My World/datapacks/{namespace}".
output = "{output}"

# The Minecraft version the pack is built for.
target = "{target}"
{modules}
# Commands that mods add, such as `/scale` of Pehkui. The build stops at a
# command Minecraft itself does not have, unless its first word is listed
# here. Remove the `#` to use it.
# mod_commands = ["scale"]
"""

_MAIN = """\
# The first source file of the project.
# `beaconmc build` turns every {suffix} file under {folder}/ into a datapack.

on load {{
    /tellraw @a {{"text":"{namespace} loaded","color":"gold"}}
}}

# Run this in the game with:  /function {namespace}:main/hello
void hello() {{
    /say Hello from Beacon
}}
"""

_MODULES = """
# The modules of Beacon that are switched on. `origins` is for the Origins
# mod: Beacon checks its powers, origins and layers, and lets `/power`,
# `/origin` and `/resource` through.
modules = [{names}]
"""

_MAIN_ORIGINS = """\
# The first source file of the project.
# `beaconmc build` turns every {suffix} file under {folder}/ into a datapack.

on load {{
    /tellraw @a {{"text":"{namespace} loaded","color":"gold"}}
}}

# A power. Every second it runs `sparks` below, as the player who has it.
json powers sparks {{
  "type": "origins:action_over_time",
  "name": "Sparks",
  "description": "You give off sparks.",
  "interval": 20,
  "entity_action": {{
    "type": "origins:execute_command",
    "command": "function {namespace}:main/sparks"
  }}
}}

void sparks() {{
    /particle minecraft:electric_spark ~ ~1 ~ 0.3 0.5 0.3 0 10
}}

# An origin with that power. The file {layer}
# puts it on the screen where a player chooses an origin.
json origins spark {{
  "powers": ["{namespace}:main/sparks"],
  "icon": {{ "id": "minecraft:blaze_powder" }},
  "impact": 1,
  "name": "Spark",
  "description": "Built with Beacon."
}}
"""

_LAYER = """\
{{
  "replace": false,
  "origins": ["{namespace}:main/spark"]
}}
"""

_GITIGNORE = """\
# The datapack built by Beacon.
{output}/
"""


class InitError(Exception):
    """The project cannot be started. The text says why, and what to do."""


@dataclass(frozen=True)
class NewProject:
    root: Path
    namespace: str
    created: tuple[str, ...]
    """The files that were written, by their path inside the project."""
    kept: tuple[str, ...]
    """The files that were already there and were left as they are."""


def default_namespace(root: Path) -> str | None:
    """The namespace a folder's name gives: `My Pack` gives `my_pack`.

    The result is `None` when no namespace can be made from the name.
    """
    name = root.resolve().name
    found = name if is_path_name(name) else suggest_path_name(name)
    return None if found == "minecraft" else found


def create_project(
    root: Path, namespace: str | None = None, modules: tuple[str, ...] = ()
) -> NewProject:
    """Write the first files of a project into a folder, making the folder if needed.

    `modules` are the modules of Beacon to switch on, such as `origins`. The
    first source file then uses them. A file that is already there is never
    changed. Raises `InitError` when the folder is a project already, when
    there is no usable namespace, or when a module is not one Beacon has.
    """
    for module in modules:
        if module not in MODULES:
            raise InitError(f"Beacon has no module called `{module}`")
    modules = tuple(dict.fromkeys(modules))
    if root.exists() and not root.is_dir():
        raise InitError(f"`{root}` is a file, not a folder")
    if (root / CONFIG_NAME).exists():
        raise InitError(f"there is already a {CONFIG_NAME} in {root.resolve()}")

    if namespace is None:
        namespace = default_namespace(root)
        if namespace is None:
            raise InitError(
                f"the folder name `{root.resolve().name}` cannot be turned into a namespace. "
                "Give one with `--namespace`, such as `--namespace mypack`"
            )
    elif not is_path_name(namespace):
        suggestion = suggest_path_name(namespace)
        raise InitError(
            f"`{namespace}` cannot be a namespace. A namespace must {PATH_NAME_RULE}"
            + (f". Try `{suggestion}`" if suggestion is not None else "")
        )
    elif namespace == "minecraft":
        raise InitError("the namespace `minecraft` belongs to the game. Choose a name of your own")

    values = {
        "namespace": namespace,
        "output": DEFAULT_OUTPUT,
        "target": DEFAULT_TARGET,
        "folder": SOURCE_FOLDER,
        "suffix": SOURCE_SUFFIX,
        "layer": LAYER_NAME,
        "modules": (
            _MODULES.format(names=", ".join(f'"{name}"' for name in modules)) if modules else ""
        ),
    }
    with_origins = origins.NAME in modules
    files = {CONFIG_NAME: _CONFIG}
    # A folder that already has source files does not get another one.
    source_folder = root / SOURCE_FOLDER
    if not source_folder.is_dir() or not any(source_folder.rglob(f"*{SOURCE_SUFFIX}")):
        files[MAIN_NAME] = _MAIN_ORIGINS if with_origins else _MAIN
        if with_origins:
            files[LAYER_NAME] = _LAYER
    files[GITIGNORE_NAME] = _GITIGNORE

    created: list[str] = []
    kept: list[str] = []
    for name, template in files.items():
        path = root / name
        if path.exists():
            kept.append(name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        # UTF-8 without a byte-order mark and with `\n` line ends, on every system.
        path.write_bytes(template.format(**values).encode("utf-8"))
        created.append(name)
    return NewProject(root, namespace, tuple(created), tuple(kept))
