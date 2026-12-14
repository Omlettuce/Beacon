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
DATA_PATH = TokenKind.DATA_PATH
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
    tokens, diagnostics = lex_text("x = a & b | 'text' ~ ^")
    assert len(diagnostics) == 0  # the parser reports these, not the lexer
    assert tokens == [
        (NAME, "x"),
        (OPERATOR, "="),
        (NAME, "a"),
        (ERROR, "&"),
        (NAME, "b"),
        (ERROR, "|"),
        (ERROR, "'text'"),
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
    # The next line is read as the language reads a line, where `NoAI:1b` is a full name.
    assert tokens[2] == (TokenKind.FULL_NAME, "NoAI:1b")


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


def origins_of(text: str) -> list[str]:
    """For each part of the one command in some source text, the characters of the
    file that the part's plain text came from."""
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    (command,) = [token for token in tokens if token.kind is COMMAND]
    assert len(command.origins) == len(command.parts)
    for part, places in zip(command.parts, command.origins, strict=True):
        assert len(places) == (len(part) if isinstance(part, str) else 0)
    return ["".join(text[place] for place in places) for places in command.origins]


def test_a_command_knows_where_each_character_is_in_the_file() -> None:
    assert origins_of("    /say hi  \n") == ["say hi"]


def test_an_insertion_has_no_characters_of_its_own() -> None:
    assert origins_of("/say ${x} and ${y}!") == ["say ", "", " and ", "", "!"]


def test_an_escaped_insertion_leaves_its_backslash_out() -> None:
    """The command is one character shorter than the source, so what follows is still found."""
    assert origins_of(r"/say \${x} now") == ["say ${x} now"]
    assert origins_of(r"/say \\${x} now") == [r"say \${x} now"]


def test_a_continued_command_finds_its_words_on_their_own_lines() -> None:
    text = "/say one \\\n      two\n"
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    (command,) = [token for token in tokens if token.kind is COMMAND]
    assert command.text == "say one two"
    (places,) = command.origins
    assert [text[place] for place in places] == list("say one two")
    assert places[: len("say one")] == tuple(range(1, 8))
    assert places[len("say one ") :] == tuple(range(text.index("two"), text.index("two") + 3))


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


@pytest.mark.parametrize("text", ["0.5", "12.345", "0.0", "3.10"])
def test_a_number_with_a_decimal_point_is_one_token(text: str) -> None:
    tokens, diagnostics = lex_text(f"x = {text}")
    assert len(diagnostics) == 0
    assert tokens == [(NAME, "x"), (OPERATOR, "="), (NUMBER, text)]


def test_a_point_needs_a_digit_on_both_sides_to_be_part_of_a_number() -> None:
    assert lex_text("game.round")[0] == [(NAME, "game"), (DOT, "."), (NAME, "round")]
    assert lex_text("1.x")[0][:2] == [(NUMBER, "1"), (DOT, ".")]


@pytest.mark.parametrize("text", ["2fast", "1_000", "0.5f", "1.2.3"])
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


def test_the_path_after_tracks_data_is_one_token() -> None:
    assert lex_text("entity float hp tracks data Health for @a  # every tick\n")[0] == [
        (KEYWORD, "entity"),
        (KEYWORD, "float"),
        (NAME, "hp"),
        (KEYWORD, "tracks"),
        (KEYWORD, "data"),
        (DATA_PATH, "Health"),
        (KEYWORD, "for"),
        (SELECTOR, "@a"),
        (NEWLINE, "\n"),
    ]


def test_a_data_path_runs_on_over_spaces_inside_brackets_and_quotes() -> None:
    tokens, _ = lex_text(
        'entity int n tracks data Inventory[{Slot: 0b}].components."a b".x for @a\n'
    )
    assert tokens[5] == (DATA_PATH, 'Inventory[{Slot: 0b}].components."a b".x')
    assert tokens[6] == (KEYWORD, "for")


def test_a_data_path_has_its_insertions_split_off() -> None:
    diagnostics = Diagnostics()
    tokens = lex(
        SourceFile("src/main.bcon", "entity int n tracks data Inventory[${SLOT}] for @a\n"),
        diagnostics,
    )
    path = tokens[5]
    assert path.kind is DATA_PATH
    assert path.parts[0] == "Inventory["
    assert isinstance(path.parts[1], Insertion)
    assert path.parts[2] == "]"


def test_tracks_data_at_the_end_of_a_line_has_no_path() -> None:
    assert kinds("entity int n tracks data  # nothing yet\n") == [
        KEYWORD, KEYWORD, NAME, KEYWORD, KEYWORD, NEWLINE
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("entity int n tracks data Inventory[0 for @a\n", "this `[` is never closed"),
        ("entity int n tracks data Health{ for @a\n", "this `{` is never closed"),
        ('entity int n tracks data a[{id:"stone}] for @a\n', 'this `"` is never closed'),
    ],
)
def test_a_data_path_that_is_not_closed(text: str, message: str) -> None:
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    assert [item.message for item in diagnostics.in_order()] == [message]
    # The path takes the rest of the line, and the parser says nothing more.
    assert tokens[5].kind is DATA_PATH
    assert tokens[5].reported
    assert tokens[6].kind is NEWLINE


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


