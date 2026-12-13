"""The checked tree: what names stand for and what type everything has.

Source with mistakes is in `tests/cases/errors/`. These tests look at the
tree that comes out of source that is right.
"""

import pytest

from beaconmc import checked
from beaconmc.analysis import COPY_LIMIT, is_single_selector
from beaconmc.diagnostics import Severity
from beaconmc.ir import dump
from beaconmc.syntax import EntryKind, Type
from harness import analyse_sources, checked_sources, lower_sources

TOP = """\
int n = 0
bool lit = false
entity int score
entity bool marked

int double(int x) {
    return x * 2
}

bool is_big(int x) {
    return x > 100
}

"""


def body_of(text: str) -> tuple[checked.Statement, ...]:
    """The statements of a function `void f()` whose body is the given lines."""
    lines = "".join(f"    {line}\n" for line in text.splitlines())
    program = checked_sources({"main": f"{TOP}void f() {{\n{lines}}}\n"})
    body = program.bodies[-1]
    assert body.unit.name == "f"
    return body.block.statements


def value_of(text: str) -> checked.Expression:
    """The checked value of an expression, written as the start of a local variable."""
    for type_ in ("int", "bool"):
        lines = "".join(f"    {line}\n" for line in [f"{type_} v = {text}"])
        program, diagnostics = analyse_sources({"main": f"{TOP}void f() {{\n{lines}}}\n"})
        if len(diagnostics) == 0:
            (statement,) = program.bodies[-1].block.statements
            assert isinstance(statement, checked.Assign)
            return statement.value
    raise AssertionError(f"`{text}` is neither an `int` nor a `bool`")


# --- selectors ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("selector", "single"),
    [
        ("@s", True),
        ("@s[tag=a]", True),
        ("@p", True),
        ("@r", True),
        ("@n", True),
        ("@n[type=pig]", True),
        ("@n[limit=1]", True),
        ("@p[limit=2]", False),
        ("@a", False),
        ("@e", False),
        ("@a[limit=1]", True),
        ("@e[type=pig,limit=1]", True),
        ("@e[limit=1,sort=nearest]", True),
        ("@e[ limit = 1 ]", True),
        ("@e[limit=2]", False),
        ("@e[type=pig]", False),
        # `limit` inside something else is not the selector's own `limit`.
        ("@e[nbt={limit:1}]", False),
        ('@e[name="limit=1"]', False),
        ('@e[name="a,limit=1"]', False),
        ("@e[scores={limit=1}]", False),
        ("@e[tag=limit]", False),
    ],
)
def test_whether_a_selector_can_match_only_one_entity(selector: str, single: bool) -> None:
    assert is_single_selector(selector) is single


def test_a_per_entity_target_knows_whether_it_is_one_entity() -> None:
    statements = body_of("@s.score = 1\n@a.score = 1\n@a[limit=1].score = 1")
    targets = [
        statement.target for statement in statements if isinstance(statement, checked.Assign)
    ]
    assert [
        (target.selector, target.single)
        for target in targets
        if isinstance(target, checked.EntityTarget)
    ] == [
        ("@s", True),
        ("@a", False),
        ("@a[limit=1]", True),
    ]


# --- types -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "type_"),
    [
        ("1", Type.INT),
        ("-5", Type.INT),
        ("true", Type.BOOL),
        ("n", Type.INT),
        ("lit", Type.BOOL),
        ("@s.score", Type.INT),
        ("@s.marked", Type.BOOL),
        ("-n", Type.INT),
        ("!lit", Type.BOOL),
        ("n + 1", Type.INT),
        ("n % 2", Type.INT),
        ("n < 1", Type.BOOL),
        ("n == 1", Type.BOOL),
        ("lit == true", Type.BOOL),
        ("lit && n > 0", Type.BOOL),
        ("lit || !lit", Type.BOOL),
        ("(entity @e[type=pig])", Type.BOOL),
        ("(!block ~ ~-1 ~ minecraft:air)", Type.BOOL),
        ("double(n)", Type.INT),
        ("is_big(double(n))", Type.BOOL),
    ],
)
def test_the_type_of_an_expression(text: str, type_: Type) -> None:
    assert checked.type_of(value_of(text)) is type_


def test_literals_are_numbers() -> None:
    assert value_of("7") == checked.Literal(7, Type.INT)
    assert value_of("-7") == checked.Literal(-7, Type.INT)
    assert value_of("true") == checked.Literal(1, Type.BOOL)
    assert value_of("false") == checked.Literal(0, Type.BOOL)


def test_the_shape_of_an_expression() -> None:
    value = value_of("-n + double(n) * 2 > 0 && !(entity @s[tag=a])")
    match value:
        case checked.Logic(
            operator="&&",
            left=checked.Comparison(
                operator=">",
                left=checked.Arithmetic(
                    operator="+",
                    left=checked.Negate(operand=checked.VariableRead()),
                    right=checked.Arithmetic(
                        operator="*",
                        left=checked.CallValue(arguments=(checked.VariableRead(),)),
                        right=checked.Literal(value=2),
                    ),
                ),
                right=checked.Literal(value=0),
            ),
            right=checked.Not(operand=checked.MinecraftTest(text="entity @s[tag=a]")),
        ):
            pass
        case _:
            pytest.fail(f"unexpected shape: {value}")


# --- names -------------------------------------------------------------------


def test_a_name_is_the_nearest_variable() -> None:
    source = (
        "int x = 1\n\nvoid f(int p) {\n    int y = x\n    int x = x + 1\n    x = 5\n    p = 2\n}\n"
    )
    program = checked_sources({"main": source})
    (top,) = program.variables
    (body,) = program.bodies
    first, second, third, fourth = body.block.statements
    assert isinstance(first, checked.Assign)
    assert isinstance(second, checked.Assign)
    assert isinstance(third, checked.Assign)
    assert isinstance(fourth, checked.Assign)

    # Before the local `x` exists, `x` is the top-level one.
    assert first.value == checked.VariableRead(top)
    # The value of a declaration is worked out before the name exists.
    assert isinstance(second.value, checked.Arithmetic)
    assert second.value.left == checked.VariableRead(top)
    assert isinstance(second.target, checked.VariableTarget)
    local = second.target.variable
    assert (local.name, local.owner, local.type) == ("x", "f", Type.INT)
    assert local is not top
    # After it, `x` is the local one.
    assert third.target == checked.VariableTarget(local)
    assert fourth.target == checked.VariableTarget(body.unit.parameters[0])


def test_a_path_reaches_another_file() -> None:
    sources = {
        "main": (
            "void uses() {\n"
            "    lib.shapes.drawn += 1\n"
            "    lib.shapes.draw(3)\n"
            "    @s.lib.shapes.sides = lib.shapes.area(2, 3)\n"
            "}\n"
        ),
        "lib/shapes": (
            "int drawn = 0\n"
            "entity int sides\n"
            "\n"
            "int area(int width, int height) {\n"
            "    return width * height\n"
            "}\n"
            "\n"
            "void draw(int size) {\n"
            "}\n"
        ),
    }
    program = checked_sources(sources)
    uses = next(body for body in program.bodies if body.unit.name == "uses")
    add, call, store = uses.block.statements
    assert isinstance(add, checked.Assign)
    assert isinstance(add.target, checked.VariableTarget)
    assert add.target.variable is program.variables[0]
    assert add.target.variable.module.dotted == "lib.shapes"
    assert isinstance(call, checked.CallStatement)
    assert call.unit.dotted == "lib.shapes.draw"
    assert isinstance(store, checked.Assign)
    assert isinstance(store.target, checked.EntityTarget)
    assert store.target.value is program.entity_values[0]
    assert isinstance(store.value, checked.CallValue)
    assert store.value.unit.dotted == "lib.shapes.area"


def test_a_local_variable_may_have_the_name_of_a_function_or_a_per_entity_value() -> None:
    statements = body_of("int double = 1\nint score = double + 1\n@s.score = double(score)")
    first, second, third = statements
    assert isinstance(first, checked.Assign)
    assert isinstance(second, checked.Assign)
    assert isinstance(third, checked.Assign)
    assert isinstance(first.target, checked.VariableTarget)
    assert second.value == checked.Arithmetic(
        "+", checked.VariableRead(first.target.variable), checked.Literal(1, Type.INT)
    )
    # With parentheses the name is the function, and after a selector it is the per-entity value.
    assert isinstance(third.value, checked.CallValue)
    assert third.value.unit.name == "double"
    assert isinstance(third.target, checked.EntityTarget)


# --- the whole project -------------------------------------------------------


