"""The parser on source that is right. Source with mistakes is in `tests/cases/errors/`."""

import pytest

from beaconmc import floats
from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.parser import parse
from beaconmc.source import SourceFile
from beaconmc.syntax import (
    ActionLine,
    Assign,
    Binary,
    Block,
    BoolLiteral,
    Break,
    Call,
    CallStatement,
    Command,
    ConstantDecl,
    ConstFor,
    ConstIf,
    Context,
    Continue,
    EntityDecl,
    EntityRef,
    EntryBlock,
    EntryKind,
    Expression,
    File,
    FloatLiteral,
    For,
    FunctionDecl,
    HasTest,
    If,
    ImportDecl,
    Insert,
    IntLiteral,
    JsonDecl,
    Local,
    Move,
    Name,
    PowerDecl,
    Resource,
    ResourceDecl,
    Return,
    Statement,
    StringLiteral,
    ToggleDecl,
    Type,
    Unary,
    VariableDecl,
    While,
)
from beaconmc.syntax import (
    Test as MinecraftTest,
)
from harness import EXAMPLES


def parse_text(text: str) -> File:
    diagnostics = Diagnostics()
    file = parse(SourceFile("src/main.bcon", text), diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    return file


def body_of(text: str) -> tuple[Statement, ...]:
    """The statements of a function whose body is the given lines."""
    lines = "".join(f"    {line}\n" for line in text.splitlines())
    (function,) = parse_text(f"void f() {{\n{lines}}}\n").items
    assert isinstance(function, FunctionDecl)
    return function.body.statements


def show(expression: Expression) -> str:
    """An expression with every operator in parentheses, so that its shape can be read."""
    match expression:
        case IntLiteral(value=number):
            return str(number)
        case FloatLiteral(value=number):
            return floats.written(number)
        case BoolLiteral(value=truth):
            return "true" if truth else "false"
        case StringLiteral(parts=parts):
            inside = "".join(
                part if isinstance(part, str) else f"${{{show(part.value)}}}" for part in parts
            )
            return f'"{inside}"'
        case Name():
            return expression.dotted
        case EntityRef(selector=selector, parts=parts):
            return f"{selector}.{'.'.join(parts)}"
        case Call(parts=parts, arguments=arguments):
            return f"{'.'.join(parts)}({', '.join(show(argument) for argument in arguments)})"
        case Unary(operator=operator, operand=operand):
            return f"({operator}{show(operand)})"
        case Binary(operator=operator, left=left, right=right):
            return f"({show(left)} {operator} {show(right)})"
        case MinecraftTest(text=text):
            return f"<{text}>"
        case HasTest(word=word, selector=selector, name=name, layer=layer):
            shown = f"<{word} {selector} {_block_name(name)}"
            return shown + (">" if layer is None else f" in {_block_name(layer)}>")


def _block_name(name: Name | Resource) -> str:
    return name.dotted if isinstance(name, Name) else f"full {name.text}"


def value_of(text: str) -> str:
    """The shape of an expression, read as the value of an assignment."""
    (statement,) = body_of(f"x = {text}")
    assert isinstance(statement, Assign)
    return show(statement.value)


def commands_in(block: Block) -> list[str]:
    return [statement.text for statement in block.statements if isinstance(statement, Command)]


def headers(file: File) -> list[str]:
    return [item.header for item in file.items if isinstance(item, FunctionDecl | EntryBlock)]


# --- files, functions and entry blocks ---------------------------------------


def test_an_empty_file_has_no_items() -> None:
    assert parse_text("").items == ()
    assert parse_text("\n\n# only a comment\n").items == ()


def test_a_function() -> None:
    file = parse_text("void dash() {\n    /effect give @s speed 2 3\n    /say dash\n}\n")
    (function,) = file.items
    assert isinstance(function, FunctionDecl)
    assert function.name == "dash"
    assert function.return_type is None
    assert function.parameters == ()
    assert function.header == "void dash()"
    assert (function.span.line, function.span.column) == (1, 1)
    assert (function.name_span.line, function.name_span.column) == (1, 6)
    assert commands_in(function.body) == ["effect give @s speed 2 3", "say dash"]
    assert function.body.statements[1].span.line == 3


def test_a_function_with_parameters_and_a_return_type() -> None:
    (function,) = parse_text("int clamp(int x, int low, bool strict) {\n    return x\n}\n").items
    assert isinstance(function, FunctionDecl)
    assert function.return_type is Type.INT
    assert [(item.type, item.name) for item in function.parameters] == [
        (Type.INT, "x"),
        (Type.INT, "low"),
        (Type.BOOL, "strict"),
    ]
    assert function.header == "int clamp(int x, int low, bool strict)"
    assert function.parameters[1].name_span.column == 22


def test_entry_blocks() -> None:
    file = parse_text("on load {\n    /say loaded\n}\n\non tick {\n}\n")
    load, tick = file.items
    assert isinstance(load, EntryBlock)
    assert isinstance(tick, EntryBlock)
    assert (load.kind, load.header) == (EntryKind.LOAD, "on load")
    assert (tick.kind, tick.header) == (EntryKind.TICK, "on tick")
    assert commands_in(load.body) == ["say loaded"]
    assert tick.body.statements == ()
    assert tick.span.line == 5


def test_an_empty_block_may_be_written_on_one_line() -> None:
    file = parse_text("void nothing() { }\non tick {}\n")
    assert [
        item.body.statements for item in file.items if isinstance(item, FunctionDecl | EntryBlock)
    ] == [(), ()]


def test_spacing_and_blank_lines_do_not_matter() -> None:
    file = parse_text("\n\nvoid   spaced  (  )   {\n\n\n\t/say hi\n\n}\n\n\n")
    (function,) = file.items
    assert isinstance(function, FunctionDecl)
    assert function.header == "void spaced()"
    assert commands_in(function.body) == ["say hi"]


def test_comments_between_and_after_things() -> None:
    file = parse_text(
        "# before\n"
        "on load {   # after the brace\n"
        "    # between statements\n"
        "    /say hi\n"
        "}   # after the closing brace\n"
        "# at the end"
    )
    (load,) = file.items
    assert isinstance(load, EntryBlock)
    assert commands_in(load.body) == ["say hi"]


def test_no_line_end_after_the_last_brace() -> None:
    assert len(parse_text("on load {\n    /say hi\n}").items) == 1


def test_several_blocks_of_the_same_kind_are_allowed() -> None:
    file = parse_text("on tick {\n}\non tick {\n}\non load {\n}\n")
    assert headers(file) == ["on tick", "on tick", "on load"]


def test_load_and_tick_may_be_function_names() -> None:
    file = parse_text("void load() {\n}\nvoid tick() {\n}\n")
    assert headers(file) == ["void load()", "void tick()"]


# --- variables and per-entity values -----------------------------------------


def test_top_level_variables() -> None:
    file = parse_text("int ticks_left = 200\nbool running = false\nint lowest = -5\nint count\n")
    found = [
        (item.type, item.name, item.value and show(item.value))
        for item in file.items
        if isinstance(item, VariableDecl)
    ]
    assert found == [
        (Type.INT, "ticks_left", "200"),
        (Type.BOOL, "running", "false"),
        (Type.INT, "lowest", "-5"),
        (Type.INT, "count", None),
    ]


def test_a_variable_is_told_from_a_function_by_what_follows_its_name() -> None:
    variable, function = parse_text("int speed = 3\nint speed_of() {\n    return 3\n}\n").items
    assert isinstance(variable, VariableDecl)
    assert isinstance(function, FunctionDecl)


def test_per_entity_values() -> None:
    file = parse_text(
        "entity int cooldown\n"
        "entity bool ready\n"
        "entity int kills tracks minecraft.killed:minecraft.zombie\n"
    )
    found = [
        (item.type, item.name, item.criterion)
        for item in file.items
        if isinstance(item, EntityDecl)
    ]
    assert found == [
        (Type.INT, "cooldown", None),
        (Type.BOOL, "ready", None),
        (Type.INT, "kills", "minecraft.killed:minecraft.zombie"),
    ]


def test_a_per_entity_value_that_tracks_data() -> None:
    (item,) = parse_text("entity vec3 speed tracks data Motion for @e[type=arrow]\n").items
    assert isinstance(item, EntityDecl)
    assert item.criterion is None
    data = item.data
    assert data is not None
    assert (data.path, data.path_parts) == ("Motion", ("Motion",))
    assert (data.selector, data.selector_parts) == ("@e[type=arrow]", ("@e[type=arrow]",))
    assert data.path_span.file.text[data.path_span.start : data.path_span.end] == "Motion"
    assert data.selector_span.start == data.path_span.end + len(" for ")


def test_capital_letters_are_allowed_in_the_name_of_a_value() -> None:
    (variable,) = parse_text("int ticksLeft = 0\n").items
    assert isinstance(variable, VariableDecl)
    assert variable.name == "ticksLeft"


# --- expressions -------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "shape"),
    [
        ("1 + 2 * 3", "(1 + (2 * 3))"),
        ("1 * 2 + 3", "((1 * 2) + 3)"),
        ("(1 + 2) * 3", "((1 + 2) * 3)"),
        ("a - b - c", "((a - b) - c)"),
        ("a / b % c * d", "(((a / b) % c) * d)"),
        ("a + b < c * d", "((a + b) < (c * d))"),
        ("a == b < c", "(a == (b < c))"),
        ("a < b == c >= d", "((a < b) == (c >= d))"),
        ("a || b && c", "(a || (b && c))"),
        ("a && b || c && d", "((a && b) || (c && d))"),
        ("a || b || c", "((a || b) || c)"),
        ("a == 1 && b != 2", "((a == 1) && (b != 2))"),
        ("!a && b", "((!a) && b)"),
        ("!(a && b)", "(!(a && b))"),
        ("!!a", "(!(!a))"),
        ("!a == b", "((!a) == b)"),
        ("-a * b", "((-a) * b)"),
        ("a - -b", "(a - (-b))"),
        ("a * -3", "(a * -3)"),
        ("-(3)", "(-3)"),
        ("a <= b", "(a <= b)"),
        ("a > b", "(a > b)"),
    ],
)
def test_precedence(text: str, shape: str) -> None:
    assert value_of(text) == shape


