"""Minecraft's own list of commands for one version: the command tree.

The game can write out every command it has, as a tree. Under the root is
one node for each command. Under a node is what can come next: a fixed word
(a *literal*, such as `players` after `scoreboard`) or a value (an
*argument*, such as the selector after `kill`). An argument names the
*parser* that reads it, `minecraft:entity` for a selector, and that is all
the tree says about what the value looks like.

The data file of a version is that tree as the game's data generator writes
it. `commandcheck.py` reads commands against it.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, cast


class CommandTreeError(Exception):
    """The data file of a command tree is wrong. Not a mistake in the user's project."""


@dataclass(frozen=True, eq=False)
class Node:
    """One word or value of a command, and what can follow it."""

    name: str
    """The word itself for a literal, the name Minecraft gives the value for
    an argument (`targets`), and nothing for the root."""
    literal: bool
    """Whether this is a fixed word. The root counts as one."""
    parser: str | None = None
    """For an argument: what reads it, such as `minecraft:entity`."""
    properties: Mapping[str, object] = field(default_factory=dict[str, object])
    """What the tree says about an argument beyond its parser, such as the
    least and the greatest number."""
    executable: bool = False
    """Whether a command may end here."""
    redirect: tuple[str, ...] | None = None
    """The path, from the root, of the node whose children follow this one
    instead of its own. `tp` carries on as `teleport` does."""
    children: Mapping[str, Node] = field(default_factory=dict[str, "Node"])

    @property
    def literals(self) -> tuple[Node, ...]:
        return tuple(child for child in self.children.values() if child.literal)

    @property
    def arguments(self) -> tuple[Node, ...]:
        return tuple(child for child in self.children.values() if not child.literal)


def follow(node: Node, root: Node) -> Node:
    """The node whose children can come after `node`.

    That is the node itself, unless it sends the command on somewhere else.
    The tree leaves out a redirect to the root, so a node that has no
    children, is not the end of a command and names no other node is one:
    `execute run` is written that way, and a whole command follows it.
    """
    if node.redirect is not None:
        found = root
        for name in node.redirect:
            found = found.children[name]
        return found
    if not node.children and not node.executable and node is not root:
        return root
    return node


def read_tree(text: str, name: str) -> Node:
    """Read the text of a command tree. `name` is the file's name, for a message about it."""
    try:
        data: Any = json.loads(text)
    except json.JSONDecodeError as error:
        raise CommandTreeError(f"{name}: {error}") from error
    if not isinstance(data, dict) or cast(dict[str, Any], data).get("type") != "root":
        raise CommandTreeError(f'{name}: the tree must start with a node of type "root"')
    root = _node("", cast(dict[str, Any], data), name, ())
    _check_redirects(root, root, name)
    return root


def _node(node_name: str, data: dict[str, Any], name: str, path: tuple[str, ...]) -> Node:
    where = " ".join(path) or "the root"
    kind = data.get("type")
    if kind not in ("root", "literal", "argument"):
        raise CommandTreeError(f"{name}: {where} has the unknown type {kind!r}")
    parser = data.get("parser")
    if kind == "argument" and not isinstance(parser, str):
        raise CommandTreeError(f"{name}: the argument {where} names no parser")
    properties = data.get("properties", {})
    if not isinstance(properties, dict):
        raise CommandTreeError(f"{name}: the properties of {where} must be a table")
    redirect = data.get("redirect")
    if redirect is not None and not (
        isinstance(redirect, list)
        and all(isinstance(part, str) for part in cast(list[Any], redirect))
    ):
        raise CommandTreeError(f"{name}: the redirect of {where} must be a list of names")
    found = data.get("children", {})
    if not isinstance(found, dict):
        raise CommandTreeError(f"{name}: the children of {where} must be a table")
    children: dict[str, Node] = {}
    for child_name, child in cast(dict[Any, Any], found).items():
        if not isinstance(child_name, str) or not isinstance(child, dict):
            raise CommandTreeError(f"{name}: {where} has a child that is not a node")
        children[child_name] = _node(
            child_name, cast(dict[str, Any], child), name, (*path, child_name)
        )
    return Node(
        name=node_name,
        literal=kind != "argument",
        parser=parser if kind == "argument" else None,
        properties=cast(dict[str, object], properties),
        executable=data.get("executable") is True,
        redirect=None if redirect is None else tuple(cast(list[str], redirect)),
        children=children,
    )


def _check_redirects(node: Node, root: Node, name: str) -> None:
    """Every redirect must name a node that is there, so that `follow` cannot fail."""
    if node.redirect is not None:
        found = root
        for part in node.redirect:
            if part not in found.children:
                path = " ".join(node.redirect)
                raise CommandTreeError(f"{name}: a redirect names `{path}`, which is not there")
            found = found.children[part]
    for child in node.children.values():
        _check_redirects(child, root, name)
