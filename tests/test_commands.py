"""The command text of every instruction, in the syntax of Minecraft 1.21.1.

The last part is what those commands need from the game, and what a build
says when the version it is for does not have it.
"""

from pathlib import Path

import pytest

from beaconmc.commands import check_target, command, function_text, needs, storage
from beaconmc.compiler import compile_project
from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.ir import (
    INT_MAX,
    INT_MIN,
    Add,
    AddObjective,
    Call,
    Condition,
    Constant,
    DefineConstant,
    EntityScore,
    Execute,
    Function,
    FunctionId,
    Instruction,
    MacroCall,
    MacroCommand,
    Modifiers,
    Operation,
    Program,
    Random,
    RawCommand,
    ReadData,
    Return,
    ScoreCompare,
    ScoreMatches,
    ScoreText,
    Set,
    Slot,
    StoreCondition,
    StoreMacroArgument,
    StoreResult,
    Template,
)
from beaconmc.ir import (
    Test as MinecraftTest,
)
from beaconmc.source import text_source
from beaconmc.target import Target, features, read_target
from harness import write_project

X = Slot("main:x")
Y = Slot("main:f.y")
COOLDOWN = EntityScore("@s", "demo.main.cooldown")
PIGS = EntityScore("@e[type=pig,limit=1]", "demo.game.mobs.age")
GO = FunctionId("demo", "main/go")
MACRO = FunctionId("demo", "_beacon/main/go/macro-0")


def is_positive(score: Slot | EntityScore) -> Condition:
    return Condition(False, ScoreMatches(score, 1, INT_MAX))


