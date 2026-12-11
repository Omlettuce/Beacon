"""Which function calls which, and the check that none of them calls itself.

The messages as they are printed are in `tests/cases/errors/recursion.txt` and
`tests/cases/projects/recursion_across_files/expected.txt`.
"""

import pytest

from beaconmc import checked
from beaconmc.callgraph import call_graph, has_call
from harness import analyse_sources, checked_sources

HELPERS = """\
int n = 0

int one() {
    return 1
}

bool yes() {
    return true
}

void go(int x) {
}

"""


def calls_of(program: checked.Program) -> dict[str, list[str]]:
    """For every function and entry block: the names of what it calls, in order."""
    return {
        caller.name: [callee.name for callee in callees]
        for caller, callees in call_graph(program).items()
    }


def test_calls_are_found_in_every_kind_of_statement() -> None:
    source = HELPERS + (
        "int in_values() {\n"
        "    int a = one()\n"
        "    n += a_plus()\n"
        "    go(b_argument())\n"
        "    /say ${c_command()}\n"
        "    return d_return()\n"
        "}\n"
        "\n"
        "void in_blocks() {\n"
        "    if (e_condition()) {\n"
        "        f_then()\n"
        "    } else {\n"
        "        g_else()\n"
        "    }\n"
        "    for (int i = h_start(); i < i_test(); i += j_change()) {\n"
        "        k_body()\n"
        "    }\n"
        "    as @a {\n"
        "        l_context()\n"
        "    }\n"
        "}\n"
    )
    for name in ("a_plus", "b_argument", "c_command", "d_return", "h_start", "i_test", "j_change"):
        source += f"\nint {name}() {{\n    return 1\n}}\n"
    source += "\nbool e_condition() {\n    return true\n}\n"
    for name in ("f_then", "g_else", "k_body", "l_context"):
        source += f"\nvoid {name}() {{\n}}\n"

    calls = calls_of(checked_sources({"main": source}))
    assert calls["in_values"] == ["one", "a_plus", "b_argument", "go", "c_command", "d_return"]
    assert calls["in_blocks"] == [
        "e_condition",
        "f_then",
        "g_else",
        "h_start",
        "i_test",
        "k_body",
        "j_change",
        "l_context",
    ]
    assert calls["one"] == []


def test_the_graph_keeps_the_first_call_of_each_function() -> None:
    source = HELPERS + "void twice() {\n    go(1)\n    go(2)\n    go(one())\n}\n"
    program = checked_sources({"main": source})
    graph = call_graph(program)
    twice = next(unit for unit in graph if unit.name == "twice")
    assert [(callee.name, span.line) for callee, span in graph[twice].items()] == [
        ("go", 15),
        ("one", 17),
    ]


def test_entry_blocks_are_in_the_graph() -> None:
    source = HELPERS + "on tick {\n    go(one())\n}\n\non load {\n}\n"
    calls = calls_of(checked_sources({"main": source}))
    assert calls["tick-0"] == ["one", "go"]
    assert calls["load-0"] == []


@pytest.mark.parametrize(
    ("text", "calls"),
    [
        ("1", False),
        ("n + 1", False),
        ("(entity @s[tag=a])", False),
        ("@s.cooldown > n", False),
        ("one()", True),
        ("n + one()", True),
        ("-one()", True),
        ("!yes()", True),
        ("n > 0 && yes()", True),
        ("one() == 1 || n > 0", True),
        ("one() + one() * 2", True),
    ],
)
def test_whether_an_expression_calls_a_function(text: str, calls: bool) -> None:
    source = "entity int cooldown\n" + HELPERS
    for type_ in ("int", "bool"):
        program, diagnostics = analyse_sources(
            {"main": f"{source}void f() {{\n    {type_} v = {text}\n}}\n"}
        )
        if len(diagnostics) == 0:
            (statement,) = program.bodies[-1].block.statements
            assert isinstance(statement, checked.Assign)
            assert has_call(statement.value) is calls
            return
    pytest.fail(f"`{text}` did not pass the checks")


def messages(source: str) -> list[tuple[str, int]]:
    _, diagnostics = analyse_sources({"main": source})
    return [(item.message, item.span.line) for item in diagnostics.in_order()]


def test_a_function_that_only_calls_into_a_circle_is_not_blamed() -> None:
    source = (
        "void outside() {\n"
        "    first()\n"
        "}\n"
        "\n"
        "void first() {\n"
        "    second()\n"
        "}\n"
        "\n"
        "void second() {\n"
        "    first()\n"
        "}\n"
    )
    assert messages(source) == [("`first` calls `second`, which calls `first` again", 6)]


def test_the_shortest_circle_through_a_function_is_the_one_reported() -> None:
    source = "void a() {\n    b()\n    c()\n}\n\nvoid b() {\n    c()\n}\n\nvoid c() {\n    a()\n}\n"
    # `b` is on a longer circle through the same functions, which is reported too.
    assert messages(source) == [
        ("`a` calls `c`, which calls `a` again", 3),
        ("`b` calls `c`, which calls `a`, which calls `b` again", 7),
    ]


def test_two_circles_that_do_not_touch_are_reported_one_by_one() -> None:
    source = "void a() {\n    a()\n}\n\nvoid b() {\n    b()\n}\n\nvoid c() {\n    a()\n    b()\n}\n"
    assert messages(source) == [("`a` calls itself", 2), ("`b` calls itself", 6)]


def test_an_entry_block_can_call_what_it_likes() -> None:
    source = "void a() {\n}\n\non tick {\n    a()\n    a()\n}\n\non tick {\n    a()\n}\n"
    assert messages(source) == []


def test_a_call_in_a_block_that_is_left_out_of_the_pack_still_counts() -> None:
    # The circle is found whichever way the constant is set.
    for debug in ("true", "false"):
        source = (
            f"const bool DEBUG = {debug}\n"
            "\n"
            "void a() {\n"
            "    const if (DEBUG) {\n"
            "        b()\n"
            "    }\n"
            "}\n"
            "\n"
            "void b() {\n"
            "    a()\n"
            "}\n"
        )
        assert messages(source) == [("`a` calls `b`, which calls `a` again", 5)]


def test_a_call_in_a_const_for_that_is_never_copied_still_counts() -> None:
    source = "void a() {\n    const for (int i = 0; i < 0; i += 1) {\n        a()\n    }\n}\n"
    assert messages(source) == [("`a` calls itself", 3)]


def test_a_call_in_every_copy_of_a_const_for_is_one_call() -> None:
    source = HELPERS + (
        "void copies() {\n"
        "    const for (int i = 0; i < 3; i += 1) {\n"
        "        go(i)\n"
        "        const if (i == 1) {\n"
        "            n = one()\n"
        "        } else {\n"
        "            n = 0\n"
        "        }\n"
        "    }\n"
        "}\n"
    )
    assert calls_of(checked_sources({"main": source}))["copies"] == ["go", "one"]


# --- calls inside ${...} outside commands ------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "as @e[tag=t${f()}] {\n    }",
        "if (entity @e[tag=t${f()}]) {\n    }",
        "while (entity @s; positioned ^ ^ ^${f()}) {\n    }",
        "@e[tag=t${f()}].lives = 1",
        "x = @e[tag=t${f()},limit=1].lives",
        "/say ${@e[tag=t${f()},limit=1].lives}",
    ],
)
def test_a_call_in_text_for_minecraft_is_a_call(line: str) -> None:
    source = f"int x = 0\nentity int lives\n\nint f() {{\n    {line}\n    return 1\n}}\n"
    assert messages(source) == [("`f` calls itself", 5)]