def test_numbers_and_truth_values() -> None:
    assert value_of("0") == "0"
    assert value_of("2147483647") == "2147483647"
    assert value_of("-2147483648") == "-2147483648"
    assert value_of("true") == "true"
    assert value_of("false") == "false"


def test_a_number_with_a_point_is_a_float_held_as_its_thousandths() -> None:
    assert value_of("1.5") == "1.5"
    assert value_of("0.250") == "0.25"
    assert value_of("3.0") == "3.0"
    assert value_of("2147483.647") == "2147483.647"
    assert value_of("-2147483.648") == "-2147483.648"
    (statement,) = body_of("x = -0.25")
    assert isinstance(statement, Assign)
    assert statement.value == FloatLiteral(-250, statement.value.span)
    assert statement.value.span.end - statement.value.span.start == 5


def test_float_is_a_type_and_a_conversion() -> None:
    file = parse_text(
        "float speed = 1.5\nconst float GAP = 0.3\nentity float reach\n\n"
        "float half(float x, int n) {\n    float y = x / float(n)\n    return y\n}\n"
    )
    assert headers(file) == ["float half(float x, int n)"]
    function = file.items[-1]
    assert isinstance(function, FunctionDecl)
    (local, _) = function.body.statements
    assert isinstance(local, Local)
    assert show(local.value) == "(x / float(n))"


def test_a_minus_sign_and_its_number_are_one_literal() -> None:
    (statement,) = body_of("x = -7")
    assert isinstance(statement, Assign)
    assert statement.value == IntLiteral(-7, statement.value.span)
    assert statement.value.span.end - statement.value.span.start == 2


def test_names_paths_and_calls() -> None:
    assert value_of("steps") == "steps"
    assert value_of("game.round.number") == "game.round.number"
    assert value_of("f()") == "f()"
    assert value_of("helpers.clamp(x + 1, 0, max(a, b))") == "helpers.clamp((x + 1), 0, max(a, b))"
    assert value_of("f(1) + g(2) * 3") == "(f(1) + (g(2) * 3))"


def test_per_entity_access() -> None:
    assert value_of("@s.cooldown") == "@s.cooldown"
    assert value_of("@s.game.players.lives + 1") == "(@s.game.players.lives + 1)"
    assert value_of("@e[type=zombie,limit=1].hp > 5") == "(@e[type=zombie,limit=1].hp > 5)"


