import pytest

from beaconmc.diagnostics import Diagnostics, render_all
from beaconmc.lexer import TokenKind, lex
from beaconmc.naming import RESERVED_WORDS
from beaconmc.source import SourceFile, decode_source

NAME = TokenKind.NAME
KEYWORD = TokenKind.KEYWORD
LBRACE = TokenKind.LBRACE
RBRACE = TokenKind.RBRACE
LPAREN = TokenKind.LPAREN
RPAREN = TokenKind.RPAREN
COMMAND = TokenKind.COMMAND
NEWLINE = TokenKind.NEWLINE
ERROR = TokenKind.ERROR
EOF = TokenKind.EOF


def lex_text(text: str) -> tuple[list[tuple[TokenKind, str]], Diagnostics]:
    """The tokens of some source text, without the `EOF` at the end, and what was reported."""
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    assert tokens[-1].kind is EOF
    return [(token.kind, token.text) for token in tokens[:-1]], diagnostics


def kinds(text: str) -> list[TokenKind]:
    tokens, diagnostics = lex_text(text)
    assert len(diagnostics) == 0
    return [kind for kind, _ in tokens]


def commands(text: str) -> list[str]:
    """The commands in some source text, which must lex without anything being reported."""
    tokens, diagnostics = lex_text(text)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    return [value for kind, value in tokens if kind is COMMAND]


# --- names, reserved words, braces, parentheses, line ends -------------------


def test_a_function_header() -> None:
    tokens, diagnostics = lex_text("void dash() {\n}\n")
    assert len(diagnostics) == 0
    assert tokens == [
        (KEYWORD, "void"),
        (NAME, "dash"),
        (LPAREN, "("),
        (RPAREN, ")"),
        (LBRACE, "{"),
        (NEWLINE, "\n"),
        (RBRACE, "}"),
        (NEWLINE, "\n"),
    ]


def test_load_and_tick_are_ordinary_names() -> None:
    tokens, _ = lex_text("on load {")
    assert tokens == [(KEYWORD, "on"), (NAME, "load"), (LBRACE, "{")]
    tokens, _ = lex_text("on tick {")
    assert tokens == [(KEYWORD, "on"), (NAME, "tick"), (LBRACE, "{")]


@pytest.mark.parametrize("word", sorted(RESERVED_WORDS))
def test_every_reserved_word_is_a_keyword(word: str) -> None:
    assert lex_text(word)[0] == [(KEYWORD, word)]


@pytest.mark.parametrize("word", ["dash", "Dash", "swingLeft", "x9", "_hidden", "voided", "iff"])
def test_other_words_are_names(word: str) -> None:
    assert lex_text(word)[0] == [(NAME, word)]


def test_an_empty_file_has_only_the_end() -> None:
    assert kinds("") == []
    assert kinds("   \t  ") == []
    assert kinds("\n\n") == [NEWLINE, NEWLINE]


def test_text_the_skeleton_does_not_know_is_one_error_token_per_run() -> None:
    tokens, diagnostics = lex_text("x = @s.cooldown+5 (7)")
    assert len(diagnostics) == 0  # the parser reports these, not the lexer
    assert tokens == [
        (NAME, "x"),
        (ERROR, "="),
        (ERROR, "@s.cooldown+5"),
        (LPAREN, "("),
        (ERROR, "7"),
        (RPAREN, ")"),
    ]


def test_token_positions() -> None:
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", "on load {\n    /say hi\n}\n"), diagnostics)
    where = [(token.kind, token.span.line, token.span.column) for token in tokens]
    assert where == [
        (KEYWORD, 1, 1),
        (NAME, 1, 4),
        (LBRACE, 1, 9),
        (NEWLINE, 1, 10),
        (COMMAND, 2, 5),
        (NEWLINE, 2, 12),
        (RBRACE, 3, 1),
        (NEWLINE, 3, 2),
        (EOF, 4, 1),
    ]


# --- comments ----------------------------------------------------------------


def test_a_comment_runs_to_the_end_of_the_line() -> None:
    text = "# a comment on its own line\non tick {   # a comment after a brace\n}\n"
    assert kinds(text) == [NEWLINE, KEYWORD, NAME, LBRACE, NEWLINE, RBRACE, NEWLINE]


