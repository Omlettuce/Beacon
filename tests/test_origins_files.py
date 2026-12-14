"""The checks of powers, origins and layers that the Origins module makes.

The two test projects `origins_files` and `origins_files_with_mistakes` in
`tests/cases/projects/` hold a pack that builds and the messages of one that
does not. These tests hold what those do not show: where a message points
in a file with `${...}` in it, what is left alone, the data the checks read,
and the script that reads that data from the source of Origins.
"""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

from beaconmc import origins
from beaconmc.compiler import check_project, check_source, compile_project
from beaconmc.diagnostics import Diagnostics, Severity, render_all
from beaconmc.jsontext import check_json, parse_json
from beaconmc.lexer import TokenKind, lex
from beaconmc.naming import POWER_EVENTS
from beaconmc.originscheck import _TAKES  # pyright: ignore[reportPrivateUsage]
from beaconmc.source import text_source
from harness import REPO, lower_project, write_project
from scoreboard import Scoreboard

TOML = 'namespace = "demo"\nmodules = ["origins"]\n'
BUILD = origins.load_build("1.13.0-pre.4")


def messages(tmp_path: Path, source: str, toml: str = TOML, **files: str) -> list[str]:
    """The messages of a project with `source` as `src/main.bcon`, one line each."""
    root = write_project(tmp_path, {"beacon.toml": toml, "src/main.bcon": source, **files})
    return [
        f"{d.span.line}:{d.span.column} {d.severity.value}: {d.message}"
        for d in compile_project(root).diagnostics
    ]


# --- reading JSON with its places ------------------------------------------------


def test_parse_json_keeps_where_each_value_is() -> None:
    text = '{ "a": [1, true, null, "x\\n"], "b": {"c": -2.5e3} }'
    assert check_json(text) is None
    value = parse_json(text)
    assert value.kind == "object"
    assert [(name, text[start:end]) for name, start, end, _ in value.entries] == [
        ("a", '"a"'),
        ("b", '"b"'),
    ]
    listed = value.entries[0][3]
    assert text[listed.start : listed.end] == '[1, true, null, "x\\n"]'
    assert [(item.kind, item.text) for item in listed.items] == [
        ("number", "1"),
        ("bool", "true"),
        ("null", "null"),
        ("string", "x\n"),
    ]
    inner = value.entries[1][3].entries[0][3]
    assert (inner.kind, inner.text) == ("number", "-2.5e3")


def test_parse_json_reads_escapes_in_names_and_an_empty_object() -> None:
    value = parse_json('{"a\\"b": {}, "c": []}')
    assert [name for name, _, _, _ in value.entries] == ['a"b', "c"]
    assert value.entries[0][3].entries == ()
    assert value.entries[1][3].items == ()


# --- where a message points ------------------------------------------------------------


def test_a_mistake_after_a_pasted_value_points_at_its_own_place(tmp_path: Path) -> None:
    source = (
        "const int N = 1000\n"
        'json powers p { "type": "origins:cooldown", "cooldown": ${N}, "hidden": "no" }\n'
    )
    assert messages(tmp_path, source) == ["2:73 error: `hidden` must be `true` or `false`"]


def test_a_mistake_in_a_pasted_value_points_at_its_whole_insertion(tmp_path: Path) -> None:
    source = (
        "const vec3 V = vec3(1.0, 2.0, 3.0)\n"
        'json powers p { "type": "origins:cooldown", "cooldown": ${V} }\n'
    )
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    (found,) = compile_project(root).diagnostics
    assert found.message == "`cooldown` must be a whole number"
    assert found.span.file.text[found.span.start : found.span.end] == "${V}"


def test_a_value_made_of_several_pieces_is_pointed_at_as_a_whole(tmp_path: Path) -> None:
    source = (
        'const string N = "soon"\n'
        'json powers p { "type": "origins:cooldown", "cooldown": "${N} or later" }\n'
    )
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    (found,) = compile_project(root).diagnostics
    assert found.message == "`cooldown` must be a whole number"
    assert found.span.file.text[found.span.start : found.span.end] == '"${N} or later"'
    assert "^^^^^^^^^^^^^^^" in render_all([found])


def test_an_escaped_insertion_is_counted_as_it_is_written(tmp_path: Path) -> None:
    # `\${` is `${` in the file, one character shorter than in the source.
    source = (
        'json powers p { "type": "origins:action_over_time", "name": "\\${x}",\n'
        '  "interval": "a" }\n'
    )
    assert messages(tmp_path, source) == ["2:15 error: `interval` must be a whole number"]