# --- text in quotes ------------------------------------------------------------

STRING = TokenKind.STRING


def text_parts(text: str) -> tuple[str | Insertion, ...]:
    """The parts of the one piece of text in quotes in some source text."""
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    (found,) = [token for token in tokens if token.kind is STRING]
    return found.parts


def test_text_in_quotes_is_one_token() -> None:
    tokens, diagnostics = lex_text('const string TAG = "tail of the fox"')
    assert len(diagnostics) == 0
    assert tokens == [
        (KEYWORD, "const"),
        (KEYWORD, "string"),
        (NAME, "TAG"),
        (OPERATOR, "="),
        (STRING, '"tail of the fox"'),
    ]
    assert text_parts('x = "tail of the fox"') == ("tail of the fox",)


def test_empty_text_has_no_parts() -> None:
    assert text_parts('x = ""') == ()


def test_nothing_inside_text_is_beacon_code() -> None:
    # Not a comment, not a command, not a selector, not the end of a block.
    assert text_parts('x = "a # b / c @s } d"  # a comment') == ("a # b / c @s } d",)
    assert kinds('x = "a # b"  # a comment') == [NAME, OPERATOR, STRING]


def test_text_is_split_at_its_insertions() -> None:
    first, between, second = text_parts('x = "${TAG}_${i + 1}"')
    assert inside(first) == [(NAME, "TAG")]
    assert between == "_"
    assert inside(second) == [(NAME, "i"), (OPERATOR, "+"), (NUMBER, "1")]


def test_a_quote_a_backslash_and_a_plain_dollar_brace_inside_text() -> None:
    assert text_parts(r'x = "say \"hi\""') == ('say "hi"',)
    assert text_parts(r'x = "a\\b"') == ("a\\b",)
    assert text_parts(r'x = "costs \${price}"') == ("costs ${price}",)


def test_any_other_backslash_in_text_stays_as_it_is_written() -> None:
    assert text_parts(r'x = "one\ntwo é"') == (r"one\ntwo é",)


def test_the_text_of_the_token_is_what_was_written() -> None:
    tokens, _ = lex_text(r'x = "say \"hi\" ${n}"')
    assert tokens[-1] == (STRING, r'"say \"hi\" ${n}"')


def test_text_inside_an_insertion_does_not_end_the_text_around_it() -> None:
    before, value, after = text_parts('x = "a ${"b } c"} d"')
    assert (before, after) == ("a ", " d")
    assert inside(value) == [(STRING, '"b } c"')]


def test_text_in_an_insertion_of_a_command() -> None:
    before, value = parts_of('/say ${"}"}')
    assert before == "say "
    assert inside(value) == [(STRING, '"}"')]


