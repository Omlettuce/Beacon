import pytest

from beaconmc.diagnostics import Diagnostics, Severity, render_all
from beaconmc.lexer import Insertion, Token, TokenKind, lex
from beaconmc.naming import RESERVED_WORDS
from beaconmc.source import SourceFile, decode_source

NAME = TokenKind.NAME
KEYWORD = TokenKind.KEYWORD
LBRACE = TokenKind.LBRACE
RBRACE = TokenKind.RBRACE
LPAREN = TokenKind.LPAREN
RPAREN = TokenKind.RPAREN
COMMA = TokenKind.COMMA
SEMICOLON = TokenKind.SEMICOLON
DOT = TokenKind.DOT
NUMBER = TokenKind.NUMBER
SELECTOR = TokenKind.SELECTOR
OPERATOR = TokenKind.OPERATOR
HEADER = TokenKind.HEADER
MOVE = TokenKind.MOVE
TEST = TokenKind.TEST
CRITERION = TokenKind.CRITERION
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


def test_text_that_is_not_beacon_code_is_an_error_token() -> None:
    tokens, diagnostics = lex_text('x = a & b | "text" ~ ^')
    assert len(diagnostics) == 0  # the parser reports these, not the lexer
    assert tokens == [
        (NAME, "x"),
        (OPERATOR, "="),
        (NAME, "a"),
        (ERROR, "&"),
        (NAME, "b"),
        (ERROR, "|"),
        (ERROR, '"text"'),
        (ERROR, "~"),
        (ERROR, "^"),
    ]


def test_text_that_is_not_beacon_code_ends_at_a_comment() -> None:
    assert lex_text("x = ~# note\n")[0] == [
        (NAME, "x"),
        (OPERATOR, "="),
        (ERROR, "~"),
        (NEWLINE, "\n"),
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
    assert len(lex_text("void f(#minecraft:logs) {")[1]) == 0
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
        (OPERATOR, "/"),  # anywhere else it divides
        (NAME, "say"),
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
    assert commands("/say $5 and {$} and $") == ["say $5 and {$} and $"]


def parts_of(text: str) -> tuple[str | Insertion, ...]:
    """The parts of the one command in some source text."""
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    (command,) = [token for token in tokens if token.kind is COMMAND]
    return command.parts


def inside(part: str | Insertion) -> list[tuple[TokenKind, str]]:
    assert isinstance(part, Insertion)
    assert part.tokens[-1].kind is EOF
    return [(token.kind, token.text) for token in part.tokens[:-1]]


def test_a_command_without_insertions_is_one_part() -> None:
    assert parts_of("/say hi") == ("say hi",)


def test_a_command_is_split_at_its_insertions() -> None:
    first, a, second, b, third = parts_of('/tellraw @s "Rewards: ${@s.rewards} of ${total + 1}"')
    assert (first, second, third) == ('tellraw @s "Rewards: ', " of ", '"')
    assert inside(a) == [(SELECTOR, "@s"), (DOT, "."), (NAME, "rewards")]
    assert inside(b) == [(NAME, "total"), (OPERATOR, "+"), (NUMBER, "1")]


def test_the_text_of_a_command_token_is_the_command_as_written() -> None:
    tokens, _ = lex_text("/say ${x} and \\${y}")
    assert tokens == [(COMMAND, "say ${x} and ${y}")]


def test_an_insertion_at_the_start_or_end_leaves_no_empty_part() -> None:
    (only,) = parts_of("/${word}")
    assert inside(only) == [(NAME, "word")]
    before, value = parts_of("/say ${x}")
    assert before == "say "
    assert inside(value) == [(NAME, "x")]


def test_tokens_inside_an_insertion_know_where_they_are_in_the_file() -> None:
    _, value, _ = parts_of('    /say "${steps + 1}"')
    assert isinstance(value, Insertion)
    assert [(token.span.line, token.span.column) for token in value.tokens] == [
        (1, 13),
        (1, 19),
        (1, 21),
        (1, 22),  # the end: the closing brace
    ]
    assert (value.span.line, value.span.column) == (1, 11)
    assert value.span.end - value.span.start == len("${steps + 1}")


def test_an_insertion_may_be_split_over_two_lines() -> None:
    before, value = parts_of("/say $\\\n    {x}\n")
    assert before == "say "
    assert isinstance(value, Insertion)
    assert [(token.kind, token.span.line, token.span.column) for token in value.tokens] == [
        (NAME, 2, 6),
        (EOF, 2, 7),
    ]


def test_braces_inside_an_insertion_are_matched() -> None:
    _, value, after = parts_of("/say ${@e[nbt={a:1},limit=1].x} done")
    assert inside(value) == [(SELECTOR, "@e[nbt={a:1},limit=1]"), (DOT, "."), (NAME, "x")]
    assert after == " done"


def test_an_insertion_that_is_never_closed_is_an_error() -> None:
    tokens, diagnostics = lex_text("/say ${x\n")
    assert tokens[0] == (COMMAND, "say ${x")
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:1:6: error: this `${` has no closing `}`\n"
        "    1 | /say ${x\n"
        "      |      ^^\n"
        "  hint: Close it, as in `${steps}`, or write `\\${` if the command needs "
        "the plain characters `${`.\n"
    )