def test_minecraft_tests() -> None:
    assert value_of("(entity @e[type=zombie,distance=..5])") == (
        "<entity @e[type=zombie,distance=..5]>"
    )
    assert value_of("(!block ~ ~ ~ #minecraft:air && ready)") == (
        "((!<block ~ ~ ~ #minecraft:air>) && ready)"
    )
    assert value_of("(predicate demo:ok || @s.cooldown > 0 || biome ~ ~ ~ plains)") == (
        "((<predicate demo:ok> || (@s.cooldown > 0)) || <biome ~ ~ ~ plains>)"
    )


def test_power_and_origin_tests() -> None:
    assert value_of("(power @s smoke.eyes && !power @a[tag=x] origins:no_shield)") == (
        "(<power @s smoke.eyes> && (!<power @a[tag=x] full origins:no_shield>))"
    )
    assert value_of("(origin @s fox in origins:origin || origin @p birds.owl in extra)") == (
        "(<origin @s fox in full origins:origin> || <origin @p birds.owl in extra>)"
    )
    # `power` and `origin` without a selector after them are names.
    assert value_of("power + origin") == "(power + origin)"


def test_resource_and_toggle_lines() -> None:
    first, second, third, power = parse_text(
        "resource mana LOW..game.HIGH = 100 shown\n"
        "resource charge -5..5\n"
        "toggle flying key primary default !OFF\n"
        "power smoke {\n"
        "    resource heat 0..20\n"
        "    toggle lit key secondary\n"
        "}\n"
    ).items
    assert isinstance(first, ResourceDecl)
    assert (first.name, show(first.lowest), show(first.highest)) == ("mana", "LOW", "game.HIGH")
    assert first.start is not None and show(first.start) == "100"
    assert first.shown
    assert first.span.file.text[first.span.start : first.span.end] == (
        "resource mana LOW..game.HIGH = 100 shown"
    )
    assert isinstance(second, ResourceDecl)
    assert (show(second.lowest), second.start, second.shown) == ("-5", None, False)
    assert isinstance(third, ToggleDecl)
    assert (third.name, third.key) == ("flying", "primary")
    assert third.default is not None and show(third.default) == "(!OFF)"
    assert isinstance(power, PowerDecl)
    heat, lit = power.items
    assert isinstance(heat, ResourceDecl) and isinstance(lit, ToggleDecl)
    assert (heat.name, lit.name, lit.key, lit.default) == ("heat", "lit", "secondary", None)


def test_action_lines() -> None:
    first, second = body_of(
        'origins add_velocity { "y": ${LIFT} }\norigins apoli:heal {\n    "amount": 2\n}'
    )
    assert isinstance(first, ActionLine) and isinstance(second, ActionLine)
    assert (first.name, second.name) == ("add_velocity", "apoli:heal")
    assert first.parts[0] == '{ "y": ' and first.parts[2] == " }"
    assert first.span.file.text[first.span.start : first.span.end] == "origins add_velocity"
    assert second.parts == ('{\n        "amount": 2\n    }',)


def test_spans_of_expressions() -> None:
    (statement,) = body_of("total = first + second * 2")
    assert isinstance(statement, Assign)
    value = statement.value
    assert isinstance(value, Binary)
    assert (value.span.column, value.span.end - value.span.start) == (13, 18)
    assert (value.operator_span.column, value.right.span.column) == (19, 21)
    assert (statement.span.column, statement.span.end - statement.span.start) == (5, 26)


# --- statements --------------------------------------------------------------


def test_local_variables() -> None:
    first, second = body_of("int steps = 0\nbool hit = steps > 3")
    assert isinstance(first, Local)
    assert isinstance(second, Local)
    assert (first.type, first.name, show(first.value)) == (Type.INT, "steps", "0")
    assert (second.type, second.name, show(second.value)) == (Type.BOOL, "hit", "(steps > 3)")
    assert first.name_span.column == 9


@pytest.mark.parametrize("operator", ["=", "+=", "-=", "*=", "/=", "%="])
def test_assignments(operator: str) -> None:
    (statement,) = body_of(f"count {operator} n + 1")
    assert isinstance(statement, Assign)
    assert isinstance(statement.target, Name)
    assert (statement.target.dotted, statement.operator, show(statement.value)) == (
        "count",
        operator,
        "(n + 1)",
    )


def test_assignment_targets() -> None:
    path, entity, far = body_of(
        "game.round.number = 1\n@s.cooldown -= 1\n@a[tag=x].game.players.lives = 3"
    )
    assert isinstance(path, Assign)
    assert isinstance(entity, Assign)
    assert isinstance(far, Assign)
    assert isinstance(path.target, Name)
    assert path.target.parts == ("game", "round", "number")
    assert isinstance(entity.target, EntityRef)
    assert (entity.target.selector, entity.target.parts) == ("@s", ("cooldown",))
    assert isinstance(far.target, EntityRef)
    assert (far.target.selector, far.target.parts) == ("@a[tag=x]", ("game", "players", "lives"))


def test_a_call_as_a_statement() -> None:
    first, second = body_of("dash()\ngame.mobs.spawn_wave(number, 2 + 1)")
    assert isinstance(first, CallStatement)
    assert isinstance(second, CallStatement)
    assert show(first.call) == "dash()"
    assert show(second.call) == "game.mobs.spawn_wave(number, (2 + 1))"


def test_if() -> None:
    (statement,) = body_of("if (@s.cooldown > 0) {\n    /say wait\n}")
    assert isinstance(statement, If)
    assert show(statement.condition) == "(@s.cooldown > 0)"
    assert commands_in(statement.then) == ["say wait"]
    assert statement.otherwise is None
    assert statement.else_span is None


def test_if_else() -> None:
    (statement,) = body_of("if (ready) {\n    /say yes\n} else {\n    /say no\n}")
    assert isinstance(statement, If)
    assert isinstance(statement.otherwise, Block)
    assert commands_in(statement.otherwise) == ["say no"]
    assert statement.else_span is not None
    assert (statement.else_span.line, statement.else_span.column) == (4, 7)


def test_else_if() -> None:
    (statement,) = body_of(
        "if (a > 60) {\n    /say one\n} else if (a > 0) {\n    /say two\n} else {\n    /say 3\n}"
    )
    assert isinstance(statement, If)
    second = statement.otherwise
    assert isinstance(second, If)
    assert show(second.condition) == "(a > 0)"
    assert commands_in(second.then) == ["say two"]
    assert isinstance(second.otherwise, Block)
    assert commands_in(second.otherwise) == ["say 3"]


