"""Lowering: from the checked tree to the intermediate representation.

What every feature becomes, command by command, is in the packs under
`tests/cases/projects/`. These tests look at the names, at the rules the
packs cannot show, and at things that must hold for every program.
"""

from pathlib import Path

import pytest

from beaconmc.ir import (
    Call,
    Execute,
    Function,
    MacroCall,
    Modifiers,
    Program,
    Return,
    check,
    dump,
    show,
    walk,
)
from beaconmc.lower import lower
from harness import CASES, EXAMPLES, analyse_sources, lower_project, lower_sources

TOP = """\
int x = 0
int y = 0
bool done = false
entity int cooldown

int double(int n) {
    return n * 2
}

"""


def bodies_of(text: str) -> dict[str, list[str]]:
    """Every function made from `void f()` with the given lines as its body, by its name."""
    lines = "".join(f"    {line}\n" for line in text.splitlines())
    program = lower_sources({"main": f"{TOP}void f() {{\n{lines}}}\n"})
    return {
        str(function.id): [show(instruction) for instruction in function.body]
        for function in program.functions
    }


def body_of(text: str, name: str = "demo:main/f") -> list[str]:
    """The instructions of one function made from `void f()` with the given lines as its body."""
    return bodies_of(text)[name]


def names(program: Program) -> list[str]:
    return [str(function.id) for function in program.functions]


# --- names and tags ----------------------------------------------------------


def test_hello_as_intermediate_representation() -> None:
    assert dump(lower_project(EXAMPLES / "hello")) == (
        "program hello\n"
        "\n"
        "function hello:_beacon/main/load-0\n"
        "  # src/main.bcon:7  on load\n"
        "  raw scoreboard objectives add hello_ticks dummy\n"
        "  raw scoreboard players set #ticks hello_ticks 0\n"
        '  raw tellraw @a {"text":"Hello from Beacon","color":"gold"}\n'
        "\n"
        "function hello:_beacon/main/tick-0\n"
        "  # src/main.bcon:13  on tick\n"
        "  raw scoreboard players add #ticks hello_ticks 1\n"
        "\n"
        "function hello:main/report\n"
        "  # src/main.bcon:18  void report()\n"
        '  raw tellraw @a ["Ticks since load: ",'
        '{"score":{"name":"#ticks","objective":"hello_ticks"}}]\n'
        "\n"
        "tag load\n"
        "  hello:_beacon/main/load-0\n"
        "\n"
        "tag tick\n"
        "  hello:_beacon/main/tick-0\n"
    )


def test_names_and_tag_order_across_files() -> None:
    program = lower_project(CASES / "projects" / "several_files")
    assert names(program) == [
        "demo:abilities/dash/start",
        "demo:_beacon/abilities/dash/tick-0",
        "demo:_beacon/abilities/deep/blink/load-0",
        "demo:abilities/deep/blink/go",
        "demo:_beacon/main/load-0",
        "demo:main/start",
        "demo:_beacon/main/tick-0",
        "demo:_beacon/main/load-1",
        "demo:main/nothing",
        "demo:_beacon/zeta/tick-0",
        "demo:_beacon/zeta/tick-1",
    ]
    # Top to bottom within a file, then file by file in alphabetical order of path.
    assert [str(entry) for entry in program.load] == [
        "demo:_beacon/abilities/deep/blink/load-0",
        "demo:_beacon/main/load-0",
        "demo:_beacon/main/load-1",
    ]
    assert [str(entry) for entry in program.tick] == [
        "demo:_beacon/abilities/dash/tick-0",
        "demo:_beacon/main/tick-0",
        "demo:_beacon/zeta/tick-0",
        "demo:_beacon/zeta/tick-1",
    ]
    # Nothing in this project needs a score, so there is no setup function.
    assert program.setup is None


def test_a_project_without_entry_blocks_has_empty_tags() -> None:
    assert dump(lower_sources({"lib": "void only() {\n}\n"})) == (
        "program demo\n"
        "\n"
        "function demo:lib/only\n"
        "  # src/lib.bcon:1  void only()\n"
        "\n"
        "tag load\n"
        "  (nothing)\n"
        "\n"
        "tag tick\n"
        "  (nothing)\n"
    )