def test_the_program_lists_everything_in_the_order_of_the_files() -> None:
    sources = {
        "main": (
            "int a = 5\n"
            "bool b\n"
            "entity int kills tracks minecraft.killed:minecraft.zombie\n"
            "\n"
            "on load {\n"
            "}\n"
            "\n"
            "int clamp(int x,int low,   int high) {\n"
            "    return x\n"
            "}\n"
            "\n"
            "on tick {\n"
            "}\n"
            "\n"
            "on load {\n"
            "}\n"
        ),
        "game/round": "bool active = true\nentity bool ready\n\non tick {\n}\n",
    }
    program = checked_sources(sources)
    assert [(body.unit.module.dotted, body.unit.name) for body in program.bodies] == [
        ("game.round", "tick-0"),
        ("main", "load-0"),
        ("main", "clamp"),
        ("main", "tick-0"),
        ("main", "load-1"),
    ]
    assert [body.unit.entry for body in program.bodies] == [
        EntryKind.TICK,
        EntryKind.LOAD,
        None,
        EntryKind.TICK,
        EntryKind.LOAD,
    ]
    assert [(item.name, item.type, item.owner, item.start) for item in program.variables] == [
        ("active", Type.BOOL, None, 1),
        ("a", Type.INT, None, 5),
        ("b", Type.BOOL, None, None),
    ]
    assert [(item.name, item.type, item.criterion) for item in program.entity_values] == [
        ("ready", Type.BOOL, None),
        ("kills", Type.INT, "minecraft.killed:minecraft.zombie"),
    ]

    clamp = program.bodies[2].unit
    assert clamp.header == "int clamp(int x, int low, int high)"
    assert clamp.return_type is Type.INT
    assert [(item.name, item.owner) for item in clamp.parameters] == [
        ("x", "clamp"),
        ("low", "clamp"),
        ("high", "clamp"),
    ]
    assert program.bodies[1].unit.header == "on load"
    assert program.bodies[1].unit.parameters == ()


def test_tracked_data_has_what_is_known_while_building_pasted_in() -> None:
    program = checked_sources(
        {
            "main": (
                'const string KIND = "zombie"\n'
                "const int SLOT = 2\n"
                "entity int count tracks data Inventory[${SLOT}].count for @e[type=${KIND}]\n"
                "entity vec3 speed tracks data Motion for @e[type=arrow]\n"
            )
        }
    )
    count, speed = program.entity_values
    assert count.data == checked.TrackedData("Inventory[2].count", "@e[type=zombie]")
    assert count.criterion is None
    assert [part.data for part in checked.value_parts(speed)] == [
        checked.TrackedData(f"Motion[{index}]", "@e[type=arrow]") for index in range(3)
    ]


# --- statements --------------------------------------------------------------


def test_headers_are_kept_as_they_were_written() -> None:
    statements = body_of(
        "if (n > 0) {\n"
        "} else if (n   <   0) {\n"
        "} else {\n"
        "}\n"
        "for (int i = 0; i < 3; i += 1) {\n"
        "}\n"
        "while (n < 3; n += 1, positioned ^ ^ ^1) {\n"
        "}\n"
        "as @a at @s {\n"
        "}"
    )
    first, loop, second_loop, context = statements
    assert isinstance(first, checked.If)
    assert first.header == "if (n > 0)"
    # An `else if` is an `else` block that holds one `if`.
    assert first.otherwise is not None
    (nested,) = first.otherwise.statements
    assert isinstance(nested, checked.If)
    assert nested.header == "if (n   <   0)"
    assert nested.otherwise == checked.Block(())
    assert isinstance(loop, checked.Loop)
    assert loop.header == "for (int i = 0; i < 3; i += 1)"
    assert isinstance(second_loop, checked.Loop)
    assert second_loop.header == "while (n < 3; n += 1, positioned ^ ^ ^1)"
    assert isinstance(context, checked.Context)
    assert context.header == "as @a at @s"


def test_the_parts_of_a_loop_header() -> None:
    for_loop, while_loop = body_of(
        "for (int i = 0; i < 3; i += 1, positioned ~ ~1 ~, n -= 1, rotated ~10 ~) {\n"
        "}\n"
        "while (lit) {\n"
        "}"
    )
    assert isinstance(for_loop, checked.Loop)
    assert for_loop.keyword == "for"
    assert for_loop.start is not None
    assert isinstance(for_loop.start.target, checked.VariableTarget)
    assert for_loop.start.target.variable.name == "i"
    assert [(change.operator, change.value) for change in for_loop.changes] == [
        ("+=", checked.Literal(1, Type.INT)),
        ("-=", checked.Literal(1, Type.INT)),
    ]
    assert for_loop.moves == ("positioned ~ ~1 ~", "rotated ~10 ~")

    assert isinstance(while_loop, checked.Loop)
    assert (while_loop.keyword, while_loop.start) == ("while", None)
    assert (while_loop.changes, while_loop.moves) == ((), ())


def test_a_command_keeps_its_text_and_its_values_apart() -> None:
    (command,) = body_of("/say ${n} of ${n + 1}, and \\${plain}")
    assert isinstance(command, checked.Command)
    first, second, third, fourth, fifth = command.parts
    assert (first, third, fifth) == ("say ", " of ", ", and ${plain}")
    assert isinstance(second, checked.VariableRead)
    assert isinstance(fourth, checked.Arithmetic)


def test_a_statement_with_a_mistake_is_left_out_and_the_rest_is_still_checked() -> None:
    source = "int n = 0\n\nvoid f() {\n    missing = 1\n    n = 2\n    n = true\n    n = 3\n}\n"
    program, diagnostics = analyse_sources({"main": source})
    assert [(item.message, item.span.line) for item in diagnostics.in_order()] == [
        ("there is no variable called `missing` here", 4),
        ("`n` is an `int`, but this value is a `bool`", 6),
    ]
    (body,) = program.bodies
    values = [
        statement.value
        for statement in body.block.statements
        if isinstance(statement, checked.Assign)
    ]
    assert values == [checked.Literal(2, Type.INT), checked.Literal(3, Type.INT)]


def test_a_line_that_can_never_run_is_a_warning_not_an_error() -> None:
    source = "void f() {\n    return\n    /say never\n    /say never\n}\n"
    program, diagnostics = analyse_sources({"main": source})
    assert [(item.severity, item.message, item.span.line) for item in diagnostics.in_order()] == [
        (Severity.WARNING, "this line can never run", 3)
    ]
    (body,) = program.bodies
    assert len(body.block.statements) == 3


# --- what is worked out while building ----------------------------------------

CONSTANTS = "const int SEGMENTS = 6\nconst bool DEBUG = false\nint n = 0\nbool lit = false\n\n"


def built(text: str, top: str = CONSTANTS) -> tuple[checked.Statement, ...]:
    """The statements of `void f()` after the constants in `top`, with no message at all."""
    lines = "".join(f"    {line}\n" for line in text.splitlines())
    program, diagnostics = analyse_sources({"main": f"{top}void f() {{\n{lines}}}\n"})
    assert len(diagnostics) == 0, [item.message for item in diagnostics.in_order()]
    return program.bodies[-1].block.statements


def commands_of(statements: tuple[checked.Statement, ...]) -> list[str]:
    """The commands, with the copies of a `const for` and the chosen blocks opened up."""
    found: list[str] = []
    for statement in statements:
        match statement:
            case checked.Command(parts=parts):
                shown = [
                    part if isinstance(part, str) else str(part.value)
                    for part in parts
                    if isinstance(part, str | checked.Literal)
                ]
                assert len(shown) == len(parts), "a value from the game is in this command"
                found.append("".join(shown))
            case checked.Inline(block=block):
                found += commands_of(block.statements)
            case _:
                pass
    return found


def messages_of(text: str, top: str = CONSTANTS) -> list[str]:
    lines = "".join(f"    {line}\n" for line in text.splitlines())
    _, diagnostics = analyse_sources({"main": f"{top}void f() {{\n{lines}}}\n"})
    return [item.message for item in diagnostics.in_order()]


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("1 + 2 * 3", 7),
        ("(1 + 2) * 3", 9),
        ("-(4 - 6)", 2),
        ("7 / 2", 3),
        ("-7 / 2", -4),
        ("7 / -2", -4),
        ("7 % 2", 1),
        ("-7 % 2", 1),
        ("7 % -2", -1),
        ("2147483646 + 1", 2147483647),
        ("-2147483647 - 1", -2147483648),
        ("46340 * 46340", 2147395600),
    ],
)
def test_a_calculation_on_numbers_alone_is_worked_out_while_building(text: str, value: int) -> None:
    assert value_of(text) == checked.Literal(value, Type.INT)


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("1 < 2", 1),
        ("2 <= 1", 0),
        ("3 >= 3", 1),
        ("3 > 3", 0),
        ("1 == 1", 1),
        ("1 != 1", 0),
        ("true == false", 0),
        ("true != false", 1),
        ("!true", 0),
        ("!(1 == 2)", 1),
        ("true && !false", 1),
        ("true && false", 0),
        ("false || 1 < 2", 1),
        ("false || false", 0),
    ],
)
def test_a_test_on_numbers_alone_is_worked_out_while_building(text: str, value: int) -> None:
    assert value_of(text) == checked.Literal(value, Type.BOOL)


