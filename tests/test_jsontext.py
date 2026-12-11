"""The check that a piece of text is JSON, and what it says when it is not."""

import json

import pytest

from beaconmc.jsontext import JsonError, check_json

BACKSLASH = chr(92)
UNICODE = BACKSLASH + "u00e9"  # a `u` escape, put together here so that it stays six characters

RIGHT = [
    "{}",
    "[]",
    '{"a": 1}',
    ' { "a" : { "b" : [ ] } } ',
    '{"a": [1, 2.5, -3, 0, -0, 1e9, 2.5E-3, 1E+5, 0.0]}',
    '{"a": [true, false, null]}',
    '{"a": "text", "b": ""}',
    '{"a": "a ' + BACKSLASH + '" quote, a ' + BACKSLASH * 2 + " and " + BACKSLASH + '/"}',
    '{"a": "' + "".join(BACKSLASH + letter for letter in "bfnrt") + UNICODE + '"}',
    '{"a":{"b":{"c":[[],[{}]]}}}',
    '{\n  "a": 1,\n\t"b": [\n    2\n  ]\r\n}\n',
    '{"a": "braces } { ] [ and a # and // inside text"}',
    '{"a": 1, "a": 2}',
    "0",
    '"text"',
    "null",
]


@pytest.mark.parametrize("text", RIGHT)
def test_json_that_is_right(text: str) -> None:
    assert check_json(text) is None
    json.loads(text)  # Python's own reader agrees


def found(text: str) -> tuple[str, str, str | None]:
    """The part of the text the mistake is at, the message and the hint."""
    error = check_json(text)
    assert error is not None, text
    with pytest.raises(json.JSONDecodeError):
        json.loads(text)
    return text[error.start : error.end], error.message, error.hint


QUOTES_HINT = 'In JSON a name and a piece of text are written in double quotes, as in `"values"`.'
COMMA_HINT = "JSON does not allow a comma after the last entry. Remove it."
COMMENT_HINT = (
    "A JSON file cannot hold a comment. Put the comment above the `json` line, "
    "where `#` starts one."
)
VALUE_HINT = (
    "A value is a number, text in double quotes, `true`, `false`, `null`, "
    "a list in `[ ]` or a group of entries in `{ }`."
)
NUMBER_HINT = (
    "A JSON number is written with digits before and after the point, as in `0.5`, "
    "without a `+` in front and without extra zeros in front."
)
SEPARATED = "Entries are separated by commas."


def test_a_missing_value() -> None:
    assert found('{"a": }') == ("}", "expected a value here, not `}`", VALUE_HINT)
    assert found('{"a": ') == ("", "expected a value here, but the file ends here", VALUE_HINT)
    assert found("") == ("", "expected a value here, but the file ends here", VALUE_HINT)
    assert found("[,]") == (",", "expected a value here, not `,`", VALUE_HINT)


def test_a_word_that_is_not_a_value() -> None:
    assert found('{"a": stone}') == (
        "stone",
        "expected a value here, not `stone`",
        'Text is written in double quotes, as in `"stone"`. '
        "Without quotes JSON only knows numbers, `true`, `false` and `null`.",
    )
    assert found('{"a": tru}')[:2] == ("tru", "expected a value here, not `tru`")


@pytest.mark.parametrize(
    ("word", "right"), [("True", "true"), ("FALSE", "false"), ("Null", "null")]
)
def test_a_word_with_capital_letters(word: str, right: str) -> None:
    assert found(f'{{"a": {word}}}') == (
        word,
        f"expected a value here, not `{word}`",
        f"It is written in small letters: `{right}`.",
    )


def test_a_comma_after_the_last_entry() -> None:
    assert found('{"a": 1,}') == (
        "}",
        "expected a name in double quotes here, not `}`",
        COMMA_HINT,
    )
    assert found('{"a": 1 , \n }')[2] == COMMA_HINT
    assert found("[1, 2,]") == ("]", "expected a value here, not `]`", COMMA_HINT)


def test_a_name_without_double_quotes() -> None:
    assert found("{a: 1}") == ("a", "expected a name in double quotes here, not `a`", QUOTES_HINT)
    assert found("{'a': 1}") == ("'", "expected a name in double quotes here, not `'`", QUOTES_HINT)
    assert found("{1: 2}") == ("1", "expected a name in double quotes here, not `1`", QUOTES_HINT)
    assert found("{") == (
        "",
        "expected a name in double quotes here, but the file ends here",
        QUOTES_HINT,
    )


def test_text_in_single_quotes() -> None:
    assert found("{\"a\": 'b'}") == ("'", "expected a value here, not `'`", QUOTES_HINT)


def test_a_missing_colon() -> None:
    hint = 'An entry is written as a name, a colon and a value: `"count": 3`.'
    assert found('{"a" 1}') == ("1", "expected `:` after the name, not `1`", hint)
    assert found('{"a"}') == ("}", "expected `:` after the name, not `}`", hint)
    assert found('{"a" = 1}') == ("=", "expected `:` after the name, not `=`", hint)


