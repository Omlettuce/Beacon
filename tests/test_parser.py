"""The parser on source that is right. Source with mistakes is in `tests/cases/errors/`."""

from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.parser import parse
from beaconmc.source import SourceFile
from beaconmc.syntax import Command, EntryBlock, EntryKind, File, FunctionDecl
from harness import EXAMPLES


def parse_text(text: str) -> File:
    diagnostics = Diagnostics()
    file = parse(SourceFile("src/main.bcon", text), diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    return file


def test_an_empty_file_has_no_items() -> None:
    assert parse_text("").items == ()
    assert parse_text("\n\n# only a comment\n").items == ()


def test_a_function() -> None:
    file = parse_text("void dash() {\n    /effect give @s speed 2 3\n    /say dash\n}\n")
    (function,) = file.items
    assert isinstance(function, FunctionDecl)
    assert function.name == "dash"
    assert function.header == "void dash()"
    assert (function.span.line, function.span.column) == (1, 1)
    assert (function.name_span.line, function.name_span.column) == (1, 6)
    assert [statement.text for statement in function.body.statements] == [
        "effect give @s speed 2 3",
        "say dash",
    ]
    assert isinstance(function.body.statements[0], Command)
    assert function.body.statements[1].span.line == 3


def test_entry_blocks() -> None:
    file = parse_text("on load {\n    /say loaded\n}\n\non tick {\n}\n")
    load, tick = file.items
    assert isinstance(load, EntryBlock)
    assert isinstance(tick, EntryBlock)
    assert (load.kind, load.header) == (EntryKind.LOAD, "on load")
    assert (tick.kind, tick.header) == (EntryKind.TICK, "on tick")
    assert [statement.text for statement in load.body.statements] == ["say loaded"]
    assert tick.body.statements == ()
    assert tick.span.line == 5


def test_an_empty_block_may_be_written_on_one_line() -> None:
    file = parse_text("void nothing() { }\non tick {}\n")
    assert [item.body.statements for item in file.items] == [(), ()]


def test_spacing_and_blank_lines_do_not_matter() -> None:
    file = parse_text("\n\nvoid   spaced  (  )   {\n\n\n\t/say hi\n\n}\n\n\n")
    (function,) = file.items
    assert isinstance(function, FunctionDecl)
    assert function.header == "void spaced()"
    assert [statement.text for statement in function.body.statements] == ["say hi"]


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
    assert [statement.text for statement in load.body.statements] == ["say hi"]


def test_no_line_end_after_the_last_brace() -> None:
    assert len(parse_text("on load {\n    /say hi\n}").items) == 1


def test_several_blocks_of_the_same_kind_are_allowed() -> None:
    file = parse_text("on tick {\n}\non tick {\n}\non load {\n}\n")
    assert [item.header for item in file.items] == ["on tick", "on tick", "on load"]


def test_load_and_tick_may_be_function_names() -> None:
    file = parse_text("void load() {\n}\nvoid tick() {\n}\n")
    assert [item.header for item in file.items] == ["void load()", "void tick()"]


def test_the_hello_example() -> None:
    text = (EXAMPLES / "hello" / "src" / "main.bcon").read_text(encoding="utf-8")
    file = parse_text(text)
    assert [item.header for item in file.items] == ["on load", "on tick", "void report()"]
    assert [len(item.body.statements) for item in file.items] == [3, 1, 1]
    assert file.items[0].body.statements[2].text == (
        'tellraw @a {"text":"Hello from Beacon","color":"gold"}'
    )


def test_the_mixed_example() -> None:
    text = (EXAMPLES / "mixed" / "src" / "main.bcon").read_text(encoding="utf-8")
    file = parse_text(text)
    assert [item.header for item in file.items] == [
        "on load",
        "on tick",
        "void sneak_sparkle()",
        "void glow()",
    ]