def test_a_constant_is_replaced_by_its_value() -> None:
    first, second, third = built("n = SEGMENTS\nn = SEGMENTS * 2 + 1\nlit = !DEBUG")
    values = [
        statement.value
        for statement in (first, second, third)
        if isinstance(statement, checked.Assign)
    ]
    assert values == [
        checked.Literal(6, Type.INT),
        checked.Literal(13, Type.INT),
        checked.Literal(1, Type.BOOL),
    ]


def test_a_constant_may_be_declared_after_it_is_used_and_in_another_file() -> None:
    sources = {
        "main": (
            "const int DOUBLE = sizes.WIDTH * 2\n"
            "const int TRIPLE = WIDTH_HERE * 3\n"
            "const int WIDTH_HERE = sizes.WIDTH\n"
            "int n = 0\n\n"
            "void f() {\n    n = DOUBLE + TRIPLE\n}\n"
        ),
        "sizes": "const int WIDTH = 5\n",
    }
    program = checked_sources(sources)
    (statement,) = program.bodies[-1].block.statements
    assert isinstance(statement, checked.Assign)
    assert statement.value == checked.Literal(25, Type.INT)


def test_a_constant_in_a_block_lasts_to_the_end_of_the_block() -> None:
    first, context, last = built(
        "const int SEGMENTS = 2\n"
        "n = SEGMENTS\n"
        "as @a {\n"
        "    const int HALF = SEGMENTS / 2\n"
        "    n = HALF\n"
        "}\n"
        "const int HALF = 40\n"
        "n = HALF"
    )
    assert isinstance(first, checked.Assign)
    assert first.value == checked.Literal(2, Type.INT)
    assert isinstance(context, checked.Context)
    (inner,) = context.body.statements
    assert isinstance(inner, checked.Assign)
    assert inner.value == checked.Literal(1, Type.INT)
    assert isinstance(last, checked.Assign)
    assert last.value == checked.Literal(40, Type.INT)


def test_only_the_part_that_uses_nothing_from_the_game_is_worked_out() -> None:
    (statement,) = built("n = n + SEGMENTS * 2")
    assert isinstance(statement, checked.Assign)
    assert isinstance(statement.value, checked.Arithmetic)
    assert isinstance(statement.value.left, checked.VariableRead)
    assert statement.value.right == checked.Literal(12, Type.INT)


def test_a_top_level_variable_starts_from_a_worked_out_value() -> None:
    program = checked_sources(
        {
            "main": (
                "const int SEGMENTS = 6\n"
                "int total = SEGMENTS * 2 - 1\n"
                "bool long = SEGMENTS > 4\n"
                "int unset\n"
            )
        }
    )
    assert [(variable.name, variable.start) for variable in program.variables] == [
        ("total", 11),
        ("long", 1),
        ("unset", None),
    ]


def test_a_constant_in_a_command_is_its_value() -> None:
    (command,) = built("/say ${SEGMENTS} of ${SEGMENTS * 2}, ${n} left, ${DEBUG}")
    assert isinstance(command, checked.Command)
    assert [part for part in command.parts if not isinstance(part, checked.VariableRead)] == [
        "say ",
        checked.Literal(6, Type.INT),
        " of ",
        checked.Literal(12, Type.INT),
        ", ",
        " left, ",
        checked.Literal(0, Type.BOOL),
    ]


def test_const_for_copies_its_body_once_for_each_step() -> None:
    assert commands_of(built("const for (int i = 0; i < 3; i += 1) {\n    /say ${i}\n}")) == [
        "say 0",
        "say 1",
        "say 2",
    ]
    assert commands_of(
        built("const for (int i = SEGMENTS; i > 0; i -= 2) {\n    /say ${i * 10}\n}")
    ) == ["say 60", "say 40", "say 20"]
    assert commands_of(
        built("const for (int i = 1; i < 40; i *= 3, i += 1) {\n    /say ${i}\n}")
    ) == ["say 1", "say 4", "say 13"]


def test_const_for_may_count_with_a_bool() -> None:
    assert commands_of(
        built("const for (bool first = true; first; first = false) {\n    /say ${first}\n}")
    ) == ["say 1"]


def test_const_for_inside_const_for() -> None:
    assert commands_of(
        built(
            "const for (int i = 0; i < 2; i += 1) {\n"
            "    const for (int j = i; j < 2; j += 1) {\n"
            "        /say ${i}${j}\n"
            "    }\n"
            "}"
        )
    ) == ["say 00", "say 01", "say 11"]


def test_const_for_that_never_runs_leaves_nothing() -> None:
    assert built("const for (int i = 0; i < 0; i += 1) {\n    /say never\n}") == ()


def test_each_copy_has_variables_of_its_own_name() -> None:
    statements = built(
        "const for (int i = 0; i < 2; i += 1) {\n    int twice = i * 2\n    n += twice\n}"
    )
    assert len(statements) == 1
    assert messages_of(
        "const for (int i = 0; i < 2; i += 1) {\n    int twice = i * 2\n}\nn = twice"
    ) == ["there is no variable called `twice` here"]


def test_const_if_keeps_the_chosen_block() -> None:
    chain = (
        "const if (SEGMENTS < 3) {\n"
        "    /say few\n"
        "} else const if (SEGMENTS < 10) {\n"
        "    /say some\n"
        "} else {\n"
        "    /say many\n"
        "}"
    )
    assert commands_of(built(chain)) == ["say some"]
    assert commands_of(built(chain, "const int SEGMENTS = 1\n")) == ["say few"]
    assert commands_of(built(chain, "const int SEGMENTS = 64\n")) == ["say many"]


def test_const_if_that_is_false_and_has_no_else_leaves_nothing() -> None:
    assert built("const if (DEBUG) {\n    /say never\n}") == ()


def test_an_if_in_the_game_may_follow_a_const_if() -> None:
    (statement,) = built("const if (DEBUG) {\n    /say a\n} else if (lit) {\n    /say b\n}")
    assert isinstance(statement, checked.Inline)
    (inner,) = statement.block.statements
    assert isinstance(inner, checked.If)


def test_a_block_that_is_left_out_is_checked_without_its_values() -> None:
    # Dividing by zero is only a mistake where the line is built.
    assert messages_of("const if (DEBUG) {\n    n = 10 / (SEGMENTS - 6)\n}") == []
    assert messages_of("const if (!DEBUG) {\n    n = 10 / (SEGMENTS - 6)\n}") == [
        "this divides by zero"
    ]
    assert messages_of("const if (DEBUG) {\n    n = true\n}") == [
        "`n` is an `int`, but this value is a `bool`"
    ]


def test_a_const_for_in_a_block_that_is_left_out_is_not_copied() -> None:
    assert (
        messages_of(
            "const if (DEBUG) {\n"
            "    const for (int i = 0; i >= 0; i += 0) {\n"
            "        n = 1 / i\n"
            "    }\n"
            "}"
        )
        == []
    )


def test_the_copy_limit_is_the_last_number_of_copies_that_builds() -> None:
    def looping(count: int) -> list[str]:
        return messages_of(f"const for (int i = 0; i < {count}; i += 1) {{\n}}")

    assert looping(COPY_LIMIT) == []
    assert looping(COPY_LIMIT + 1) == [
        f"this `const for` has been copied {COPY_LIMIT} times, which is the limit"
    ]


def test_the_copy_limit_counts_the_copies_of_an_inner_const_for_together() -> None:
    def looping(outer: int, inner: int) -> list[str]:
        return messages_of(
            f"const for (int i = 0; i < {outer}; i += 1) {{\n"
            f"    const for (int j = 0; j < {inner}; j += 1) {{\n"
            "    }\n"
            "}"
        )

    assert COPY_LIMIT == 100 * 100
    assert looping(100, 100) == []
    assert looping(100, 101) == [
        f"this `const for` has been copied {COPY_LIMIT} times, which is the limit"
    ]


