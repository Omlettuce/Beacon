"""Building the pack in memory and writing it to the output folder."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from beaconmc.compiler import build_project, compile_project
from beaconmc.diagnostics import Severity, render_all
from beaconmc.emit import MANIFEST_NAME
from beaconmc.target import load_target
from harness import read_tree, write_project

TOML = 'namespace = "demo"\ndescription = "A test"\n'
MAIN = "on load {\n    /say loaded\n}\n\nvoid hi() {\n    /say hi\n}\n"

PACK_FILES = {
    "pack.mcmeta",
    "data/demo/function/_beacon/main/load-0.mcfunction",
    "data/demo/function/main/hi.mcfunction",
    "data/minecraft/tags/function/load.json",
}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return write_project(tmp_path / "project", {"beacon.toml": TOML, "src/main.bcon": MAIN})


def built(project: Path) -> dict[str, bytes]:
    """The files in the output folder, without the manifest."""
    files = read_tree(project / "build")
    files.pop(MANIFEST_NAME, None)
    return files


def manifest(project: Path) -> list[str]:
    return json.loads((project / "build" / MANIFEST_NAME).read_bytes())["files"]


# --- the pack in memory ------------------------------------------------------


def test_pack_files(project: Path) -> None:
    result = compile_project(project)
    assert result.pack is not None
    assert set(result.pack.files) == PACK_FILES
    assert not (project / "build").exists()  # compiling alone writes nothing
    assert json.loads(result.pack.files["pack.mcmeta"]) == {
        "pack": {"pack_format": 48, "description": "A test"}
    }
    assert result.pack.files["data/demo/function/main/hi.mcfunction"] == (
        b"# src/main.bcon:5  void hi()\nsay hi\n"
    )


def test_a_tag_without_entries_is_not_written(project: Path) -> None:
    result = compile_project(project)
    assert result.pack is not None
    assert "data/minecraft/tags/function/tick.json" not in result.pack.files


def test_every_file_is_utf8_without_bom_and_with_lf(tmp_path: Path) -> None:
    files = {
        "beacon.toml": 'namespace = "demo"\ndescription = "Café ☃"\n',
        "src/main.bcon": "on load {\r\n    /say café ☃\r\n}\r\n",
    }
    result = compile_project(write_project(tmp_path, files))
    assert result.pack is not None
    for name, data in result.pack.files.items():
        assert not data.startswith(b"\xef\xbb\xbf"), name
        assert b"\r" not in data, name
        assert data.endswith(b"\n"), name
        data.decode("utf-8")
    load = result.pack.files["data/demo/function/_beacon/main/load-0.mcfunction"]
    assert load == "# src/main.bcon:1  on load\nsay café ☃\n".encode()
    assert "Café ☃".encode() in result.pack.files["pack.mcmeta"]


def test_hand_written_files_are_copied_byte_for_byte(project: Path) -> None:
    picture = bytes(range(256))
    write_project(
        project,
        {
            "data/demo/textures/odd.bin": picture,
            "data/demo/function/by_hand.mcfunction": b"say hi\r\n",
        },
    )
    result = compile_project(project)
    assert result.pack is not None
    assert result.pack.files["data/demo/textures/odd.bin"] == picture
    assert result.pack.files["data/demo/function/by_hand.mcfunction"] == b"say hi\r\n"


def test_a_clash_that_differs_only_in_capitals_is_still_a_clash(project: Path) -> None:
    write_project(project, {"data/demo/function/main/HI.mcfunction": "say by hand\n"})
    result = compile_project(project)
    assert result.pack is None
    assert [item.message for item in result.diagnostics] == [
        "this becomes the function `demo:main/hi`, "
        "but the project's own file `data/demo/function/main/HI.mcfunction` is that function too"
    ]


def test_two_hand_written_files_that_differ_only_in_capitals(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Windows and macOS cannot hold such a pair, so the list of files is given directly.
    write_project(project, {"data/demo/loot/chest.json": "{}\n"})
    on_disk = project / "data" / "demo" / "loot" / "chest.json"

    def both_files(_: object) -> list[tuple[str, Path]]:
        return [("data/demo/loot/Chest.json", on_disk), ("data/demo/loot/chest.json", on_disk)]

    monkeypatch.setattr("beaconmc.emit._hand_written", both_files)
    result = compile_project(project)
    assert result.pack is None
    assert [(item.message, item.span.file.name) for item in result.diagnostics] == [
        (
            "another file of the project has this name, apart from capital letters",
            "data/demo/loot/chest.json",
        )
    ]


def test_a_hand_written_tag_that_is_not_utf8(project: Path) -> None:
    tag = b'{"values": ["caf\xe9:start"]}\n'
    write_project(project, {"data/minecraft/tags/function/load.json": tag})
    result = compile_project(project)
    assert result.pack is None
    assert [(item.message, item.span.line, item.span.column) for item in result.diagnostics] == [
        ("this file is not valid UTF-8", 1, 17)
    ]


def test_a_project_without_source_files_builds_with_a_warning(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "data/demo/function/by_hand.mcfunction": "say hi\n"}
    result = compile_project(write_project(tmp_path, files))
    assert result.pack is not None
    assert set(result.pack.files) == {"pack.mcmeta", "data/demo/function/by_hand.mcfunction"}
    assert (result.errors, result.warnings) == (0, 1)
    assert render_all(result.diagnostics) == (
        "beacon.toml:1:1: warning: this project has no `.bcon` files in `src/`\n"
        '    1 | namespace = "demo"\n'
        "      | ^\n"
    )


# --- writing to the output folder --------------------------------------------


def test_first_build_writes_the_pack_and_a_manifest(project: Path) -> None:
    result = build_project(project)
    assert result.diagnostics == ()
    assert result.pack is not None
    assert built(project) == dict(result.pack.files)
    assert manifest(project) == sorted(PACK_FILES)
    assert result.written is not None
    assert (result.written.written, result.written.unchanged, result.written.removed) == (4, 0, 0)


def test_a_second_build_changes_nothing(project: Path) -> None:
    build_project(project)
    stamp = (project / "build" / "pack.mcmeta").stat().st_mtime_ns
    result = build_project(project)
    assert result.written is not None
    assert (result.written.written, result.written.unchanged, result.written.removed) == (0, 4, 0)
    assert (project / "build" / "pack.mcmeta").stat().st_mtime_ns == stamp


def test_only_changed_files_are_written_again(project: Path) -> None:
    build_project(project)
    write_project(project, {"src/main.bcon": MAIN.replace("say hi", "say hello")})
    result = build_project(project)
    assert result.written is not None
    assert (result.written.written, result.written.unchanged, result.written.removed) == (1, 3, 0)
    assert (project / "build/data/demo/function/main/hi.mcfunction").read_bytes() == (
        b"# src/main.bcon:5  void hi()\nsay hello\n"
    )


def test_files_from_an_earlier_build_are_removed(project: Path) -> None:
    build_project(project)
    write_project(project, {"src/main.bcon": "void renamed() {\n    /say hi\n}\n"})
    result = build_project(project)
    assert result.written is not None
    assert result.written.removed == 3
    assert set(built(project)) == {"pack.mcmeta", "data/demo/function/main/renamed.mcfunction"}
    assert manifest(project) == ["data/demo/function/main/renamed.mcfunction", "pack.mcmeta"]
    # Folders that became empty go too.
    assert not (project / "build/data/minecraft").exists()
    assert not (project / "build/data/demo/function/_beacon").exists()


def test_files_beacon_did_not_write_are_left_alone(project: Path) -> None:
    build_project(project)
    mine = {
        "build/notes.txt": "my notes\n",
        "build/data/demo/function/main/mine.mcfunction": "say mine\n",
        "build/data/demo/function/_beacon/main/mine.txt": "in a folder Beacon will empty\n",
    }
    write_project(project, mine)
    write_project(project, {"src/main.bcon": "void renamed() {\n    /say hi\n}\n"})
    result = build_project(project)
    assert result.pack is not None
    for name, content in mine.items():
        assert (project / name).read_text(encoding="utf-8") == content
    assert not (project / "build/data/demo/function/_beacon/main/load-0.mcfunction").exists()


def test_a_file_in_the_way_that_beacon_did_not_write_stops_the_build(project: Path) -> None:
    write_project(project, {"build/pack.mcmeta": "{}\n", "build/keep.txt": "keep\n"})
    result = build_project(project)
    assert result.pack is None
    assert result.written is None
    assert render_all(result.diagnostics) == (
        "beacon.toml:1:1: error: the output folder already has files that Beacon did not write: "
        "`pack.mcmeta`\n"
        '    1 | namespace = "demo"\n'
        "      | ^\n"
        "  hint: Beacon only replaces files it wrote itself. Empty the folder if it holds an old "
        "build, or choose another `output` folder.\n"
    )
    assert read_tree(project / "build") == {"pack.mcmeta": b"{}\n", "keep.txt": b"keep\n"}


def test_the_message_points_at_the_output_setting(project: Path) -> None:
    write_project(project, {"beacon.toml": TOML + 'output = "out"\n', "out/pack.mcmeta": "{}\n"})
    result = build_project(project)
    assert [(item.span.line, item.span.column) for item in result.diagnostics] == [(3, 10)]


def test_a_file_in_the_way_with_the_same_content_is_adopted(project: Path) -> None:
    build_project(project)
    (project / "build" / MANIFEST_NAME).unlink()
    result = build_project(project)
    assert result.pack is not None
    assert manifest(project) == sorted(PACK_FILES)


def test_a_lost_manifest_and_a_changed_source_stops_the_build(project: Path) -> None:
    build_project(project)
    (project / "build" / MANIFEST_NAME).unlink()
    write_project(project, {"src/main.bcon": MAIN.replace("say hi", "say hello")})
    result = build_project(project)
    assert result.pack is None
    assert "`data/demo/function/main/hi.mcfunction`" in result.diagnostics[0].message


def test_a_manifest_cannot_make_a_build_delete_files_elsewhere(project: Path) -> None:
    build_project(project)
    outside = write_project(project, {"precious.txt": "keep me\n"}) / "precious.txt"
    entries = [*manifest(project), "../precious.txt", str(outside), "data/../../precious.txt"]
    (project / "build" / MANIFEST_NAME).write_text(json.dumps({"files": entries}), "utf-8")
    result = build_project(project)
    assert result.pack is not None
    assert outside.read_text(encoding="utf-8") == "keep me\n"
    assert manifest(project) == sorted(PACK_FILES)


@pytest.mark.parametrize("content", ["not json", "[]", '{"files": "pack.mcmeta"}', "{}"])
def test_a_manifest_that_cannot_be_read_counts_as_no_manifest(project: Path, content: str) -> None:
    build_project(project)
    (project / "build" / MANIFEST_NAME).write_text(content, "utf-8")
    result = build_project(project)
    assert result.pack is not None  # the files are the same, so they are adopted
    assert manifest(project) == sorted(PACK_FILES)


def test_an_output_that_is_a_file_stops_the_build(project: Path) -> None:
    write_project(project, {"build": "not a folder\n"})
    result = build_project(project)
    assert result.pack is None
    assert [item.message for item in result.diagnostics] == [
        "the output folder is a file, not a folder"
    ]


def test_nothing_is_written_when_the_source_has_errors(project: Path) -> None:
    build_project(project)
    before = read_tree(project / "build")
    write_project(project, {"src/main.bcon": "void broken( {\n"})
    result = build_project(project)
    assert result.pack is None
    assert result.errors == 1
    assert read_tree(project / "build") == before


def test_the_output_folder_can_be_outside_the_project(tmp_path: Path) -> None:
    world = tmp_path / "world" / "datapacks" / "demo"
    project = write_project(
        tmp_path / "project",
        {"beacon.toml": TOML + f"output = '{world}'\n", "src/main.bcon": MAIN},
    )
    result = build_project(project)
    assert result.pack is not None
    assert (world / "pack.mcmeta").is_file()
    assert not (project / "build").exists()


# --- files and folders the system refuses -------------------------------------


def test_a_hand_written_file_that_cannot_be_read_is_reported_at_the_file(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_project(project, {"data/demo/function/locked.mcfunction": "say hi\n"})
    real = Path.read_bytes

    def read_bytes(self: Path) -> bytes:
        if self.name == "locked.mcfunction":
            raise PermissionError(13, "Permission denied", str(self))
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    result = compile_project(project)
    assert result.pack is None
    assert render_all(result.diagnostics) == (
        "data/demo/function/locked.mcfunction:1:1: error: "
        "this file cannot be read: Permission denied\n"
        "  hint: Check that no other program has it open and that you are allowed to read it.\n"
    )


def test_an_output_folder_that_cannot_be_made_is_reported_at_the_setting(project: Path) -> None:
    # `taken` is a file, so no folder can be made inside it.
    write_project(project, {"beacon.toml": TOML + 'output = "taken/pack"\n', "taken": ""})
    result = build_project(project)
    assert result.pack is None
    assert result.written is None
    [error] = result.diagnostics
    assert error.message.startswith("the pack could not be written to the output folder: ")
    assert error.hint is not None
    assert (error.span.file.name, error.span.line, error.span.column) == ("beacon.toml", 3, 10)


# --- JSON files --------------------------------------------------------------

JSON_MAIN = (
    "const int REACH = 6\n"
    "\n"
    "json predicate near {\n"
    '  "max": ${REACH}\n'
    "}\n"
    "\n"
    'json powers glide { "type": "origins:elytra_flight" }\n'
)


@pytest.fixture
def json_project(tmp_path: Path) -> Path:
    files = {
        "beacon.toml": TOML,
        "src/main.bcon": MAIN + JSON_MAIN,
        "src/game/rules.bcon": 'json predicate day { "period": 24000 }\n',
    }
    return write_project(tmp_path / "project", files)


def test_json_files_are_written_as_they_stand_with_a_line_end_after_them(
    json_project: Path,
) -> None:
    result = compile_project(json_project)
    assert result.diagnostics == ()
    assert result.pack is not None
    assert set(result.pack.files) == PACK_FILES | {
        "data/demo/predicate/main/near.json",
        "data/demo/powers/main/glide.json",
        "data/demo/predicate/game/rules/day.json",
    }
    assert result.pack.files["data/demo/predicate/main/near.json"] == b'{\n  "max": 6\n}\n'
    assert result.pack.files["data/demo/powers/main/glide.json"] == (
        b'{ "type": "origins:elytra_flight" }\n'
    )
    assert result.pack.files["data/demo/predicate/game/rules/day.json"] == (
        b'{ "period": 24000 }\n'
    )


def test_a_json_file_from_a_source_with_windows_line_ends_has_unix_ones(tmp_path: Path) -> None:
    source = 'json predicate a {\r\n  "x": 1\r\n}\r\n'
    project = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    result = compile_project(project)
    assert result.pack is not None
    assert result.pack.files["data/demo/predicate/main/a.json"] == b'{\n  "x": 1\n}\n'


def test_json_files_are_built_into_the_output_folder_and_removed_with_their_source(
    json_project: Path,
) -> None:
    build_project(json_project)
    assert "data/demo/predicate/main/near.json" in built(json_project)
    assert "data/demo/predicate/main/near.json" in manifest(json_project)
    (json_project / "src/main.bcon").write_text(MAIN, encoding="utf-8", newline="\n")
    build_project(json_project)
    assert set(built(json_project)) == PACK_FILES | {"data/demo/predicate/game/rules/day.json"}


def test_a_json_file_next_to_hand_written_files_of_the_same_folder(json_project: Path) -> None:
    write_project(json_project, {"data/demo/predicate/main/by_hand.json": "{}\n"})
    result = compile_project(json_project)
    assert result.pack is not None
    assert result.pack.files["data/demo/predicate/main/by_hand.json"] == b"{}\n"
    assert "data/demo/predicate/main/near.json" in result.pack.files


def test_a_json_file_and_a_hand_written_file_with_the_same_name(json_project: Path) -> None:
    write_project(json_project, {"data/demo/predicate/main/near.json": "{}\n"})
    result = compile_project(json_project)
    assert result.pack is None
    (item,) = result.diagnostics
    assert item.message == (
        "this becomes the file `data/demo/predicate/main/near.json`, "
        "but the project's own `data/` folder has that file too"
    )
    assert (item.span.file.name, item.span.line, item.span.column) == ("src/main.bcon", 10, 16)
    assert item.hint == "Rename one of them, or delete the hand-written file."


def test_a_folder_name_from_before_1_21_is_a_warning_and_the_pack_is_still_built(
    tmp_path: Path,
) -> None:
    source = 'json predicates old { "a": 1 }\njson tags/items sticks { "values": [] }\n'
    project = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    result = build_project(project)
    assert result.errors == 0
    assert [
        (item.severity, item.message, item.span.line, item.span.column, item.hint)
        for item in result.diagnostics
    ] == [
        (
            Severity.WARNING,
            "Minecraft 1.21.1 does not read the folder `predicates`",
            1,
            6,
            "Since Minecraft 1.21 that folder is called `predicate`. "
            "Write `json predicate ...`, or the game will not find this file.",
        ),
        (
            Severity.WARNING,
            "Minecraft 1.21.1 does not read the folder `tags/items`",
            2,
            6,
            "Since Minecraft 1.21 that folder is called `tags/item`. "
            "Write `json tags/item ...`, or the game will not find this file.",
        ),
    ]
    # The file is written where the source asks for it.
    assert "data/demo/predicates/main/old.json" in built(project)
    assert "data/demo/tags/items/main/sticks.json" in built(project)


@pytest.mark.parametrize(("old", "new"), load_target().old_folders)
def test_every_folder_renamed_in_1_21_gets_the_warning(tmp_path: Path, old: str, new: str) -> None:
    project = write_project(
        tmp_path, {"beacon.toml": TOML, "src/main.bcon": f"json {old} x {{}}\njson {new} x {{}}\n"}
    )
    result = compile_project(project)
    if old == "functions":
        # Its new name is the function folder, which takes no JSON file at all.
        assert [item.message for item in result.diagnostics] == [
            "Minecraft 1.21.1 does not read the folder `functions`",
            "a JSON file cannot go in the folder `function`",
        ]
        return
    assert result.pack is not None
    (item,) = result.diagnostics
    assert item.severity is Severity.WARNING
    assert item.message == f"Minecraft 1.21.1 does not read the folder `{old}`"
    assert item.hint is not None
    assert f"called `{new}`" in item.hint


def test_a_json_file_cannot_go_into_the_function_folder(tmp_path: Path) -> None:
    project = write_project(
        tmp_path, {"beacon.toml": TOML, "src/main.bcon": "json function start {}\n" + MAIN}
    )
    result = compile_project(project)
    assert result.pack is None
    (item,) = result.diagnostics
    assert item.message == "a JSON file cannot go in the folder `function`"
    assert (item.span.line, item.span.column) == (1, 6)
    assert item.hint == (
        "Minecraft reads only `.mcfunction` files from that folder. A function is "
        "written as a Beacon function, as in `void start() { ... }`."
    )


def test_a_function_tag_of_the_projects_own_can_be_a_json_file(tmp_path: Path) -> None:
    source = MAIN + 'json tags/function greetings { "values": ["demo:main/hi"] }\n'
    project = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    result = compile_project(project)
    assert result.diagnostics == ()
    assert result.pack is not None
    assert result.pack.files["data/demo/tags/function/main/greetings.json"] == (
        b'{ "values": ["demo:main/hi"] }\n'
    )


def test_two_json_files_that_become_the_same_file(tmp_path: Path) -> None:
    files = {
        "beacon.toml": TOML,
        "src/main.bcon": "json tags/custom twice {}\n",
        "src/custom/main.bcon": "\njson tags twice {}\n",
    }
    result = compile_project(write_project(tmp_path, files))
    assert result.pack is None
    (item,) = result.diagnostics
    assert item.message == (
        "this becomes the file `data/demo/tags/custom/main/twice.json`, "
        "and so does the one on line 2 of `src/custom/main.bcon`"
    )
    assert (item.span.file.name, item.span.line, item.span.column) == ("src/main.bcon", 1, 18)
    assert item.hint == "Give one of them another name."


def test_a_version_can_keep_a_kind_of_json_file_in_a_folder_of_another_name(
    json_project: Path,
) -> None:
    older = replace(
        load_target(),
        json_folders=(("predicate", "predicates"),),
        old_folders=(("advancement", "advancements"),),
    )
    source = MAIN + JSON_MAIN + "json advancement root {}\n"
    (json_project / "src/main.bcon").write_text(source, encoding="utf-8", newline="\n")
    result = compile_project(json_project, older)
    assert result.pack is not None
    names = set(result.pack.files) - PACK_FILES
    assert names == {
        "data/demo/predicates/main/near.json",
        "data/demo/predicates/game/rules/day.json",
        "data/demo/powers/main/glide.json",  # not in the table, so it keeps its name
        "data/demo/advancement/main/root.json",
    }
    # What counts as an old name comes from the version's data too.
    assert [item.message for item in result.diagnostics] == [
        "Minecraft 1.21.1 does not read the folder `advancement`"
    ]
