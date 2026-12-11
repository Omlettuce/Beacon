"""Fetch the data of a Minecraft version that Beacon keeps in `src/beaconmc/targets/`.

    python scripts/refresh_targets.py 1.21.1

For the version it is given, this downloads the command tree, checks that
Beacon can read it, and writes it to `targets/<version>.commands.json`
exactly as it was downloaded. It also looks up the version's data pack
format and compares it with `pack_format` in `targets/<version>.toml`. The
`.toml` file itself is written by hand: when there is none yet, the pack
format to put in it is printed.

The data comes from https://github.com/misode/mcmeta, which keeps what
Minecraft's own data generator writes for every version since 1.14, one tag
for each version: `<version>-summary`. That repository states no licence.
Its README says the data was made with Mojang's data generator and public
API. `PLAN.md` records why it was chosen.

Only the standard library is used, and nothing is run from what is fetched.
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, cast

from beaconmc.commandtree import CommandTreeError, read_tree

SOURCE = "https://raw.githubusercontent.com/misode/mcmeta/{version}-summary/{file}"
COMMANDS_FILE = "commands/data.min.json"
VERSIONS_FILE = "versions/data.min.json"
TARGETS = Path(__file__).resolve().parent.parent / "src" / "beaconmc" / "targets"


def fetch(version: str, file: str) -> bytes:
    url = SOURCE.format(version=version, file=file)
    print(f"fetching {url}")
    with urllib.request.urlopen(url, timeout=60) as response:
        return cast(bytes, response.read())


def pack_format(version: str, versions: bytes) -> int | None:
    """The data pack format of a version, from the list of versions."""
    found: Any = json.loads(versions)
    if not isinstance(found, list):
        return None
    for entry in cast(list[Any], found):
        if isinstance(entry, dict) and cast(dict[str, Any], entry).get("id") == version:
            number = cast(dict[str, Any], entry).get("data_pack_version")
            return number if isinstance(number, int) else None
    return None


def refresh(version: str) -> int:
    try:
        commands = fetch(version, COMMANDS_FILE)
        versions = fetch(version, VERSIONS_FILE)
    except urllib.error.HTTPError as error:
        print(f"error: {error}. Is `{version}` a version mcmeta has a tag for?", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    name = f"{version}.commands.json"
    try:
        tree = read_tree(commands.decode("utf-8"), name)
    except (CommandTreeError, UnicodeDecodeError) as error:
        print(f"error: the command tree cannot be read: {error}", file=sys.stderr)
        return 1

    path = TARGETS / name
    changed = not path.is_file() or path.read_bytes() != commands
    path.write_bytes(commands)
    state = "written" if changed else "unchanged"
    print(f"{path.relative_to(TARGETS.parent.parent.parent).as_posix()}: {state},")
    print(f"  {len(commands)} bytes, {len(tree.children)} commands")

    found = pack_format(version, versions)
    if found is None:
        print(f"error: the list of versions has no pack format for {version}", file=sys.stderr)
        return 1
    settings = TARGETS / f"{version}.toml"
    if not settings.is_file():
        print(f"There is no {settings.name} yet. Its pack format is: pack_format = {found}")
        return 0
    stated = tomllib.loads(settings.read_text(encoding="utf-8")).get("pack_format")
    if stated != found:
        print(
            f"error: {settings.name} says pack_format = {stated}, "
            f"and the list of versions says {found}",
            file=sys.stderr,
        )
        return 1
    print(f"{settings.name}: pack_format = {stated}, as the list of versions says")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("version", nargs="+", help="a Minecraft version, such as 1.21.1")
    arguments = parser.parse_args()
    return max(refresh(version) for version in arguments.version)


if __name__ == "__main__":
    sys.exit(main())