def test_while() -> None:
    plain, changing = body_of(
        "while (b != 0) {\n    b -= 1\n}\n"
        "while (steps < 100 && !hit; steps += 1, positioned ^ ^ ^0.1) {\n}"
    )
    assert isinstance(plain, While)
    assert isinstance(changing, While)
    assert (show(plain.condition), plain.change, len(plain.body.statements)) == ("(b != 0)", (), 1)
    assert show(changing.condition) == "((steps < 100) && (!hit))"
    assign, move = changing.change
    assert isinstance(assign, Assign)
    assert (assign.operator, show(assign.value)) == ("+=", "1")
    assert isinstance(move, Move)
    assert move.text == "positioned ^ ^ ^0.1"


def test_for() -> None:
    declared, assigned = body_of(
        "for (int i = 0; i < 10; i += 1) {\n    /say hi\n}\nfor (n = 5; n > 0; n -= 1, at @s) {\n}"
    )
    assert isinstance(declared, For)
    assert isinstance(assigned, For)
    assert isinstance(declared.start, Local)
    assert (declared.start.name, show(declared.start.value)) == ("i", "0")
    assert show(declared.condition) == "(i < 10)"
    assert len(declared.change) == 1
    assert commands_in(declared.body) == ["say hi"]
    assert isinstance(assigned.start, Assign)
    assert [type(item) for item in assigned.change] == [Assign, Move]


def test_a_loop_header_may_set_per_entity_values() -> None:
    counted, waiting = body_of(
        "for (@s.timer = 0; @s.timer < 3; @s.timer += 1) {\n}\n"
        "while (@s.timer > 0; @s.timer -= 1, @s.game.lives += 1) {\n}"
    )
    assert isinstance(counted, For)
    assert isinstance(counted.start, Assign)
    assert isinstance(counted.start.target, EntityRef)
    assert (show(counted.start.target), show(counted.start.value)) == ("@s.timer", "0")
    assert isinstance(waiting, While)
    targets = [
        item.target for item in (*counted.change, *waiting.change) if isinstance(item, Assign)
    ]
    assert [show(target) for target in targets] == ["@s.timer", "@s.timer", "@s.game.lives"]


def test_break_continue_and_return() -> None:
    (loop,) = body_of("while (true) {\n    continue\n    break\n    return\n    return a + 1\n}")
    assert isinstance(loop, While)
    first, second, third, fourth = loop.body.statements
    assert isinstance(first, Continue)
    assert isinstance(second, Break)
    assert isinstance(third, Return)
    assert isinstance(fourth, Return)
    assert third.value is None
    assert fourth.value is not None
    assert show(fourth.value) == "(a + 1)"


def test_context_blocks() -> None:
    outer, plain = body_of(
        "as @a[scores={dash=1..}] at @s {   # everyone who asked\n"
        "    /say dash\n"
        "    positioned ~ ~1 ~ {\n"
        "    }\n"
        "}\n"
        "anchored eyes positioned ^ ^ ^ { }"
    )
    assert isinstance(outer, Context)
    assert isinstance(plain, Context)
    assert outer.header == "as @a[scores={dash=1..}] at @s"
    assert (outer.span.line, outer.span.column) == (2, 5)
    inner = outer.body.statements[1]
    assert isinstance(inner, Context)
    assert inner.header == "positioned ~ ~1 ~"
    assert plain.header == "anchored eyes positioned ^ ^ ^"
    assert plain.body.statements == ()


def test_a_command_with_insertions() -> None:
    (command,) = body_of('/tellraw @s "${@s.rewards} of ${total + 1}"')
    assert isinstance(command, Command)
    assert command.text == 'tellraw @s "${@s.rewards} of ${total + 1}"'
    start, first, middle, second, end = command.parts
    assert (start, middle, end) == ('tellraw @s "', " of ", '"')
    assert isinstance(first, Insert)
    assert isinstance(second, Insert)
    assert show(first.value) == "@s.rewards"
    assert show(second.value) == "(total + 1)"
    assert (first.span.column, second.span.column) == (18, 35)


def test_a_command_without_insertions_is_one_part() -> None:
    (command,) = body_of("/say \\${not} an insertion")
    assert isinstance(command, Command)
    assert command.parts == ("say ${not} an insertion",)


# --- the examples ------------------------------------------------------------


def test_the_hello_example() -> None:
    text = (EXAMPLES / "hello" / "src" / "main.bcon").read_text(encoding="utf-8")
    file = parse_text(text)
    assert headers(file) == ["on load", "on tick", "void report()"]
    load = file.items[0]
    assert isinstance(load, EntryBlock)
    assert commands_in(load.body)[2] == 'tellraw @a {"text":"Hello from Beacon","color":"gold"}'


V0_1_EXAMPLES = ["cooldown", "countdown", "hello", "kill_counter", "maths", "mixed", "multifile"]


@pytest.mark.parametrize("name", [*V0_1_EXAMPLES, "raycast"])
def test_every_v0_1_example_parses(name: str) -> None:
    sources = sorted((EXAMPLES / name / "src").rglob("*.bcon"))
    assert sources
    for source in sources:
        assert parse_text(source.read_text(encoding="utf-8")).items


def test_the_maths_helpers() -> None:
    text = (EXAMPLES / "maths" / "src" / "helpers.bcon").read_text(encoding="utf-8")
    assert headers(parse_text(text)) == [
        "int abs(int x)",
        "int min(int a, int b)",
        "int max(int a, int b)",
        "int clamp(int x, int low, int high)",
        "bool is_even(int x)",
        "int power(int base, int exponent)",
        "int gcd(int a, int b)",
    ]


# --- constants, `const for` and `const if` -----------------------------------


def test_constants() -> None:
    file = parse_text(
        "const int SEGMENTS = 6\n"
        "const bool DEBUG = !false\n"
        "const int LAST = SEGMENTS - 1\n"
        "const int FAR = other.DISTANCE * 2\n"
    )
    found = [
        (item.type, item.name, show(item.value))
        for item in file.items
        if isinstance(item, ConstantDecl)
    ]
    assert found == [
        (Type.INT, "SEGMENTS", "6"),
        (Type.BOOL, "DEBUG", "(!false)"),
        (Type.INT, "LAST", "(SEGMENTS - 1)"),
        (Type.INT, "FAR", "(other.DISTANCE * 2)"),
    ]
    first = file.items[0]
    assert isinstance(first, ConstantDecl)
    assert (first.name_span.line, first.name_span.column) == (1, 11)


