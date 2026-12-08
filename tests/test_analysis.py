"""The checked tree: what names stand for and what type everything has.

Source with mistakes is in `tests/cases/errors/`. These tests look at the
tree that comes out of source that is right.
"""

import pytest

from beaconmc import checked
from beaconmc.analysis import is_single_selector
from beaconmc.diagnostics import Severity
from beaconmc.syntax import EntryKind, Type
from harness import analyse_sources, checked_sources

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
