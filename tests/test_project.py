from pathlib import Path

import pytest

from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.naming import RESERVED_WORDS, is_path_name, suggest_path_name
from beaconmc.project import NoProjectError, Project, load_project, target_hint
from beaconmc.target import DEFAULT_TARGET
from harness import EXAMPLES, write_project

TOML = 'namespace = "demo"\n'


def load(root: Path) -> tuple[Project, Diagnostics]:
    diagnostics = Diagnostics()
    return load_project(root, diagnostics), diagnostics


def messages(diagnostics: Diagnostics) -> list[str]:
    return [item.message for item in diagnostics.in_order()]


def located(diagnostics: Diagnostics) -> list[tuple[str, int, int]]:
    """Each message with the line and column it points at."""
    return [(item.message, item.span.line, item.span.column) for item in diagnostics.in_order()]


# --- names -------------------------------------------------------------------


@pytest.mark.parametrize("name", ["a", "main", "tail_2", "x9_"])
def test_allowed_path_names(name: str) -> None:
    assert is_path_name(name)


@pytest.mark.parametrize("name", ["", "Main", "swingLeft", "2fast", "_hidden", "my-file", "a.b"])
def test_path_names_that_are_not_allowed(name: str) -> None:
    assert not is_path_name(name)


@pytest.mark.parametrize(
    ("name", "suggestion"),
    [
        ("swingLeft", "swing_left"),
        ("Main", "main"),
        ("my-file", "my_file"),
        ("2fast", "fast"),
        ("_hidden", "hidden"),
        ("If", None),  # `if` is a reserved word
        ("---", None),
    ],
)
def test_suggested_names(name: str, suggestion: str | None) -> None:
    assert suggest_path_name(name) == suggestion


# --- the examples ------------------------------------------------------------


def test_hello_example() -> None:
    project, diagnostics = load(EXAMPLES / "hello")
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.namespace == "hello"
    assert project.config.description == "Hello from Beacon"
    assert project.config.output == (EXAMPLES / "hello" / "build" / "hello").resolve()
    assert [module.path for module in project.modules] == [("main",)]
    assert project.modules[0].source.name == "src/main.bcon"
    assert project.data_folder is None


def test_mixed_example_has_a_data_folder() -> None:
    project, diagnostics = load(EXAMPLES / "mixed")
    assert len(diagnostics) == 0
    assert project.data_folder == (EXAMPLES / "mixed" / "data").resolve()


def test_files_come_in_alphabetical_order_of_path() -> None:
    project, diagnostics = load(EXAMPLES / "multifile")
    assert len(diagnostics) == 0
    assert [module.dotted for module in project.modules] == [
        "game.mobs",
        "game.players",
        "game.round",
        "main",
        "util.text",
    ]
    assert project.modules[0].slashed == "game/mobs"
    assert project.modules[0].source.name == "src/game/mobs.bcon"


# --- beacon.toml -------------------------------------------------------------


def test_a_folder_without_beacon_toml_is_not_a_project(tmp_path: Path) -> None:
    with pytest.raises(NoProjectError, match=r"there is no beacon\.toml in"):
        load(tmp_path)


def test_description_and_output_have_defaults(tmp_path: Path) -> None:
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": TOML}))
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.description == ""
    assert project.config.output == tmp_path.resolve() / "build"
    assert project.modules == ()


def test_output_may_be_an_absolute_path(tmp_path: Path) -> None:
    project_folder = tmp_path / "project"
    target = (tmp_path / "world" / "datapacks" / "demo").resolve()
    toml = TOML + f"output = '{target}'\n"
    project, diagnostics = load(write_project(project_folder, {"beacon.toml": toml}))
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.output == target


def test_missing_namespace(tmp_path: Path) -> None:
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": 'output = "build"\n'}))
    assert project.config is None
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:1:1: error: beacon.toml does not set `namespace`\n"
        "    1 | output = \"build\"\n"
        "      | ^\n"
        "  hint: Add a line such as `namespace = \"mypack\"`. "
        "Every function in the pack is named `<namespace>:...`.\n"
    )  # fmt: skip


def test_toml_syntax_error_has_a_position(tmp_path: Path) -> None:
    toml = 'namespace = "demo"\ndescription = \n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    rendered = render_all(diagnostics.in_order())
    assert rendered.startswith("beacon.toml:2:15: error: beacon.toml cannot be read: ")
    assert "at line" not in rendered