def test_what_a_block_becomes_is_named_after_where_it_is() -> None:
    source = (
        "int n = 0\n"
        "\n"
        "void work() {\n"
        "    if (n > 0) {\n"
        "        /say a\n"
        "        /say b\n"
        "    }\n"
        "    while (n < 3) {\n"
        "        as @a {\n"
        "            /say c\n"
        "            /say ${n}\n"
        "        }\n"
        "        n += 1\n"
        "    }\n"
        "}\n"
        "\n"
        "on tick {\n"
        "    if (n > 5) {\n"
        "        /say d\n"
        "        /say e\n"
        "    }\n"
        "}\n"
    )
    program = lower_sources({"game/round": source}, "arena")
    assert names(program) == [
        "arena:_beacon/setup",
        "arena:game/round/work",
        "arena:_beacon/game/round/work/if-0",
        "arena:_beacon/game/round/work/macro-0",
        "arena:_beacon/game/round/work/execute-0",
        "arena:_beacon/game/round/work/while-0",
        "arena:_beacon/game/round/tick-0",
        "arena:_beacon/game/round/tick-0/if-0",
    ]
    comments = {str(function.id): function.comment for function in program.functions}
    assert comments["arena:game/round/work"] == "src/game/round.bcon:3  void work()"
    assert comments["arena:_beacon/game/round/work/if-0"] == "src/game/round.bcon:4  if (n > 0)"
    assert comments["arena:_beacon/game/round/work/while-0"] == (
        "src/game/round.bcon:8  while (n < 3)"
    )
    assert comments["arena:_beacon/game/round/work/execute-0"] == "src/game/round.bcon:9  as @a"
    assert comments["arena:_beacon/game/round/work/macro-0"] == (
        "src/game/round.bcon:11  command with inserted values"
    )
    assert comments["arena:_beacon/game/round/tick-0"] == "src/game/round.bcon:17  on tick"
    # Only the functions the user named have a place in the source for messages.
    spans = {str(function.id): function.span for function in program.functions}
    work = spans.pop("arena:game/round/work")
    tick = spans.pop("arena:_beacon/game/round/tick-0")
    assert work is not None
    assert tick is not None
    assert (work.line, tick.line) == (3, 17)
    assert set(spans.values()) == {None}


# --- setup -------------------------------------------------------------------


def test_setup_creates_what_the_program_uses_and_nothing_else() -> None:
    source = (
        "int kept\n"
        "int steps = 3\n"
        "bool done = true\n"
        "entity int cooldown\n"
        "entity int deaths tracks deathCount\n"
        "\n"
        "void f() {\n"
        "    steps = steps * 5 % 2 * -1\n"
        "    steps += 7\n"
        "}\n"
    )
    program = lower_sources({"main": source})
    setup = program.functions[0]
    assert setup.id == program.setup
    assert str(setup.id) == "demo:_beacon/setup"
    assert [show(instruction) for instruction in setup.body] == [
        "objective demo.vars dummy",
        "objective demo.main.cooldown dummy",
        "objective demo.main.deaths deathCount",
        # Only numbers that a command needs as a score. `+= 7` does not.
        "constant -1",
        "constant 2",
        "constant 5",
        "set #main:steps 3",
        "set #main:done 1",
        # A variable without a starting value keeps what it has, and starts at 0.
        "add #main:kept 0",
    ]


def test_setup_without_variables() -> None:
    source = "entity int cooldown\n\nvoid f() {\n    @s.cooldown = 100\n}\n"
    (setup, _) = lower_sources({"main": source}).functions
    assert [show(instruction) for instruction in setup.body] == [
        "objective demo.main.cooldown dummy"
    ]
    # A parameter or a local variable needs the objective for variables too.
    source = "void f() {\n    int local = 1\n}\n"
    (setup, _) = lower_sources({"main": source}).functions
    assert [show(instruction) for instruction in setup.body] == ["objective demo.vars dummy"]


# --- values ------------------------------------------------------------------


def test_a_value_is_worked_out_straight_into_its_place() -> None:
    assert body_of("x = y + 1") == ["#main:x = #main:y", "add #main:x 1"]
    assert body_of("x = x + 1") == ["add #main:x 1"]
    assert body_of("x = x * y + 2") == ["#main:x *= #main:y", "add #main:x 2"]
    assert body_of("int local = x - y") == ["#main:f.local = #main:x", "#main:f.local -= #main:y"]