def test_break_in_a_loop_inside_a_const_for_still_works() -> None:
    statements = built(
        "const for (int i = 0; i < 2; i += 1) {\n    while (lit) {\n        break\n    }\n}"
    )
    assert len(statements) == 1


# --- text ----------------------------------------------------------------------

TEXTS = CONSTANTS + 'const string TAG = "tail"\nconst string OWNER = "${TAG}_owner"\n\n'


def test_text_is_written_into_the_command_that_uses_it() -> None:
    (command,) = built("/tag @s add ${OWNER}", TEXTS)
    assert isinstance(command, checked.Command)
    assert command.parts == ("tag @s add tail_owner",)


def test_pieces_of_text_that_touch_become_one_part() -> None:
    (command,) = built('/say ${TAG}${"-"}${TAG} and ${n} then ${TAG}.', TEXTS)
    assert isinstance(command, checked.Command)
    first, value, last = command.parts
    assert (first, last) == ("say tail-tail and ", " then tail.")
    assert isinstance(value, checked.VariableRead)


@pytest.mark.parametrize(
    ("text", "pasted"),
    [
        ('"plain"', "plain"),
        ('""', ""),
        ('"${SEGMENTS}"', "6"),
        ('"${SEGMENTS * 2 - 1}"', "11"),
        ('"${DEBUG}"', "0"),
        ('"${!DEBUG}"', "1"),
        ('"${TAG}_${SEGMENTS}"', "tail_6"),
        ('"${"${TAG}"}"', "tail"),
        (r'"a\"b\\c\${d}\n"', r'a"b\c${d}\n'),
    ],
)
def test_what_text_comes_to(text: str, pasted: str) -> None:
    assert commands_of(built(f"/say ${{{text}}}", TEXTS)) == [f"say {pasted}"]


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ('TAG == "tail"', 1),
        ('TAG != "tail"', 0),
        ('TAG == "Tail"', 0),
        ('"a" == "a" && OWNER != TAG', 1),
        ('"${SEGMENTS}" == "6"', 1),
    ],
)
def test_text_is_compared_while_building(text: str, value: int) -> None:
    assert commands_of(built(f"/say ${{{text}}}", TEXTS)) == [f"say {value}"]


def test_text_chooses_the_block_of_a_const_if() -> None:
    statements = built(
        'const if (TAG == "tail") {\n    /say yes\n} else {\n    /say no\n}',
        TEXTS,
    )
    assert commands_of(statements) == ["say yes"]


def test_text_for_each_copy_of_a_const_for() -> None:
    statements = built(
        "const for (int i = 0; i < 3; i += 1) {\n"
        '    const string NAME = "${TAG}_${i}"\n'
        "    /tag @s add ${NAME}\n"
        "}",
        TEXTS,
    )
    assert commands_of(statements) == [
        "tag @s add tail_0",
        "tag @s add tail_1",
        "tag @s add tail_2",
    ]


def test_a_text_constant_in_a_block_hides_the_one_at_the_top() -> None:
    statements = built('const string TAG = "local"\n/say ${TAG} ${main.TAG}', TEXTS)
    assert commands_of(statements) == ["say local tail"]


def test_text_from_another_file_and_from_further_down() -> None:
    program, diagnostics = analyse_sources(
        {
            "names": 'const string PREFIX = "pre"\n',
            "main": (
                'const string FULL = "${names.PREFIX}.${LATER}"\n'
                'const string LATER = "later"\n'
                "void f() {\n"
                "    /say ${FULL}\n"
                "}\n"
            ),
        }
    )
    assert len(diagnostics) == 0, [item.message for item in diagnostics.in_order()]
    assert commands_of(program.bodies[-1].block.statements) == ["say pre.later"]


def test_text_constants_in_a_circle() -> None:
    messages = messages_of("", 'const string A = "${B}"\nconst string B = "${A}"\n')
    assert messages == ["`A` is worked out from `B`, which is worked out from `A` again"]


def test_a_value_from_the_game_cannot_be_in_text() -> None:
    assert messages_of('/say ${"n is ${n}"}', TEXTS) == [
        "`n` is a variable, so it cannot be used in text in quotes"
    ]


def test_text_cannot_be_calculated_with() -> None:
    assert messages_of("/say ${TAG + 1}", TEXTS) == [
        "`+` needs a number on both sides, but the left side is a `string`"
    ]
    assert messages_of('/say ${TAG < "b"}', TEXTS) == [
        "`<` needs a number on both sides, but the left side is a `string`",
        "`<` needs a number on both sides, but the right side is a `string`",
    ]
    assert messages_of("/say ${!TAG}", TEXTS) == ["`!` needs a `bool`, but this is a `string`"]


def test_the_hint_for_adding_text_says_how_to_join_it() -> None:
    lines = '    /say ${"a" + "b"}\n'
    _, diagnostics = analyse_sources({"main": f"void f() {{\n{lines}}}\n"})
    hints = {item.hint for item in diagnostics.in_order()}
    assert hints == {
        'To join pieces of text, put `${...}` inside the quotes, as in `"${TAG}_${i}"`.'
    }


def test_text_is_only_compared_with_text() -> None:
    assert messages_of("/say ${TAG == 6}", TEXTS) == [
        "`==` compares two values of the same type, but the left side is a `string` "
        "and the right side is an `int`"
    ]


def test_text_is_not_a_condition() -> None:
    assert messages_of("if (TAG) {\n}", TEXTS) == [
        "the condition of an `if` must be a `bool`, but this is a `string`"
    ]
    assert messages_of("const if (TAG) {\n}", TEXTS) == [
        "the condition of a `const if` must be a `bool`, but this is a `string`"
    ]


def test_text_cannot_be_stored_in_a_variable() -> None:
    assert messages_of("n = TAG", TEXTS) == ["`n` is an `int`, but this value is a `string`"]
    assert messages_of('int x = "one"', TEXTS) == ["`x` is an `int`, but this value is a `string`"]
    assert messages_of('n += "one"', TEXTS) == ["`+=` needs a number, but this value is a `string`"]


def test_a_constant_has_the_type_it_is_declared_with() -> None:
    top = 'const string A = 5\nconst int B = "five"\nint c = "one"\n'
    assert messages_of("", top) == [
        "`A` is a `string`, but its value is an `int`",
        "`B` is an `int`, but its value is a `string`",
        "`c` is an `int`, but its starting value is a `string`",
    ]


def test_text_with_a_macro_mark_and_a_value_from_the_game_cannot_share_a_command() -> None:
    top = TEXTS + 'const string MARK = "$(name)"\n\n'
    # Alone, or next to a constant, the command is an ordinary one.
    assert commands_of(built("/say ${MARK}", top)) == ["say $(name)"]
    assert commands_of(built("/say ${MARK} ${SEGMENTS}", top)) == ["say $(name) 6"]
    assert messages_of("/say ${MARK} ${n}", top) == [
        "this text holds `$(`, and the command also inserts a value from the game"
    ]


def test_a_string_where_it_cannot_be_is_reported_once_each() -> None:
    # The parser reports each declaration. The checker adds nothing about the same mistake.
    source = (
        'string name = "top"\n'
        "entity string title\n"
        "string describe(string what) {\n"
        '    string local = "x"\n'
        "    local = what\n"
        '    name = "other"\n'
        '    @s.title = "x"\n'
        '    if (name == "top" && what == local) {\n'
        "    }\n"
        "    return local\n"
        "}\n"
        "string direct() {\n"
        '    return "text"\n'
        "}\n"
        "void g() {\n"
        '    describe("x")\n'
        '    /say ${name} ${describe("y")}\n'
        '    const for (string s = "a"; s == "a"; s = "b") {\n'
        "    }\n"
        "}\n"
    )
    _, diagnostics = analyse_sources({"main": source})
    assert [item.message for item in diagnostics.in_order()] == [
        "a variable cannot be a `string`",
        "a per-entity value cannot be a `string`",
        "a function cannot return a `string`",
        "a parameter cannot be a `string`",
        "a variable cannot be a `string`",
        "a function cannot return a `string`",
        "the constant that counts the steps of a `const for` cannot be a `string`",
    ]


# --- import ----------------------------------------------------------------------

LIBRARY = {
    "game/players": (
        "entity int lives\n"
        "int count = 0\n"
        "const int MAX = 8\n"
        "void reset() {\n"
        "    count = 0\n"
        "}\n"
        "int twice(int x) {\n"
        "    return x * 2\n"
        "}\n"
    ),
    "game/rounds": "int number = 0\n",
    "settings": 'const string TAG = "playing"\n',
}


