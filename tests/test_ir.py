"""The intermediate representation: its text dump and the check for malformed programs."""

from typing import cast

import pytest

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
    Origin,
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
    arguments,
    check,
    dump,
    is_macro,
    operands,
    show,
    texts,
    variables_objective,
    walk,
)
from beaconmc.ir import (
    Test as MinecraftTest,
)

X = Slot("main:x")
Y = Slot("main:f.y")
COOLDOWN = EntityScore("@s", "demo.main.cooldown")
SETUP = FunctionId("demo", "_beacon/setup")
GO = FunctionId("demo", "main/go")
OTHER = FunctionId("demo", "main/other")
MACRO = FunctionId("demo", "_beacon/main/go/macro-0")

POSITIVE = Condition(False, ScoreMatches(X, 1, INT_MAX))


def function(name: FunctionId, *body: Instruction) -> Function:
    return Function(name, f"made for {name}", body)


def program(*body: Instruction, extra: tuple[Function, ...] = ()) -> Program:
    """A program whose function `demo:main/go` has this body, with a setup that fits most tests."""
    setup = function(
        SETUP,
        AddObjective("demo.vars", "dummy"),
        AddObjective("demo.main.cooldown", "dummy"),
        DefineConstant(2),
    )
    return Program("demo", (setup, function(GO, *body), *extra), (), (), SETUP)


# --- text --------------------------------------------------------------------


def test_names() -> None:
    assert str(GO) == "demo:main/go"
    assert str(Origin("src/main.bcon", 7, "on load")) == "src/main.bcon:7  on load"
    assert variables_objective("my_pack") == "my_pack.vars"


@pytest.mark.parametrize(
    ("instruction", "text"),
    [
        (RawCommand("say hi"), "raw say hi"),
        (Set(X, 5), "set #main:x 5"),
        (Add(COOLDOWN, -1), "add @s.demo.main.cooldown -1"),
        (Operation(X, "+=", Constant(2)), "#main:x += 2"),
        (Operation(X, "=", COOLDOWN), "#main:x = @s.demo.main.cooldown"),
        (StoreCondition(Y, POSITIVE), "#main:f.y = if #main:x in 1.."),
        (
            StoreCondition(Y, Condition(True, ScoreMatches(X, INT_MIN, 0))),
            "#main:f.y = unless #main:x in ..0",
        ),
        (StoreCondition(Y, Condition(False, ScoreMatches(X, 3, 3))), "#main:f.y = if #main:x in 3"),
        (
            StoreCondition(Y, Condition(False, ScoreCompare(X, "<", Y))),
            "#main:f.y = if #main:x < #main:f.y",
        ),
        (
            Execute(
                (Modifiers("as @a"), Condition(True, MinecraftTest("entity @s[tag=a]")), POSITIVE),
                Call(GO),
            ),
            "context as @a, unless test entity @s[tag=a], if #main:x in 1..: call demo:main/go",
        ),
        (Return(None), "return"),
        (Return(Set(X, 0)), "return after set #main:x 0"),
        (ReadData(X, "@s", "Pos[0]", 1000), "#main:x = data @s Pos[0] * 1000"),
        (ReadData(X, "@s", "Inventory", None), "#main:x = data @s Inventory"),
        (
            StoreResult(X, "power has @s demo:main/smoke"),
            "#main:x = result power has @s demo:main/smoke",
        ),
        (
            ReadData(COOLDOWN, Template(("@e[tag=t", 0, ",limit=1]")), "Rotation[1]", 1000),
            "@s.demo.main.cooldown = data @e[tag=t<0>,limit=1] Rotation[1] * 1000",
        ),
        (Random(X, 850, 1100), "#main:x = random 850..1100"),
        (StoreMacroArgument(1, X), "argument 1 = #main:x"),
        (StoreMacroArgument(1, X, decimal=True), "argument 1 = #main:x as float"),
        (MacroCall(MACRO), "call macro demo:_beacon/main/go/macro-0"),
        (MacroCommand(("say ", 0, " of ", 1)), "macro say <0> of <1>"),
        (ScoreText(('tellraw @a ["x is ",', X, "]")), 'text tellraw @a ["x is ",<#main:x>]'),
        (AddObjective("demo.vars", "dummy"), "objective demo.vars dummy"),
        (DefineConstant(-1), "constant -1"),
    ],
)
def test_one_instruction_as_text(instruction: Instruction, text: str) -> None:
    assert show(instruction) == text