@pytest.mark.parametrize(
    ("instruction", "text"),
    [
        (RawCommand('tellraw @a {"text":"hi"}'), 'tellraw @a {"text":"hi"}'),
        (Set(X, 5), "scoreboard players set #main:x demo.vars 5"),
        (Set(Y, -3), "scoreboard players set #main:f.y demo.vars -3"),
        (Set(COOLDOWN, 100), "scoreboard players set @s demo.main.cooldown 100"),
        (Add(X, 2), "scoreboard players add #main:x demo.vars 2"),
        # `scoreboard players add` does not take a negative number.
        (Add(X, -2), "scoreboard players remove #main:x demo.vars 2"),
        (Add(X, 0), "scoreboard players add #main:x demo.vars 0"),
        (Add(COOLDOWN, -1), "scoreboard players remove @s demo.main.cooldown 1"),
        (
            Operation(X, "=", Y),
            "scoreboard players operation #main:x demo.vars = #main:f.y demo.vars",
        ),
        (
            Operation(X, "*=", Constant(2)),
            "scoreboard players operation #main:x demo.vars *= #2 demo.vars",
        ),
        (
            Operation(X, "%=", Constant(-1)),
            "scoreboard players operation #main:x demo.vars %= #-1 demo.vars",
        ),
        (
            Operation(X, "<", Constant(20)),
            "scoreboard players operation #main:x demo.vars < #20 demo.vars",
        ),
        (
            Operation(X, ">", Y),
            "scoreboard players operation #main:x demo.vars > #main:f.y demo.vars",
        ),
        (
            Operation(X, "><", Y),
            "scoreboard players operation #main:x demo.vars >< #main:f.y demo.vars",
        ),
        (
            Operation(COOLDOWN, "-=", PIGS),
            "scoreboard players operation @s demo.main.cooldown "
            "-= @e[type=pig,limit=1] demo.game.mobs.age",
        ),
        (
            StoreCondition(X, is_positive(Y)),
            "execute store success score #main:x demo.vars "
            "if score #main:f.y demo.vars matches 1..",
        ),
        (
            StoreCondition(COOLDOWN, Condition(True, MinecraftTest("entity @e[type=zombie]"))),
            "execute store success score @s demo.main.cooldown unless entity @e[type=zombie]",
        ),
        (
            Execute((is_positive(X),), RawCommand("say hi")),
            "execute if score #main:x demo.vars matches 1.. run say hi",
        ),
        (
            Execute(
                (
                    Modifiers("as @a at @s"),
                    Condition(True, ScoreCompare(COOLDOWN, "<", X)),
                    Condition(False, MinecraftTest("block ~ ~-1 ~ minecraft:stone")),
                    Modifiers("positioned ~ ~1 ~"),
                ),
                Call(GO),
            ),
            "execute as @a at @s unless score @s demo.main.cooldown < #main:x demo.vars "
            "if block ~ ~-1 ~ minecraft:stone positioned ~ ~1 ~ run function demo:main/go",
        ),
        (Call(GO), "function demo:main/go"),
        (Return(None), "return 0"),
        (Return(Set(X, 1)), "return run scoreboard players set #main:x demo.vars 1"),
        (Return(Call(GO)), "return run function demo:main/go"),
        (
            Execute((is_positive(X),), Return(None)),
            "execute if score #main:x demo.vars matches 1.. run return 0",
        ),
        (
            Execute((is_positive(X),), Return(Set(X, 0))),
            "execute if score #main:x demo.vars matches 1.. "
            "run return run scoreboard players set #main:x demo.vars 0",
        ),
        (
            StoreMacroArgument(0, X),
            "execute store result storage demo:_beacon macro.v0 int 1 "
            "run scoreboard players get #main:x demo.vars",
        ),
        (
            # Where an entity is, as the score of a `float`: the game rounds down.
            ReadData(X, "@s", "Pos[0]", 1000),
            "execute store result score #main:x demo.vars run data get entity @s Pos[0] 1000",
        ),
        (
            ReadData(COOLDOWN, "@e[tag=goal,limit=1]", "Rotation[1]", 1000),
            "execute store result score @s demo.main.cooldown "
            "run data get entity @e[tag=goal,limit=1] Rotation[1] 1000",
        ),
        (
            # With no scale, the game rounds a number down and counts a list.
            ReadData(COOLDOWN, "@s", "Inventory", None),
            "execute store result score @s demo.main.cooldown run data get entity @s Inventory",
        ),
        (
            # What a command gives back, such as how many entities have a power.
            StoreResult(X, "power has @s demo:main/smoke"),
            "execute store result score #main:x demo.vars run power has @s demo:main/smoke",
        ),
        (
            Execute((Modifiers("as @a"),), StoreResult(X, "power has @s demo:main/smoke")),
            "execute as @a store result score #main:x demo.vars run power has @s demo:main/smoke",
        ),
        (
            # `random(1, 6)`: the game draws a number, both ends included.
            Random(X, 1, 6),
            "execute store result score #main:x demo.vars run random value 1..6",
        ),
        (
            # Under `execute as`, each entity gets a number of its own.
            Execute((Modifiers("as @a"),), Random(COOLDOWN, -5, -1)),
            "execute as @a store result score @s demo.main.cooldown run random value -5..-1",
        ),
        (
            # Under `execute as`, the `store` goes into the same command.
            Execute((Modifiers("as @a"),), ReadData(COOLDOWN, "@s", "Health", 1000)),
            "execute as @a store result score @s demo.main.cooldown "
            "run data get entity @s Health 1000",
        ),
        (
            # A `float` is stored as a decimal number: its score divided by 1000.
            StoreMacroArgument(1, X, decimal=True),
            "execute store result storage demo:_beacon macro.v1 double 0.001 "
            "run scoreboard players get #main:x demo.vars",
        ),
        (
            StoreMacroArgument(3, COOLDOWN),
            "execute store result storage demo:_beacon macro.v3 int 1 "
            "run scoreboard players get @s demo.main.cooldown",
        ),
        (
            MacroCall(MACRO),
            "function demo:_beacon/main/go/macro-0 with storage demo:_beacon macro",
        ),
        (MacroCommand(("say ", 0, " of ", 1)), "$say $(v0) of $(v1)"),
        (MacroCommand((0, " ${plain}")), "$$(v0) ${plain}"),
        (
            ScoreText(("tellraw @a [", Slot("main:x"), ',"!"]')),
            'tellraw @a [{"score":{"name":"#main:x","objective":"demo.vars"}},"!"]',
        ),
        (AddObjective("demo.vars", "dummy"), "scoreboard objectives add demo.vars dummy"),
        (
            AddObjective("demo.main.kills", "minecraft.killed:minecraft.zombie"),
            "scoreboard objectives add demo.main.kills minecraft.killed:minecraft.zombie",
        ),
        (DefineConstant(20), "scoreboard players set #20 demo.vars 20"),
        (DefineConstant(-1), "scoreboard players set #-1 demo.vars -1"),
    ],
)
def test_the_command_for_an_instruction(instruction: Instruction, text: str) -> None:
    assert command(instruction, "demo") == text