def test_tokens_inside_text_know_where_they_are_in_the_file() -> None:
    _, value = text_parts('    x = "n: ${steps}"')
    assert isinstance(value, Insertion)
    assert [(token.span.line, token.span.column) for token in value.tokens] == [
        (1, 15),
        (1, 20),  # the end: the closing brace
    ]
    assert (value.span.line, value.span.column) == (1, 13)


def test_text_that_is_not_closed_is_reported_once() -> None:
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", 'x = "never closed\ny = 1\n'), diagnostics)
    (found,) = diagnostics.in_order()
    assert found.message == 'this text has no closing `"`'
    assert (found.span.line, found.span.column) == (1, 5)
    (text,) = [token for token in tokens if token.kind is STRING]
    assert text.reported
    # The next line is read as usual.
    assert [token.text for token in tokens if token.span.line == 2][:3] == ["y", "=", "1"]


def test_a_dollar_parenthesis_in_text_is_not_warned_about() -> None:
    assert text_parts('x = "$(name)"') == ("$(name)",)


def test_an_insertion_that_is_not_closed_inside_text() -> None:
    _, diagnostics = lex_text('x = "${SEGMENTS"')
    (found,) = diagnostics.in_order()
    assert found.message == "this `${` has no closing `}`"
    assert found.hint is not None and "if the text needs" in found.hint


def test_text_in_single_quotes_is_not_a_value() -> None:
    tokens, diagnostics = lex_text("x = 'tail'")
    assert len(diagnostics) == 0  # the parser reports it
    assert tokens[-1] == (ERROR, "'tail'")


# --- JSON files --------------------------------------------------------------

JSON = TokenKind.JSON
RESOURCE = TokenKind.RESOURCE
JSON_TEXT = TokenKind.JSON_TEXT


def json_token(text: str) -> Token:
    """The text of the one JSON file in some source text, which must lex without a report."""
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    (found,) = [token for token in tokens if token.kind is JSON_TEXT]
    return found


def test_a_json_file_is_the_word_two_names_and_its_text() -> None:
    tokens, diagnostics = lex_text('json predicate is_sneaking { "a": 1 }\n')
    assert len(diagnostics) == 0
    assert tokens == [
        (JSON, "json"),
        (RESOURCE, "predicate"),
        (RESOURCE, "is_sneaking"),
        (JSON_TEXT, '{ "a": 1 }'),
        (NEWLINE, "\n"),
    ]


def test_the_folder_and_the_name_of_a_json_file_are_read_as_they_stand() -> None:
    # The parser says which of them cannot be used. A reserved word is only a word here.
    tokens, _ = lex_text("json tags/entity_type if {}\njson Tags\\Block Bad-Name 3rd {}\n")
    assert [text for kind, text in tokens if kind is RESOURCE] == [
        "tags/entity_type",
        "if",
        "Tags\\Block",
        "Bad-Name",
        "3rd",
    ]


def test_the_text_of_a_json_file_can_start_right_after_the_name() -> None:
    tokens, _ = lex_text('json predicate tight{"a": 1}\n')
    assert tokens[1:4] == [(RESOURCE, "predicate"), (RESOURCE, "tight"), (JSON_TEXT, '{"a": 1}')]


def test_a_json_file_goes_on_over_lines_until_its_closing_brace() -> None:
    source = 'json predicate deep {\n  "a": { "b": [ { }, { "c": 1 } ] },\n  "d": 2\n}\nint x = 0\n'
    tokens, diagnostics = lex_text(source)
    assert len(diagnostics) == 0
    assert tokens[3] == (JSON_TEXT, '{\n  "a": { "b": [ { }, { "c": 1 } ] },\n  "d": 2\n}')
    assert tokens[4:] == [
        (NEWLINE, "\n"),
        (KEYWORD, "int"),
        (NAME, "x"),
        (OPERATOR, "="),
        (NUMBER, "0"),
        (NEWLINE, "\n"),
    ]