def test_dump_of_a_program() -> None:
    load = FunctionId("demo", "_beacon/main/load-0")
    made = Program(
        "demo",
        (
            function(SETUP, AddObjective("demo.vars", "dummy")),
            function(load, Set(X, 1), Call(GO)),
            function(GO),
        ),
        (load,),
        (),
        SETUP,
    )
    assert dump(made) == (
        "program demo\n"
        "\n"
        "function demo:_beacon/setup\n"
        "  # made for demo:_beacon/setup\n"
        "  objective demo.vars dummy\n"
        "\n"
        "function demo:_beacon/main/load-0\n"
        "  # made for demo:_beacon/main/load-0\n"
        "  set #main:x 1\n"
        "  call demo:main/go\n"
        "\n"
        "function demo:main/go\n"
        "  # made for demo:main/go\n"
        "\n"
        "tag load\n"
        "  demo:_beacon/setup\n"
        "  demo:_beacon/main/load-0\n"
        "\n"
        "tag tick\n"
        "  (nothing)\n"
    )


# --- looking inside instructions ---------------------------------------------


def test_walk_goes_into_execute_and_return() -> None:
    inner = Set(X, 0)
    leave = Return(inner)
    outer = Execute((POSITIVE,), leave)
    assert list(walk(outer)) == [outer, leave, inner]
    assert list(walk(Return(None))) == [Return(None)]
    assert list(walk(inner)) == [inner]


def test_operands_are_the_scores_an_instruction_uses_itself() -> None:
    assert list(operands(Set(X, 1))) == [X]
    assert list(operands(Add(COOLDOWN, 1))) == [COOLDOWN]
    assert list(operands(Operation(X, "+=", Constant(2)))) == [X, Constant(2)]
    assert list(operands(StoreCondition(Y, POSITIVE))) == [Y, X]
    compare = Condition(False, ScoreCompare(COOLDOWN, "<", Constant(5)))
    test = Condition(False, MinecraftTest("entity @s"))
    # Not the `Y` of the instruction that the execute runs.
    assert list(operands(Execute((compare, Modifiers("as @a"), test), Set(Y, 1)))) == [
        COOLDOWN,
        Constant(5),
    ]
    assert list(operands(StoreMacroArgument(0, Y))) == [Y]
    # The score that takes the number. What is read is not a score.
    assert list(operands(ReadData(Y, "@s", "Pos[0]", 1000))) == [Y]
    assert list(operands(Call(GO))) == []
    assert list(operands(RawCommand("say hi"))) == []
    assert list(operands(ScoreText(("tellraw @a [", X, ",", Y, "]")))) == [X, Y]


# --- the check ---------------------------------------------------------------


def test_a_program_that_is_put_together_right() -> None:
    macro = function(MACRO, MacroCommand(("say ", 0)))
    made = program(
        Set(X, 1),
        Add(COOLDOWN, -1),
        Operation(X, "*=", Constant(2)),
        StoreCondition(Y, POSITIVE),
        Execute((Modifiers("as @a"), POSITIVE), Call(OTHER)),
        Execute((POSITIVE,), Return(Set(X, 0))),
        StoreMacroArgument(0, X),
        MacroCall(MACRO),
        RawCommand("say hi"),
        Return(None),
        extra=(function(OTHER), macro),
    )
    assert check(made) == []


def test_a_program_without_setup_can_only_run_plain_commands() -> None:
    plain = Program("demo", (function(GO, RawCommand("say hi")),), (GO,), (GO,))
    assert check(plain) == []
    with_score = Program("demo", (function(GO, Set(X, 1)),), (), ())
    assert check(with_score) == ["demo:main/go: setup does not create objective demo.vars"]