@pytest.mark.parametrize(
    ("low", "high", "text"),
    [
        (5, 5, "5"),
        (-5, -5, "-5"),
        (1, 9, "1..9"),
        (-3, 3, "-3..3"),
        (INT_MIN, 3, "..3"),
        (2, INT_MAX, "2.."),
        (INT_MIN, INT_MIN, "-2147483648"),
        (INT_MAX, INT_MAX, "2147483647"),
        (INT_MIN, INT_MAX, "-2147483648.."),
    ],
)
def test_ranges(low: int, high: int, text: str) -> None:
    condition = Condition(False, ScoreMatches(X, low, high))
    written = command(Execute((condition,), RawCommand("say hi")), "demo")
    assert written == f"execute if score #main:x demo.vars matches {text} run say hi"


@pytest.mark.parametrize("comparison", ["<", "<=", "=", ">=", ">"])
def test_comparing_two_scores(comparison: str) -> None:
    condition = Condition(False, ScoreCompare(X, comparison, Constant(7)))
    assert command(StoreCondition(Y, condition), "demo") == (
        "execute store success score #main:f.y demo.vars "
        f"if score #main:x demo.vars {comparison} #7 demo.vars"
    )


def test_the_namespace_names_the_objective_and_the_storage() -> None:
    assert storage("my_pack") == "my_pack:_beacon"
    assert command(Set(X, 1), "my_pack") == "scoreboard players set #main:x my_pack.vars 1"
    assert command(StoreMacroArgument(0, X), "my_pack") == (
        "execute store result storage my_pack:_beacon macro.v0 int 1 "
        "run scoreboard players get #main:x my_pack.vars"
    )


def test_a_function_file_is_a_comment_and_one_command_on_each_line() -> None:
    function = Function(GO, "src/main.bcon:3  void go()", (Set(X, 1), RawCommand("say hi")))
    assert function_text(function, "demo") == (
        "# src/main.bcon:3  void go()\nscoreboard players set #main:x demo.vars 1\nsay hi\n"
    )


def test_a_function_without_instructions_is_only_its_comment() -> None:
    function = Function(GO, "src/main.bcon:3  void go()", ())
    assert function_text(function, "demo") == "# src/main.bcon:3  void go()\n"


# --- text with values from the game in it ------------------------------------

TAGGED = EntityScore(Template(("@e[tag=t", 0, ",limit=1]")), "demo.main.cooldown")


@pytest.mark.parametrize(
    ("instruction", "text"),
    [
        (Set(TAGGED, 3), "$scoreboard players set @e[tag=t$(v0),limit=1] demo.main.cooldown 3"),
        (Add(TAGGED, -1), "$scoreboard players remove @e[tag=t$(v0),limit=1] demo.main.cooldown 1"),
        (
            Operation(X, "=", TAGGED),
            "$scoreboard players operation #main:x demo.vars = "
            "@e[tag=t$(v0),limit=1] demo.main.cooldown",
        ),
        (
            StoreCondition(
                Y, Condition(False, MinecraftTest(Template(("entity @e[distance=..", 0, "]"))))
            ),
            "$execute store success score #main:f.y demo.vars if entity @e[distance=..$(v0)]",
        ),
        (
            ReadData(X, Template(("@e[tag=t", 0, ",limit=1]")), "Pos[2]", 1000),
            "$execute store result score #main:x demo.vars "
            "run data get entity @e[tag=t$(v0),limit=1] Pos[2] 1000",
        ),
        (
            Execute(
                (Modifiers(Template(("as @e[tag=t", 0, "] positioned ~ ~", 1, " ~"))),), Call(GO)
            ),
            "$execute as @e[tag=t$(v0)] positioned ~ ~$(v1) ~ run function demo:main/go",
        ),
        # The mark goes at the start of the line, whatever part holds the value.
        (
            Execute(
                (Modifiers("as @a"), is_positive(X)),
                Execute((Condition(True, ScoreMatches(TAGGED, 1, 1)),), RawCommand("say hi")),
            ),
            "$execute as @a if score #main:x demo.vars matches 1.. "
            "run execute unless score @e[tag=t$(v0),limit=1] demo.main.cooldown matches 1 "
            "run say hi",
        ),
        (
            Execute((is_positive(X),), Return(Set(TAGGED, 0))),
            "$execute if score #main:x demo.vars matches 1.. run return run "
            "scoreboard players set @e[tag=t$(v0),limit=1] demo.main.cooldown 0",
        ),
    ],
)
def test_a_line_with_inserted_values_is_a_macro_line(instruction: Instruction, text: str) -> None:
    assert command(instruction, "demo") == text