def test_a_comment_at_the_end_of_the_file() -> None:
    assert kinds("on load { }\n# the end") == [KEYWORD, NAME, LBRACE, RBRACE, NEWLINE]


def test_hash_inside_parentheses_is_not_a_comment() -> None:
    tokens, _ = lex_text("void f(#minecraft:logs) {")
    assert tokens == [
        (KEYWORD, "void"),
        (NAME, "f"),
        (LPAREN, "("),
        (ERROR, "#minecraft:logs"),
        (RPAREN, ")"),
        (LBRACE, "{"),
    ]


def test_parentheses_do_not_stay_open_onto_the_next_line() -> None:
    assert kinds("void f(\n# a comment\n") == [KEYWORD, NAME, LPAREN, NEWLINE, NEWLINE]


# --- command lines -----------------------------------------------------------


def test_a_command_runs_to_the_end_of_the_line_without_its_slash() -> None:
    tokens, _ = lex_text("    /effect give @s minecraft:speed 2 3 true\n")
    assert tokens == [(COMMAND, "effect give @s minecraft:speed 2 3 true"), (NEWLINE, "\n")]


def test_spaces_around_a_command_are_dropped() -> None:
    assert commands("\t/  say hi \t \n") == ["say hi"]


def test_a_command_keeps_everything_else_as_written() -> None:
    assert commands('/tellraw @a {"text":"a  b","color":"gold"}') == [
        'tellraw @a {"text":"a  b","color":"gold"}'
    ]


def test_hash_in_a_command_is_part_of_the_command() -> None:
    assert commands("/say standing on a log #not-a-comment\n") == [
        "say standing on a log #not-a-comment"
    ]


def test_braces_in_a_command_are_part_of_the_command() -> None:
    assert kinds("on load {\n/data merge storage a:b {x:1}\n}") == [
        KEYWORD, NAME, LBRACE, NEWLINE, COMMAND, NEWLINE, RBRACE,
    ]  # fmt: skip


def test_a_slash_only_starts_a_command_at_the_start_of_a_line() -> None:
    tokens, _ = lex_text("on load { /say hi }")
    assert tokens == [
        (KEYWORD, "on"),
        (NAME, "load"),
        (LBRACE, "{"),
        (ERROR, "/say"),
        (NAME, "hi"),
        (RBRACE, "}"),
    ]


def test_a_backslash_inside_a_command_is_kept() -> None:
    assert commands(r'/tellraw @a "one\ntwo \\ three"') == [r'tellraw @a "one\ntwo \\ three"']


def test_windows_line_ends() -> None:
    file, _ = decode_source("src/main.bcon", b"on load {\r\n    /say hi\r\n}\r\n")
    diagnostics = Diagnostics()
    tokens = lex(file, diagnostics)
    assert len(diagnostics) == 0
    assert [token.text for token in tokens if token.kind is COMMAND] == ["say hi"]


# --- long commands -----------------------------------------------------------


def test_a_backslash_at_the_end_of_a_line_continues_the_command() -> None:
    text = (
        "/execute as @e[tag=tail_1,limit=1] at @s \\\n"
        "    facing entity @e[tag=tail_0,limit=1] feet \\\n"
        "    run tp @s ^ ^ ^-0.3 ~ ~\n"
    )
    assert commands(text) == [
        "execute as @e[tag=tail_1,limit=1] at @s "
        "facing entity @e[tag=tail_0,limit=1] feet "
        "run tp @s ^ ^ ^-0.3 ~ ~"
    ]


def test_lines_are_joined_with_nothing_in_between() -> None:
    text = (
        "/summon minecraft:firework_rocket ~ ~1 ~ {\\\n"
        "    LifeTime:20,\\\n"
        '    FireworksItem:{id:"minecraft:firework_rocket",count:1}\\\n'
        "}\n"
    )
    assert commands(text) == [
        "summon minecraft:firework_rocket ~ ~1 ~ "
        '{LifeTime:20,FireworksItem:{id:"minecraft:firework_rocket",count:1}}'
    ]


