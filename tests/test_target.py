import pytest

from beaconmc.commandtree import CommandTreeError, Node
from beaconmc.target import (
    DEFAULT_TARGET,
    Target,
    TargetError,
    available_targets,
    feature,
    features,
    load_target,
    read_features,
    read_target,
    version_key,
)


def test_the_default_target_is_1_21_1() -> None:
    assert DEFAULT_TARGET == "1.21.1"
    target = load_target()
    assert (
        target.version,
        target.pack_format,
        target.function_folder,
        target.function_tag_folder,
    ) == ("1.21.1", 48, "function", "tags/function")


def test_every_data_file_loads_and_matches_its_name() -> None:
    assert "1.21.1" in available_targets()
    for version in available_targets():
        assert load_target(version).version == version


def test_an_unknown_version_says_which_are_known() -> None:
    with pytest.raises(TargetError, match=r"no data for Minecraft 1\.8; .*1\.21\.1"):
        load_target("1.8")


# --- the folders of JSON files ---------------------------------------------------


@pytest.mark.parametrize(
    "kind", ["predicate", "loot_table", "tags/block", "tags/function", "powers", "worldgen/biome"]
)
def test_in_1_21_1_a_kind_of_json_file_goes_into_the_folder_of_its_name(kind: str) -> None:
    target = load_target()
    assert target.json_folders == ()
    assert target.json_folder(kind) == kind


def test_the_folders_that_1_21_renamed() -> None:
    # From the Minecraft Wiki's pages for snapshots 24w19a (the tag folders) and 24w21a.
    target = load_target()
    assert dict(target.old_folders) == {
        "advancements": "advancement",
        "functions": "function",
        "item_modifiers": "item_modifier",
        "loot_tables": "loot_table",
        "predicates": "predicate",
        "recipes": "recipe",
        "structures": "structure",
        "tags/blocks": "tags/block",
        "tags/entity_types": "tags/entity_type",
        "tags/fluids": "tags/fluid",
        "tags/functions": "tags/function",
        "tags/game_events": "tags/game_event",
        "tags/items": "tags/item",
    }
    assert target.renamed_folder("predicates") == "predicate"
    assert target.renamed_folder("tags/items") == "tags/item"
    assert target.renamed_folder("predicate") is None
    assert target.renamed_folder("powers") is None


# --- Minecraft 1.20.1 ------------------------------------------------------------


def test_1_20_1() -> None:
    # The pack format from mcmeta's list of versions, which the refresh script
    # compares, and the Minecraft Wiki's page "Pack format" (15 for 1.20 and 1.20.1).
    target = load_target("1.20.1")
    assert (
        target.version,
        target.pack_format,
        target.function_folder,
        target.function_tag_folder,
    ) == ("1.20.1", 15, "functions", "tags/functions")
    assert target.commands is not None
    assert "random" not in target.commands.children
    assert target.old_folders == ()


def test_1_20_1_reads_each_kind_of_json_file_from_the_folder_1_21_renamed() -> None:
    renamed = load_target("1.21.1").old_folders
    target = load_target("1.20.1")
    assert {new: target.json_folder(new) for _, new in renamed} == {
        new: old for old, new in renamed
    }
    assert target.json_folder("worldgen/biome") == "worldgen/biome"
    assert target.json_folder("damage_type") == "damage_type"


def test_what_a_selector_can_be_in_1_20_1() -> None:
    target = load_target("1.20.1")
    assert target.selector_variables == ("a", "e", "p", "r", "s")  # no `@n` before 1.21
    assert target.selector_options == load_target("1.21.1").selector_options


def test_1_20_1_has_return_but_not_macros_random_or_return_run() -> None:
    target = load_target("1.20.1")
    assert {key for key in features() if target.has(feature(key))} == {
        "commands",
        "data",
        "storage",
        "return",
    }


def test_the_options_of_a_particle_in_1_20_1() -> None:
    target = load_target("1.20.1")
    assert target.particle_options("dust") == ("decimal",) * 4
    assert target.particle_options("minecraft:dust") == ("decimal",) * 4
    assert target.particle_options("dust_color_transition") == ("decimal",) * 7
    assert target.particle_options("vibration") == ("decimal", "decimal", "decimal", "integer")
    assert target.particle_options("block") == ("block",)
    assert target.particle_options("item") == ("item",)
    assert target.particle_options("flame") == ()


def test_1_21_1_reads_a_particle_and_its_options_as_one_piece() -> None:
    target = load_target("1.21.1")
    assert target.particles is None
    assert target.particle_options("dust") == ()