def with_imports(imports: str, body: str) -> tuple[checked.Program, list[str]]:
    lines = "".join(f"    {line}\n" for line in body.splitlines())
    main = f"{imports}\nint x = 0\n\nvoid f() {{\n{lines}}}\n"
    program, diagnostics = analyse_sources({**LIBRARY, "main": main})
    return program, [item.message for item in diagnostics.in_order()]


def test_a_short_name_reaches_everything_the_file_declares() -> None:
    body = (
        "players.reset()\n"
        "x = players.count + players.twice(players.MAX)\n"
        "players.count = 1\n"
        "@s.players.lives = 3\n"
        "x = @s.players.lives\n"
        "/say ${players.count} ${players.MAX} ${@s.players.lives}"
    )
    full = body.replace("players.", "game.players.")
    assert body != full

    def built_from(imports: str, lines: str) -> str:
        indented = "".join(f"    {line}\n" for line in lines.splitlines())
        main = f"{imports}\nint x = 0\n\nvoid f() {{\n{indented}}}\n"
        return dump(lower_sources({**LIBRARY, "main": main}))

    # The pack does not know which way a name was written. The import line
    # takes the place of an empty one, so the line numbers are the same.
    assert built_from("import game.players", body) == built_from("", full)


def test_a_name_chosen_with_as() -> None:
    _, messages = with_imports(
        "import game.players as p\nimport settings as cfg\n",
        "p.reset()\nx = p.count\n@s.p.lives = 1\n/tag @s add ${cfg.TAG}",
    )
    assert messages == []


def test_the_name_before_as_is_not_a_short_name() -> None:
    _, messages = with_imports("import game.players as p\n", "players.reset()")
    assert messages == ["there is no file `src/players.bcon`"]
    lines = "    @s.players.lives = 1\n"
    _, diagnostics = analyse_sources(
        {**LIBRARY, "main": f"import game.players as p\nvoid f() {{\n{lines}}}\n"}
    )
    (found,) = diagnostics.in_order()
    assert found.hint == (
        "`src/game/players.bcon` is imported as `p` in this file, so this is written `@s.p.lives`."
    )


def test_the_full_path_keeps_working_beside_the_short_name() -> None:
    _, messages = with_imports(
        "import game.players\n", "game.players.reset()\nplayers.reset()\nx = game.rounds.number"
    )
    assert messages == []


def test_an_import_does_not_reach_into_another_file() -> None:
    _, diagnostics = analyse_sources(
        {
            **LIBRARY,
            "main": "import game.players\nvoid f() {\n    players.reset()\n}\n",
            "other": "void g() {\n    players.reset()\n    main.players.reset()\n}\n",
        }
    )
    assert [item.message for item in diagnostics.in_order()] == [
        "there is no file `src/players.bcon`",
        "there is no file `src/main/players.bcon`",
    ]


def test_an_import_may_stand_below_what_uses_it() -> None:
    _, diagnostics = analyse_sources(
        {**LIBRARY, "main": "void f() {\n    players.reset()\n}\nimport game.players\n"}
    )
    assert len(diagnostics) == 0


def test_a_constant_of_an_imported_file_is_worked_out_while_building() -> None:
    program, messages = with_imports(
        "import game.players as p\nconst int HALF = p.MAX / 2\n", "/say ${HALF} of ${p.MAX}"
    )
    assert messages == []
    assert commands_of(program.bodies[-1].block.statements) == ["say 4 of 8"]


def test_a_name_missing_from_an_imported_file_names_the_file() -> None:
    _, messages = with_imports(
        "import game.players as p\n", "p.missing()\nx = p.absent\n@s.p.nothing = 1"
    )
    assert messages == [
        "`src/game/players.bcon` has no function called `missing`",
        "`src/game/players.bcon` has no variable called `absent`",
        "`src/game/players.bcon` has no per-entity value called `nothing`",
    ]


def test_a_path_through_an_import_cannot_go_on_into_a_folder() -> None:
    lines = "    p.deeper.count = 1\n"
    _, diagnostics = analyse_sources(
        {**LIBRARY, "main": f"import game.players as p\nvoid f() {{\n{lines}}}\n"}
    )
    (found,) = diagnostics.in_order()
    assert found.message == "there is no file `src/game/players/deeper.bcon`"
    assert found.hint == (
        "`p` is the file `src/game/players.bcon` in this file, because it is imported. "
        "A name in that file is written `p.count`."
    )


def test_a_wrong_import_is_reported_once_and_not_where_it_is_used() -> None:
    _, messages = with_imports("import game.playrs as p\n", "p.reset()\nx = p.count")
    assert messages == ["there is no file `src/game/playrs.bcon`"]


def test_hints_use_the_short_name_and_offer_an_import() -> None:
    lines = "    count = 1\n    rounds.number = 2\n"
    _, diagnostics = analyse_sources(
        {**LIBRARY, "main": f"import game.players as p\nvoid f() {{\n{lines}}}\n"}
    )
    assert [item.hint for item in diagnostics.in_order()] == [
        "`count` is declared in `src/game/players.bcon`. From this file it is written `p.count`.",
        "A path starts at `src/`, so this is written `game.rounds.number`. "
        "To write `rounds.number`, add the line `import game.rounds` to this file.",
    ]


def test_a_call_through_an_import_counts_for_the_recursion_check() -> None:
    _, diagnostics = analyse_sources(
        {
            "a": "import b as other\nvoid go() {\n    other.back()\n}\n",
            "b": "import a\nvoid back() {\n    a.go()\n}\n",
        }
    )
    assert diagnostics.error_count == 1


# --- JSON files ------------------------------------------------------------------


def json_texts(sources: dict[str, str]) -> list[tuple[str, str, str, str]]:
    """Each JSON file of sources with nothing wrong: its source file, folder, name and text."""
    program = checked_sources(sources)
    return [(file.module.slashed, file.folder, file.name, file.text) for file in program.json_files]


def json_reports(source: str) -> list[tuple[str, int, int]]:
    """Each message for one source file, with its line and column."""
    _, diagnostics = analyse_sources({"main": source})
    return [(item.message, item.span.line, item.span.column) for item in diagnostics.in_order()]


def test_a_json_file_keeps_its_text_as_it_is_written() -> None:
    assert json_texts({"main": 'json predicate a {\n  "x": [1,  2],\n\n  "y": { }\n}\n'}) == [
        ("main", "predicate", "a", '{\n  "x": [1,  2],\n\n  "y": { }\n}')
    ]


def test_json_files_are_in_the_order_of_the_files_and_then_top_to_bottom() -> None:
    files = json_texts(
        {
            "main": "json predicate b {}\njson loot_table a {}\n",
            "game/rules": "json tags/block c {}\n",
        }
    )
    assert [(module, folder, name) for module, folder, name, _ in files] == [
        ("game/rules", "tags/block", "c"),
        ("main", "predicate", "b"),
        ("main", "loot_table", "a"),
    ]


def test_a_json_file_knows_where_its_folder_and_its_name_are_written() -> None:
    (file,) = checked_sources({"main": "\njson tags/block stones {}\n"}).json_files
    assert (file.folder_span.line, file.folder_span.column) == (2, 6)
    assert (file.span.line, file.span.column) == (2, 17)
    assert file.span.end - file.span.start == len("stones")


def test_constants_are_pasted_into_a_json_file() -> None:
    main = (
        "import game.rules\n"
        "const int REACH = 6\n"
        'const string MOB = "minecraft:zombie"\n'
        "const bool BABIES = false\n"
        'json predicate near { "max": ${REACH * 2}, "type": "${MOB}", "baby": ${BABIES}, '
        '"far": ${REACH > 4}, "same": ${MOB == "minecraft:zombie"}, '
        '"other": "${rules.MOB}", "n": ${game.rules.N - 1}, "plain": ${7} }\n'
    )
    rules = 'const string MOB = "minecraft:husk"\nconst int N = 0\n'
    ((_, _, _, text),) = json_texts({"main": main, "game/rules": rules})
    assert text == (
        '{ "max": 12, "type": "minecraft:zombie", "baby": false, "far": true, "same": true, '
        '"other": "minecraft:husk", "n": -1, "plain": 7 }'
    )


def test_a_truth_value_is_true_or_false_in_a_json_file_and_1_or_0_in_a_command() -> None:
    source = (
        'const bool ON = true\njson predicate a { "on": ${ON} }\nvoid f() {\n    /say ${ON}\n}\n'
    )
    program = checked_sources({"main": source})
    (file,) = program.json_files
    assert file.text == '{ "on": true }'
    (statement,) = program.bodies[0].block.statements
    assert isinstance(statement, checked.Command)
    assert statement.parts == ("say ", checked.Literal(1, Type.BOOL))