def test_the_span_of_the_text_of_a_json_file() -> None:
    token = json_token('json predicate deep {\n  "a": 1\n}\n')
    assert (token.span.line, token.span.column) == (1, 21)
    assert token.span.end - token.span.start == len('{\n  "a": 1\n}')


def test_braces_and_marks_inside_json_text_in_quotes_do_not_count() -> None:
    body = '{ "a": "} ] # not a comment // either", "b": "{", "c": "a \\" quote }" }'
    assert json_token(f"json predicate marks {body}\n").text == body
    assert json_token(f"json predicate marks {body}\n").parts == (body,)


def test_a_json_file_can_be_a_list_as_far_as_the_lexer_goes() -> None:
    # The parser reports it, once, with what to do instead.
    assert json_token('json tags/block x [\n  "a", ["]"]\n]\n').text == '[\n  "a", ["]"]\n]'


def test_insertions_in_a_json_file() -> None:
    first, value, middle, text, last = json_token(
        'json predicate near {\n  "max": ${REACH * 2},\n  "type": "${names.MOB}"\n}\n'
    ).parts
    assert (first, middle, last) == ('{\n  "max": ', ',\n  "type": "', '"\n}')
    assert inside(value) == [(NAME, "REACH"), (OPERATOR, "*"), (NUMBER, "2")]
    assert inside(text) == [(NAME, "names"), (DOT, "."), (NAME, "MOB")]
    assert isinstance(text, Insertion)
    assert (text.span.line, text.span.column) == (3, 12)


def test_a_brace_inside_an_insertion_does_not_end_a_json_file() -> None:
    first, value, last = json_token('json predicate x { "a": "${"}"}" }\n').parts
    assert (first, last) == ('{ "a": "', '" }')
    assert inside(value) == [(STRING, '"}"')]


def test_backslashes_in_a_json_file() -> None:
    # `\${` is a plain `${`. Everything else is JSON's own and stays as it is written.
    assert json_token(r'json predicate x { "a": "\${REACH} \" \n \/ C:\\" }' + "\n").parts == (
        r'{ "a": "${REACH} \" \n \/ C:\\" }',
    )


def test_two_backslashes_before_an_insertion_in_a_json_file() -> None:
    # In a command this would be a backslash and a plain `${`.
    first, value, last = json_token(r'json predicate x { "a": "C:\\${DIR}" }' + "\n").parts
    assert (first, last) == ('{ "a": "C:\\\\', '" }')
    assert inside(value) == [(NAME, "DIR")]


def test_minecrafts_macro_form_in_a_json_file_gets_no_warning() -> None:
    assert json_token('json predicate x { "a": "$(name)" }\n').parts == ('{ "a": "$(name)" }',)


def test_a_comment_can_follow_a_json_file_and_cannot_be_inside_it() -> None:
    tokens, diagnostics = lex_text('json predicate x { "a": 1 } # after\n')
    assert len(diagnostics) == 0
    assert tokens[3:] == [(JSON_TEXT, '{ "a": 1 }'), (NEWLINE, "\n")]
    assert json_token("json predicate x {\n  # inside\n}\n").text == "{\n  # inside\n}"


def test_a_json_line_without_its_text() -> None:
    assert kinds("json predicate\n") == [JSON, RESOURCE, NEWLINE]
    assert kinds("json predicate x # the file is missing\n") == [JSON, RESOURCE, RESOURCE, NEWLINE]
    assert kinds("json {}\n") == [JSON, JSON_TEXT, NEWLINE]


def test_json_inside_a_block_is_still_a_json_file_for_the_parser_to_report() -> None:
    assert kinds("void f() {\n    json predicate x {}\n}\n")[6:10] == [
        JSON,
        RESOURCE,
        RESOURCE,
        JSON_TEXT,
    ]