def test_a_line_without_inserted_values_has_no_macro_mark() -> None:
    assert command(Execute((Modifiers("as @a"),), Set(COOLDOWN, 1)), "demo") == (
        "execute as @a run scoreboard players set @s demo.main.cooldown 1"
    )


# --- what the commands need from the game ---------------------------------------

NEEDS: list[tuple[Instruction, set[str]]] = [
    (RawCommand("say hi"), {"commands"}),
    (Set(X, 5), {"commands"}),
    (Add(X, -2), {"commands"}),
    (Operation(X, "=", Y), {"commands"}),
    (StoreCondition(X, is_positive(Y)), {"commands"}),
    (Execute((is_positive(X),), RawCommand("say hi")), {"commands"}),
    (Call(GO), {"commands"}),
    (AddObjective("demo.vars", "dummy"), {"commands"}),
    (DefineConstant(20), {"commands"}),
    (Return(None), {"commands", "return"}),
    (Execute((is_positive(X),), Return(None)), {"commands", "return"}),
    (Return(Set(X, 1)), {"commands", "return", "return_run"}),
    (Execute((is_positive(X),), Return(Call(GO))), {"commands", "return", "return_run"}),
    (StoreMacroArgument(0, X), {"commands", "storage"}),
    (ReadData(X, "@s", "Pos[0]", 1000), {"commands", "data"}),
    (StoreResult(X, "power has @s demo:main/smoke"), {"commands"}),
    (Random(X, 0, 3), {"commands", "random"}),
    (Execute((Modifiers("as @a"),), Random(X, 0, 3)), {"commands", "random"}),
    (
        StoreResult(X, Template(("power has @e[tag=t", 0, "] demo:main/smoke"))),
        {"commands", "macros"},
    ),
    (Execute((Modifiers("as @a"),), ReadData(X, "@s", "Air", None)), {"commands", "data"}),
    (
        ReadData(X, Template(("@e[tag=t", 0, ",limit=1]")), "Pos[0]", 1000),
        {"commands", "data", "macros"},
    ),
    (MacroCall(MACRO), {"commands", "macros"}),
    (MacroCommand(("say ", 0)), {"commands", "macros"}),
    # Text that shows a score is how a version without macros shows a value.
    (ScoreText(("tellraw @a ", Slot("main:x"))), {"commands"}),
    # A header with a value from the game makes its line a macro line.
    (Execute((Modifiers(Template(("as @e[tag=t_", 0, "]"))),), Call(GO)), {"commands", "macros"}),
    (Return(MacroCall(MACRO)), {"commands", "return", "return_run", "macros"}),
]


@pytest.mark.parametrize(("instruction", "needed"), NEEDS)
def test_what_a_line_needs_from_the_game(instruction: Instruction, needed: set[str]) -> None:
    assert set(needs(instruction)) == needed
    assert needed <= set(features())


def version(number: str) -> Target:
    """A version from before 1.21, with the folder names packs had then."""
    text = (
        f'version = "{number}"\n'
        "pack_format = 15\n"
        "\n[folders]\n"
        'function = "functions"\n'
        'function_tag = "tags/functions"\n'
    )
    return read_target(text, f"{number}.toml", number)