def test_a_data_file_can_list_the_options_of_particles() -> None:
    tables = '\n[particles]\ndust = ["decimal", "integer"]\nempty = []\n'
    target = read_target(data(tables), "9.9.toml", "9.9")
    assert target.particles == (("dust", ("decimal", "integer")), ("empty", ()))


@pytest.mark.parametrize(
    ("tables", "message"),
    [
        (
            '\n[particles]\ndust = ["colour"]\n',
            "9.9.toml: `colour` under `[particles]`, for `dust`, is not one of "
            "`decimal`, `integer`, `block`, `item`",
        ),
        (
            '\n[particles]\ndust = "decimal"\n',
            "9.9.toml: `dust` under `[particles]` must be a list of words",
        ),
    ],
)
def test_options_of_particles_that_are_wrong(tables: str, message: str) -> None:
    with pytest.raises(TargetError) as raised:
        read_target(data(tables), "9.9.toml", "9.9")
    assert str(raised.value) == message


DATA = (
    'version = "9.9"\n'
    "pack_format = 99\n"
    "{top}"
    "\n"
    "[folders]\n"
    'function = "function"\n'
    'function_tag = "tags/function"\n'
)


def data(tables: str = "", top: str = "") -> str:
    return DATA.format(top=top) + tables


def test_a_data_file_needs_no_tables_of_folder_names() -> None:
    assert read_target(data(), "9.9.toml", "9.9") == Target(
        version="9.9",
        pack_format=99,
        function_folder="function",
        function_tag_folder="tags/function",
    )


def test_a_data_file_can_name_the_folders_of_json_files() -> None:
    tables = (
        "\n[json_folders]\n"
        'predicate = "predicates"\n'
        '"tags/block" = "tags/blocks"\n'
        "\n[old_folders]\n"
        'older = "old"\n'
    )
    target = read_target(data(tables), "9.9.toml", "9.9")
    assert target.json_folders == (("predicate", "predicates"), ("tags/block", "tags/blocks"))
    assert target.json_folder("predicate") == "predicates"
    assert target.json_folder("tags/block") == "tags/blocks"
    assert target.json_folder("loot_table") == "loot_table"
    assert target.renamed_folder("older") == "old"
    assert target.renamed_folder("predicates") is None


@pytest.mark.parametrize("table", ["json_folders", "old_folders"])
def test_a_table_of_folder_names_that_is_not_a_table(table: str) -> None:
    with pytest.raises(TargetError) as raised:
        read_target(data(top=f'{table} = "predicates"\n'), "9.9.toml", "9.9")
    assert str(raised.value) == f"9.9.toml: `[{table}]` must be a table of folder names"


@pytest.mark.parametrize("table", ["json_folders", "old_folders"])
def test_a_folder_name_that_is_not_text(table: str) -> None:
    with pytest.raises(TargetError) as raised:
        read_target(data(f"\n[{table}]\npredicate = 3\n"), "9.9.toml", "9.9")
    assert str(raised.value) == f"9.9.toml: every entry under `[{table}]` must be text"


def test_a_data_file_that_is_not_toml() -> None:
    with pytest.raises(TargetError, match=r"^9\.9\.toml: "):
        read_target("version = ", "9.9.toml", "9.9")


def test_a_data_file_for_another_version_than_its_name_says() -> None:
    with pytest.raises(TargetError) as raised:
        read_target(data(), "9.8.toml", "9.8")
    assert str(raised.value) == "9.8.toml: says version '9.9', but is named '9.8'"


# --- the commands of a version ------------------------------------------------


def test_1_21_1_comes_with_its_commands() -> None:
    commands = load_target().commands
    assert commands is not None
    assert "scoreboard" in commands.children
    assert load_target() is load_target()  # the tree is read once


def test_what_a_selector_can_be_in_1_21_1() -> None:
    # From the Minecraft Wiki's page "Target selectors", for Java Edition.
    target = load_target()
    assert target.selector_variables == ("a", "e", "n", "p", "r", "s")
    assert len(target.selector_options) == 21
    for option in ("type", "tag", "distance", "scores", "nbt", "limit", "sort", "x_rotation"):
        assert option in target.selector_options
    assert "r" not in target.selector_options  # Bedrock Edition's name for `distance`


def test_values_that_are_one_word_from_a_list() -> None:
    target = load_target()
    assert target.words_of("minecraft:gamemode") == (
        "adventure",
        "creative",
        "spectator",
        "survival",
    )
    assert target.words_of("minecraft:entity_anchor") == ("eyes", "feet")
    assert target.words_of("minecraft:block_pos") is None