def test_text_pasted_outside_quotes_can_be_a_piece_of_json() -> None:
    source = (
        'const string TERM = "{ \\"condition\\": \\"minecraft:weather_check\\" }"\n'
        'const string KEY = "\\"terms\\""\n'
        "json predicate any { ${KEY}: [${TERM}, ${TERM}] }\n"
    )
    ((_, _, _, text),) = json_texts({"main": source})
    assert text == (
        '{ "terms": [{ "condition": "minecraft:weather_check" }, '
        '{ "condition": "minecraft:weather_check" }] }'
    )


def test_an_escaped_insertion_in_a_json_file_is_plain_text() -> None:
    ((_, _, _, text),) = json_texts({"main": 'json predicate a { "a": "\\${REACH}" }\n'})
    assert text == '{ "a": "${REACH}" }'


def test_the_same_json_file_twice_in_one_source_file() -> None:
    source = (
        "json predicate a {}\njson loot_table a {}\n\njson predicate a {}\njson predicate a {}\n"
    )
    program, diagnostics = analyse_sources({"main": source, "other": "json predicate a {}\n"})
    assert [
        (item.message, item.span.line, item.span.column, item.hint)
        for item in diagnostics.in_order()
    ] == [
        (
            "there is already a `predicate` file called `a` in this file",
            line,
            16,
            "The first one is on line 1. Give one of them another name.",
        )
        for line in (4, 5)
    ]
    # Another folder, or another source file, is another place in the pack.
    assert [(file.module.slashed, file.folder) for file in program.json_files] == [
        ("main", "predicate"),
        ("main", "loot_table"),
        ("other", "predicate"),
    ]


def test_a_value_from_the_game_cannot_go_into_a_json_file() -> None:
    hint = (
        "A JSON file is written while the pack is built, so a `${...}` in it can only hold "
        "numbers, constants, text and calculations on them."
    )
    source = (
        "int score = 4\n"
        "entity int lives\n"
        "int twice(int x) {\n"
        "    return x * 2\n"
        "}\n"
        'json predicate a { "a": ${score} }\n'
        'json predicate b { "a": ${@s.lives} }\n'
        'json predicate c { "a": ${twice(2)} }\n'
        'json predicate d { "a": ${missing} }\n'
    )
    program, diagnostics = analyse_sources({"main": source})
    found = [(item.message, item.span.line) for item in diagnostics.in_order()]
    assert found[0] == ("`score` is a variable, so it cannot be used in a JSON file", 6)
    assert [line for _, line in found] == [6, 7, 8, 9]
    assert all("a JSON file" in message or "no constant" in message for message, _ in found)
    assert diagnostics.in_order()[0].hint == hint
    assert program.json_files == ()


def test_text_that_is_not_json_is_reported_where_it_goes_wrong() -> None:
    source = (
        'json predicate a { "a": 1, }\n'
        "json predicate b {\n"
        '  "a": 1\n'
        '  "b": 2\n'
        "}\n"
        'json predicate c { "a": stone }\n'
        "json predicate fine {}\n"
    )
    program, diagnostics = analyse_sources({"main": source})
    assert [
        (item.message, item.span.line, item.span.column, item.span.end - item.span.start)
        for item in diagnostics.in_order()
    ] == [
        ("expected a name in double quotes here, not `}`", 1, 28, 1),
        ('expected `,` or `}` after this entry, not `"`', 4, 3, 1),
        ("expected a value here, not `stone`", 6, 25, 5),
    ]
    assert diagnostics.in_order()[0].hint == (
        "JSON does not allow a comma after the last entry. Remove it."
    )
    assert [file.name for file in program.json_files] == ["fine"]


def test_a_mistake_after_insertions_and_escapes_is_still_at_its_own_place() -> None:
    source = (
        "const int REACH = 6\n"
        'const string LONG = "minecraft:a_rather_long_name"\n'
        'json predicate a { "a": ${REACH}, "b": "${LONG}" "c": 3 }\n'
        'json predicate b { "a": "\\${REACH} \\${REACH}" "b": ${REACH} }\n'
        "json predicate c {\n"
        '  "a": ${REACH},\n'
        '  "b": "\\${x}", "c": tru\n'
        "}\n"
    )
    assert json_reports(source) == [
        ('expected `,` or `}` after this entry, not `"`', 3, 50),
        ('expected `,` or `}` after this entry, not `"`', 4, 47),
        ("expected a value here, not `tru`", 7, 22),
    ]


def test_a_mistake_inside_pasted_text_points_at_the_insertion() -> None:
    source = (
        'const string BROKEN = "oops, 1"\n'
        'json predicate a { "a": ${BROKEN} }\n'
        "const int N = 5\n"
        'json predicate b { "a": 0${N} }\n'
    )
    _, diagnostics = analyse_sources({"main": source})
    assert [
        (item.message, item.span.line, item.span.column, item.span.end - item.span.start, item.hint)
        for item in diagnostics.in_order()
    ] == [
        (
            "expected a value here, not `oops`",
            2,
            25,
            len("${BROKEN}"),
            'After the `${...}` parts are filled in, this place reads `{ "a": oops, 1 }`. '
            'Text is written in double quotes, as in `"oops"`. '
            "Without quotes JSON only knows numbers, `true`, `false` and `null`.",
        ),
        (
            "`05` is not a number JSON can read",
            4,
            25,
            1,  # the `0` that is written out. The rest of the number was pasted.
            'After the `${...}` parts are filled in, this place reads `{ "a": 05 }`. '
            "A JSON number is written with digits before and after the point, as in `0.5`, "
            "without a `+` in front and without extra zeros in front.",
        ),
    ]


def test_a_long_line_is_cut_short_in_the_hint_about_pasted_text() -> None:
    filler = ", ".join(f'"k{number}": {number}' for number in range(20))
    line = f'json predicate a {{ {filler}, "a": ${{BROKEN}}, {filler} }}'
    source = f'const string BROKEN = "oops"\n{line}\n'
    _, diagnostics = analyse_sources({"main": source})
    (item,) = diagnostics.in_order()
    assert item.hint is not None
    shown = item.hint.split("`")[3]
    assert "oops" in shown
    assert len(shown) <= 60


# --- ${...} in a header, a move, a test and a selector --------------------------

INSERTS = (
    'const int SEGMENTS = 3\nconst string TAG = "tail"\nconst bool HARD = true\n'
    "int steps = 2\nentity int lives\n\nint next() {\n    return 1\n}\n\n"
)


def shown_text(text: checked.MinecraftText) -> str:
    """Text for Minecraft, with each value from the game as the kind of node it is."""
    if isinstance(text, str):
        return text
    return "".join(
        part if isinstance(part, str) else f"<{type(part).__name__}>" for part in text.parts
    )


def test_constants_are_pasted_into_the_header_of_a_context_block() -> None:
    (context,) = built("as @e[tag=${TAG}_${SEGMENTS}] at @s {\n    /say hi\n}", INSERTS)
    assert isinstance(context, checked.Context)
    assert context.modifiers == "as @e[tag=tail_3] at @s"
    assert context.header == "as @e[tag=${TAG}_${SEGMENTS}] at @s"  # as it was written


@pytest.mark.parametrize(
    ("written", "pasted"),
    [
        ("positioned ~ ~${SEGMENTS * 2 - 1} ~", "positioned ~ ~5 ~"),
        ("positioned ~ ~${HARD} ~", "positioned ~ ~1 ~"),  # a `bool` is 1 or 0, as in a command
        ('as @e[tag=${TAG == "tail"}]', "as @e[tag=1]"),
        ('as @e[tag=${"a_${TAG}"}]', "as @e[tag=a_tail]"),
        ('as @e[name="\\${TAG}"]', 'as @e[name="${TAG}"]'),
        ("as @e[tag=${TAG}${TAG}]", "as @e[tag=tailtail]"),
    ],
)
def test_what_is_pasted_into_a_header(written: str, pasted: str) -> None:
    (context,) = built(f"{written} {{\n    /say hi\n}}", INSERTS)
    assert isinstance(context, checked.Context)
    assert context.modifiers == pasted


def test_a_value_from_the_game_stays_in_the_header() -> None:
    (context,) = built("as @e[tag=${TAG}_${steps + 1}] at @s {\n    /say hi\n}", INSERTS)
    assert isinstance(context, checked.Context)
    modifiers = context.modifiers
    assert isinstance(modifiers, checked.Template)
    before, value, after = modifiers.parts
    # The constant before the value is pasted, and the text around it is joined.
    assert (before, after) == ("as @e[tag=tail_", "] at @s")
    assert isinstance(value, checked.Arithmetic)
    assert isinstance(value.left, checked.VariableRead)