@pytest.mark.parametrize(
    "line",
    [
        "json",
        "json = 3",
        "json += 1",
        "json()",
        "json.count = 1",
        "int json = 3",
        "x = json predicate",
    ],
)
def test_json_is_a_name_when_it_does_not_start_a_json_file(line: str) -> None:
    for source in (f"{line}\n", f"void f() {{\n    {line}\n}}\n"):
        tokens, _ = lex_text(source)
        assert JSON not in [kind for kind, _ in tokens]
        assert (NAME, "json") in tokens


def test_a_tab_separates_the_words_of_a_json_line_as_a_space_does() -> None:
    assert kinds("json\tpredicate\tx\t{}\n") == [JSON, RESOURCE, RESOURCE, JSON_TEXT, NEWLINE]


def test_json_is_not_a_reserved_word() -> None:
    assert "json" not in RESERVED_WORDS


def test_json_in_a_command_is_part_of_the_command() -> None:
    assert commands("/say json predicate x {}") == ["say json predicate x {}"]
    assert commands("/data merge storage a:b \\\n    json predicate {}") == [
        "data merge storage a:b json predicate {}"
    ]


def test_a_json_file_that_is_never_closed() -> None:
    source = (
        'json predicate open {\n  "a": { "b": 1 },\n  "c": [true,\nfalse]\n\nvoid after() {\n}\n'
    )
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", source), diagnostics)
    (item,) = diagnostics.in_order()
    assert item.message == "this JSON file has no closing `}`"
    assert (item.span.line, item.span.column) == (1, 21)
    assert item.hint == (
        "The file ends at the `}` that matches this `{`. Check that every `{` in it has its `}`."
    )
    (text,) = [token for token in tokens if token.kind is JSON_TEXT]
    assert text.reported
    assert text.text == '{\n  "a": { "b": 1 },\n  "c": [true,\nfalse]\n'
    # The line that starts like a declaration is read as code again.
    after = tokens[tokens.index(text) + 1 :]
    assert [(token.kind, token.text) for token in after[:3]] == [
        (NEWLINE, "\n"),
        (KEYWORD, "void"),
        (NAME, "after"),
    ]


def test_a_json_list_that_is_never_closed() -> None:
    _, diagnostics = lex_text("json tags/block x [\n  1, 2\n")
    (item,) = diagnostics.in_order()
    assert item.message == "this JSON file has no closing `]`"
    assert item.hint == (
        "The file ends at the `]` that matches this `[`. Check that every `[` in it has its `]`."
    )


def test_an_unclosed_json_file_ends_at_a_comment_that_starts_a_line() -> None:
    tokens, diagnostics = lex_text('json predicate open {\n  "a": 1\n# next\nint x = 0\n')
    assert len(diagnostics) == 1
    assert (JSON_TEXT, '{\n  "a": 1') in tokens
    assert tokens[-5:] == [
        (KEYWORD, "int"),
        (NAME, "x"),
        (OPERATOR, "="),
        (NUMBER, "0"),
        (NEWLINE, "\n"),
    ]


def test_json_text_in_quotes_that_hides_the_closing_brace() -> None:
    source = 'json predicate open { "a": "never closed }\nint x = 0\n'
    tokens, diagnostics = lex_text(source)
    (item,) = diagnostics.in_order()
    assert item.message == 'this text has no closing `"`'
    assert (item.span.line, item.span.column) == (1, 28)
    assert item.hint == (
        "Text in JSON ends on the line it starts on. Because of this one, "
        "the `}` that ends the JSON file was not found."
    )
    assert (KEYWORD, "int") in tokens


def test_an_unclosed_quote_in_a_later_json_file_is_not_blamed_on_this_one() -> None:
    source = 'json predicate first {\n  "a": 1\n\njson predicate second {\n  "b": "open\n'
    _, diagnostics = lex_text(source)
    assert [(item.span.line, item.message) for item in diagnostics.in_order()] == [
        (1, "this JSON file has no closing `}`"),
        (5, 'this text has no closing `"`'),
    ]


