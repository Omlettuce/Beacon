"""Minecraft's list of commands for a version, as the compiler reads it."""

import json

import pytest

from beaconmc.commandtree import CommandTreeError, Node, follow, read_tree
from beaconmc.target import load_target


def tree() -> Node:
    commands = load_target().commands
    assert commands is not None
    return commands


def at(*path: str) -> Node:
    """The node of the 1.21.1 tree that a path of names leads to."""
    node = tree()
    for name in path:
        node = node.children[name]
    return node


SMALL = {
    "type": "root",
    "children": {
        "say": {
            "type": "literal",
            "children": {
                "message": {"type": "argument", "parser": "minecraft:message", "executable": True}
            },
        },
        "speak": {"type": "literal", "redirect": ["say"]},
        "run": {"type": "literal"},
    },
}


def small(**changes: object) -> str:
    """The text of a small tree, with the node `say` changed."""
    data = json.loads(json.dumps(SMALL))
    data["children"]["say"].update(changes)
    return json.dumps(data)


# --- the tree of 1.21.1 ------------------------------------------------------


def test_the_tree_of_1_21_1_has_minecrafts_commands() -> None:
    root = tree()
    assert root.literal and root.name == ""
    assert len(root.children) == 83
    for name in ("say", "execute", "scoreboard", "function", "return", "tp"):
        assert root.children[name].literal


def test_a_command_that_needs_nothing_more_can_end() -> None:
    assert at("seed").executable
    assert not at("seed").children
    assert not at("say").executable


def test_an_argument_names_what_reads_it() -> None:
    targets = at("kill", "targets")
    assert not targets.literal
    assert targets.parser == "minecraft:entity"
    assert targets.properties == {"type": "entities", "amount": "multiple"}
    assert targets.executable


def test_the_least_and_the_most_of_a_number_are_kept() -> None:
    amplifier = at("effect", "give", "targets", "effect", "seconds", "amplifier")
    assert amplifier.parser == "brigadier:integer"
    assert amplifier.properties == {"min": 0, "max": 255}


def test_fixed_words_and_values_are_told_apart() -> None:
    node = at("time", "set")
    assert sorted(child.name for child in node.literals) == ["day", "midnight", "night", "noon"]
    assert [child.name for child in node.arguments] == ["time"]


# --- what follows a node -----------------------------------------------------


def test_a_node_is_followed_by_its_own_children() -> None:
    node = at("scoreboard", "players")
    assert follow(node, tree()) is node


def test_tp_carries_on_as_teleport_does() -> None:
    assert at("tp").redirect == ("teleport",)
    assert follow(at("tp"), tree()) is at("teleport")


def test_a_part_of_execute_is_followed_by_another() -> None:
    assert follow(at("execute", "as", "targets"), tree()) is at("execute")


@pytest.mark.parametrize("command", ["execute", "return"])
def test_a_whole_command_follows_run(command: str) -> None:
    run = at(command, "run")
    assert not run.children and not run.executable and run.redirect is None
    assert follow(run, tree()) is tree()


def test_nothing_follows_a_command_that_is_complete() -> None:
    assert follow(at("seed"), tree()) is at("seed")


# --- reading a tree ----------------------------------------------------------


def test_a_small_tree() -> None:
    root = read_tree(json.dumps(SMALL), "small.json")
    assert sorted(root.children) == ["run", "say", "speak"]
    assert follow(root.children["speak"], root) is root.children["say"]
    assert follow(root.children["run"], root) is root


def test_what_the_compiler_does_not_know_about_a_node_is_left_out() -> None:
    root = read_tree(small(required_level=2), "small.json")
    assert root.children["say"].literal


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("{", r"small\.json: "),
        ("[]", r'small\.json: the tree must start with a node of type "root"'),
        ('{"type": "literal"}', r'the tree must start with a node of type "root"'),
        (small(type="word"), r"small\.json: say has the unknown type 'word'"),
        (small(type="argument"), r"the argument say names no parser"),
        (small(properties=[]), r"the properties of say must be a table"),
        (small(redirect="say"), r"the redirect of say must be a list of names"),
        (small(redirect=[1]), r"the redirect of say must be a list of names"),
        (small(children=[]), r"the children of say must be a table"),
        (small(children={"message": "text"}), r"say has a child that is not a node"),
        (small(redirect=["shout"]), r"a redirect names `shout`, which is not there"),
    ],
)
def test_a_tree_that_is_wrong(text: str, message: str) -> None:
    with pytest.raises(CommandTreeError, match=message):
        read_tree(text, "small.json")