def test_a_command_with_an_escape_is_pointed_at_as_a_whole(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "origins:action_over_time", "entity_action": '
        '{ "type": "origins:execute_command", "command": "fly \\"high\\"" } }\n'
    )
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    (found,) = compile_project(root).diagnostics
    assert found.message == "Minecraft 1.21.1 has no command `fly`"
    assert found.span.file.text[found.span.start : found.span.end] == '"fly \\"high\\""'


# --- what is left alone ----------------------------------------------------------------


def test_without_the_module_a_powers_file_is_not_read(tmp_path: Path) -> None:
    source = 'json powers p { "type": "origins:no_such_type", "hidden": "no" }\n'
    root = write_project(tmp_path, {"beacon.toml": 'namespace = "demo"\n', "src/main.bcon": source})
    result = compile_project(root)
    assert result.diagnostics == ()
    assert result.pack is not None
    assert "data/demo/powers/main/p.json" in result.pack.files


def test_types_and_names_of_other_mods_and_namespaces_are_not_checked(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "extramod:wings", "anything": [1, 2] }\n'
        'json origins o { "powers": ["othermod:fly", "origins:water_breathing"] }\n'
        'json powers q { "type": "origins:action_over_time", "entity_action": {\n'
        '  "type": "extramod:spin", "speed": "fast" } }\n'
    )
    assert messages(tmp_path, source) == []


def test_editor_fields_are_not_reported(tmp_path: Path) -> None:
    source = (
        'json origins o { "$schema": "../schema.json", "fabric:load_conditions": [] }\n'
        'json powers p { "type": "origins:multiple", "fabric:load_conditions": [],\n'
        '  "$schema": "x" }\n'
    )
    assert messages(tmp_path, source) == []