@pytest.mark.parametrize("version", available_targets())
def test_every_list_of_words_is_for_a_value_the_commands_have(version: str) -> None:
    target = load_target(version)
    assert target.commands is not None
    used: set[str] = set()
    waiting = [target.commands]
    while waiting:
        node = waiting.pop()
        if node.parser is not None:
            used.add(node.parser)
        waiting.extend(node.children.values())
    assert {parser for parser, _ in target.words} <= used
    if target.particles is not None:
        assert "minecraft:particle" in used


def test_a_data_file_without_selectors_or_words_has_none() -> None:
    target = read_target(data(), "9.9.toml", "9.9")
    assert target.commands is None
    assert (target.selector_variables, target.selector_options, target.words) == ((), (), ())
    assert target.words_of("minecraft:gamemode") is None


def test_a_data_file_can_say_what_a_selector_and_a_word_can_be() -> None:
    tables = (
        "\n[selectors]\n"
        'variables = ["a", "s"]\n'
        'options = ["tag"]\n'
        "\n[words]\n"
        '"minecraft:swizzle" = ["x", "y"]\n'
        '"minecraft:gamemode" = ["survival"]\n'
    )
    target = read_target(data(tables), "9.9.toml", "9.9")
    assert target.selector_variables == ("a", "s")
    assert target.selector_options == ("tag",)
    assert target.words == (
        ("minecraft:gamemode", ("survival",)),
        ("minecraft:swizzle", ("x", "y")),
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (data(top='selectors = "aeprs"\n'), "`[selectors]` must be a table"),
        (
            data('\n[selectors]\nvariables = "aeprs"\n'),
            "`variables` under `[selectors]` must be a list of words",
        ),
        (
            data("\n[selectors]\noptions = [1, 2]\n"),
            "`options` under `[selectors]` must be a list of words",
        ),
        (data(top="words = 3\n"), "`[words]` must be a table"),
        (
            data('\n[words]\n"minecraft:gamemode" = "survival"\n'),
            "`minecraft:gamemode` under `[words]` must be a list of words",
        ),
    ],
)
def test_selectors_or_words_that_are_wrong(text: str, message: str) -> None:
    with pytest.raises(TargetError) as raised:
        read_target(text, "9.9.toml", "9.9")
    assert str(raised.value) == f"9.9.toml: {message}"


