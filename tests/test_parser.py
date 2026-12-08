"""The parser on source that is right. Source with mistakes is in `tests/cases/errors/`."""

import pytest

from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.parser import parse
from beaconmc.source import SourceFile
from beaconmc.syntax import (
    Assign,
    Binary,
    Block,
    BoolLiteral,
    Break,
    Call,
    CallStatement,
    Command,
    Context,
    Continue,
    EntityDecl,
    EntityRef,
    EntryBlock,
    EntryKind,
    Expression,
    File,
    For,
    FunctionDecl,
    If,
    Insert,
    IntLiteral,
    Local,
    Move,
    Name,
    Return,
    Statement,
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
        case BoolLiteral(value=truth):
            return "true" if truth else "false"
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