def test_minecrafts_own_macro_form_gets_a_warning() -> None:
    tokens, diagnostics = lex_text("/say $(name) and $(other)\n")
    assert tokens[0] == (COMMAND, "say $(name) and $(other)")  # passed on as it is
    assert not diagnostics.has_errors
    assert [(item.message, item.span.column) for item in diagnostics.in_order()] == [
        ("Beacon does not fill in Minecraft's own `$(...)`", 6),
        ("Beacon does not fill in Minecraft's own `$(...)`", 18),
    ]


def test_no_warning_for_the_macro_form_next_to_an_insertion() -> None:
    # That is a mistake, not a warning, and the parser reports it once.
    _, diagnostics = lex_text("/say ${steps} and $(other)\n")
    assert len(diagnostics) == 0


# --- numbers and operators ---------------------------------------------------


def test_numbers() -> None:
    # A number that is too big is still a number here. The parser reports it.
    assert lex_text("0 7 2147483648")[0] == [(NUMBER, "0"), (NUMBER, "7"), (NUMBER, "2147483648")]


def test_a_minus_sign_is_an_operator_of_its_own() -> None:
    assert lex_text("-3")[0] == [(OPERATOR, "-"), (NUMBER, "3")]


@pytest.mark.parametrize("text", ["0.5", "2fast", "1_000"])
def test_a_number_that_runs_on_is_one_error_token(text: str) -> None:
    tokens, diagnostics = lex_text(f"x = {text}")
    assert len(diagnostics) == 0  # the parser reports it
    assert tokens == [(NAME, "x"), (OPERATOR, "="), (ERROR, text)]


@pytest.mark.parametrize(
    "operator",
    ["+", "-", "*", "/", "%", "=", "+=", "-=", "*=", "/=", "%=", "==", "!=", "<", "<=", ">", ">=",
     "&&", "||", "!"],
)  # fmt: skip
def test_every_operator_is_one_token(operator: str) -> None:
    assert lex_text(f"a {operator} b")[0] == [(NAME, "a"), (OPERATOR, operator), (NAME, "b")]


def test_operators_need_no_spaces() -> None:
    assert lex_text("a+=b*-c<=!d")[0] == [
        (NAME, "a"),
        (OPERATOR, "+="),
        (NAME, "b"),
        (OPERATOR, "*"),
        (OPERATOR, "-"),
        (NAME, "c"),
        (OPERATOR, "<="),
        (OPERATOR, "!"),
        (NAME, "d"),
    ]


def test_punctuation() -> None:
    assert kinds("f(a, b); c.d") == [
        NAME, LPAREN, NAME, COMMA, NAME, RPAREN, SEMICOLON, NAME, DOT, NAME,
    ]  # fmt: skip


def test_true_and_false_are_reserved_words() -> None:
    assert lex_text("true false")[0] == [(KEYWORD, "true"), (KEYWORD, "false")]


# --- selectors ---------------------------------------------------------------