SOURCE = text_source("src/main.bcon", "void go() {\n}\n\nvoid other() {\n}\n")
PROGRAM = Program(
    "demo",
    (
        Function(FunctionId("demo", "_beacon/setup"), "setup", (AddObjective("demo.vars", "x"),)),
        Function(GO, "go", (Return(None), MacroCall(MACRO)), SOURCE.span(0, 9)),
        # Made for a block of `go`, so it has no place of its own in the source.
        Function(MACRO, "macro", (MacroCommand(("say ", 0)),)),
        Function(
            FunctionId("demo", "main/other"),
            "other",
            (Execute((is_positive(X),), Return(Set(X, 0))), MacroCall(MACRO), Random(X, 1, 6)),
            SOURCE.span(15, 27),
        ),
    ),
    load=(),
    tick=(),
)


def reported(target: Target) -> list[tuple[str, int, str | None]]:
    """What `PROGRAM` needs that a version lacks: each message, its line and its hint."""
    diagnostics = Diagnostics()
    check_target(PROGRAM, target, SOURCE.span(3, 4), diagnostics)
    return [(item.message, item.span.line, item.hint) for item in diagnostics.in_order()]


def test_a_program_is_fine_for_a_version_that_has_what_it_needs() -> None:
    assert reported(version("1.20.3")) == []
    assert reported(version("1.21")) == []


def test_what_a_version_lacks_is_reported_once_where_it_is_first_needed() -> None:
    assert reported(version("1.20.2")) == [
        (
            "Minecraft 1.20.2 does not have `return run`",
            4,
            "Beacon needs this for a `return`, `break` or `continue` inside an `if` or a loop, "
            "and it came with Minecraft 1.20.3. Build for that version or a newer one.",
        )
    ]
    assert reported(version("1.20.1")) == [
        (
            "Minecraft 1.20.1 does not have macro functions",
            1,
            "Beacon needs this for inserting a value from the game with `${...}` anywhere but in "
            "the words of text, "
            "and it came with Minecraft 1.20.2. Build for that version or a newer one.",
        ),
        (
            "Minecraft 1.20.1 does not have `return run`",
            4,
            "Beacon needs this for a `return`, `break` or `continue` inside an `if` or a loop, "
            "and it came with Minecraft 1.20.3. Build for that version or a newer one.",
        ),
        (
            "Minecraft 1.20.1 does not have the `random` command",
            4,
            "Beacon needs this for `random(low, high)`, "
            "and it came with Minecraft 1.20.2. Build for that version or a newer one.",
        ),
    ]


def test_every_feature_has_a_message_of_its_own() -> None:
    found = {message: line for message, line, _ in reported(version("1.12"))}
    assert found == {
        # The setup function is the first to need commands at all. It has no
        # place in the source, so this one is reported where the caller says.
        "Minecraft 1.12 does not have datapacks, or the `execute` and `scoreboard` commands "
        "as they are written now": 1,
        "Minecraft 1.12 does not have the `return` command": 1,
        "Minecraft 1.12 does not have macro functions": 1,
        "Minecraft 1.12 does not have `return run`": 4,
        "Minecraft 1.12 does not have the `random` command": 4,
    }
    hints = [hint for _, _, hint in reported(version("1.14"))]
    assert hints[0] == (
        "Beacon needs this for `return`, `break` and `continue`, "
        "and it came with Minecraft 1.20. Build for that version or a newer one."
    )


COUNT = """\
int n = 2

void count() {
    as @e[limit=${n}] {
        /say hi
    }
}
"""


def test_a_project_is_not_built_for_a_version_that_lacks_what_it_needs(tmp_path: Path) -> None:
    files = {"beacon.toml": 'namespace = "demo"\n', "src/main.bcon": COUNT}
    root = write_project(tmp_path, files)
    result = compile_project(root, version("1.20.1"))
    assert result.pack is None
    assert render_all(result.diagnostics) == (
        "src/main.bcon:3:1: error: Minecraft 1.20.1 does not have macro functions\n"
        "    3 | void count() {\n"
        "      | ^^^^^^^^^^^^\n"
        "  hint: Beacon needs this for inserting a value from the game with `${...}` anywhere "
        "but in the words of text, and it came with Minecraft 1.20.2. Build for that version "
        "or a newer one.\n"
    )

    # One version later it builds, into the folders that version reads.
    built = compile_project(root, version("1.20.2"))
    assert built.pack is not None, render_all(built.diagnostics)
    assert "data/demo/functions/main/count.mcfunction" in built.pack.files