def test_an_insertion_in_a_json_file_ends_on_its_line() -> None:
    source = 'json predicate x {\n  "a": ${REACH,\n  "b": 2\n}\nint x = 0\n'
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", source), diagnostics)
    (item,) = diagnostics.in_order()
    assert item.message == "this `${` has no closing `}`"
    assert (item.span.line, item.span.column) == (2, 8)
    assert item.hint == (
        "Close it, as in `${steps}`, or write `\\${` "
        "if the JSON file needs the plain characters `${`."
    )
    (text,) = [token for token in tokens if token.kind is JSON_TEXT]
    assert text.reported  # so the parser does not check text that is known to be wrong
    assert text.text.endswith('"b": 2\n}')


# --- ${...} in a header, a move, a test and a selector --------------------------


def minecraft_parts(text: str, kind: TokenKind) -> tuple[str | Insertion, ...]:
    """The parts of the one token of a kind in some source text."""
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    assert len(diagnostics) == 0, render_all(diagnostics.in_order())
    (found,) = [token for token in tokens if token.kind is kind]
    return found.parts


def test_text_for_minecraft_without_insertions_is_one_part() -> None:
    assert minecraft_parts("{\nas @a at @s {", HEADER) == ("as @a at @s",)
    assert minecraft_parts("while (x; positioned ^ ^ ^1)", MOVE) == ("positioned ^ ^ ^1",)
    assert minecraft_parts("if (entity @e[tag=a])", TEST) == ("entity @e[tag=a]",)
    assert minecraft_parts("@e[tag=a].lives = 1", SELECTOR) == ("@e[tag=a]",)
    assert minecraft_parts("@s.lives = 1", SELECTOR) == ("@s",)


def test_a_header_is_split_at_its_insertions() -> None:
    tokens, _ = lex_text("{\nas @e[tag=${TAG}_${i}] at @s {")
    assert tokens[2:] == [(HEADER, "as @e[tag=${TAG}_${i}] at @s"), (LBRACE, "{")]
    first, tag, second, number, third = minecraft_parts("{\nas @e[tag=${TAG}_${i}] at @s {", HEADER)
    assert (first, second, third) == ("as @e[tag=", "_", "] at @s")
    assert inside(tag) == [(NAME, "TAG")]
    assert inside(number) == [(NAME, "i")]


def test_an_insertion_outside_brackets_does_not_open_the_block_of_a_header() -> None:
    tokens, diagnostics = lex_text("{\npositioned ~ ~${height} ~ { /say hi }")
    assert len(diagnostics) == 0
    # The header ends at the brace that opens the block, not at the one of the `${`.
    assert tokens[2:4] == [(HEADER, "positioned ~ ~${height} ~"), (LBRACE, "{")]
    before, value, after = minecraft_parts("{\npositioned ~ ~${height} ~ {", HEADER)
    assert (before, after) == ("positioned ~ ~", " ~")
    assert inside(value) == [(NAME, "height")]


def test_a_move_is_split_at_its_insertions() -> None:
    text = "for (i = 0; i < 3; i += 1, positioned ^ ^ ^${step(1, 2)}, rotated ~${turn} 0) {"
    tokens, _ = lex_text(text)
    assert [value for kind, value in tokens if kind is MOVE] == [
        "positioned ^ ^ ^${step(1, 2)}",  # the comma inside the `${...}` does not end the move
        "rotated ~${turn} 0",
    ]
    diagnostics = Diagnostics()
    moves = [
        token for token in lex(SourceFile("src/main.bcon", text), diagnostics) if token.kind is MOVE
    ]
    before, value = moves[0].parts
    assert before == "positioned ^ ^ ^"
    assert inside(value) == [
        (NAME, "step"),
        (LPAREN, "("),
        (NUMBER, "1"),
        (COMMA, ","),
        (NUMBER, "2"),
        (RPAREN, ")"),
    ]