def test_a_top_level_variable_may_start_from_a_calculation() -> None:
    (variable,) = parse_text("int total = SEGMENTS * 2 + 1\n").items
    assert isinstance(variable, VariableDecl)
    assert variable.value is not None
    assert show(variable.value) == "((SEGMENTS * 2) + 1)"


def test_a_constant_inside_a_block() -> None:
    constant, local = body_of("const int HALF = SEGMENTS / 2\nint x = HALF")
    assert isinstance(constant, ConstantDecl)
    assert (constant.type, constant.name, show(constant.value)) == (
        Type.INT,
        "HALF",
        "(SEGMENTS / 2)",
    )
    assert isinstance(local, Local)


def test_const_for() -> None:
    (statement,) = body_of("const for (int i = 0; i < SEGMENTS; i += 1) {\n    /say hi\n}")
    assert isinstance(statement, ConstFor)
    assert (statement.start.type, statement.start.name) == (Type.INT, "i")
    assert show(statement.start.value) == "0"
    assert show(statement.condition) == "(i < SEGMENTS)"
    (change,) = statement.change
    assert (change.operator, show(change.value)) == ("+=", "1")
    assert commands_in(statement.body) == ["say hi"]
    assert (statement.span.line, statement.span.column) == (2, 5)


def test_const_for_may_change_its_constant_more_than_once() -> None:
    (statement,) = body_of("const for (int i = 1; i < 100; i *= 2, i += 1) {\n}")
    assert isinstance(statement, ConstFor)
    assert [(change.operator, show(change.value)) for change in statement.change] == [
        ("*=", "2"),
        ("+=", "1"),
    ]


def test_const_if() -> None:
    (statement,) = body_of("const if (DEBUG) {\n    /say on\n}")
    assert isinstance(statement, ConstIf)
    assert show(statement.condition) == "DEBUG"
    assert commands_in(statement.then) == ["say on"]
    assert statement.otherwise is None
    assert statement.else_span is None


def test_const_if_else() -> None:
    (statement,) = body_of(
        "const if (LEVEL == 1) {\n"
        "    /say one\n"
        "} else const if (LEVEL == 2) {\n"
        "    /say two\n"
        "} else {\n"
        "    /say more\n"
        "}"
    )
    assert isinstance(statement, ConstIf)
    assert statement.else_span is not None
    assert (statement.else_span.line, statement.else_span.column) == (4, 7)
    second = statement.otherwise
    assert isinstance(second, ConstIf)
    assert show(second.condition) == "(LEVEL == 2)"
    assert commands_in(second.then) == ["say two"]
    assert isinstance(second.otherwise, Block)
    assert commands_in(second.otherwise) == ["say more"]


def test_const_if_and_if_may_follow_each_other() -> None:
    built_first, game_first = body_of(
        "const if (DEBUG) {\n} else if (ready) {\n}\nif (ready) {\n} else const if (DEBUG) {\n}"
    )
    assert isinstance(built_first, ConstIf)
    assert isinstance(built_first.otherwise, If)
    assert isinstance(game_first, If)
    assert isinstance(game_first.otherwise, ConstIf)


def test_the_tail_example_parses() -> None:
    # The constants of the example are in a file of their own.
    text = (EXAMPLES / "tail" / "src" / "parts" / "shape.bcon").read_text(encoding="utf-8")
    file = parse_text(text)
    names = [item.name for item in file.items if isinstance(item, ConstantDecl)]
    assert names == ["SEGMENTS", "TAG", "OWNER", "GAP", "HIGH", "LOW", "BLOCK", "TIP_BLOCK"]


# --- text in quotes ------------------------------------------------------------


def messages_from(text: str) -> tuple[File, list[str]]:
    diagnostics = Diagnostics()
    file = parse(SourceFile("src/main.bcon", text), diagnostics)
    return file, [item.message for item in diagnostics.in_order()]


def test_a_text_constant() -> None:
    (constant,) = parse_text('const string TAG = "tail"\n').items
    assert isinstance(constant, ConstantDecl)
    assert (constant.type, constant.name) == (Type.STRING, "TAG")
    value = constant.value
    assert isinstance(value, StringLiteral)
    assert value.parts == ("tail",)
    assert (value.span.column, value.span.end - value.span.start) == (20, len('"tail"'))


def test_text_with_values_pasted_in() -> None:
    assert value_of('"${TAG}_${i + 1} of ${names.COUNT}"') == (
        '"${TAG}_${(i + 1)} of ${names.COUNT}"'
    )
    assert value_of('""') == '""'
    assert value_of('"a ${"b"} c"') == '"a ${"b"} c"'


def test_text_is_a_value_like_any_other() -> None:
    assert value_of('TAG == "tail" && "a" != "b"') == '((TAG == "tail") && ("a" != "b"))'
    assert value_of('("x")') == '"x"'


def test_a_text_constant_inside_a_block() -> None:
    (constant,) = body_of('const string SEGMENT = "${TAG}_${i}"')
    assert isinstance(constant, ConstantDecl)
    assert (constant.type, constant.name, show(constant.value)) == (
        Type.STRING,
        "SEGMENT",
        '"${TAG}_${i}"',
    )


def test_text_in_a_command() -> None:
    (command,) = body_of('/say ${"written ${HERE}"}')
    assert isinstance(command, Command)
    before, value = command.parts
    assert before == "say "
    assert not isinstance(value, str)
    assert show(value.value) == '"written ${HERE}"'


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ('string name = "top"\n', "a variable cannot be a `string`"),
        ("string label\n", "a variable cannot be a `string`"),
        ("entity string title\n", "a per-entity value cannot be a `string`"),
        ("string describe() {\n}\n", "a function cannot return a `string`"),
        ("void takes(string what) {\n}\n", "a parameter cannot be a `string`"),
        ('void f() {\n    string local = "x"\n}\n', "a variable cannot be a `string`"),
        (
            'void f() {\n    for (string s = "a"; true; x += 1) {\n    }\n}\n',
            "a variable cannot be a `string`",
        ),
        (
            'void f() {\n    const for (string s = "a"; s == "a"; s = "b") {\n    }\n}\n',
            "the constant that counts the steps of a `const for` cannot be a `string`",
        ),
    ],
)
def test_only_a_constant_can_be_a_string(text: str, message: str) -> None:
    file, messages = messages_from(text)
    assert messages == [message]
    # The declaration is still read, so nothing else is reported because of it.
    assert len(file.items) == 1


