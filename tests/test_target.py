import pytest

from beaconmc.target import (
    DEFAULT_TARGET,
    Target,
    TargetError,
    available_targets,
    load_target,
    read_target,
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


def test_a_data_file_with_something_missing() -> None:
    with pytest.raises(TargetError) as raised:
        read_target('version = "9.9"\n', "9.9.toml", "9.9")
    assert str(raised.value) == (
        "9.9.toml: needs `version`, `pack_format`, "
        "and `function` and `function_tag` under `[folders]`"
    )