def test_insertions_in_a_test() -> None:
    pasted, kept = built(
        "if (entity @e[tag=${TAG},distance=..${SEGMENTS}]) {\n    /say a\n}\n"
        "if (!entity @e[tag=${TAG},distance=..${steps}]) {\n    /say b\n}",
        INSERTS,
    )
    assert isinstance(pasted, checked.If)
    assert pasted.condition == checked.MinecraftTest("entity @e[tag=tail,distance=..3]")
    assert isinstance(kept, checked.If)
    assert isinstance(kept.condition, checked.Not)
    test = kept.condition.operand
    assert isinstance(test, checked.MinecraftTest)
    assert shown_text(test.text) == "entity @e[tag=tail,distance=..<VariableRead>]"


def test_insertions_in_the_moves_of_a_loop() -> None:
    (loop,) = built(
        "while (steps < 9; positioned ^ ^ ^${SEGMENTS}, steps += 1, rotated ~${steps} 0) {\n}",
        INSERTS,
    )
    assert isinstance(loop, checked.Loop)
    assert [shown_text(move) for move in loop.moves] == [
        "positioned ^ ^ ^3",
        "rotated ~<VariableRead> 0",
    ]
    assert loop.header == (
        "while (steps < 9; positioned ^ ^ ^${SEGMENTS}, steps += 1, rotated ~${steps} 0)"
    )


def test_insertions_in_a_selector_that_is_written_to() -> None:
    pasted, kept = built(
        "@e[tag=${TAG}_${SEGMENTS}].lives = 3\n@e[tag=${TAG}_${steps},limit=1].lives = 3",
        INSERTS,
    )
    assert isinstance(pasted, checked.Assign)
    assert isinstance(pasted.target, checked.EntityTarget)
    assert (pasted.target.selector, pasted.target.single) == ("@e[tag=tail_3]", False)
    assert isinstance(kept, checked.Assign)
    assert isinstance(kept.target, checked.EntityTarget)
    assert shown_text(kept.target.selector) == "@e[tag=tail_<VariableRead>,limit=1]"
    assert kept.target.single


def test_insertions_in_a_selector_that_is_read() -> None:
    pasted, kept = built(
        "steps = @e[tag=${TAG},limit=1].lives\nsteps = @e[tag=t${steps},limit=1].lives",
        INSERTS,
    )
    assert isinstance(pasted, checked.Assign)
    assert pasted.value == checked.EntityRead("@e[tag=tail,limit=1]", pasted.value.value)  # type: ignore[union-attr]
    assert isinstance(kept, checked.Assign)
    assert isinstance(kept.value, checked.EntityRead)
    assert shown_text(kept.value.selector) == "@e[tag=t<VariableRead>,limit=1]"


def test_whether_a_selector_matches_one_entity_is_decided_after_pasting() -> None:
    # `limit=${ONE}` is `limit=1` once the constant is pasted in.
    top = INSERTS + "const int ONE = 1\n"
    (assign,) = built("steps = @e[tag=a,limit=${ONE}].lives", top)
    assert isinstance(assign, checked.Assign)
    assert assign.value == checked.EntityRead("@e[tag=a,limit=1]", assign.value.value)  # type: ignore[union-attr]
    # A limit that is read in the game is not known to be 1.
    assert messages_of("steps = @e[tag=a,limit=${steps}].lives", INSERTS) == [
        "`@e[tag=a,limit=${steps}]` can match several entities, so this cannot be read"
    ]
    (write,) = built("@e[tag=a,limit=${steps}].lives = 1", INSERTS)
    assert isinstance(write, checked.Assign)
    assert isinstance(write.target, checked.EntityTarget)
    assert not write.target.single


def test_each_copy_of_a_const_for_pastes_its_own_number_into_a_header() -> None:
    (copies,) = built(
        "const for (int i = 0; i < 3; i += 1) {\n"
        "    as @e[tag=${TAG}_${i}] {\n        /say ${i}\n    }\n}",
        INSERTS,
    )
    assert isinstance(copies, checked.Inline)
    found: list[str] = []
    for context in copies.block.statements:
        assert isinstance(context, checked.Context)
        assert isinstance(context.modifiers, str)
        found.append(context.modifiers)
    assert found == ["as @e[tag=tail_0]", "as @e[tag=tail_1]", "as @e[tag=tail_2]"]


def test_a_call_can_be_inserted_outside_a_command() -> None:
    (context,) = built("as @e[tag=t${next()}] {\n    /say hi\n}", INSERTS)
    assert isinstance(context, checked.Context)
    assert shown_text(context.modifiers) == "as @e[tag=t<CallValue>]"


@pytest.mark.parametrize(
    ("line", "what"),
    [
        ("as @e[tag=${MACRO}_${steps}] {\n}", "header"),
        ("if (entity @e[tag=${MACRO}_${steps}]) {\n}", "test"),
        ("while (steps < 3; positioned ^ ^ ^${steps}${MACRO}) {\n}", "move"),
        ("@e[tag=${MACRO}_${steps}].lives = 1", "selector"),
    ],
)
def test_pasted_text_with_a_macro_mark_beside_a_value_from_the_game(line: str, what: str) -> None:
    top = INSERTS + 'const string MACRO = "$(x)"\n'
    lines = "".join(f"    {part}\n" for part in line.splitlines())
    _, diagnostics = analyse_sources({"main": f"{top}void f() {{\n{lines}}}\n"})
    (found,) = diagnostics.in_order()
    assert found.message == (
        f"this text holds `$(`, and the {what} also inserts a value from the game"
    )
    assert found.span.end - found.span.start == len("${MACRO}")
    assert found.hint == (
        "Minecraft fills in such a line itself, and would try to fill in the `$(...)` as well. "
        "Take the `$(` out of the text."
    )


def test_pasted_text_with_a_macro_mark_alone_is_passed_on() -> None:
    top = INSERTS + 'const string MACRO = "$(x)"\n'
    (context,) = built("as @e[tag=${MACRO}_${SEGMENTS}] {\n    /say hi\n}", top)
    assert isinstance(context, checked.Context)
    assert context.modifiers == "as @e[tag=$(x)_3]"


def test_the_body_of_a_context_block_is_checked_when_its_header_is_wrong() -> None:
    assert messages_of(
        "as @e[tag=${missing}] {\n    /say ${gone}\n}\n/say ${also_gone}", INSERTS
    ) == [
        "there is no variable called `missing` here",
        "there is no variable called `gone` here",
        "there is no variable called `also_gone` here",
    ]


@pytest.mark.parametrize(
    ("line", "messages"),
    [
        (
            "if (entity @e[tag=${missing}]) {\n}",
            ["there is no variable called `missing` here"],
        ),
        (
            "while (steps < 3; positioned ^ ^ ^${missing}) {\n}",
            ["there is no variable called `missing` here"],
        ),
        (
            "@e[tag=${missing}].lives = 1",
            ["there is no variable called `missing` here"],
        ),
        (
            "@e[tag=${missing}].gone = 1",
            [
                "there is no per-entity value called `gone` here",
                "there is no variable called `missing` here",
            ],
        ),
        (
            "steps = @e[tag=${missing},limit=1].lives",
            ["there is no variable called `missing` here"],
        ),
        (
            "as @e[tag=${steps + HARD}] {\n}",
            ["`+` needs a number on both sides, but the right side is a `bool`"],
        ),
    ],
)
def test_a_mistake_in_a_value_that_is_inserted_outside_a_command(
    line: str, messages: list[str]
) -> None:
    assert messages_of(line, INSERTS) == messages


def test_a_selector_with_an_insertion_cannot_be_part_of_a_constant() -> None:
    source = INSERTS + "const int BAD = @e[tag=${TAG},limit=1].lives\n"
    _, diagnostics = analyse_sources({"main": source})
    assert [item.message for item in diagnostics.in_order()] == [
        "`@e[tag=${TAG},limit=1].lives` is read in the game, "
        "so it cannot be used in the value of a constant"
    ]


# --- numbers with decimal places ---------------------------------------------

FLOATS = "float speed = 1.5\nint count = 3\n\n"


def float_value(text: str, declared: str = "float") -> checked.Expression:
    """The checked value of an expression, written as the start of a local variable."""
    source = f"{FLOATS}void f() {{\n    {declared} v = {text}\n}}\n"
    (statement,) = checked_sources({"main": source}).bodies[-1].block.statements
    assert isinstance(statement, checked.Assign)
    return statement.value