def test_text_in_single_quotes_is_reported_with_a_hint() -> None:
    diagnostics = Diagnostics()
    parse(SourceFile("src/main.bcon", "const string TAG = 'tail'\n"), diagnostics)
    (found,) = diagnostics.in_order()
    assert found.message == "expected a value, not `'tail'`"
    assert found.hint == 'Text is written in double quotes, as in `"tail"`.'


def test_text_that_is_not_closed_is_reported_by_the_lexer_alone() -> None:
    _, messages = messages_from('const string TAG = "tail\nint x = 0\n')
    assert messages == ['this text has no closing `"`']


def test_a_mistake_inside_the_braces_of_text_is_reported_where_it_is() -> None:
    diagnostics = Diagnostics()
    parse(SourceFile("src/main.bcon", 'const string TAG = "a ${1 +} b"\n'), diagnostics)
    (found,) = diagnostics.in_order()
    assert (found.span.line, found.span.column) == (1, 28)


def test_const_needs_a_type() -> None:
    _, messages = messages_from("const TAG = 1\n")
    assert messages == [
        "expected `int`, `float`, `bool`, `string`, `vec3`, `for` or `if` after `const`, not `TAG`"
    ]


# --- import ----------------------------------------------------------------------


def test_an_import() -> None:
    first, second, third = parse_text(
        "import game.players\nimport game.rounds as r\nimport settings as cfg  # a note\n"
    ).items
    assert isinstance(first, ImportDecl)
    assert (first.parts, first.name, first.renamed) == (("game", "players"), "players", False)
    assert first.dotted == "game.players"
    assert (first.path_span.column, first.name_span.column) == (8, 13)
    assert isinstance(second, ImportDecl)
    assert (second.parts, second.name, second.renamed) == (("game", "rounds"), "r", True)
    assert (second.name_span.column, second.span.end - second.span.start) == (
        23,
        len("import game.rounds as r"),
    )
    assert isinstance(third, ImportDecl)
    assert (third.parts, third.name) == (("settings",), "cfg")


def test_an_import_may_stand_anywhere_at_the_top_level() -> None:
    file = parse_text("int x = 0\nimport game.players\nvoid f() {\n}\nimport game.rounds\n")
    assert [type(item).__name__ for item in file.items] == [
        "VariableDecl",
        "ImportDecl",
        "FunctionDecl",
        "ImportDecl",
    ]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("import\n", "expected the path of a file after `import`, but the line ends here"),
        ("import 5\n", "expected the path of a file after `import`, not `5`"),
        ("import game.\n", "expected a name after `.`, but the line ends here"),
        (
            "import game.players as\n",
            "expected the name of the imported file after `as`, but the line ends here",
        ),
        (
            "import game.players as if\n",
            "`if` is a reserved word and cannot be the name of the imported file",
        ),
        ("import data.players\n", "`data` is a reserved word and cannot be part of a path"),
        ("import game.players, game.rounds\n", "expected the end of the line, not `,`"),
        ("void f() {\n    import game.players\n}\n", "`import` must be at the top level of a file"),
    ],
)
def test_mistakes_in_an_import(text: str, message: str) -> None:
    _, messages = messages_from(text)
    assert messages == [message]


def test_the_lines_after_a_wrong_import_are_still_read() -> None:
    file, messages = messages_from("import\nimport game.players\nint x = 0\n")
    assert len(messages) == 1
    assert [type(item).__name__ for item in file.items] == ["ImportDecl", "VariableDecl"]


# --- JSON files --------------------------------------------------------------


def json_files(text: str) -> list[JsonDecl]:
    return [item for item in parse_text(text).items if isinstance(item, JsonDecl)]


def test_a_json_file() -> None:
    (file,) = json_files('json predicate is_sneaking {\n  "a": 1\n}\n')
    assert (file.folder, file.name) == ("predicate", "is_sneaking")
    assert file.parts == ('{\n  "a": 1\n}',)
    assert (file.folder_span.line, file.folder_span.column) == (1, 6)
    assert (file.name_span.line, file.name_span.column) == (1, 16)
    assert (file.span.column, file.span.end - file.span.start) == (
        1,
        len("json predicate is_sneaking"),
    )
    assert (file.body_span.line, file.body_span.column) == (1, 28)
    assert file.body_span.end - file.body_span.start == len('{\n  "a": 1\n}')


def test_the_folder_of_a_json_file_can_have_slashes_dots_and_dashes() -> None:
    files = json_files("json tags/entity_type a {}\njson worldgen/noise-settings.v2 b {}\n")
    assert [file.folder for file in files] == ["tags/entity_type", "worldgen/noise-settings.v2"]


def test_a_json_file_can_have_a_reserved_word_as_its_name() -> None:
    (file,) = json_files("json predicate if {}\n")
    assert file.name == "if"


def test_insertions_in_a_json_file_are_expressions() -> None:
    (file,) = json_files('json predicate near { "max": ${REACH * 2}, "type": "${names.MOB}" }\n')
    first, value, middle, text, last = file.parts
    assert (first, middle, last) == ('{ "max": ', ', "type": "', '" }')
    assert isinstance(value, Insert)
    assert isinstance(text, Insert)
    assert (show(value.value), show(text.value)) == ("(REACH * 2)", "names.MOB")
    assert (value.span.column, value.span.end - value.span.start) == (
        30,
        len("${REACH * 2}"),
    )


def test_json_files_stand_among_the_other_top_level_items() -> None:
    file = parse_text(
        "import game.rules\n"
        "const int REACH = 6\n"
        "json predicate a {}\n"
        "void f() {\n"
        "}\n"
        "json loot_table b {}\n"
    )
    assert [type(item).__name__ for item in file.items] == [
        "ImportDecl",
        "ConstantDecl",
        "JsonDecl",
        "FunctionDecl",
        "JsonDecl",
    ]