def test_spaces_after_the_backslash_do_not_stop_it() -> None:
    assert commands("/say one \\  \t\n  two\n") == ["say one two"]


def test_a_continued_command_is_one_token_and_the_next_line_is_separate() -> None:
    assert kinds("/say one \\\n    two\n/say three\n") == [COMMAND, NEWLINE, COMMAND, NEWLINE]


def test_hash_and_slash_on_a_continued_line_are_part_of_the_command() -> None:
    assert commands("/execute if block ~ ~ ~ \\\n    #minecraft:logs run \\\n/say hi\n") == [
        "execute if block ~ ~ ~ #minecraft:logs run /say hi"
    ]


def test_continuing_onto_an_empty_line_ends_the_command() -> None:
    assert commands("/say one \\\n\n/say two\n") == ["say one", "say two"]


def test_only_the_last_backslash_of_a_line_continues_it() -> None:
    assert commands("/say a\\\\\nb\n") == ["say a\\b"]


def test_an_open_brace_does_not_continue_a_command() -> None:
    tokens, _ = lex_text("/summon pig ~ ~ ~ {\n    NoAI:1b\n")
    assert tokens[0] == (COMMAND, "summon pig ~ ~ ~ {")
    assert tokens[1] == (NEWLINE, "\n")
    assert tokens[2] == (NAME, "NoAI")


@pytest.mark.parametrize("text", ["on load {\n    /say hi \\", "on load {\n    /say hi \\\n"])
def test_a_backslash_that_ends_the_last_line_is_an_error(text: str) -> None:
    tokens, diagnostics = lex_text(text)
    assert (COMMAND, "say hi") in tokens
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:2:13: error: this backslash ends the last line of the file, "
        "so there is no line to join\n"
        "    2 |     /say hi \\\n"
        "      |             ^\n"
        "  hint: Remove the backslash, or write the rest of the command on the next line.\n"
    )


def test_an_empty_command_is_an_error() -> None:
    tokens, diagnostics = lex_text("on load {\n    /   \n}\n")
    assert (COMMAND, "") in tokens
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:2:5: error: this command is empty\n"
        "    2 |     /   \n"
        "      |     ^\n"
        "  hint: Write the Minecraft command after the slash, such as `/say hello`.\n"
    )


# --- ${...} ------------------------------------------------------------------


def test_backslash_dollar_brace_is_plain_text() -> None:
    assert commands(r'/tellraw @a "costs \${price}"') == ['tellraw @a "costs ${price}"']
    assert commands(r"/say \\${x}") == [r"say \${x}"]


def test_a_dollar_alone_is_plain_text() -> None:
    assert commands("/say $5 and $(name) and {$}") == ["say $5 and $(name) and {$}"]


def test_inserting_a_value_is_not_supported_yet() -> None:
    _, diagnostics = lex_text('/tellraw @s "Rewards: ${@s.rewards} of ${total}"\n')
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:1:23: error: inserting a value with `${...}` is not supported yet\n"
        '    1 | /tellraw @s "Rewards: ${@s.rewards} of ${total}"\n'
        "      |                       ^^\n"
        "  hint: Write `\\${` if the command needs the plain characters `${`.\n"
    )


def test_an_insertion_split_over_two_lines_is_still_found() -> None:
    _, diagnostics = lex_text("/say $\\\n    {x}\n")
    assert [(item.span.line, item.span.column) for item in diagnostics.in_order()] == [(1, 6)]


# --- byte-order mark ---------------------------------------------------------


def test_a_byte_order_mark_is_an_error() -> None:
    file, _ = decode_source("src/main.bcon", b"\xef\xbb\xbfon load {\n    /say hi\n}\n")
    diagnostics = Diagnostics()
    tokens = lex(file, diagnostics)
    assert [token.kind for token in tokens][:3] == [KEYWORD, NAME, LBRACE]  # the rest still lexes
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:1:1: error: this file starts with a byte-order mark, "
        "which Minecraft and Beacon do not accept\n"
        "    1 | on load {\n"
        "      | ^\n"
        '  hint: Save it as plain "UTF-8", not "UTF-8 with BOM". '
        "In Windows PowerShell, `Set-Content -Encoding utf8` adds the mark.\n"
    )