# A `Constant` where only a score that can be written is allowed.
WRONG_TARGET = cast("Slot", Constant(2))


@pytest.mark.parametrize(
    ("body", "problem"),
    [
        ((Set(X, INT_MAX + 1),), "`set #main:x 2147483648`: the number does not fit in a score"),
        ((Set(WRONG_TARGET, 1),), "`set 2 1`: a constant cannot be written to"),
        (
            (Add(X, INT_MIN),),
            "`add #main:x -2147483648`: the amount cannot be written as add or remove",
        ),
        ((Add(WRONG_TARGET, 1),), "`add 2 1`: a constant cannot be written to"),
        ((Operation(X, "**=", Y),), "`#main:x **= #main:f.y`: `**=` is not an operation"),
        ((Operation(WRONG_TARGET, "=", X),), "`2 = #main:x`: a constant cannot be written to"),
        # A swap writes to both of its scores.
        ((Operation(X, "><", WRONG_TARGET),), "`#main:x >< 2`: a constant cannot be written to"),
        (
            (StoreCondition(Y, Condition(False, ScoreMatches(X, 5, 1))),),
            "`#main:f.y = if #main:x in 5..1`: the range 5..1 is not a range of scores",
        ),
        (
            (StoreCondition(Y, Condition(False, ScoreCompare(X, "!=", Y))),),
            "`#main:f.y = if #main:x != #main:f.y`: `!=` is not a comparison of scores",
        ),
        (
            (StoreCondition(Y, Condition(False, MinecraftTest("  "))),),
            "`#main:f.y = if test   `: the test is empty",
        ),
        (
            (Execute((), RawCommand("say hi")),),
            "`: raw say hi`: an execute needs a condition or a context",
        ),
        (
            (Execute((POSITIVE,), Execute((POSITIVE,), RawCommand("say hi"))),),
            "`if #main:x in 1..: if #main:x in 1..: raw say hi`: "
            "an execute inside an execute should be one execute",
        ),
        (
            (Execute((Modifiers(" "),), RawCommand("say hi")),),
            "`context  : raw say hi`: the context is empty",
        ),
        (
            (Call(FunctionId("demo", "main/missing")),),
            "`call demo:main/missing`: there is no such function",
        ),
        ((Return(Return(None)),), "`return after return`: a return inside a return"),
        (
            (MacroCall(FunctionId("demo", "main/missing")),),
            "`call macro demo:main/missing`: there is no such function",
        ),
        ((MacroCall(OTHER),), "`call macro demo:main/other`: the function is not a macro"),
        ((RawCommand(" "),), "`raw  `: a command must be one line that is not empty"),
        (
            (RawCommand("say a\nsay b"),),
            "`raw say a\nsay b`: a command must be one line that is not empty",
        ),
        (
            (Set(Slot("main:x"), 1), AddObjective("demo.more", "dummy")),
            "only setup may run `objective demo.more dummy`",
        ),
        ((DefineConstant(7),), "only setup may run `constant 7`"),
        (
            (Random(X, 3, 3),),
            "`#main:x = random 3..3`: `random value` needs 2 to 2147483646 numbers "
            "in a score's range",
        ),
        (
            (Random(X, -2147483648, 0),),
            "`#main:x = random -2147483648..0`: `random value` needs 2 to 2147483646 numbers "
            "in a score's range",
        ),
        (
            (ReadData(X, " ", "Pos[0]", 1000),),
            "`#main:x = data   Pos[0] * 1000`: reading data needs an entity and a path",
        ),
        (
            (ReadData(X, "@s", "", 1000),),
            "`#main:x = data @s  * 1000`: reading data needs an entity and a path",
        ),
        (
            (ReadData(X, "@s", "Pos[0]", 0),),
            "`#main:x = data @s Pos[0] * 0`: the scale has to be 1 or more",
        ),
        (
            (ReadData(EntityScore("@s", "demo.main.unknown"), "@s", "Pos[0]", 1000),),
            "setup does not create objective demo.main.unknown",
        ),
        ((Operation(X, "+=", Constant(9)),), "setup does not define constant 9"),
        (
            (Set(EntityScore("@s", "demo.main.unknown"), 1),),
            "setup does not create objective demo.main.unknown",
        ),
        (
            (Execute((POSITIVE,), AddObjective("demo.vars", "dummy")),),
            "`objective demo.vars dummy` cannot be inside another",
        ),
        (
            (ScoreText(('tellraw @a "x"',)),),
            '`text tellraw @a "x"`: text that shows scores must show at least one',
        ),
        (
            (ScoreText((X,)),),
            "`text <#main:x>`: a command must be one line that is not empty",
        ),
    ],
)
def test_a_malformed_instruction_is_found(body: tuple[Instruction, ...], problem: str) -> None:
    assert f"demo:main/go: {problem}" in check(program(*body, extra=(function(OTHER),)))


