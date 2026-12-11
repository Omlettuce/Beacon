"""The script that fetches a version's data, without the network.

`scripts/refresh_targets.py` is only in the repository, so these tests are
skipped where the folder is missing. What the script downloads is given to it
here by the test.
"""

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from harness import REPO

SCRIPT = REPO / "scripts" / "refresh_targets.py"

pytestmark = pytest.mark.skipif(not SCRIPT.is_file(), reason="needs the scripts folder")

TREE = json.dumps(
    {
        "type": "root",
        "children": {
            "say": {
                "type": "literal",
                "children": {
                    "message": {
                        "type": "argument",
                        "parser": "minecraft:message",
                        "executable": True,
                    }
                },
            },
            "seed": {"type": "literal", "executable": True},
        },
    }
).encode()
VERSIONS = json.dumps(
    [{"id": "9.9", "data_pack_version": 99}, {"id": "9.8", "data_pack_version": 98}]
).encode()
TOML = 'version = "9.9"\npack_format = {pack_format}\n'


@pytest.fixture
def script(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The script as a module, with its downloads and its folder replaced."""
    spec = importlib.util.spec_from_file_location("refresh_targets", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    targets = tmp_path / "src" / "beaconmc" / "targets"
    targets.mkdir(parents=True)
    monkeypatch.setattr(module, "TARGETS", targets)
    serve(module, monkeypatch, TREE, VERSIONS)
    return module


def serve(
    module: ModuleType, monkeypatch: pytest.MonkeyPatch, tree: bytes, versions: bytes
) -> None:
    def fetch(version: str, file: str) -> bytes:
        return tree if file == module.COMMANDS_FILE else versions

    monkeypatch.setattr(module, "fetch", fetch)


def targets(script: ModuleType) -> Path:
    found = script.TARGETS
    assert isinstance(found, Path)
    return found


def test_the_tree_is_written_as_it_was_downloaded(
    script: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    (targets(script) / "9.9.toml").write_text(TOML.format(pack_format=99), encoding="utf-8")
    assert script.refresh("9.9") == 0
    assert (targets(script) / "9.9.commands.json").read_bytes() == TREE
    assert capsys.readouterr().out == (
        "src/beaconmc/targets/9.9.commands.json: written,\n"
        f"  {len(TREE)} bytes, 2 commands\n"
        "9.9.toml: pack_format = 99, as the list of versions says\n"
    )
    assert script.refresh("9.9") == 0
    assert "9.9.commands.json: unchanged,\n" in capsys.readouterr().out


def test_a_version_without_a_data_file_is_told_its_pack_format(
    script: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    assert script.refresh("9.8") == 0
    assert capsys.readouterr().out.endswith(
        "There is no 9.8.toml yet. Its pack format is: pack_format = 98\n"
    )


def test_a_pack_format_that_differs_is_an_error(
    script: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    (targets(script) / "9.9.toml").write_text(TOML.format(pack_format=48), encoding="utf-8")
    assert script.refresh("9.9") == 1
    assert capsys.readouterr().err == (
        "error: 9.9.toml says pack_format = 48, and the list of versions says 99\n"
    )


def test_a_version_the_list_does_not_have_is_an_error(
    script: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    assert script.refresh("9.7") == 1
    assert capsys.readouterr().err == "error: the list of versions has no pack format for 9.7\n"


def test_a_tree_that_cannot_be_read_is_not_written(
    script: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    serve(script, monkeypatch, b'{"type": "literal"}', VERSIONS)
    assert script.refresh("9.9") == 1
    assert not (targets(script) / "9.9.commands.json").exists()
    assert capsys.readouterr().err.startswith("error: the command tree cannot be read: ")


def test_a_download_that_fails_is_an_error(
    script: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fetch(version: str, file: str) -> bytes:
        raise OSError("no network")

    monkeypatch.setattr(script, "fetch", fetch)
    assert script.refresh("9.9") == 1
    assert capsys.readouterr().err == "error: no network\n"


@pytest.mark.parametrize(
    "versions", [b"{}", b"[3]", b'[{"id": "9.9"}]', b'[{"id": "9.9", "data_pack_version": "x"}]']
)
def test_a_list_of_versions_without_the_pack_format(script: ModuleType, versions: bytes) -> None:
    assert script.pack_format("9.9", versions) is None


def test_the_tree_in_the_package_is_kept_as_it_was_fetched() -> None:
    """One line of JSON without spaces, then a line end, which git keeps as it is."""
    shipped = (REPO / "src" / "beaconmc" / "targets" / "1.21.1.commands.json").read_bytes()
    assert b"\r" not in shipped
    assert json.dumps(json.loads(shipped), separators=(",", ":")).encode() + b"\n" == shipped