def test_unknown_setting(tmp_path: Path) -> None:
    toml = TOML + 'namspace = "typo"\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is not None  # the rest of the file is still usable
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:2:1: error: `namspace` is not a setting Beacon knows\n"
        "    2 | namspace = \"typo\"\n"
        "      | ^^^^^^^^\n"
        "  hint: The settings are `namespace`, `description`, `output`, `target`, "
        "`mod_commands` and `modules`, and a table such as `[origins]` for a module.\n"
    )  # fmt: skip


def test_unknown_table(tmp_path: Path) -> None:
    toml = TOML + "\n[mods]\norigins = true\n"
    _, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert render_all(diagnostics.in_order()).startswith(
        "beacon.toml:3:2: error: `mods` is not a setting Beacon knows\n"
    )


def test_setting_of_the_wrong_type(tmp_path: Path) -> None:
    toml = "namespace = 5\ndescription = true\noutput = []\n"
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert located(diagnostics) == [
        ("`namespace` must be text in quotes", 1, 13),
        ("`description` must be text in quotes", 2, 15),
        ("`output` must be text in quotes", 3, 10),
    ]


def test_a_project_is_built_for_the_usual_version_unless_it_says_so(tmp_path: Path) -> None:
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": TOML}))
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.target == DEFAULT_TARGET == "1.21.1"
    assert project.config.target_span is None


def test_target_names_the_version_to_build_for(tmp_path: Path, another_version: str) -> None:
    toml = TOML + f'target = "{another_version}"\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.target == another_version
    span = project.config.target_span
    assert span is not None
    assert (span.line, span.column, span.end - span.start) == (2, 10, 5)


@pytest.mark.parametrize("value", ["1.21", "121", "true", '["1.21.1"]'])
def test_a_target_that_is_not_text(tmp_path: Path, value: str) -> None:
    toml = TOML + f"target = {value}\n"
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:2:10: error: `target` must be a Minecraft version in quotes\n"
        f"    2 | target = {value}\n"
        f"      |          {'^' * len(value)}\n"
        '  hint: For example: `target = "1.21.1"`. '
        "Without the quotes, `1.21` is the number 1.21.\n"
    )


@pytest.mark.parametrize("version", ["1.20.1", "1.21", "latest", "9.9", ""])
def test_a_target_beacon_has_no_data_for(tmp_path: Path, version: str) -> None:
    toml = TOML + f'target = "{version}"\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert render_all(diagnostics.in_order()) == (
        f"beacon.toml:2:10: error: `{version}` is not a Minecraft version Beacon can build for\n"
        f'    2 | target = "{version}"\n'
        f"      |          {'^' * (len(version) + 2)}\n"
        f"  hint: {target_hint()} "
        'Write the version in full, as in `target = "1.21.1"`.\n'
    )


def test_the_hint_for_a_target_names_the_versions_there_is_data_for(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def versions(*found: str) -> None:
        monkeypatch.setattr("beaconmc.project.available_targets", lambda: found)

    versions("1.21.1")
    assert target_hint() == "Beacon can build for Minecraft 1.21.1 only."
    versions("1.21.1", "1.21.4")
    assert target_hint() == "Beacon can build for Minecraft 1.21.1 and 1.21.4."
    versions("1.21.1", "1.21.4", "26.1")
    assert target_hint() == "Beacon can build for Minecraft 1.21.1, 1.21.4 and 26.1."


def test_a_project_names_no_mod_commands_unless_it_says_so(tmp_path: Path) -> None:
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": TOML}))
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.mod_commands == ()


def test_mod_commands_are_kept_as_written(tmp_path: Path) -> None:
    toml = TOML + 'mod_commands = ["power", "origin", "mymod:fly", "Resource"]\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.mod_commands == ("power", "origin", "mymod:fly", "Resource")


@pytest.mark.parametrize("value", ['"power"', "true", "[1, 2]", '["power", 3]', '{ a = "b" }'])
def test_mod_commands_that_are_not_a_list_of_names(tmp_path: Path, value: str) -> None:
    toml = TOML + f"mod_commands = {value}\n"
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:2:16: error: `mod_commands` must be a list of command names in quotes\n"
        f"    2 | mod_commands = {value}\n"
        f"      |                {'^' * len(value)}\n"
        '  hint: For example: `mod_commands = ["scale", "carry"]`.\n'
    )


