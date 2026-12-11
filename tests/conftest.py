import json
from importlib.resources import files

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        default=False,
        help="Rewrite the expected folders and files from what the compiler produces now.",
    )


@pytest.fixture
def update_snapshots(request: pytest.FixtureRequest) -> bool:
    return bool(request.config.getoption("--update-snapshots"))


OTHER_VERSION = "9.9"
"""A version that is made up for `another_version`."""

_OTHER_DATA = """\
version = "9.9"
pack_format = 99

[folders]
function = "function"
function_tag = "tags/function"

[selectors]
variables = ["s"]
options = ["tag"]
"""

# Its only command is `hello`, which can be followed by `world`.
_OTHER_COMMANDS = {
    "type": "root",
    "children": {
        "hello": {
            "type": "literal",
            "executable": True,
            "children": {"world": {"type": "literal", "executable": True}},
        }
    },
}


@pytest.fixture
def another_version(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> str:
    """Give Beacon data for a second version, `9.9`, beside the ones it comes with.

    Beacon comes with the data of few versions, so what it does when a
    project names another one is tried with a version that is made up: pack
    format 99, and a single command, `hello`. The result is its name.
    """
    folder = tmp_path_factory.mktemp("targets")
    for entry in (files("beaconmc") / "targets").iterdir():
        if entry.is_file():
            (folder / entry.name).write_bytes(entry.read_bytes())
    (folder / f"{OTHER_VERSION}.toml").write_text(_OTHER_DATA, encoding="utf-8")
    (folder / f"{OTHER_VERSION}.commands.json").write_text(
        json.dumps(_OTHER_COMMANDS), encoding="utf-8"
    )
    monkeypatch.setattr("beaconmc.target._folder", lambda: folder)
    monkeypatch.setattr("beaconmc.target._loaded", {})
    return OTHER_VERSION