@pytest.mark.parametrize("selector", ["@s", "@p", "@r", "@a", "@e", "@n"])
def test_the_selectors(selector: str) -> None:
    assert lex_text(f"{selector}.lives")[0] == [(SELECTOR, selector), (DOT, "."), (NAME, "lives")]


def test_a_selector_with_arguments_is_one_token() -> None:
    selector = '@e[type=zombie,scores={k=1..},nbt={Tags:["a b"]},name="x]y",limit=1]'
    assert lex_text(f"{selector}.hp = 1")[0] == [
        (SELECTOR, selector),
        (DOT, "."),
        (NAME, "hp"),
        (OPERATOR, "="),
        (NUMBER, "1"),
    ]


def test_hash_inside_a_selector_is_not_a_comment() -> None:
    assert lex_text("@e[type=#minecraft:zombies].hp")[0][0] == (
        SELECTOR,
        "@e[type=#minecraft:zombies]",
    )


def test_a_word_after_the_at_sign_that_is_not_a_selector() -> None:
    tokens, diagnostics = lex_text("@self.x = 1\n")
    assert tokens[0] == (SELECTOR, "@self")  # the parser can carry on
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:1:1: error: `@self` is not a selector\n"
        "    1 | @self.x = 1\n"
        "      | ^^^^^\n"
        "  hint: The selectors are `@s`, `@p`, `@r`, `@a`, `@e` and `@n`.\n"
    )


def test_selector_brackets_that_never_close() -> None:
    tokens, diagnostics = lex_text("@e[tag=x.hp = 1\n@s.hp = 2\n")
    assert tokens[0] == (SELECTOR, "@e[tag=x.hp = 1")  # it stops at the end of the line
    assert tokens[2] == (SELECTOR, "@s")
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:1:3: error: this `[` is never closed\n"
        "    1 | @e[tag=x.hp = 1\n"
        "      |   ^\n"
        "  hint: A selector's brackets must close on the same line: `@e[type=zombie]`.\n"
    )


def test_a_backslash_in_quotes_keeps_the_next_character_inside_them() -> None:
    selector = r'@e[name="a\"]b"]'
    assert lex_text(f"{selector}.hp")[0] == [(SELECTOR, selector), (DOT, "."), (NAME, "hp")]


def test_quotes_in_a_selector_that_never_close() -> None:
    # The text in quotes runs to the end of the line, so the bracket is not closed either.
    tokens, diagnostics = lex_text('@e[name="abc].hp = 1\n@s.hp = 2\n')
    assert tokens[0] == (SELECTOR, '@e[name="abc].hp = 1')
    assert tokens[2] == (SELECTOR, "@s")
    assert [item.message for item in diagnostics.in_order()] == ["this `[` is never closed"]