def test_macro_functions_and_their_calls() -> None:
    macro = function(MACRO, MacroCommand(("say ", 0, " and ", 1)))

    assert check(program(Call(MACRO), extra=(macro,))) == [
        "demo:main/go: `call demo:_beacon/main/go/macro-0`: "
        "a macro function must be called as a macro"
    ]
    assert check(program(StoreMacroArgument(0, X), MacroCall(MACRO), extra=(macro,))) == [
        "demo:main/go: `call macro demo:_beacon/main/go/macro-0`: "
        "argument 1 was not stored before the call"
    ]
    # What was stored for one call does not count for the next.
    twice = program(
        StoreMacroArgument(0, X),
        StoreMacroArgument(1, X),
        MacroCall(MACRO),
        MacroCall(MACRO),
        extra=(macro,),
    )
    assert check(twice) == [
        "demo:main/go: `call macro demo:_beacon/main/go/macro-0`: "
        "argument 0 was not stored before the call",
        "demo:main/go: `call macro demo:_beacon/main/go/macro-0`: "
        "argument 1 was not stored before the call",
    ]

    two_lines = function(MACRO, MacroCommand(("say ", 0)), RawCommand("say hi"))
    assert "demo:_beacon/main/go/macro-0: a macro command must be the only instruction" in check(
        program(StoreMacroArgument(0, X), MacroCall(MACRO), extra=(two_lines,))
    )
    no_value = function(MACRO, MacroCommand(("say hi",)))
    assert check(program(extra=(no_value,))) == [
        "demo:_beacon/main/go/macro-0: `macro say hi`: "
        "a macro command must insert at least one value"
    ]
    inside = program(Execute((POSITIVE,), MacroCommand(("say ", 0))))
    assert "demo:main/go: `macro say <0>` cannot be inside another" in check(inside)


def test_the_parts_of_a_program_must_fit_together() -> None:
    go = function(GO)
    missing = FunctionId("demo", "main/missing")

    assert check(Program("demo", (go, go), (), ())) == [
        "demo:main/go: there are two functions with this name"
    ]
    assert check(Program("demo", (go,), (missing,), (GO, missing))) == [
        "tag load: demo:main/missing is not a function of the program",
        "tag tick: demo:main/missing is not a function of the program",
    ]
    assert check(Program("demo", (go,), (), (), SETUP)) == [
        "setup: demo:_beacon/setup is not a function of the program"
    ]
    track = FunctionId("demo", "_beacon/track")
    assert check(Program("demo", (go,), (), (), track=track)) == [
        "track: demo:_beacon/track is not a function of the program"
    ]
    elsewhere = function(FunctionId("other", "main/go"))
    assert check(Program("demo", (elsewhere,), (), ())) == [
        "other:main/go: is not in the namespace of the program"
    ]


# --- text with values from the game in it ------------------------------------

TAGGED = Template(("@e[tag=t", 0, ",limit=1]"))
LIVES = EntityScore(TAGGED, "demo.main.cooldown")