JSON_SHAPE = (
    "A JSON file is written `json predicate is_sneaking { ... }`: the datapack folder "
    "it goes in, the name of the file, then the file itself from `{` to `}`."
)


def reports_from(text: str) -> list[tuple[str, int, int, str | None]]:
    """Each message for some source text, with its line and column and its hint."""
    diagnostics = Diagnostics()
    parse(SourceFile("src/main.bcon", text), diagnostics)
    return [
        (item.message, item.span.line, item.span.column, item.hint)
        for item in diagnostics.in_order()
    ]


def test_json_without_a_folder() -> None:
    assert reports_from("json\n") == [
        (
            "expected the folder of the JSON file after `json`, but the line ends here",
            1,
            5,
            JSON_SHAPE,
        )
    ]
    assert reports_from('json { "a": 1 }\n') == [
        ("expected the folder of the JSON file after `json`, not `{`", 1, 6, JSON_SHAPE)
    ]
    assert reports_from("json = 3\n") == [
        ("expected the folder of the JSON file after `json`, not `=`", 1, 6, JSON_SHAPE)
    ]


def test_json_with_one_word_only() -> None:
    assert reports_from("json predicate\njson is_sneaking {}\n") == [
        ("`json` needs a folder and then a name, and only `predicate` is here", 1, 6, JSON_SHAPE),
        ("`json` needs a folder and then a name, and only `is_sneaking` is here", 2, 6, JSON_SHAPE),
    ]


def test_json_with_a_word_too_many() -> None:
    assert reports_from("json tags block stones {}\n") == [
        (
            "expected `{` after the name `block`, not `stones`",
            1,
            17,
            "The name of the file is one word. A folder inside a folder is written "
            "with a slash, as in `tags/block`.",
        )
    ]


def test_json_without_the_file_itself() -> None:
    assert reports_from("json predicate is_sneaking\n{\n}\n")[0] == (
        "expected `{` after the name of the JSON file, but the line ends here",
        1,
        27,
        "The file starts on the same line: `json predicate is_sneaking {`.",
    )


def test_a_folder_a_json_file_cannot_have() -> None:
    hint = (
        "A folder is written as a datapack names it, in small letters: `predicate`, "
        "`loot_table`, `tags/block`. It can hold `a-z`, `0-9`, `_`, `-`, `.` and `/`."
    )
    assert reports_from(
        "json Predicate a {}\njson tags/ b {}\njson tags//block c {}\njson tags\\block d {}\n"
    ) == [
        ("`Predicate` cannot be the folder of a JSON file", 1, 6, hint),
        ("`tags/` cannot be the folder of a JSON file", 2, 6, hint),
        ("`tags//block` cannot be the folder of a JSON file", 3, 6, hint),
        ("`tags\\block` cannot be the folder of a JSON file", 4, 6, hint),
    ]
    # A folder cannot start with a slash, and then `json` is not taken as starting a file.
    assert reports_from("json /tags c {}\n") == [
        ("expected the folder of the JSON file after `json`, not `/`", 1, 6, JSON_SHAPE)
    ]


def test_a_name_a_json_file_cannot_have() -> None:
    rule = (
        "The name becomes part of the file's name in the pack, so it must "
        "use `a-z`, `0-9` and `_`, and start with a letter."
    )
    assert reports_from("json predicate Is-Sneaking {}\njson predicate 9 {}\n") == [
        ("`Is-Sneaking` cannot be the name of a JSON file", 1, 16, f"{rule} Try `is_sneaking`."),
        ("`9` cannot be the name of a JSON file", 2, 16, rule),
    ]


def test_a_wrong_folder_and_a_wrong_name_are_both_reported_and_the_file_is_kept() -> None:
    file, messages = messages_from("json Tags Bad-Name {}\nint x = 0\n")
    assert messages == [
        "`Tags` cannot be the folder of a JSON file",
        "`Bad-Name` cannot be the name of a JSON file",
    ]
    assert [type(item).__name__ for item in file.items] == ["JsonDecl", "VariableDecl"]


def test_a_json_file_that_is_a_list() -> None:
    assert reports_from('json tags/block stones ["minecraft:stone"]\nint x = 0\n') == [
        (
            "a JSON file written with `json` starts with `{`",
            1,
            24,
            "A file that is a list at the top cannot be written this way yet. Put it in "
            "the project's `data/` folder, which is copied into the pack as it is.",
        )
    ]


def test_something_after_a_json_file_on_its_line() -> None:
    assert reports_from('json predicate a { "a": 1 } { "b": 2 }\n') == [
        ("expected the end of the line, not `{`", 1, 29, "Each statement has a line to itself.")
    ]


def test_a_json_file_inside_a_block() -> None:
    file, messages = messages_from(
        'void f() {\n    json predicate a {\n      "a": 1\n    }\n    /say after\n}\n'
    )
    assert messages == ["a JSON file must be at the top level of a file"]
    (function,) = file.items
    assert isinstance(function, FunctionDecl)
    assert commands_in(function.body) == ["say after"]
    assert reports_from("on load {\n    json predicate a {}\n}\n") == [
        (
            "a JSON file must be at the top level of a file",
            2,
            5,
            "Move it out of the block. A `json` declaration writes a file into the "
            "pack while it is built. Nothing runs it.",
        )
    ]


def test_a_mistake_inside_an_insertion_of_a_json_file() -> None:
    file, messages = messages_from('json predicate a { "a": ${REACH + } }\nint x = 0\n')
    assert messages == ["expected a value, but the `${...}` ends here"]
    assert [type(item).__name__ for item in file.items] == ["VariableDecl"]


def test_a_json_file_the_lexer_has_reported_is_left_out_without_a_second_message() -> None:
    file, messages = messages_from('json predicate a {\n  "a": 1\n\nint x = 0\n')
    assert messages == ["this JSON file has no closing `}`"]
    assert [type(item).__name__ for item in file.items] == ["VariableDecl"]
    _, messages = messages_from("json tags/block a [\n  1\n\nint x = 0\n")
    assert messages == ["this JSON file has no closing `]`"]


# --- ${...} in a header, a move, a test and a selector --------------------------


def shown_parts(parts: tuple[str | Insert, ...]) -> list[str]:
    """Plain text as it is, and each `${...}` as its value in angle brackets."""
    return [part if isinstance(part, str) else f"<{show(part.value)}>" for part in parts]


