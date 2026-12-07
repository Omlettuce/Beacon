"""Lowering: turning the syntax trees of a project into the intermediate representation.

The names used here are fixed by `docs/output.md`.

For the walking skeleton (milestone 2):

- a function `name` in `src/<path>.bcon` becomes `<namespace>:<path>/<name>`
- an `on load` block becomes `<namespace>:_beacon/<path>/load-<n>`, and an
  `on tick` block `<namespace>:_beacon/<path>/tick-<n>`, where `<n>` counts
  the blocks of that kind in the file from 0
- the load and tick tags run those blocks top to bottom within a file, then
  file by file in alphabetical order of path
"""

from __future__ import annotations

from collections.abc import Sequence

from beaconmc.ir import Function, FunctionId, Instruction, Origin, Program, RawCommand
from beaconmc.project import Module
from beaconmc.syntax import Block, Command, EntryBlock, EntryKind, File, FunctionDecl

GENERATED_FOLDER = "_beacon"
"""Everything the compiler makes, as opposed to what the user named, is under this folder."""


def lower(namespace: str, files: Sequence[tuple[Module, File]]) -> Program:
    """Lower a whole project. `files` must be in alphabetical order of path."""
    functions: list[Function] = []
    entries: dict[EntryKind, list[FunctionId]] = {kind: [] for kind in EntryKind}

    for module, file in files:
        counts = dict.fromkeys(EntryKind, 0)
        for item in file.items:
            match item:
                case FunctionDecl():
                    path = f"{module.slashed}/{item.name}"
                case EntryBlock(kind=kind):
                    path = f"{GENERATED_FOLDER}/{module.slashed}/{kind.value}-{counts[kind]}"
                    counts[kind] += 1
                    entries[kind].append(FunctionId(namespace, path))
            functions.append(
                Function(
                    id=FunctionId(namespace, path),
                    origin=Origin(module.source.name, item.span.line, item.header),
                    body=_lower_block(item.body),
                    span=item.span,
                )
            )

    return Program(
        namespace=namespace,
        functions=tuple(functions),
        load=tuple(entries[EntryKind.LOAD]),
        tick=tuple(entries[EntryKind.TICK]),
    )


def _lower_block(block: Block) -> tuple[Instruction, ...]:
    instructions: list[Instruction] = []
    for statement in block.statements:
        match statement:
            case Command(text=text):
                instructions.append(RawCommand(text))
    return tuple(instructions)