@pytest.mark.parametrize(
    ("instruction", "shown"),
    [
        (Set(LIVES, 3), "set @e[tag=t<0>,limit=1].demo.main.cooldown 3"),
        (Operation(X, "=", LIVES), "#main:x = @e[tag=t<0>,limit=1].demo.main.cooldown"),
        (
            StoreCondition(
                X, Condition(False, MinecraftTest(Template(("entity @e[distance=..", 0, "]"))))
            ),
            "#main:x = if test entity @e[distance=..<0>]",
        ),
        (
            Execute(
                (Modifiers(Template(("as @e[tag=t", 0, "] positioned ~ ~", 1, " ~"))),), Call(GO)
            ),
            "context as @e[tag=t<0>] positioned ~ ~<1> ~: call demo:main/go",
        ),
    ],
)
def test_text_with_inserted_values_is_shown_with_the_argument_numbers(
    instruction: Instruction, shown: str
) -> None:
    assert show(instruction) == shown
    assert is_macro(instruction)


def test_the_text_and_the_arguments_of_an_instruction() -> None:
    header = Template(("as @e[tag=t", 1, "]"))
    test = Template(("entity @e[distance=..", 0, "]"))
    nested = Execute(
        (Modifiers(header), Condition(True, MinecraftTest("block ~ ~ ~ air")), POSITIVE),
        Execute((Condition(False, MinecraftTest(test)),), Set(COOLDOWN, 1)),
    )
    # The text of the instruction itself, then the selectors it names.
    assert list(texts(nested)) == [header, "block ~ ~ ~ air"]
    assert list(texts(nested.run)) == [test]
    assert list(texts(Set(COOLDOWN, 1))) == ["@s"]
    assert list(texts(Operation(LIVES, "=", COOLDOWN))) == [TAGGED, "@s"]
    assert list(texts(RawCommand("say hi"))) == ["say hi"]
    assert list(texts(MacroCommand(("say ", 0)))) == [Template(("say ", 0))]
    assert list(texts(StoreMacroArgument(0, COOLDOWN))) == ["@s"]
    # The entity that is read, then the one whose score takes the number.
    assert list(texts(ReadData(COOLDOWN, TAGGED, "Pos[0]", 1000))) == [TAGGED, "@s"]
    assert list(texts(ReadData(X, "@p", "Pos[0]", 1000))) == ["@p"]
    assert list(texts(Call(GO))) == []
    # The arguments count what is inside an instruction too.
    assert arguments(nested) == {0, 1}
    assert arguments(Return(Set(LIVES, 1))) == {0}
    assert arguments(Set(COOLDOWN, 1)) == set()
    assert is_macro(nested) and is_macro(Return(Set(LIVES, 1)))
    assert not is_macro(Set(COOLDOWN, 1))
    assert is_macro(MacroCommand(("say ", 0)))


def test_an_instruction_with_inserted_values_is_checked_like_a_macro_command() -> None:
    line = Execute((Modifiers(Template(("as @e[tag=t", 0, "] at @e[tag=u", 1, "]"))),), Call(OTHER))
    macro = function(MACRO, line)
    other = function(OTHER)

    assert (
        check(
            program(
                StoreMacroArgument(0, X),
                StoreMacroArgument(1, X),
                MacroCall(MACRO),
                extra=(macro, other),
            )
        )
        == []
    )
    assert check(program(Call(MACRO), extra=(macro, other))) == [
        "demo:main/go: `call demo:_beacon/main/go/macro-0`: "
        "a macro function must be called as a macro"
    ]
    assert check(program(StoreMacroArgument(0, X), MacroCall(MACRO), extra=(macro, other))) == [
        "demo:main/go: `call macro demo:_beacon/main/go/macro-0`: "
        "argument 1 was not stored before the call"
    ]
    # Outside a function of its own, Minecraft would not fill the values in.
    assert "demo:main/go: a macro command must be the only instruction" in check(
        program(StoreMacroArgument(0, X), Set(LIVES, 1))
    )
    empty = Template(("as @a",))
    assert check(program(Execute((Modifiers(empty),), Call(OTHER)), extra=(other,))) == [
        "demo:main/go: `context as @a: call demo:main/other`: "
        "text with nothing to insert must be plain text"
    ]
    blank = Template((" ",))
    assert "demo:main/go: `context  : call demo:main/other`: the context is empty" in check(
        program(Execute((Modifiers(blank),), Call(OTHER)), extra=(other,))
    )