def test_text_for_minecraft_without_insertions_is_one_part() -> None:
    context, loop, assign = body_of(
        "as @a at @s {\n}\nwhile (entity @s[tag=a]; positioned ^ ^ ^1) {\n}\n@e[tag=a].lives = 1\n"
    )
    assert isinstance(context, Context)
    assert context.parts == ("as @a at @s",)
    assert isinstance(loop, While)
    assert isinstance(loop.condition, MinecraftTest)
    assert loop.condition.parts == ("entity @s[tag=a]",)
    (move,) = loop.change
    assert isinstance(move, Move)
    assert move.parts == ("positioned ^ ^ ^1",)
    assert isinstance(assign, Assign)
    assert isinstance(assign.target, EntityRef)
    assert assign.target.selector_parts == ("@e[tag=a]",)


def test_insertions_in_the_header_of_a_context_block() -> None:
    (context,) = body_of("as @e[tag=${TAG}_${i + 1}] at @s {\n    /say hi\n}\n")
    assert isinstance(context, Context)
    assert context.header == "as @e[tag=${TAG}_${i + 1}] at @s"  # as it was written
    assert shown_parts(context.parts) == ["as @e[tag=", "<TAG>", "_", "<(i + 1)>", "] at @s"]
    assert commands_in(context.body) == ["say hi"]
    insert = context.parts[1]
    assert isinstance(insert, Insert)
    assert (insert.span.column, insert.span.end - insert.span.start) == (15, len("${TAG}"))


def test_insertions_in_a_test_and_in_a_move() -> None:
    (loop,) = body_of(
        "while (entity @e[distance=..${reach}] && x; positioned ^ ^ ^${step}, x += 1) {\n}\n"
    )
    assert isinstance(loop, While)
    assert isinstance(loop.condition, Binary)
    test = loop.condition.left
    assert isinstance(test, MinecraftTest)
    assert test.text == "entity @e[distance=..${reach}]"
    assert shown_parts(test.parts) == ["entity @e[distance=..", "<reach>", "]"]
    move, change = loop.change
    assert isinstance(move, Move)
    assert move.text == "positioned ^ ^ ^${step}"
    assert shown_parts(move.parts) == ["positioned ^ ^ ^", "<step>"]
    assert isinstance(change, Assign)


def test_insertions_in_a_selector() -> None:
    write, read = body_of(
        "@e[tag=${TAG}_${i},limit=1].lives = 3\nx = @e[tag=${TAG},limit=1].game.lives + 1\n"
    )
    assert isinstance(write, Assign)
    target = write.target
    assert isinstance(target, EntityRef)
    assert target.selector == "@e[tag=${TAG}_${i},limit=1]"
    assert shown_parts(target.selector_parts) == ["@e[tag=", "<TAG>", "_", "<i>", ",limit=1]"]
    assert isinstance(read, Assign)
    assert isinstance(read.value, Binary)
    source = read.value.left
    assert isinstance(source, EntityRef)
    assert source.parts == ("game", "lives")
    assert shown_parts(source.selector_parts) == ["@e[tag=", "<TAG>", ",limit=1]"]


def test_an_escaped_insertion_outside_a_command_is_plain_text() -> None:
    (context,) = body_of('as @e[name="\\${x}"] {\n}\n')
    assert isinstance(context, Context)
    assert context.header == 'as @e[name="\\${x}"]'
    assert context.parts == ('as @e[name="${x}"]',)


@pytest.mark.parametrize(
    ("line", "what", "column", "length"),
    [
        ("as @e[tag=$(tag)_${i}] {\n    }", "header", 5, len("as @e[tag=$(tag)_${i}]")),
        ("if (entity @e[tag=$(tag)_${i}]) {\n    }", "test", 9, len("entity @e[tag=$(tag)_${i}]")),
        (
            "while (x < 3; positioned ^ ^ ^$(far)${i}) {\n    }",
            "move",
            19,
            len("positioned ^ ^ ^$(far)${i}"),
        ),
        ("@e[tag=$(tag)_${i}].lives = 1", "selector", 5, len("@e[tag=$(tag)_${i}]")),
    ],
)
def test_minecrafts_macro_form_next_to_an_insertion(
    line: str, what: str, column: int, length: int
) -> None:
    diagnostics = Diagnostics()
    parse(SourceFile("src/main.bcon", f"void f() {{\n    {line}\n}}\n"), diagnostics)
    (found,) = diagnostics.in_order()
    assert found.message == (
        f"a {what} that inserts a value with `${{...}}` cannot also contain `$(`"
    )
    assert (found.span.line, found.span.column) == (2, column)
    assert found.span.end - found.span.start == length
    assert found.hint == (
        "Minecraft would try to fill in the `$(...)` as well, and the command would fail. "
        "Remove the `$(`."
    )


@pytest.mark.parametrize(
    "line",
    [
        "as @e[tag=${TAG] at @s {\n        /say inside\n    }",
        "if (entity @e[tag=${TAG]) {\n        /say inside\n    }",
        "for (int i = 0; i < 3; i += 1, positioned ^ ^ ^${i) {\n        /say inside\n    }",
        "@e[tag=${TAG,limit=1].lives = 3",
    ],
)
def test_an_insertion_the_lexer_has_reported_gives_no_second_message(line: str) -> None:
    file, messages = messages_from(f"void f() {{\n    {line}\n    /say after\n}}\n")
    assert messages == ["this `${` has no closing `}`"]
    (function,) = file.items
    assert isinstance(function, FunctionDecl)
    assert commands_in(function.body) == ["say after"]


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("as @e[tag=${}] {\n    }", "expected a value inside `${...}`, but the `${...}` ends here"),
        (
            "if (entity @e[tag=${steps + }]) {\n    }",
            "expected a value, but the `${...}` ends here",
        ),
        (
            "while (x < 3; positioned ^ ^ ^${a b}) {\n    }",
            "expected `}` after the value, not `b`",
        ),
        ("@e[tag=${1 +}].lives = 3", "expected a value, but the `${...}` ends here"),
    ],
)
def test_a_mistake_inside_an_insertion_outside_a_command(line: str, message: str) -> None:
    file, messages = messages_from(f"void f() {{\n    {line}\n    /say after\n}}\n")
    assert messages == [message]
    (function,) = file.items
    assert isinstance(function, FunctionDecl)
    assert commands_in(function.body) == ["say after"]
