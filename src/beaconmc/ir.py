"""The intermediate representation: a program as Minecraft functions.

The stages before this one deal with Beacon source. The emitter after it
deals with files. In between, a program is a list of functions, each with a
Minecraft name and a list of instructions, plus the functions that the load
and tick tags run.

For the walking skeleton (milestone 2) the only instruction is a raw command.
"""

from __future__ import annotations

from dataclasses import dataclass

from beaconmc.source import Span


@dataclass(frozen=True)
class FunctionId:
    """The name of a Minecraft function: `<namespace>:<path>`."""

    namespace: str
    path: str

    def __str__(self) -> str:
        return f"{self.namespace}:{self.path}"


@dataclass(frozen=True)
class Origin:
    """The piece of source a generated function came from."""

    file: str
    line: int
    text: str

    def __str__(self) -> str:
        return f"{self.file}:{self.line}  {self.text}"


@dataclass(frozen=True)
class RawCommand:
    """A command the user wrote, passed on as it is."""

    text: str


# The kinds of instruction. Milestone 3 adds the rest.
type Instruction = RawCommand


@dataclass(frozen=True)
class Function:
    id: FunctionId
    origin: Origin
    body: tuple[Instruction, ...]
    span: Span
    """The declaration in the source, for messages about this function."""


@dataclass(frozen=True)
class Program:
    namespace: str
    functions: tuple[Function, ...]
    load: tuple[FunctionId, ...]
    """The functions made from `on load` blocks, in the order they run."""
    tick: tuple[FunctionId, ...]
    """The functions made from `on tick` blocks, in the order they run."""


def dump(program: Program) -> str:
    """The program as text, for tests and for looking at by eye.

    program hello

    function hello:main/report
      from src/main.bcon:18  void report()
      raw tellraw @a "hi"

    tag load
      hello:_beacon/main/load-0

    tag tick
      (nothing)
    """
    lines = [f"program {program.namespace}"]
    for function in program.functions:
        lines += ["", f"function {function.id}", f"  from {function.origin}"]
        for instruction in function.body:
            match instruction:
                case RawCommand(text):
                    lines.append(f"  raw {text}")
    for name, entries in (("load", program.load), ("tick", program.tick)):
        lines += ["", f"tag {name}"]
        lines += [f"  {entry}" for entry in entries] or ["  (nothing)"]
    return "\n".join(lines) + "\n"