@pytest.mark.parametrize("name", ["/power", "power grant", "", "a/b", " power"])
def test_a_mod_command_is_named_by_its_first_word(tmp_path: Path, name: str) -> None:
    toml = TOML + f'mod_commands = ["origin", "{name}"]\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert located(diagnostics) == [(f"`{name}` cannot be the name of a command", 2, 16)]
    assert diagnostics.in_order()[0].hint == (
        "Name each command by its first word alone, without the slash, "
        'as in `mod_commands = ["scale", "carry"]`.'
    )


def test_namespace_that_is_not_allowed(tmp_path: Path) -> None:
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": 'namespace = "MyPack"\n'}))
    assert project.config is None
    assert render_all(diagnostics.in_order()) == (
        "beacon.toml:1:13: error: `MyPack` cannot be a namespace\n"
        "    1 | namespace = \"MyPack\"\n"
        "      |             ^^^^^^^^\n"
        "  hint: A namespace must use `a-z`, `0-9` and `_`, and start with a letter. "
        "Try `my_pack`.\n"
    )  # fmt: skip


def test_namespace_minecraft_is_refused(tmp_path: Path) -> None:
    toml = 'namespace = "minecraft"\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert messages(diagnostics) == ["the namespace `minecraft` belongs to the game"]


@pytest.mark.parametrize(
    ("output", "message"),
    [
        ("", "`output` is empty"),
        (".", "the output folder cannot be the project folder or a folder around it"),
        ("..", "the output folder cannot be the project folder or a folder around it"),
        ("src", "the output folder cannot be inside `src/`"),
        ("src/out", "the output folder cannot be inside `src/`"),
        ("data/built", "the output folder cannot be inside `data/`"),
    ],
)
def test_output_folders_that_are_refused(tmp_path: Path, output: str, message: str) -> None:
    toml = TOML + f'output = "{output}"\n'
    project, diagnostics = load(write_project(tmp_path, {"beacon.toml": toml}))
    assert project.config is None
    assert messages(diagnostics) == [message]
    assert diagnostics.in_order()[0].span.line == 2


def test_byte_order_mark_in_beacon_toml(tmp_path: Path) -> None:
    files = {"beacon.toml": b"\xef\xbb\xbf" + TOML.encode()}
    project, diagnostics = load(write_project(tmp_path, files))
    assert project.config is not None
    assert messages(diagnostics) == [
        "this file starts with a byte-order mark, which Minecraft and Beacon do not accept"
    ]


def test_beacon_toml_that_is_not_utf8(tmp_path: Path) -> None:
    files = {"beacon.toml": b'namespace = "demo"\ndescription = "caf\xe9"\n'}
    project, diagnostics = load(write_project(tmp_path, files))
    assert project.config is None
    assert located(diagnostics) == [("this file is not valid UTF-8", 2, 19)]


# --- source files ------------------------------------------------------------


def test_only_bcon_files_under_src_are_sources(tmp_path: Path) -> None:
    files = {
        "beacon.toml": TOML,
        "src/main.bcon": "",
        "src/notes.txt": "",
        "src/deep/er/file.bcon": "",
        "other/skipped.bcon": "",
    }
    project, diagnostics = load(write_project(tmp_path, files))
    assert len(diagnostics) == 0
    assert [module.dotted for module in project.modules] == ["deep.er.file", "main"]


