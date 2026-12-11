"""Starting a new project with `beaconmc init`."""

from pathlib import Path

import pytest

from beaconmc.compiler import build_project
from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.project import load_project
from beaconmc.scaffold import InitError, create_project, default_namespace
from beaconmc.target import DEFAULT_TARGET
from harness import read_tree, write_project


def test_a_new_project_has_three_files(tmp_path: Path) -> None:
    project = create_project(tmp_path / "mypack")
    assert project.namespace == "mypack"
    assert project.created == ("beacon.toml", "src/main.bcon", ".gitignore")
    assert project.kept == ()
    assert set(read_tree(tmp_path / "mypack")) == {"beacon.toml", ".gitignore", "src/main.bcon"}


def test_the_new_project_builds_without_a_message(tmp_path: Path) -> None:
    create_project(tmp_path / "mypack")
    result = build_project(tmp_path / "mypack")
    assert result.pack is not None, render_all(result.diagnostics)
    assert result.diagnostics == ()
    assert "data/mypack/function/main/hello.mcfunction" in result.pack.files
    assert (tmp_path / "mypack" / "build" / "pack.mcmeta").is_file()


def test_the_files_are_utf8_without_bom_and_with_lf(tmp_path: Path) -> None:
    create_project(tmp_path / "mypack")
    for name, data in read_tree(tmp_path / "mypack").items():
        assert not data.startswith(b"\xef\xbb\xbf"), name
        assert b"\r" not in data, name
        assert data.endswith(b"\n"), name


def test_the_gitignore_names_the_output_folder(tmp_path: Path) -> None:
    create_project(tmp_path / "mypack")
    assert "build/" in (tmp_path / "mypack" / ".gitignore").read_text(encoding="utf-8").split()


def test_the_settings_file_names_the_minecraft_version(tmp_path: Path) -> None:
    """A new project says which version it is for, so it keeps it when Beacon learns others."""
    root = tmp_path / "mypack"
    create_project(root)
    text = (root / "beacon.toml").read_text(encoding="utf-8")
    assert f'\ntarget = "{DEFAULT_TARGET}"\n' in text
    diagnostics = Diagnostics()
    config = load_project(root, diagnostics).config
    assert len(diagnostics) == 0
    assert config is not None
    assert config.target == DEFAULT_TARGET
    # The line is the setting itself, not a default that was filled in.
    assert config.target_span is not None


def test_the_settings_file_shows_how_to_name_the_commands_of_mods(tmp_path: Path) -> None:
    """The line is a comment at first. With its `#` removed it is a setting that works."""
    root = tmp_path / "mypack"
    create_project(root)
    config = root / "beacon.toml"
    text = config.read_text(encoding="utf-8")
    line = '# mod_commands = ["power", "origin"]\n'
    assert line in text
    (root / "src" / "main.bcon").write_bytes(
        b"void grant() {\n    /power grant @s mypack:tail\n}\n"
    )
    refused = build_project(root)
    assert refused.pack is None
    assert "Minecraft 1.21.1 has no command `power`" in render_all(refused.diagnostics)
    config.write_bytes(text.replace(line, line.removeprefix("# ")).encode("utf-8"))
    built = build_project(root)
    assert built.pack is not None, render_all(built.diagnostics)
    assert built.diagnostics == ()


def test_the_namespace_can_be_given(tmp_path: Path) -> None:
    project = create_project(tmp_path / "Some Folder", "sky_wars")
    assert project.namespace == "sky_wars"
    files = read_tree(tmp_path / "Some Folder")
    assert b'namespace = "sky_wars"' in files["beacon.toml"]
    assert b"sky_wars:main/hello" in files["src/main.bcon"]


@pytest.mark.parametrize(
    ("folder", "namespace"),
    [
        ("mypack", "mypack"),
        ("My Pack", "my_pack"),
        ("skyWars", "sky_wars"),
        ("2fast", "fast"),
        ("data", "data"),  # a reserved word can be a namespace: it is never part of a path
        ("---", None),
        ("minecraft", None),
    ],
)
def test_the_namespace_made_from_a_folder_name(
    tmp_path: Path, folder: str, namespace: str | None
) -> None:
    assert default_namespace(tmp_path / folder) == namespace


def test_a_folder_name_that_gives_no_namespace(tmp_path: Path) -> None:
    with pytest.raises(InitError, match=r"cannot be turned into a namespace.*--namespace"):
        create_project(tmp_path / "---")
    assert not (tmp_path / "---").exists()


@pytest.mark.parametrize(
    ("namespace", "message"),
    [
        ("My Pack", "`My Pack` cannot be a namespace.*Try `my_pack`"),
        ("---", "`---` cannot be a namespace"),
        ("minecraft", "belongs to the game"),
    ],
)
def test_a_namespace_that_is_not_allowed(tmp_path: Path, namespace: str, message: str) -> None:
    with pytest.raises(InitError, match=message):
        create_project(tmp_path / "pack", namespace)
    assert not (tmp_path / "pack").exists()


def test_a_folder_that_is_a_project_already_is_refused(tmp_path: Path) -> None:
    write_project(tmp_path, {"beacon.toml": 'namespace = "mine"\n'})
    with pytest.raises(InitError, match=r"there is already a beacon\.toml in "):
        create_project(tmp_path)
    assert read_tree(tmp_path) == {"beacon.toml": b'namespace = "mine"\n'}


def test_a_path_that_is_a_file_is_refused(tmp_path: Path) -> None:
    write_project(tmp_path, {"notes": "hello\n"})
    with pytest.raises(InitError, match="is a file, not a folder"):
        create_project(tmp_path / "notes")


def test_files_that_are_already_there_are_kept(tmp_path: Path) -> None:
    root = write_project(tmp_path / "pack", {".gitignore": "*.log\n", "src/main.bcon": "# mine\n"})
    project = create_project(root)
    assert project.created == ("beacon.toml",)
    assert project.kept == (".gitignore",)
    files = read_tree(root)
    assert files[".gitignore"] == b"*.log\n"
    assert files["src/main.bcon"] == b"# mine\n"


def test_a_folder_with_source_files_gets_no_main_file(tmp_path: Path) -> None:
    root = write_project(tmp_path / "pack", {"src/game/round.bcon": ""})
    project = create_project(root)
    assert project.created == ("beacon.toml", ".gitignore")
    assert not (root / "src" / "main.bcon").exists()