def test_a_float_is_held_as_its_thousandths() -> None:
    assert float_value("1.5") == checked.Literal(1500, Type.FLOAT)
    assert float_value("-0.25") == checked.Literal(-250, Type.FLOAT)
    assert float_value("0.250") == checked.Literal(250, Type.FLOAT)


def test_an_int_becomes_a_float_where_one_is_wanted() -> None:
    count = checked.VariableRead
    assert float_value("3") == checked.Literal(3000, Type.FLOAT)
    converted = float_value("count")
    assert isinstance(converted, checked.ToFloat)
    assert isinstance(converted.operand, count)
    assert checked.type_of(converted) is Type.FLOAT
    mixed = float_value("speed + count")
    assert isinstance(mixed, checked.Arithmetic)
    assert isinstance(mixed.right, checked.ToFloat)
    assert checked.type_of(mixed) is Type.FLOAT
    assert checked.type_of(float_value("-speed")) is Type.FLOAT
    compared = float_value("count < speed", "bool")
    assert isinstance(compared, checked.Comparison)
    assert isinstance(compared.left, checked.ToFloat)


def test_sums_on_fixed_floats_are_worked_out_while_building() -> None:
    assert float_value("1.5 * 1.5") == checked.Literal(2250, Type.FLOAT)
    assert float_value("1 / 3.0") == checked.Literal(333, Type.FLOAT)
    assert float_value("-1 / 3.0") == checked.Literal(-334, Type.FLOAT)
    assert float_value("7.5 % 2") == checked.Literal(1500, Type.FLOAT)
    assert float_value("0.1 + 0.2 == 0.3", "bool") == checked.Literal(1, Type.BOOL)
    assert float_value("2 < 2.5", "bool") == checked.Literal(1, Type.BOOL)
    assert float_value("float(7) / 2") == checked.Literal(3500, Type.FLOAT)


def test_rounding_gives_an_int() -> None:
    assert float_value("floor(2.7)", "int") == checked.Literal(2, Type.INT)
    assert float_value("round(-2.5)", "int") == checked.Literal(-2, Type.INT)
    assert float_value("ceil(-2.5)", "int") == checked.Literal(-2, Type.INT)
    rounded = float_value("round(speed * 2)", "int")
    assert isinstance(rounded, checked.Round)
    assert rounded.mode == "round"
    assert checked.type_of(rounded) is Type.INT
    assert isinstance(float_value("float(speed)"), checked.VariableRead)


def test_maths_functions_of_fixed_numbers_are_worked_out_while_building() -> None:
    assert float_value("abs(-2.5)") == checked.Literal(2500, Type.FLOAT)
    assert float_value("abs(-3)", "int") == checked.Literal(3, Type.INT)
    assert float_value("min(3, 7)", "int") == checked.Literal(3, Type.INT)
    assert float_value("max(3, 7.5)") == checked.Literal(7500, Type.FLOAT)
    assert float_value("clamp(15, 0, 10)", "int") == checked.Literal(10, Type.INT)
    assert float_value("clamp(-0.5, 0, 10)") == checked.Literal(0, Type.FLOAT)
    assert float_value("lerp(10.0, 20.0, 0.25)") == checked.Literal(12500, Type.FLOAT)
    assert float_value("lerp(10, 20, 2)") == checked.Literal(30000, Type.FLOAT)
    assert float_value("sqrt(6.25)") == checked.Literal(2500, Type.FLOAT)
    assert float_value("sqrt(2)") == checked.Literal(1414, Type.FLOAT)
    assert float_value("sin(30.0)") == checked.Literal(500, Type.FLOAT)
    assert float_value("cos(60)") == checked.Literal(500, Type.FLOAT)
    assert float_value("atan2(1.0, 1.0)") == checked.Literal(45000, Type.FLOAT)
    assert float_value("atan2(-1, 0)") == checked.Literal(-90000, Type.FLOAT)
    assert float_value("sqrt(sin(90.0) + 3)") == checked.Literal(2000, Type.FLOAT)


def test_a_maths_function_is_an_int_only_when_every_argument_is_one() -> None:
    whole = float_value("max(count, 2)", "int")
    assert isinstance(whole, checked.Maths)
    assert (whole.name, whole.type) == ("max", Type.INT)
    assert whole.arguments[1] == checked.Literal(2, Type.INT)

    mixed = float_value("max(count, speed)")
    assert isinstance(mixed, checked.Maths)
    assert mixed.type is Type.FLOAT
    assert isinstance(mixed.arguments[0], checked.ToFloat)

    fixed = float_value("min(speed, 2)")
    assert isinstance(fixed, checked.Maths)
    assert fixed.arguments[1] == checked.Literal(2000, Type.FLOAT)

    for text in ("sqrt(count)", "sin(count)", "cos(count)", "lerp(count, 1, 2)", "atan2(count, 1)"):
        value = float_value(text)
        assert isinstance(value, checked.Maths), text
        assert value.type is Type.FLOAT
        assert isinstance(value.arguments[0], checked.ToFloat), text


def test_clamp_is_the_smaller_of_its_highest_value_and_the_larger_of_the_others() -> None:
    kept = float_value("clamp(speed, 0, 10)")
    assert isinstance(kept, checked.Maths)
    assert kept.name == "min"
    assert kept.arguments[1] == checked.Literal(10000, Type.FLOAT)
    inner = kept.arguments[0]
    assert isinstance(inner, checked.Maths)
    assert inner.name == "max"
    assert inner.arguments[1] == checked.Literal(0, Type.FLOAT)


def test_a_function_of_the_file_comes_before_a_maths_function_of_the_same_name() -> None:
    source = "int abs(int x) {\n    return x\n}\n\nvoid f() {\n    int v = abs(-3)\n}\n"
    (statement,) = checked_sources({"main": source}).bodies[-1].block.statements
    assert isinstance(statement, checked.Assign)
    assert isinstance(statement.value, checked.CallValue)
    assert statement.value.unit.name == "abs"


def test_dividing_two_ints_for_a_float_is_a_warning() -> None:
    source = FLOATS + "void f() {\n    float half = count / 2\n    float third = 1 / 3\n}\n"
    program, diagnostics = analyse_sources({"main": source})
    assert [(item.severity, item.message, item.span.line) for item in diagnostics.in_order()] == [
        (
            Severity.WARNING,
            "this division is done on whole numbers, so it rounds down before it becomes a `float`",
            line,
        )
        for line in (5, 6)
    ]
    first, second = program.bodies[-1].block.statements
    assert isinstance(first, checked.Assign)
    assert isinstance(first.value, checked.ToFloat)
    assert isinstance(second, checked.Assign)
    assert second.value == checked.Literal(0, Type.FLOAT)


@pytest.mark.parametrize(
    "line",
    ["float half = float(count / 2)", "float half = float(count) / 2", "int half = count / 2"],
)
def test_a_division_that_says_what_it_means_is_not_warned_about(line: str) -> None:
    checked_sources({"main": f"{FLOATS}void f() {{\n    {line}\n}}\n"})


def test_a_function_of_the_file_comes_before_one_of_beacon() -> None:
    source = (
        "float speed = 2.5\n\n"
        "int round(int n) {\n    return n + 1\n}\n\n"
        "void f() {\n    int a = round(3)\n    int b = floor(speed)\n}\n"
    )
    first, second = checked_sources({"main": source}).bodies[-1].block.statements
    assert isinstance(first, checked.Assign)
    assert isinstance(first.value, checked.CallValue)
    assert first.value.unit.name == "round"
    assert isinstance(second, checked.Assign)
    assert isinstance(second.value, checked.Round)


def test_only_a_function_takes_the_name_of_one_of_beacon() -> None:
    # A variable called `round`, and a function called `round` in another file.
    sources = {
        "main": "float speed = 2.5\nint round = 1\n\nvoid f() {\n    round = round(speed)\n}\n",
        "other": "int round(int n) {\n    return n\n}\n",
    }
    (statement,) = checked_sources(sources).bodies[0].block.statements
    assert isinstance(statement, checked.Assign)
    assert isinstance(statement.value, checked.Round)


def test_a_float_is_pasted_with_no_more_digits_than_it_needs() -> None:
    source = (
        "const float GAP = 0.25\nconst float TWO = 2.0\n"
        'const string TEXT = "${GAP}/${TWO}/${GAP * -2}"\n\n'
        "void f() {\n    /say ${TEXT} ${GAP} ${TWO}\n}\n"
    )
    assert "raw say 0.25/2/-0.5 0.25 2\n" in dump(lower_sources({"main": source}))