def test_a_missing_comma() -> None:
    assert found('{"a": 1 "b": 2}') == (
        '"',
        'expected `,` or `}` after this entry, not `"`',
        SEPARATED,
    )
    assert found("[1 2]") == ("2", "expected `,` or `]` after this entry, not `2`", SEPARATED)
    assert found('{"a": 1') == (
        "",
        "expected `,` or `}` after this entry, but the file ends here",
        SEPARATED,
    )
    assert found("[1") == (
        "",
        "expected `,` or `]` after this entry, but the file ends here",
        SEPARATED,
    )
    assert found('{"a": [1}')[1] == "expected `,` or `]` after this entry, not `}`"


def test_a_comment() -> None:
    assert found('{\n  # note\n  "a": 1\n}') == (
        "#",
        "expected a name in double quotes here, not `#`",
        COMMENT_HINT,
    )
    assert found('{"a": 1 // note\n}') == (
        "/",
        "expected `,` or `}` after this entry, not `/`",
        COMMENT_HINT,
    )
    assert found("[1, # note\n2]") == ("#", "expected a value here, not `#`", COMMENT_HINT)
    assert found('{"a": 1} # note') == (
        "#",
        "expected the end of the JSON file here, not `#`",
        COMMENT_HINT,
    )


def test_something_after_the_value() -> None:
    assert found("{} {}") == (
        "{",
        "expected the end of the JSON file here, not `{`",
        "A JSON file holds one value. Everything belongs inside it.",
    )
    assert found('{"a": 1} extra')[:2] == (
        "extra",
        "expected the end of the JSON file here, not `extra`",
    )


@pytest.mark.parametrize(
    "number", ["01", "007", "1.", "1e", "1e+", "--1", "1-2", "1.2.3", "-", "1e+-5"]
)
def test_a_number_json_cannot_read(number: str) -> None:
    assert found(f'{{"a": {number}}}') == (
        number,
        f"`{number}` is not a number JSON can read",
        NUMBER_HINT,
    )


@pytest.mark.parametrize("start", ["+", "."])
def test_a_number_that_starts_wrong(start: str) -> None:
    assert found(f'{{"a": {start}5}}') == (
        start,
        f"expected a value here, not `{start}`",
        NUMBER_HINT,
    )


def test_text_that_is_never_closed() -> None:
    hint = "Text in JSON ends on the line it starts on. A line break inside it is written `\\n`."
    assert found('{"a": "open}') == ('"', 'this text has no closing `"`', hint)
    assert found('{"a": "open\n}') == ('"', 'this text has no closing `"`', hint)
    assert found('{"a') == ('"', 'this text has no closing `"`', hint)


def test_a_backslash_json_does_not_know() -> None:
    hint = (
        'After a backslash JSON allows `"`, `\\`, `/`, `b`, `f`, `n`, `r`, `t`, '
        "and `u` with four hex digits. A backslash itself is written `\\\\`."
    )
    assert found('{"a": "C:' + BACKSLASH + 'Users"}') == (
        BACKSLASH + "U",
        "`" + BACKSLASH + "U` is not something JSON knows",
        hint,
    )
    assert found('{"a": "x' + BACKSLASH + "'" + '"}')[1] == (
        "`" + BACKSLASH + "'` is not something JSON knows"
    )
    assert found('{"a": "x' + BACKSLASH)[:2] == (
        BACKSLASH,
        "`" + BACKSLASH + "` is not something JSON knows",
    )


@pytest.mark.parametrize("digits", ["12", "12g4", "", " 1234"])
def test_a_unicode_escape_needs_four_hex_digits(digits: str) -> None:
    assert found('{"a": "' + BACKSLASH + "u" + digits + '"}') == (
        BACKSLASH + "u",
        "`" + BACKSLASH + "u` needs four hex digits after it",
        "For example `" + UNICODE + "`.",
    )


def test_a_tab_or_another_control_character_in_text() -> None:
    assert found('{"a": "left\tright"}') == (
        "\t",
        "a tab cannot stand inside text in JSON",
        "Write `\\t` for a tab.",
    )
    assert found('{"a": "left\x0cright"}') == (
        "\x0c",
        "this character cannot stand inside text in JSON",
        None,
    )


def test_only_the_first_mistake_is_found() -> None:
    assert check_json('{"a": stone, "b": tru}') == JsonError(
        6,
        11,
        "expected a value here, not `stone`",
        'Text is written in double quotes, as in `"stone"`. '
        "Without quotes JSON only knows numbers, `true`, `false` and `null`.",
    )


def test_not_a_number_and_infinity_are_not_json() -> None:
    # Python's reader takes these, and Minecraft's does not have to.
    for word in ("NaN", "Infinity"):
        error = check_json(f'{{"a": {word}}}')
        assert error is not None
        assert error.message == f"expected a value here, not `{word}`"
    error = check_json('{"a": -Infinity}')
    assert error is not None
    assert error.message == "`-` is not a number JSON can read"