def test_a_test_is_split_at_its_insertions() -> None:
    text = "if (entity @e[tag=${TAG},distance=..${reach}] && x) {"
    tokens, _ = lex_text(text)
    assert (TEST, "entity @e[tag=${TAG},distance=..${reach}]") in tokens
    first, tag, second, reach, third = minecraft_parts(text, TEST)
    assert (first, second, third) == ("entity @e[tag=", ",distance=..", "]")
    assert inside(tag) == [(NAME, "TAG")]
    assert inside(reach) == [(NAME, "reach")]


def test_what_would_end_a_test_does_not_end_it_inside_an_insertion() -> None:
    text = "if (entity @e[tag=t${a || b}] || y) {"
    tokens, diagnostics = lex_text(text)
    assert len(diagnostics) == 0
    assert tokens[2:5] == [(TEST, "entity @e[tag=t${a || b}]"), (OPERATOR, "||"), (NAME, "y")]
    # Outside brackets too, where only the `${...}` keeps the `;` from ending the test.
    tokens, _ = lex_text("while (block ~ ~${a; b} ~ stone; x) {")
    assert tokens[2] == (TEST, "block ~ ~${a; b} ~ stone")


def test_a_selector_is_split_at_its_insertions() -> None:
    tokens, _ = lex_text("@e[tag=${TAG}_${i},limit=1].lives = 3")
    assert tokens[0] == (SELECTOR, "@e[tag=${TAG}_${i},limit=1]")
    first, tag, second, number, third = minecraft_parts(
        "@e[tag=${TAG}_${i},limit=1].lives = 3", SELECTOR
    )
    assert (first, second, third) == ("@e[tag=", "_", ",limit=1]")
    assert inside(tag) == [(NAME, "TAG")]
    assert inside(number) == [(NAME, "i")]


def test_a_bracket_inside_an_insertion_does_not_close_a_selector() -> None:
    tokens, diagnostics = lex_text('@e[name=${"]"},limit=1].lives = 3')
    assert len(diagnostics) == 0
    assert tokens[0] == (SELECTOR, '@e[name=${"]"},limit=1]')


def test_an_insertion_inside_minecraft_quotes() -> None:
    text = '{\nas @e[name="seg ${i}"] {'
    before, value, after = minecraft_parts(text, HEADER)
    assert (before, after) == ('as @e[name="seg ', '"]')
    assert inside(value) == [(NAME, "i")]
    # A quote inside the `${...}` does not end the quotes around it.
    tokens, diagnostics = lex_text('{\nas @e[name="a${MODE == "x"}b",limit=1] {')
    assert len(diagnostics) == 0
    assert tokens[2:] == [(HEADER, 'as @e[name="a${MODE == "x"}b",limit=1]'), (LBRACE, "{")]


def test_a_selector_inside_an_insertion_can_hold_an_insertion() -> None:
    _, value = parts_of("/say ${@e[tag=t${i},limit=1].lives}")
    assert isinstance(value, Insertion)
    selector = value.tokens[0]
    assert (selector.kind, selector.text) == (SELECTOR, "@e[tag=t${i},limit=1]")
    before, inner, after = selector.parts
    assert (before, after) == ("@e[tag=t", ",limit=1]")
    assert isinstance(inner, Insertion)
    (name, _) = inner.tokens
    assert (name.kind, name.text, name.span.line, name.span.column) == (NAME, "i", 1, 18)
    assert (selector.span.column, selector.span.end - selector.span.start) == (8, 21)


def test_backslash_dollar_brace_is_plain_text_outside_commands_too() -> None:
    assert minecraft_parts('{\nas @e[name="\\${x}"] {', HEADER) == ('as @e[name="${x}"]',)
    assert minecraft_parts("if (entity @e[tag=\\${x}])", TEST) == ("entity @e[tag=${x}]",)
    assert minecraft_parts("while (x; positioned ~ ~\\${x} ~)", MOVE) == ("positioned ~ ~${x} ~",)
    assert minecraft_parts("@e[tag=\\${x}].lives = 1", SELECTOR) == ("@e[tag=${x}]",)
    # The token keeps what was written, for messages and for the comment in the pack.
    tokens, _ = lex_text("@e[tag=\\${x}].lives = 1")
    assert tokens[0] == (SELECTOR, "@e[tag=\\${x}]")