def test_a_temporary_score_is_used_when_the_place_is_still_being_read() -> None:
    assert body_of("x = 1 - x") == [
        "set #main:f.tmp-0 1",
        "#main:f.tmp-0 -= #main:x",
        "#main:x = #main:f.tmp-0",
    ]
    assert body_of("x = y * (x + 1)") == [
        "#main:f.tmp-0 = #main:y",
        "#main:f.tmp-1 = #main:x",
        "add #main:f.tmp-1 1",
        "#main:f.tmp-0 *= #main:f.tmp-1",
        "#main:x = #main:f.tmp-0",
    ]


def test_a_top_level_variable_is_kept_safe_from_a_call() -> None:
    # `double` could change `x`, so its old value is copied before the call.
    assert body_of("x = x + double(y)") == [
        "#main:f.tmp-0 = #main:x",
        "#main:double.n = #main:y",
        "call demo:main/double",
        "#main:f.tmp-0 += #return",
        "#main:x = #main:f.tmp-0",
    ]
    # No function can reach a local variable of another function.
    assert body_of("int local = 1\nlocal = local + double(y)") == [
        "set #main:f.local 1",
        "#main:double.n = #main:y",
        "call demo:main/double",
        "#main:f.local += #return",
    ]


def test_numbers_that_do_not_fit_in_add_or_remove() -> None:
    assert body_of("x += 2147483647") == ["add #main:x 2147483647"]
    assert body_of("x -= 2147483647") == ["add #main:x -2147483647"]
    # Adding the smallest number would be `remove 2147483648`, which is too big.
    assert body_of("x += -2147483648") == ["#main:x += -2147483648"]
    assert body_of("x = -(-2147483648)") == ["set #main:x -2147483648", "#main:x *= -1"]


# --- conditions --------------------------------------------------------------


def test_and_is_one_execute_and_or_is_worked_out_first() -> None:
    assert body_of("if (x > 0 && y > 0 && !done) {\n/say a\n}") == [
        "if #main:x in 1.., if #main:y in 1.., if #main:done in 0: raw say a"
    ]
    assert body_of("if (x > 0 || y > 0) {\n/say a\n}") == [
        "#main:f.tmp-0 = if #main:x in 1..",
        "if #main:y in 1..: set #main:f.tmp-0 1",
        "if #main:f.tmp-0 in 1: raw say a",
    ]


def test_the_right_side_of_and_does_not_run_when_the_left_side_decides() -> None:
    source = TOP + "void f() {\n    bool both = x > 0 && double(y) > 3\n}\n"
    program = lower_sources({"main": source})
    functions = {str(function.id): function for function in program.functions}
    assert [show(instruction) for instruction in functions["demo:main/f"].body] == [
        "#main:f.both = if #main:x in 1..",
        "if #main:f.both in 1: call demo:_beacon/main/f/and-0",
    ]
    helper = functions["demo:_beacon/main/f/and-0"]
    assert helper.comment == "src/main.bcon:11  the right-hand side of `&&`"
    assert [show(instruction) for instruction in helper.body] == [
        "#main:double.n = #main:y",
        "call demo:main/double",
        "#main:f.both = if #return in 4..",
    ]
    # `||` is the same the other way round: the right side runs when the left side is false.
    assert body_of("bool either = x > 0 || double(y) > 3") == [
        "#main:f.either = if #main:x in 1..",
        "if #main:f.either in 0: call demo:_beacon/main/f/or-0",
    ]
    # `double` could read a top-level variable, so that one is only written at the end.
    assert body_of("done = x > 0 && double(y) > 3") == [
        "#main:f.tmp-0 = if #main:x in 1..",
        "if #main:f.tmp-0 in 1: call demo:_beacon/main/f/and-0",
        "#main:done = #main:f.tmp-0",
    ]


def test_a_condition_that_is_always_the_same_needs_no_test() -> None:
    assert body_of("if (true) {\n/say a\n}") == ["raw say a"]
    assert body_of("if (false) {\n/say a\n}") == []
    assert body_of("if (!false && x > 0) {\n/say a\n}") == ["if #main:x in 1..: raw say a"]
    # Nothing is smaller than the smallest number.
    assert body_of("if (x < -2147483648) {\n/say a\n}") == []
    assert body_of("if (x >= -2147483648) {\n/say a\n}") == ["raw say a"]