def test_a_type_without_a_namespace_is_apolis(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "action_over_time", "entity_action": {\n'
        '  "type": "and", "actions": [] }, "condition": { "type": "or", "conditions": [] } }\n'
    )
    assert messages(tmp_path, source) == []


def test_an_alias_reads_the_fields_of_the_type_it_stands_for(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "origins:active_self", "entity_action": {\n'
        '  "type": "origins:chance", "chance": 0.5, "action": { "type": "origins:heal",\n'
        '  "amount": 2 } } }\n'
    )
    assert messages(tmp_path, source) == []


def test_origins_own_callback_power_has_more_fields_than_apolis(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "origins:action_on_callback",\n'
        '  "execute_chosen_when_orb": true }\n'
        'json powers q { "type": "apoli:action_on_callback",\n'
        '  "execute_chosen_when_orb": true }\n'
    )
    assert messages(tmp_path, source) == [
        "4:3 warning: Origins does not read `execute_chosen_when_orb` "
        "in an `apoli:action_on_callback` power",
    ]


def test_any_sub_power_of_a_hand_written_power_is_taken(tmp_path: Path) -> None:
    source = (
        'json origins o { "powers": ["demo:wings_flap", "demo:main/p_tick", "demo:main/p_tock"] }\n'
        'json powers p { "type": "origins:multiple", "tick": { "type": "origins:toggle" } }\n'
    )
    hand = '{ "type": "origins:multiple" }\n'
    assert messages(tmp_path, source, **{"data/demo/powers/wings.json": hand}) == [
        "1:68 error: the pack has no power called `demo:main/p_tock`",
    ]


def test_a_function_written_by_hand_can_be_called(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "origins:action_over_time", "entity_action": {\n'
        '  "type": "origins:execute_command", "command": "function demo:by_hand" } }\n'
    )
    hand = {"data/demo/function/by_hand.mcfunction": "say hi\n"}
    assert messages(tmp_path, source, **hand) == []


def test_the_commands_of_origins_are_let_through_in_a_power(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "origins:action_over_time", "entity_action": {\n'
        '  "type": "origins:execute_command",\n'
        '  "command": "execute as @s run power revoke @s demo:main/p" } }\n'
    )
    assert messages(tmp_path, source) == []


def test_a_mod_command_from_the_settings_is_let_through_in_a_power(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "origins:action_over_time", "entity_action": {\n'
        '  "type": "origins:execute_command", "command": "/scale set pehkui:base 2 @s" } }\n'
    )
    toml = TOML + 'mod_commands = ["scale"]\n'
    assert messages(tmp_path, source, toml) == []


def test_the_language_server_shows_the_same_messages(tmp_path: Path) -> None:
    source = 'json powers p { "type": "origins:cooldown" }\n'
    root = write_project(tmp_path, {"beacon.toml": TOML, "src/main.bcon": source})
    result = check_project(root)
    assert [(d.severity, d.message) for d in result.diagnostics] == [
        (Severity.ERROR, "an `origins:cooldown` power needs `cooldown`"),
    ]


# --- the data the checks read --------------------------------------------------------


def test_every_kind_of_field_in_the_data_is_one_the_checks_know() -> None:
    registries = origins.types_of(BUILD)
    known = {*_TAKES, "any", "text", *registries}
    for registry in registries.values():
        for type_info in registry.types.values():
            for name, field in type_info.fields.items():
                kind = field.kind.removeprefix("list:")
                assert kind in known, f"{type_info.id} {name}: {field.kind}"


def test_the_data_has_every_type_and_no_type_is_left_open() -> None:
    registries = origins.types_of(BUILD)
    assert {kind: len(registry.types) for kind, registry in registries.items()} == {
        "bientity_action": 19,
        "bientity_condition": 21,
        "biome_condition": 8,
        "block_action": 17,
        "block_condition": 25,
        "damage_condition": 16,
        "entity_action": 59,
        "entity_condition": 74,
        "fluid_condition": 7,
        "item_action": 15,
        "item_condition": 23,
        "power": 124,
    }
    assert not [
        full
        for registry in registries.values()
        for full, type_info in registry.types.items()
        if type_info.open
    ]


def test_some_types_as_their_source_writes_them() -> None:
    power = origins.types_of(BUILD)["power"]
    over_time = power.types["apoli:action_over_time"].fields
    assert {name: (f.kind, f.required) for name, f in over_time.items()} == {
        "condition": ("entity_condition", False),
        "entity_action": ("entity_action", False),
        "falling_action": ("entity_action", False),
        "interval": ("int", False),
        "rising_action": ("entity_action", False),
    }
    resource = power.types["apoli:resource"].fields
    assert resource["min"].required and resource["max"].required
    assert not resource["start_value"].required
    assert power.path_aliases == {
        "active_self": "action_on_key_press",
        "self_action_when_hit": "action_when_damage_taken",
        "simple": "dummy",
    }
    command = origins.types_of(BUILD)["entity_action"].types["apoli:execute_command"]
    assert {name: f.kind for name, f in command.fields.items()} == {"command": "string"}


def test_find_type_follows_the_aliases_of_namespaces_and_paths() -> None:
    registries = origins.types_of(BUILD)
    power, condition = registries["power"], registries["entity_condition"]

    def found(registry: origins.Registry, written: str) -> str | None:
        type_info = origins.find_type(BUILD, registry, written)
        return None if type_info is None else type_info.id

    assert found(power, "multiple") == "apoli:multiple"
    assert found(power, "origins:multiple") == "apoli:multiple"
    assert found(power, "origins:action_on_callback") == "origins:action_on_callback"
    assert found(power, "apoli:action_on_callback") == "apoli:action_on_callback"
    assert found(power, "origins:active_self") == "apoli:action_on_key_press"
    assert found(condition, "origins:and") == "apoli:all_of"
    assert found(power, "apoli:water_breathing") is None
    assert found(power, "extramod:wings") is None
    assert origins.owns_namespace(BUILD, "wings")
    assert not origins.owns_namespace(BUILD, "extramod:wings")


def test_the_licences_of_the_source_are_kept_with_the_data() -> None:
    text = (REPO / "src" / "beaconmc" / "targets" / "origins" / "LICENSES.txt").read_text(
        encoding="utf-8"
    )
    for name in ("--- apoli ---", "--- calio ---", "--- origins-fabric ---"):
        assert name in text
    assert text.count("MIT License") == 3


# --- the script that reads the data, without the network --------------------------

SCRIPT = REPO / "scripts" / "refresh_origins.py"
# The script is only in the repository, not in the source package.
needs_script = pytest.mark.skipif(not SCRIPT.is_file(), reason="needs the scripts folder")


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("refresh_origins", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Its dataclasses look themselves up there.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# A small piece of source written the way Apoli writes it. The script reads a
# registration one line at a time, so those lines are as long as Apoli's.
POWER_TYPES = """
public class PowerTypes {
    public static final PowerConfiguration<GlowPowerType> GLOW = register(PowerConfiguration.of(Apoli.identifier("glow"), GlowPowerType.DATA_FACTORY));
    public static final PowerConfiguration<SimplePowerType> SIMPLE = register(PowerConfiguration.simple(Apoli.identifier("simple"), SimplePowerType::new));
    public static final PowerConfiguration<HealPowerType> HEAL = register(HealPowerType.createConfiguration(Apoli.identifier("heal")));
    public static final PowerConfiguration<OddPowerType> ODD = register(Something.elsewhere(Apoli.identifier("odd")));
    static {
        ALIASES.addPathAlias("shine", GLOW.id().getPath());
    }
}
"""  # noqa: E501
GLOW = """
public class GlowPowerType extends PowerType {
    public static final TypedDataObjectFactory<GlowPowerType> DATA_FACTORY = createConditionedDataFactory(
        new SerializableData()
            .add("brightness", SerializableDataTypes.FLOAT, 1.0F)
            .add("colour", SerializableDataTypes.STRING)
            .add("on_start", EntityAction.DATA_TYPE.optional(), Optional.empty())
            .add("ticks", SerializableDataType.boundNumber(SerializableDataTypes.INT, 0, 20)),
        (data, condition) -> new GlowPowerType(data.get("colour"))
    );
}
"""  # noqa: E501
POWER_TYPE = """
public abstract class PowerType {
    public static <T> TypedDataObjectFactory<T> createConditionedDataFactory(SerializableData data, Object fromData) {
        return TypedDataObjectFactory.simple(
            data.add("condition", EntityCondition.DATA_TYPE.optional(), Optional.empty()),
            fromData
        );
    }
}
"""  # noqa: E501
HEAL = """
public class HealPowerType extends PowerType {
    public static PowerConfiguration<HealPowerType> createConfiguration(Identifier id) {
        return PowerConfiguration.of(id, TypedDataObjectFactory.simple(
            new SerializableData().add("amount", SerializableDataTypes.INT), data -> null));
    }
}
"""


@needs_script
def test_the_script_reads_types_and_their_fields() -> None:
    script = load_script()
    source = script.Source(
        {
            "apoli/power/type/PowerTypes.java": POWER_TYPES,
            "apoli/power/type/GlowPowerType.java": GLOW,
            "apoli/power/type/PowerType.java": POWER_TYPE,
            "apoli/power/type/HealPowerType.java": HEAL,
        }
    )
    types, aliases = script.read_registry(source, "power", POWER_TYPES)
    assert aliases == {"shine": "glow"}
    assert sorted(types) == ["apoli:glow", "apoli:heal", "apoli:odd", "apoli:simple"]
    glow = {name: (f.kind, f.required) for name, f in types["apoli:glow"].fields.items()}
    assert glow == {
        "brightness": ("number", False),
        "colour": ("string", True),
        "on_start": ("entity_action", False),
        "ticks": ("int", True),
        "condition": ("entity_condition", False),
    }
    assert not types["apoli:glow"].open
    assert types["apoli:simple"].fields == {} and not types["apoli:simple"].open
    assert {name: f.kind for name, f in types["apoli:heal"].fields.items()} == {"amount": "int"}
    # A way of registering that the script does not follow leaves the type open.
    assert types["apoli:odd"].open


@needs_script
def test_the_script_names_kinds_of_fields() -> None:
    script = load_script()
    assert script.kind_of("SerializableDataTypes.INT") == "int"
    assert script.kind_of("EntityCondition.DATA_TYPE.optional()") == "entity_condition"
    assert script.kind_of("EntityAction.DATA_TYPE.list()") == "list:entity_action"
    assert script.kind_of("SerializableDataTypes.IDENTIFIERS.list()") == "any"
    assert script.kind_of("Modifier.LIST_TYPE") == "any"


def test_the_data_file_is_what_the_script_writes() -> None:
    # The file is sorted and indented the way the script writes it, so that
    # a refresh shows only what changed.
    file = REPO / "src" / "beaconmc" / "targets" / "origins" / "1.13.0-pre.4.types.json"
    text = file.read_text(encoding="utf-8")
    assert text == json.dumps(json.loads(text), indent=1, sort_keys=True) + "\n"


def test_text_takes_a_number_but_not_true_or_false(tmp_path: Path) -> None:
    source = (
        'json powers p { "type": "origins:action_over_time", "entity_action": {\n'
        '  "type": "origins:execute_command", "command": true } }\n'
        'json powers q { "type": "origins:action_over_time", "entity_action": {\n'
        '  "type": "origins:execute_command", "command": 12 } }\n'
    )
    assert messages(tmp_path, source) == ["2:49 error: `command` must be text in quotes"]


def test_impact_is_a_number_or_a_name_in_any_case(tmp_path: Path) -> None:
    source = (
        'json origins a { "impact": 2 }\n'
        'json origins b { "impact": "High" }\n'
        'json origins c { "impact": "severe" }\n'
    )
    assert messages(tmp_path, source) == [
        "3:28 error: `impact` must be a number from 0 to 3, or `none`, `low`, `medium` or `high`",
    ]


# --- power blocks ----------------------------------------------------------------------


def test_every_event_builds_a_type_with_the_fields_it_fills_in() -> None:
    registry = origins.types_of(BUILD)["power"]
    events = dict(BUILD.events)
    # `on start` and `on stop` are made of other events.
    assert list(events) == [word for word in POWER_EVENTS if word not in ("start", "stop")]
    assert dict(BUILD.life).keys() == origins.LIFE_SUB_POWERS.keys()
    for name, words in BUILD.life:
        assert len({events[word].type for word in words}) == 1, name
    for word, info in events.items():
        found = origins.find_type(BUILD, registry, info.type)
        assert found is not None, word
        kind = "bientity_action" if info.runs_as is not None else "entity_action"
        assert found.fields[info.action].kind == kind, word
        for option, field in (("every", info.every), ("cooldown", info.cooldown)):
            assert (field is not None) == (option in POWER_EVENTS[word]), (word, option)
            if field is not None:
                assert found.fields[field].kind == "int", (word, field)
        assert (info.key is not None) == (word == "key"), word
    assert set(dict(BUILD.keys)) == {"primary", "secondary"}
    for role in ("multiple", "execute_command", "and", "actor_action", "target_action"):
        assert BUILD.type(role)


def test_on_is_an_event_in_a_power_and_a_context_block_inside_its_on_blocks() -> None:
    text = (
        "power p {\n"
        "    on tick {\n"
        "        on attacker {\n"
        "            /say hi\n"
        "        }\n"
        "    }\n"
        "}\n"
        "void f() {\n"
        "    on attacker {\n"
        "    }\n"
        "}\n"
    )
    tokens = lex(text_source("main.bcon", text), Diagnostics())
    ons = [token.kind for token in tokens if token.text.startswith("on ") or token.text == "on"]
    assert ons == [TokenKind.KEYWORD, TokenKind.HEADER, TokenKind.HEADER]


def test_a_full_name_is_one_word_only_in_a_line_of_settings() -> None:
    text = (
        "origin fox {\n"
        "    icon minecraft:sweet_berries\n"
        "    choosable in origins:origin\n"
        "}\n"
        "power p {\n"
        "    on tick {\n"
        "        /give @s minecraft:stone\n"
        "    }\n"
        "}\n"
    )
    tokens = lex(text_source("main.bcon", text), Diagnostics())
    names = [token.text for token in tokens if token.kind is TokenKind.FULL_NAME]
    assert names == ["minecraft:sweet_berries", "origins:origin"]


def test_a_power_in_a_file_on_its_own_says_it_needs_the_module() -> None:
    result = check_source(text_source("main.bcon", "power p {\n}\n"))
    assert [d.message for d in result.diagnostics] == ["a `power` block needs the Origins module"]
    assert result.diagnostics[0].hint is not None
    assert "beacon.toml" in result.diagnostics[0].hint


def test_power_is_still_a_name_inside_functions(tmp_path: Path) -> None:
    source = "int power = 1\nvoid f() {\n    power += 1\n}\n"
    assert messages(tmp_path, source) == []


def test_a_mistake_in_a_sub_power_points_into_its_json(tmp_path: Path) -> None:
    source = (
        "const int N = 2\n"
        "power p {\n"
        "    json slow {\n"
        '        "type": "origins:cooldown",\n'
        '        "cooldown": "${N}"\n'
        "    }\n"
        "}\n"
    )
    assert messages(tmp_path, source) == ["5:21 error: `cooldown` must be a whole number"]


def test_a_power_test_follows_what_the_command_gives_back() -> None:
    board = Scoreboard(lower_project(REPO / "tests" / "cases" / "projects" / "module_tests"))
    board.run("_beacon/main/tick-0")
    # Every command gives back 0: nobody has anything, and nothing is said.
    assert [text for text in board.ran if "has" not in text] == []
    # Inside `as @a`, the stand-in writes `@s` as `@a`.
    board.results["power has @a mt:main/smoke"] = 1
    board.results["origin has @a mt:main/extra mt:main/fox"] = 2
    board.results["power has @e[tag=mark_2,limit=1] mt:main/smoke"] = 1
    board.ran.clear()
    board.run("_beacon/main/tick-0")
    said = [text for text in board.ran if "has" not in text]
    assert said == [
        "particle minecraft:smoke ~ ~1 ~ 0.2 0.2 0.2 0 2",
        "say second",
        "say marked",
    ]
    # `power @a mt:main/smoke` outside `as @a` is the same command.
    assert board.get("main:tick-0.any") == 1


def test_the_test_of_a_when_gives_back_1_or_0() -> None:
    board = Scoreboard(lower_project(REPO / "tests" / "cases" / "projects" / "event_conditions"))
    # `on land when (count < 3 && ...)`: the mod runs the function, and the
    # condition holds when it gives back 1.
    for count, answer in [(2, 1), (3, 0), (-7, 1)]:
        board.set("main:count", count)
        board.returned = None
        board.run("_beacon/main/smoke/when-land")
        assert board.returned == answer
    # The block itself gives back nothing.
    board.returned = None
    board.run("_beacon/main/smoke/on-land")
    assert board.returned is None


def test_a_variable_keeps_its_value_across_an_action() -> None:
    board = Scoreboard(lower_project(REPO / "tests" / "cases" / "projects" / "action_lines"))
    for mana, said in [(80, ['tellraw @s "plenty left"']), (50, [])]:
        board.results["resource get @s al:main/mana"] = mana
        # The power runs the code above the action, the action, then the code below.
        board.run("_beacon/main/leap/on-key_primary")
        board.ran.clear()
        board.run("_beacon/main/leap/on-key_primary-2")
        assert board.ran == ["resource change @s al:main/mana -5", *said]


def test_on_start_and_on_stop_never_run_twice_in_a_row() -> None:
    board = Scoreboard(lower_project(REPO / "tests" / "cases" / "projects" / "life_events"))
    summon = 'summon minecraft:block_display ~ ~ ~ {Tags:["legs"]}'
    kill = "kill @e[type=minecraft:block_display,tag=legs]"
    # Apoli runs `gained` and `added` both when a power is granted.
    board.run("_beacon/main/legs/on-start")
    board.run("_beacon/main/legs/on-start")
    assert board.ran == [summon]
    # After `/reload`, and when a player changes dimension.
    board.ran.clear()
    board.run("_beacon/main/legs/restart")
    assert board.ran == [kill, summon]
    # Death, then the entity is removed.
    board.ran.clear()
    board.run("_beacon/main/legs/on-stop")
    board.run("_beacon/main/legs/on-stop")
    assert board.ran == [kill]
    # The stop that is made for a power with only `on start` lets it run again.
    board.ran.clear()
    for half in ("start", "start", "stop", "start"):
        board.run(f"_beacon/main/tail/on-{half}")
    assert board.ran == ["say tail", "say tail"]


def test_a_resource_is_read_and_changed_with_the_commands_of_the_mod() -> None:
    board = Scoreboard(
        lower_project(REPO / "tests" / "cases" / "projects" / "resources_and_toggles")
    )
    # Not enough mana: nothing is changed.
    board.results["resource get @s rt:main/mana"] = 9
    board.set_entity("@s", "rt.main.flying", 1)
    board.run("main/cast")
    assert board.ran == ["resource get @s rt:main/mana"]
    board.ran.clear()
    board.results["resource get @s rt:main/mana"] = 50
    board.set_entity("@s", "rt.main.cost", 4)
    board.run("main/cast")
    assert board.ran == [
        "resource get @s rt:main/mana",
        "resource change @s rt:main/mana -10",
        "resource change @s rt:main/mana 3",
        "resource set @s rt:main/mana 100",
        # The stand-in writes the number a score holds where the score is named.
        "resource operation @s rt:main/mana -= 4",
        "resource operation @s rt:main/mana *= 2",
        "resource operation @s rt:main/mana /= 5",
        # The stand-in keeps no resources, so this reads 50 again, and adds 1.
        "resource get @s rt:main/mana",
        "execute as @a run resource operation @s rt:main/mana = 51",
        "execute as @a run resource change @s rt:main/charge -1",
    ]
    assert board.get_entity("@s", "rt.main.flying") == 0