def test_a_list_of_commands_that_cannot_be_read(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(text: str, name: str) -> Node:
        raise CommandTreeError(f"{name}: is broken")

    monkeypatch.setattr("beaconmc.target.read_tree", broken)
    monkeypatch.setattr("beaconmc.target._loaded", {})
    with pytest.raises(TargetError) as raised:
        load_target()
    assert str(raised.value) == "1.21.1.commands.json: is broken"


def test_a_data_file_with_something_missing() -> None:
    with pytest.raises(TargetError) as raised:
        read_target('version = "9.9"\n', "9.9.toml", "9.9")
    assert str(raised.value) == (
        "9.9.toml: needs `version`, `pack_format`, "
        "and `function` and `function_tag` under `[folders]`"
    )


# --- the order of versions ------------------------------------------------------


@pytest.mark.parametrize(
    ("older", "newer"),
    [
        ("1.20", "1.20.2"),
        ("1.20.6", "1.21"),
        ("1.21.1", "1.21.2"),
        ("1.21.9", "1.21.10"),
        ("1.9", "1.13"),
        ("1.21.11", "26.1"),
    ],
)
def test_versions_sort_in_the_order_of_release(older: str, newer: str) -> None:
    assert version_key(older) < version_key(newer)


@pytest.mark.parametrize("version", ["", "latest", "1.21.x", "1..2", "v1.21", "1.21."])
def test_what_is_not_a_version(version: str) -> None:
    with pytest.raises(TargetError) as raised:
        version_key(version)
    assert str(raised.value) == (
        f"`{version}` is not a version: it must be numbers with dots between"
    )


def test_a_data_file_whose_version_is_not_one() -> None:
    with pytest.raises(TargetError) as raised:
        read_target(data().replace("9.9", "nine"), "nine.toml", "nine")
    assert str(raised.value) == (
        "nine.toml: `nine` is not a version: it must be numbers with dots between"
    )


def test_the_versions_are_listed_oldest_first(another_version: str) -> None:
    assert available_targets() == ("1.20.1", "1.21.1", another_version)
    assert load_target(another_version).pack_format == 99


def test_the_capability_table_is_not_a_version() -> None:
    assert "features" not in available_targets()


# --- the capability table -------------------------------------------------------

EVERYTHING = {"commands", "data", "storage", "return", "macros", "random", "return_run"}


def test_the_first_version_that_has_each_feature() -> None:
    # From the history tables of the Minecraft Wiki. `features.toml` names the pages.
    assert {key: row.since for key, row in features().items()} == {
        "commands": "1.13",
        "data": "1.13",
        "storage": "1.15",
        "return": "1.20",
        "macros": "1.20.2",
        "random": "1.20.2",
        "return_run": "1.20.3",
    }
    assert feature("macros").what == "macro functions"
    assert features() is features()  # the table is read once


def test_1_21_1_has_every_feature() -> None:
    assert all(load_target().has(row) for row in features().values())


@pytest.mark.parametrize(
    ("version", "has"),
    [
        ("1.12", set[str]()),
        ("1.13", {"commands", "data"}),
        ("1.14.4", {"commands", "data"}),
        ("1.15", {"commands", "data", "storage"}),
        ("1.19.4", {"commands", "data", "storage"}),
        ("1.20", {"commands", "data", "storage", "return"}),
        ("1.20.1", {"commands", "data", "storage", "return"}),
        ("1.20.2", {"commands", "data", "storage", "return", "macros", "random"}),
        ("1.20.3", EVERYTHING),
        ("1.21", EVERYTHING),
        ("26.1", EVERYTHING),
    ],
)
def test_what_a_version_has(version: str, has: set[str]) -> None:
    target = read_target(data().replace("9.9", version), f"{version}.toml", version)
    assert {key for key, row in features().items() if target.has(row)} == has


def test_a_feature_that_is_not_in_the_table() -> None:
    with pytest.raises(TargetError) as raised:
        feature("teleporting")
    assert str(raised.value) == "features.toml: there is no feature called `teleporting`"


ROW = '[macros]\nsince = "1.20.2"\nwhat = "macro functions"\nused_for = "inserting"\n'


def test_a_capability_table_is_read_row_by_row() -> None:
    table = read_features(ROW, "table.toml")
    assert list(table) == ["macros"]
    row = table["macros"]
    assert (row.key, row.since, row.what, row.used_for) == (
        "macros",
        "1.20.2",
        "macro functions",
        "inserting",
    )


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (
            '[macros]\nsince = "1.20.2"\n',
            "`[macros]` needs `since`, `what` and `used_for`, each as text",
        ),
        ("macros = 3\n", "`[macros]` needs `since`, `what` and `used_for`, each as text"),
        (
            ROW.replace('"1.20.2"', "1.20"),
            "`[macros]` needs `since`, `what` and `used_for`, each as text",
        ),
        (
            ROW.replace("1.20.2", "soon"),
            "`[macros]`: `soon` is not a version: it must be numbers with dots between",
        ),
    ],
)
def test_a_capability_table_that_is_wrong(text: str, message: str) -> None:
    with pytest.raises(TargetError) as raised:
        read_features(text, "table.toml")
    assert str(raised.value) == f"table.toml: {message}"


def test_a_capability_table_that_is_not_toml() -> None:
    with pytest.raises(TargetError, match=r"^table\.toml: "):
        read_features("[macros", "table.toml")


# --- the values of a selector's tests -------------------------------------------


def test_the_tests_of_a_selector_that_take_one_word_from_a_list() -> None:
    # Written from memory, as the lists under `[words]` were: the four ways
    # to sort have been the same since 1.13.
    target = load_target()
    assert target.selector_values_of("sort") == ("arbitrary", "furthest", "nearest", "random")
    assert target.selector_values_of("gamemode") == target.words_of("minecraft:gamemode")
    assert target.selector_values_of("type") is None
    assert {option for option, _ in target.selector_values} <= set(target.selector_options)


def test_a_data_file_can_list_the_values_of_a_test() -> None:
    tables = '\n[selectors]\noptions = ["sort"]\n\n[selectors.values]\nsort = ["nearest"]\n'
    target = read_target(data(tables), "9.9.toml", "9.9")
    assert target.selector_values == (("sort", ("nearest",)),)
    assert read_target(data(), "9.9.toml", "9.9").selector_values == ()


@pytest.mark.parametrize(
    ("tables", "message"),
    [
        ("\n[selectors]\nvalues = 3\n", "`[selectors.values]` must be a table"),
        (
            '\n[selectors.values]\nsort = "nearest"\n',
            "`sort` under `[selectors.values]` must be a list of words",
        ),
    ],
)
def test_values_of_a_test_that_are_wrong(tables: str, message: str) -> None:
    with pytest.raises(TargetError) as raised:
        read_target(data(tables), "9.9.toml", "9.9")
    assert str(raised.value) == f"9.9.toml: {message}"