# --- leaving -----------------------------------------------------------------

# A `return` that is two functions further in than the function it leaves.
LEAVES_FROM_INSIDE = "as @a {\nif (@s.cooldown > 0) {\nreturn\n}\n/say still here\n}"


def test_what_follows_a_return_is_not_built() -> None:
    source = "void f() {\n    /say before\n    return\n    /say never\n}\n"
    checked_program, diagnostics = analyse_sources({"main": source})
    assert [item.message for item in diagnostics.in_order()] == ["this line can never run"]
    (function,) = lower("demo", checked_program).functions
    assert [show(instruction) for instruction in function.body] == ["raw say before"]


def test_a_loop_that_never_starts_makes_no_functions() -> None:
    functions = bodies_of("while (false) {\nif (x > 0) {\n/say a\n/say b\n}\n}\n/say after")
    assert list(functions) == ["demo:_beacon/setup", "demo:main/double", "demo:main/f"]
    assert functions["demo:main/f"] == ["raw say after"]


def test_a_flag_is_only_used_when_leaving_one_function_is_not_enough() -> None:
    # The `return` is in the function it leaves.
    assert body_of("if (x > 0) {\nreturn\n}\n/say after") == [
        "if #main:x in 1..: return",
        "raw say after",
    ]
    # Here it is one function further in, so that one sets a flag on its way out.
    functions = bodies_of(f"{LEAVES_FROM_INSIDE}\n/say after")
    assert functions["demo:main/f"] == [
        "context as @a: call demo:_beacon/main/f/execute-0",
        # The last function on the way out sets the flag back.
        "if #main:f.return in 1: return after set #main:f.return 0",
        "raw say after",
    ]
    assert functions["demo:_beacon/main/f/execute-0"] == [
        # The entities after the one that left do nothing.
        "if #main:f.return in 1: return",
        "if @s.demo.main.cooldown in 1..: return after set #main:f.return 1",
        "raw say still here",
    ]


def test_a_flag_check_at_the_end_of_a_function_does_not_leave() -> None:
    # Nothing follows, so leaving would do nothing. The flag still goes back to 0.
    assert bodies_of(LEAVES_FROM_INSIDE)["demo:main/f"] == [
        "context as @a: call demo:_beacon/main/f/execute-0",
        "set #main:f.return 0",
    ]
    # One function further in, the flag is left for the function that sets it back.
    functions = bodies_of(f"if (x > 0) {{\n/say first\n{LEAVES_FROM_INSIDE}\n}}\n/say after")
    assert functions["demo:_beacon/main/f/if-0"] == [
        "raw say first",
        "context as @a: call demo:_beacon/main/f/execute-0",
    ]
    assert functions["demo:main/f"] == [
        "if #main:x in 1..: call demo:_beacon/main/f/if-0",
        "if #main:f.return in 1: return after set #main:f.return 0",
        "raw say after",
    ]


# --- what must hold for every program ----------------------------------------

BUILT_PROJECTS = sorted(
    path for path in (CASES / "projects").iterdir() if (path / "expected").is_dir()
) + sorted(path for path in EXAMPLES.iterdir() if (path / "expected").is_dir())


def _called(function: Function) -> set[str]:
    return {
        str(instruction.function)
        for top in function.body
        for instruction in walk(top)
        if isinstance(instruction, Call | MacroCall)
    }


@pytest.mark.parametrize("project", BUILT_PROJECTS, ids=lambda path: path.name)
def test_every_built_project_is_put_together_right(project: Path) -> None:
    program = lower_project(project)
    assert check(program) == []

    # Nothing the compiler makes is left without a caller.
    used = {str(entry) for entry in (*program.load, *program.tick)}
    if program.setup is not None:
        used.add(str(program.setup))
    for function in program.functions:
        used |= _called(function)
    made = {
        str(function.id)
        for function in program.functions
        if function.id.path.startswith("_beacon/")
    }
    assert made - used == set()

    for function in program.functions:
        for top in function.body:
            for instruction in walk(top):
                if not isinstance(instruction, Execute):
                    continue
                leaves = any(isinstance(inner, Return) for inner in walk(instruction.run))
                moved = any(isinstance(part, Modifiers) for part in instruction.parts)
                # A `return` after `as @a` would only leave for the first entity.
                assert not (leaves and moved), f"{function.id}: {show(instruction)}"