def test_file_name_with_a_capital_letter(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/swingLeft.bcon": "void go() {\n}\n"}
    project, diagnostics = load(write_project(tmp_path, files))
    assert len(project.modules) == 1  # still read, so its other mistakes are reported too
    assert render_all(diagnostics.in_order()) == (
        "src/swingLeft.bcon:1:1: error: the file name `swingLeft.bcon` is not allowed\n"
        "    1 | void go() {\n"
        "      | ^\n"
        "  hint: File and folder names become part of a Minecraft function name, so they must "
        "use `a-z`, `0-9` and `_`, and start with a letter. Try `swing_left.bcon`.\n"
    )  # fmt: skip


def test_a_bad_folder_name_is_reported_once(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/My-Tail/a.bcon": "", "src/My-Tail/b.bcon": ""}
    _, diagnostics = load(write_project(tmp_path, files))
    assert messages(diagnostics) == ["the folder name `My-Tail` is not allowed"]
    assert (diagnostics.in_order()[0].hint or "").endswith("Try `my_tail`.")


def test_file_name_with_a_dot_in_it(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/a.b.bcon": ""}
    _, diagnostics = load(write_project(tmp_path, files))
    assert messages(diagnostics) == ["the file name `a.b.bcon` is not allowed"]


def test_file_named_with_a_reserved_word(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/data.bcon": "void bump() {\n}\n"}
    project, diagnostics = load(write_project(tmp_path, files))
    assert len(project.modules) == 1  # still read, so its other mistakes are reported too
    assert render_all(diagnostics.in_order()) == (
        "src/data.bcon:1:1: error: `data` is a reserved word and cannot be the name of a file\n"
        "    1 | void bump() {\n"
        "      | ^\n"
        "  hint: Rename `data.bcon`. Beacon code reaches this file as `data`, "
        "and a reserved word cannot be part of a path.\n"
    )


def test_folder_named_with_a_reserved_word_is_reported_once(tmp_path: Path) -> None:
    files = {
        "beacon.toml": TOML,
        "src/gear/items/shield.bcon": "",
        "src/gear/items/sword.bcon": "",
    }
    _, diagnostics = load(write_project(tmp_path, files))
    assert render_all(diagnostics.in_order()) == (
        "src/gear/items/shield.bcon:1:1: error: "
        "`items` is a reserved word and cannot be the name of a folder\n"
        "  hint: Rename the folder `src/gear/items/`. Beacon code reaches this file as "
        "`gear.items.shield`, and a reserved word cannot be part of a path.\n"
    )


@pytest.mark.parametrize("word", sorted(RESERVED_WORDS))
def test_no_reserved_word_can_name_a_file_or_a_folder(tmp_path: Path, word: str) -> None:
    files = {"beacon.toml": TOML, f"src/{word}.bcon": "", f"src/a/{word}/main.bcon": ""}
    _, diagnostics = load(write_project(tmp_path, files))
    assert messages(diagnostics) == [
        f"`{word}` is a reserved word and cannot be the name of a folder",
        f"`{word}` is a reserved word and cannot be the name of a file",
    ]


def test_a_name_with_a_reserved_word_inside_it_is_fine(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/database.bcon": "", "src/in_game/blocks_2.bcon": ""}
    _, diagnostics = load(write_project(tmp_path, files))
    assert len(diagnostics) == 0


def test_uppercase_extension(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/main.BCON": ""}
    _, diagnostics = load(write_project(tmp_path, files))
    assert messages(diagnostics) == ["the file extension `.BCON` must be lowercase"]
    assert diagnostics.in_order()[0].hint == "Rename the file to `main.bcon`."


def test_file_beside_a_folder_of_the_same_name(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/game.bcon": "", "src/game/round.bcon": ""}
    _, diagnostics = load(write_project(tmp_path, files))
    assert render_all(diagnostics.in_order()) == (
        "src/game.bcon:1:1: error: `src/game.bcon` and the folder `src/game/` have the same name\n"
        "  hint: Rename one of them. Both would be `game` in Beacon code.\n"
    )


def test_an_empty_folder_of_the_same_name_is_fine(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/game.bcon": "", "src/game/readme.txt": ""}
    _, diagnostics = load(write_project(tmp_path, files))
    assert len(diagnostics) == 0


def test_source_file_that_is_not_utf8_is_left_out(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/main.bcon": b"on load {\n    /say caf\xe9\n}\n"}
    project, diagnostics = load(write_project(tmp_path, files))
    assert project.modules == ()
    assert located(diagnostics) == [("this file is not valid UTF-8", 2, 13)]


# --- text an editor holds ----------------------------------------------------


def load_with(root: Path, unsaved: dict[str, str]) -> tuple[Project, Diagnostics]:
    """Load a project with the text an editor holds for some of its files."""
    diagnostics = Diagnostics()
    texts = {(root / name).resolve(): text for name, text in unsaved.items()}
    return load_project(root, diagnostics, texts), diagnostics


def test_text_from_the_editor_is_read_in_place_of_the_file(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/main.bcon": "on load {\n}\n", "src/other.bcon": "# kept\n"}
    root = write_project(tmp_path, files)
    project, diagnostics = load_with(root, {"src/main.bcon": "on tick {\r\n}\r\n"})
    assert len(diagnostics) == 0
    assert [(module.source.name, module.source.text) for module in project.modules] == [
        ("src/main.bcon", "on tick {\n}\n"),
        ("src/other.bcon", "# kept\n"),
    ]
    assert (root / "src/main.bcon").read_bytes() == b"on load {\n}\n"


def test_beacon_toml_from_the_editor_is_read_in_place_of_the_file(tmp_path: Path) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML})
    project, diagnostics = load_with(root, {"beacon.toml": 'namespace = "edited"\n'})
    assert len(diagnostics) == 0
    assert project.config is not None
    assert project.config.namespace == "edited"

    project, diagnostics = load_with(root, {"beacon.toml": "namespace = 3\n"})
    assert project.config is None
    assert [item.span.file.name for item in diagnostics.in_order()] == ["beacon.toml"]


def test_a_file_that_is_only_in_the_editor_is_part_of_the_project(tmp_path: Path) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": ""})
    unsaved = {
        "src/game/round.bcon": "int number = 1\n",
        "src/notes.txt": "not a source file",
        "elsewhere/stray.bcon": "not under src",
    }
    project, diagnostics = load_with(root, unsaved)
    assert len(diagnostics) == 0
    assert [module.path for module in project.modules] == [("game", "round"), ("main",)]
    assert project.modules[0].source.name == "src/game/round.bcon"


def test_a_project_whose_beacon_toml_is_only_in_the_editor(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.bcon").write_text("on load {\n}\n", encoding="utf-8")
    with pytest.raises(NoProjectError):
        load(tmp_path)
    project, diagnostics = load_with(tmp_path, {"beacon.toml": TOML})
    assert len(diagnostics) == 0
    assert project.config is not None
    assert [module.path for module in project.modules] == [("main",)]


def test_a_name_that_is_not_allowed_is_reported_for_a_file_in_the_editor_too(
    tmp_path: Path,
) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML})
    _, diagnostics = load_with(root, {"src/MyFile.bcon": ""})
    assert len(diagnostics) == 1
    assert "MyFile" in messages(diagnostics)[0]


def test_the_byte_order_mark_of_a_file_is_still_known_while_it_is_open(tmp_path: Path) -> None:
    """The editor's text does not have the mark, but the file a build would read does."""
    files = {
        "beacon.toml": b"\xef\xbb\xbf" + TOML.encode(),
        "src/main.bcon": b"\xef\xbb\xbfon load {\n}\n",
    }
    root = write_project(tmp_path, files)
    unsaved = {"beacon.toml": TOML, "src/main.bcon": "on load {\n}\n"}
    project, diagnostics = load_with(root, unsaved)
    assert messages(diagnostics) == [
        "this file starts with a byte-order mark, which Minecraft and Beacon do not accept"
    ]
    assert diagnostics.in_order()[0].span.file.name == "beacon.toml"
    assert project.modules[0].source.has_bom  # the parser reports this one


def test_a_file_that_cannot_be_read_is_fine_while_the_editor_has_its_text(tmp_path: Path) -> None:
    files = {"beacon.toml": TOML, "src/main.bcon": b"on load {\n    /say caf\xe9\n}\n"}
    root = write_project(tmp_path, files)
    project, diagnostics = load_with(root, {"src/main.bcon": "on load {\n    /say café\n}\n"})
    assert len(diagnostics) == 0
    assert len(project.modules) == 1


# --- files the system will not hand over --------------------------------------


def refuse_to_read(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Make reading every file with this name fail the way a locked file does."""
    real = Path.read_bytes

    def read_bytes(self: Path) -> bytes:
        if self.name == name:
            raise PermissionError(13, "Permission denied", str(self))
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)


def test_a_source_file_that_cannot_be_read_is_reported_at_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"beacon.toml": TOML, "src/locked.bcon": "", "src/main.bcon": ""}
    root = write_project(tmp_path, files)
    refuse_to_read(monkeypatch, "locked.bcon")
    project, diagnostics = load(root)
    assert [module.dotted for module in project.modules] == ["main"]
    assert render_all(diagnostics.in_order()) == (
        "src/locked.bcon:1:1: error: this file cannot be read: Permission denied\n"
        "  hint: Check that no other program has it open and that you are allowed to read it.\n"
    )


def test_a_beacon_toml_that_cannot_be_read_is_reported_at_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": "int x = \n"})
    refuse_to_read(monkeypatch, "beacon.toml")
    project, diagnostics = load(root)
    assert project.config is None
    assert [module.dotted for module in project.modules] == ["main"]  # the sources are still read
    [error] = diagnostics.in_order()
    assert (error.span.file.name, error.message, error.span.line, error.span.column) == (
        "beacon.toml",
        "this file cannot be read: Permission denied",
        1,
        1,
    )