def test_tokens_inside_an_insertion_in_a_header_know_where_they_are() -> None:
    _, value, _ = minecraft_parts("{\n    as @e[tag=${steps + 1}] {", HEADER)
    assert isinstance(value, Insertion)
    assert [(token.span.line, token.span.column) for token in value.tokens] == [
        (2, 17),
        (2, 23),
        (2, 25),
        (2, 26),  # the end: the closing brace
    ]
    assert (value.span.line, value.span.column) == (2, 15)


@pytest.mark.parametrize(
    ("text", "place", "column"),
    [
        ("{\nas @e[tag=${TAG] at @s {\n}\n}", "header", 11),
        ("if (entity @e[tag=${TAG]) {", "test", 19),
        ("while (x < 3; positioned ^ ^ ^${x) {", "move", 31),
        ("@e[tag=${TAG,limit=1].lives = 3", "selector", 8),
    ],
)
def test_an_insertion_that_is_never_closed_outside_a_command(
    text: str, place: str, column: int
) -> None:
    diagnostics = Diagnostics()
    tokens = lex(SourceFile("src/main.bcon", text), diagnostics)
    (found,) = diagnostics.in_order()
    assert found.message == "this `${` has no closing `}`"
    assert found.span.column == column
    assert found.hint == (
        f"Close it, as in `${{steps}}`, or write `\\${{` if the {place} needs "
        "the plain characters `${`."
    )
    # The parser leaves the statement without a second message.
    assert [token.reported for token in tokens if token.parts] == [True]


@pytest.mark.parametrize(
    "text",
    [
        "{\nas @e[tag=$(tag)] {",
        "if (entity @e[tag=$(tag)]) {",
        "while (x < 3; positioned ^ ^ ^$(far)) {",
        "@e[tag=$(tag)].lives = 3",
    ],
)
def test_minecrafts_macro_form_outside_a_command_gets_a_warning(text: str) -> None:
    _, diagnostics = lex_text(text)
    assert not diagnostics.has_errors
    (found,) = diagnostics.in_order()
    assert found.message == "Beacon does not fill in Minecraft's own `$(...)`"
    assert found.hint == (
        "To insert a value, write `${...}`. This text goes into the pack exactly as it is written."
    )


def test_no_warning_for_the_macro_form_next_to_an_insertion_in_a_header() -> None:
    # That is a mistake, not a warning, and the parser reports it once.
    _, diagnostics = lex_text("{\nas @e[tag=$(tag)_${i}] {")
    assert len(diagnostics) == 0


def test_an_action_line_is_origins_its_name_and_json() -> None:
    tokens, diagnostics = lex_text('on tick {\n    origins add_velocity { "y": 1 }\n}\n')
    assert len(diagnostics) == 0
    assert tokens[4:7] == [
        (NAME, "origins"),
        (RESOURCE, "add_velocity"),
        (JSON_TEXT, '{ "y": 1 }'),
    ]
    # With the namespace, and with nothing after the name for the parser to report.
    tokens, _ = lex_text("on tick {\n    origins apoli:heal\n}\n")
    assert tokens[4:6] == [(NAME, "origins"), (RESOURCE, "apoli:heal")]


def test_origins_is_not_an_action_line_where_it_cannot_be_one() -> None:
    # The line of a layer that lists its origins, and an ordinary name.
    assert kinds("layer extra {\n    origins fox, bear\n}\n")[4:8] == [NAME, NAME, COMMA, NAME]
    assert kinds("on tick {\n    origins = 3\n}\n")[4:6] == [NAME, TokenKind.OPERATOR]
    # At the top level of a file, nothing runs an action.
    assert kinds("origins heal {\n}\n")[:3] == [NAME, NAME, LBRACE]