def test_a_token_with_a_reported_mistake_is_marked() -> None:
    # The parser leaves the statement of such a token without a second message.
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", "@e[tag=x.hp = 1\n@s.hp = 2\n"), diagnostics)
    assert [token.reported for token in tokens if token.kind is SELECTOR] == [True, False]


# --- text that is passed on to Minecraft -------------------------------------


def test_the_criterion_after_tracks_is_one_token() -> None:
    assert lex_text("entity int kills tracks minecraft.killed:minecraft.zombie  # zombies\n")[
        0
    ] == [
        (KEYWORD, "entity"),
        (KEYWORD, "int"),
        (NAME, "kills"),
        (KEYWORD, "tracks"),
        (CRITERION, "minecraft.killed:minecraft.zombie"),
        (NEWLINE, "\n"),
    ]


def test_tracks_at_the_end_of_a_line_has_no_criterion() -> None:
    assert kinds("entity int deaths tracks\n") == [KEYWORD, KEYWORD, NAME, KEYWORD, NEWLINE]


def test_the_header_of_a_context_block_is_one_token() -> None:
    text = "on tick {\n    as @a[tag=x] at @s {  # everyone\n    }\n}\n"
    tokens, diagnostics = lex_text(text)
    assert len(diagnostics) == 0
    assert tokens[4:7] == [(HEADER, "as @a[tag=x] at @s"), (LBRACE, "{"), (NEWLINE, "\n")]


@pytest.mark.parametrize(
    "header",
    [
        "at @s",
        "positioned ~ ~1 ~",
        "rotated ~ 0",
        "facing entity @p eyes",
        "anchored eyes positioned ^ ^ ^",
        "in minecraft:the_nether",
        "align xyz",
        "on attacker",
        'as @e[type=#minecraft:zombies,nbt={Tags:["a # b"]}] at @s',
        "as @a at @s if block ~ ~-1 ~ #minecraft:logs",
        "at @s if biome ~ ~ ~ #minecraft:is_forest if block ~ ~-1 ~ #minecraft:dirt",
        "as @a if score #limit settings matches 1..",
        "as @a if data entity @s {OnGround:1b}",
    ],
)
def test_every_modifier_starts_a_header(header: str) -> None:
    tokens, diagnostics = lex_text(f"void f() {{\n    {header} {{\n    }}\n}}\n")
    assert len(diagnostics) == 0
    assert tokens[6:9] == [(HEADER, header), (LBRACE, "{"), (NEWLINE, "\n")]


@pytest.mark.parametrize(
    ("header", "comment"),
    [
        ("as @a at @s", "   # everyone"),
        ("as @a", "# everyone"),
        ("at @s if block ~ ~-1 ~ #minecraft:logs", "  # on a log"),
        ("at @s if block ~ ~-1 ~ #minecraft:logs", " # a brace in a comment {"),
        ("as @a if data entity @s {OnGround:1b}", "  # on the ground"),
    ],
)
def test_a_comment_may_follow_the_brace_of_a_header(header: str, comment: str) -> None:
    # Section 2.2 of the language reference: a `#` before the `{` that opens
    # the block is part of the header, and one after it starts a comment.
    tokens, diagnostics = lex_text(f"void f() {{\n    {header} {{{comment}\n    }}\n}}\n")
    assert len(diagnostics) == 0
    assert tokens[6:9] == [(HEADER, header), (LBRACE, "{"), (NEWLINE, "\n")]


def test_a_comment_may_follow_an_empty_context_block() -> None:
    tokens, diagnostics = lex_text("void f() {\n    as @a { }  # nothing yet\n}\n")
    assert len(diagnostics) == 0
    assert tokens[6:10] == [(HEADER, "as @a"), (LBRACE, "{"), (RBRACE, "}"), (NEWLINE, "\n")]


def test_a_comment_before_the_brace_of_a_header_gets_a_warning() -> None:
    # A comment cannot sit between a header and its `{`: the words go to
    # Minecraft with the rest of the header. A `#` that stands alone is the sign.
    tokens, diagnostics = lex_text("void f() {\n    as @a # everyone {\n    }\n}\n")
    assert tokens[6:9] == [(HEADER, "as @a # everyone"), (LBRACE, "{"), (NEWLINE, "\n")]
    assert render_all(diagnostics.in_order()) == (
        "src/main.bcon:2:11: warning: this `#` does not start a comment: "
        "it is part of the header of the block\n"
        "    2 |     as @a # everyone {\n"
        "      |           ^\n"
        "  hint: Everything before the `{` goes to Minecraft as it is written. "
        "A comment can follow the `{`.\n"
    )


@pytest.mark.parametrize("header", ["as @a #", "as @a # one # two", "at @s #\tnote"])
def test_a_hash_that_stands_alone_in_a_header_gets_one_warning(header: str) -> None:
    tokens, diagnostics = lex_text(f"void f() {{\n    {header} {{\n    }}\n}}\n")
    assert tokens[6:8] == [(HEADER, header), (LBRACE, "{")]
    assert [(item.message, item.span.column) for item in diagnostics.in_order()] == [
        ("this `#` does not start a comment: it is part of the header of the block", 11)
    ]


def test_a_header_without_a_brace_runs_to_the_end_of_the_line() -> None:
    tokens, diagnostics = lex_text("void f() {\n    at @s # everyone\n    {\n    }\n}\n")
    assert tokens[6:8] == [(HEADER, "at @s # everyone"), (NEWLINE, "\n")]
    # The parser reports the missing `{`. The lexer only warns about the `#`.
    assert [item.severity for item in diagnostics.in_order()] == [Severity.WARNING]


def test_an_empty_context_block_may_be_on_one_line() -> None:
    tokens, diagnostics = lex_text("void f() {\n    as @a { }\n    as @a[nbt={a:1b}] {}\n}\n")
    assert len(diagnostics) == 0
    assert tokens[6:14] == [
        (HEADER, "as @a"),
        (LBRACE, "{"),
        (RBRACE, "}"),
        (NEWLINE, "\n"),
        (HEADER, "as @a[nbt={a:1b}]"),
        (LBRACE, "{"),
        (RBRACE, "}"),
        (NEWLINE, "\n"),
    ]
    # The block around them is still open afterwards.
    assert tokens[14:] == [(RBRACE, "}"), (NEWLINE, "\n")]


def test_a_header_ends_at_its_brace_when_something_follows_on_the_line() -> None:
    # The parser reports what follows the `{`. A brace inside brackets is not the one.
    tokens, _ = lex_text("void f() {\n    as @a[nbt={a:1b}] { x = 1 }\n}\n")
    assert tokens[6:12] == [
        (HEADER, "as @a[nbt={a:1b}]"),
        (LBRACE, "{"),
        (NAME, "x"),
        (OPERATOR, "="),
        (NUMBER, "1"),
        (RBRACE, "}"),
    ]


def test_a_modifier_word_only_starts_a_header_inside_a_block() -> None:
    assert lex_text("on load {")[0] == [(KEYWORD, "on"), (NAME, "load"), (LBRACE, "{")]
    assert lex_text("as @a {")[0][0] == (KEYWORD, "as")


def test_a_move_in_a_loop_header_is_one_token() -> None:
    tokens, _ = lex_text("while (i < 10; i += 1, positioned ^ ^ ^0.1, rotated ~5 ~) {")
    assert [token for token in tokens if token[0] in (MOVE, COMMA, SEMICOLON)] == [
        (SEMICOLON, ";"),
        (COMMA, ","),
        (MOVE, "positioned ^ ^ ^0.1"),
        (COMMA, ","),
        (MOVE, "rotated ~5 ~"),
    ]


def test_a_comma_inside_a_selector_does_not_end_a_move() -> None:
    tokens, _ = lex_text("while (ok; as @e[tag=a,limit=1], i += 1) {")
    assert (MOVE, "as @e[tag=a,limit=1]") in tokens


def test_a_minecraft_test_inside_parentheses_is_one_token() -> None:
    tokens, _ = lex_text("if (entity @e[type=zombie,distance=..5] || !predicate demo:ok) {")
    assert tokens == [
        (KEYWORD, "if"),
        (LPAREN, "("),
        (TEST, "entity @e[type=zombie,distance=..5]"),
        (OPERATOR, "||"),
        (OPERATOR, "!"),
        (TEST, "predicate demo:ok"),
        (RPAREN, ")"),
        (LBRACE, "{"),
    ]


@pytest.mark.parametrize(
    "test",
    [
        "block ~ ~-1 ~ #minecraft:logs",
        "blocks ~ ~ ~ ~1 ~1 ~1 ~ ~5 ~ all",
        "biome ~ ~ ~ minecraft:plains",
        'data entity @s {OnGround:1b,Tags:["a)"]}',
        "dimension minecraft:overworld",
        "loaded ~ ~ ~",
        "items entity @s weapon.mainhand minecraft:stick",
        "predicate demo:is_sneaking",
        "entity @e[type=pig,limit=1]",
    ],
)
def test_every_test_word_starts_a_test(test: str) -> None:
    tokens, diagnostics = lex_text(f"if ({test} && ready) {{")
    assert len(diagnostics) == 0
    assert tokens[2:4] == [(TEST, test), (OPERATOR, "&&")]


def test_a_test_word_outside_parentheses_is_a_reserved_word() -> None:
    assert lex_text("bool near = entity @e")[0][3] == (KEYWORD, "entity")


def test_a_token_carries_its_kind_text_and_place() -> None:
    diagnostics = Diagnostics()
    token = lex(SourceFile("src/main.bcon", "  dash"), diagnostics)[0]
    assert token == Token(NAME, "dash", token.span)
    assert (token.span.start, token.span.end) == (2, 6)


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
