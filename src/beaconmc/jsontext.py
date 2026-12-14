"""Checking that a piece of text is JSON.

A `json` declaration writes a file into the pack as its text stands, so the
compiler only has to say whether Minecraft will be able to read it. The
check is written by hand, as the lexer and the parser are, so that a mistake
is reported in plain words and at the exact character.

This is the JSON of the standard (RFC 8259): no comments, no trailing commas,
names and text in double quotes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

_SPACE = " \t\r\n"
_DIGITS = "0123456789"
_HEX = "0123456789abcdefABCDEF"
_ESCAPES = '"\\/bfnrt'
_WORDS = ("true", "false", "null")

_QUOTES_HINT = 'In JSON a name and a piece of text are written in double quotes, as in `"values"`.'
_COMMA_HINT = "JSON does not allow a comma after the last entry. Remove it."
_COMMENT_HINT = (
    "A JSON file cannot hold a comment. Put the comment above the `json` line, "
    "where `#` starts one."
)
_VALUE_HINT = (
    "A value is a number, text in double quotes, `true`, `false`, `null`, "
    "a list in `[ ]` or a group of entries in `{ }`."
)
_NUMBER_HINT = (
    "A JSON number is written with digits before and after the point, as in `0.5`, "
    "without a `+` in front and without extra zeros in front."
)
_ESCAPE_HINT = (
    'After a backslash JSON allows `"`, `\\`, `/`, `b`, `f`, `n`, `r`, `t`, '
    "and `u` with four hex digits. A backslash itself is written `\\\\`."
)


@dataclass(frozen=True)
class JsonError:
    """The first mistake in a piece of JSON."""

    start: int
    end: int
    """Where it is in the text: the characters from `start` up to `end`."""
    message: str
    hint: str | None = None


class _CheckError(Exception):
    def __init__(self, error: JsonError) -> None:
        super().__init__(error.message)
        self.error = error


def check_json(text: str) -> JsonError | None:
    """The first mistake in JSON text, or `None` when there is none."""
    checker = _Checker(text)
    try:
        checker.document()
    except _CheckError as failed:
        return failed.error
    return None


class _Checker:
    def __init__(self, text: str) -> None:
        self._text = text
        self._pos = 0

    def _fail(
        self, message: str, hint: str | None = None, *, end: int | None = None
    ) -> _CheckError:
        stop = self._pos + 1 if end is None else end
        return _CheckError(JsonError(self._pos, max(stop, self._pos + 1), message, hint))

    def _skip_space(self) -> None:
        text = self._text
        while self._pos < len(text) and text[self._pos] in _SPACE:
            self._pos += 1

    def _peek(self) -> str:
        """The character here, or an empty string at the end."""
        return self._text[self._pos : self._pos + 1]

    def _found(self) -> str:
        """What stands here, for a message: "not `x`" or "but the file ends here"."""
        char = self._peek()
        if char == "":
            return ", but the file ends here"
        word = self._word_end()
        shown = self._text[self._pos : word] if word > self._pos else char
        return f", not `{shown}`"

    def _word_end(self) -> int:
        """The offset after the run of letters, digits and `_` that starts here."""
        text = self._text
        end = self._pos
        while end < len(text) and (text[end].isalnum() or text[end] == "_"):
            end += 1
        return end

    def _hint_here(self, default: str | None = None) -> str | None:
        """A hint that fits the character a value or a name was expected at."""
        char = self._peek()
        if char == "'":
            return _QUOTES_HINT
        if char == "#" or self._text.startswith("//", self._pos):
            return _COMMENT_HINT
        return default

    # --- the grammar ---------------------------------------------------------

    def document(self) -> None:
        self._skip_space()
        self._value()
        self._skip_space()
        if self._pos < len(self._text):
            raise self._fail(
                "expected the end of the JSON file here" + self._found(),
                self._hint_here("A JSON file holds one value. Everything belongs inside it."),
                end=self._word_end(),
            )

    def _value(self) -> None:
        char = self._peek()
        if char == "{":
            self._object()
        elif char == "[":
            self._list()
        elif char == '"':
            self._string()
        elif char == "-" or (char != "" and char in _DIGITS):
            self._number()
        else:
            self._word()

    def _word(self) -> None:
        end = self._word_end()
        word = self._text[self._pos : end]
        if word in _WORDS:
            self._pos = end
            return
        hint = self._hint_here(_VALUE_HINT)
        if word.lower() in _WORDS:
            hint = f"It is written in small letters: `{word.lower()}`."
        elif word:
            hint = (
                f'Text is written in double quotes, as in `"{word}"`. '
                "Without quotes JSON only knows numbers, `true`, `false` and `null`."
            )
        elif self._peek() in ("+", "."):
            hint = _NUMBER_HINT
        elif self._peek() in ("]", "}") and self._after_comma():
            hint = _COMMA_HINT
        raise self._fail("expected a value here" + self._found(), hint, end=end)

    def _after_comma(self) -> bool:
        """Whether the last thing before this place, spaces aside, is a comma."""
        before = self._text[: self._pos].rstrip(_SPACE)
        return before.endswith(",")

    def _object(self) -> None:
        self._pos += 1
        self._skip_space()
        if self._peek() == "}":
            self._pos += 1
            return
        while True:
            if self._peek() != '"':
                hint = self._hint_here(_QUOTES_HINT)
                if self._peek() == "}" and self._after_comma():
                    hint = _COMMA_HINT
                raise self._fail(
                    "expected a name in double quotes here" + self._found(),
                    hint,
                    end=self._word_end(),
                )
            self._string()
            self._skip_space()
            if self._peek() != ":":
                raise self._fail(
                    "expected `:` after the name" + self._found(),
                    'An entry is written as a name, a colon and a value: `"count": 3`.',
                    end=self._word_end(),
                )
            self._pos += 1
            self._skip_space()
            self._value()
            self._skip_space()
            char = self._peek()
            if char == ",":
                self._pos += 1
                self._skip_space()
            elif char == "}":
                self._pos += 1
                return
            else:
                raise self._fail(
                    "expected `,` or `}` after this entry" + self._found(),
                    self._hint_here("Entries are separated by commas."),
                    end=self._word_end(),
                )

    def _list(self) -> None:
        self._pos += 1
        self._skip_space()
        if self._peek() == "]":
            self._pos += 1
            return
        while True:
            self._value()
            self._skip_space()
            char = self._peek()
            if char == ",":
                self._pos += 1
                self._skip_space()
            elif char == "]":
                self._pos += 1
                return
            else:
                raise self._fail(
                    "expected `,` or `]` after this entry" + self._found(),
                    self._hint_here("Entries are separated by commas."),
                    end=self._word_end(),
                )

    def _string(self) -> None:
        text = self._text
        start = self._pos
        self._pos += 1
        while True:
            char = self._peek()
            if char in ("", "\n"):
                self._pos = start
                raise self._fail(
                    'this text has no closing `"`',
                    "Text in JSON ends on the line it starts on. "
                    "A line break inside it is written `\\n`.",
                )
            if char == '"':
                self._pos += 1
                return
            if char == "\\":
                following = text[self._pos + 1 : self._pos + 2]
                if following == "u":
                    digits = text[self._pos + 2 : self._pos + 6]
                    if len(digits) != 4 or any(digit not in _HEX for digit in digits):
                        raise self._fail(
                            "`\\u` needs four hex digits after it",
                            "For example `\\u00e9`.",
                            end=self._pos + 2,
                        )
                    self._pos += 6
                elif following != "" and following in _ESCAPES:
                    self._pos += 2
                else:
                    shown = "\\" + (following if following not in ("", "\n") else "")
                    raise self._fail(
                        f"`{shown}` is not something JSON knows",
                        _ESCAPE_HINT,
                        end=self._pos + len(shown),
                    )
            elif ord(char) < 0x20:
                raise self._fail(
                    "a tab cannot stand inside text in JSON"
                    if char == "\t"
                    else "this character cannot stand inside text in JSON",
                    "Write `\\t` for a tab." if char == "\t" else None,
                )
            else:
                self._pos += 1

    def _number(self) -> None:
        text = self._text
        start = self._pos
        end = start
        while end < len(text) and (text[end] in _DIGITS or text[end] in "+-.eE"):
            end += 1
        written = text[start:end]
        if not _is_number(written):
            raise self._fail(f"`{written}` is not a number JSON can read", _NUMBER_HINT, end=end)
        self._pos = end


def _is_number(written: str) -> bool:
    """Whether text is a JSON number: `-12`, `0.5`, `1e9`, `2.5E-3`."""
    rest = written.removeprefix("-")
    whole, point, after = rest.partition(".")
    exponent = ""
    for mark in "eE":
        if mark in (after if point else whole):
            if point:
                after, _, exponent = after.partition(mark)
            else:
                whole, _, exponent = whole.partition(mark)
            if not _all_digits(exponent.removeprefix("+").removeprefix("-")):
                return False
            if exponent[:1] in "+-" and exponent[1:2] in ("+", "-"):
                return False
            break
    if not _all_digits(whole) or (len(whole) > 1 and whole[0] == "0"):
        return False
    return not point or _all_digits(after)


def _all_digits(text: str) -> bool:
    return text != "" and all(char in _DIGITS for char in text)


# --- reading JSON that is known to be right ------------------------------------


@dataclass(frozen=True)
class JsonValue:
    """A value of a JSON text, with where it is: the characters from `start` up to `end`.

    `kind` is `object`, `array`, `string`, `number`, `bool` or `null`. A string
    has its text in `text`, with the escapes worked out; a number and a word
    have the characters they are written with. An object has its entries in
    the order they are written, each with its name, where the name is (in its
    quotes) and its value. An array has its values in `items`.
    """

    kind: str
    start: int
    end: int
    text: str = ""
    entries: tuple[tuple[str, int, int, JsonValue], ...] = ()
    items: tuple[JsonValue, ...] = ()


def parse_json(text: str) -> JsonValue:
    """Read JSON text that `check_json` has found no mistake in."""
    return _Reader(text).document()


class _Reader:
    def __init__(self, text: str) -> None:
        self._text = text
        self._pos = 0

    def _skip_space(self) -> None:
        while self._pos < len(self._text) and self._text[self._pos] in _SPACE:
            self._pos += 1

    def document(self) -> JsonValue:
        self._skip_space()
        return self._value()

    def _value(self) -> JsonValue:
        char = self._text[self._pos]
        if char == "{":
            return self._object()
        if char == "[":
            return self._list()
        if char == '"':
            start = self._pos
            return JsonValue("string", start, self._skip_string(), self._string_at(start))
        start = self._pos
        while self._pos < len(self._text) and self._text[self._pos] not in _SPACE + ",]}":
            self._pos += 1
        written = self._text[start : self._pos]
        kind = "null" if written == "null" else "bool" if written in _WORDS else "number"
        return JsonValue(kind, start, self._pos, written)

    def _skip_string(self) -> int:
        """Move past the string that starts here, and give where it ends."""
        self._pos += 1
        while self._text[self._pos] != '"':
            self._pos += 2 if self._text[self._pos] == "\\" else 1
        self._pos += 1
        return self._pos

    def _string_at(self, start: int) -> str:
        decoded: object = json.loads(self._text[start : self._pos])
        return decoded if isinstance(decoded, str) else ""

    def _object(self) -> JsonValue:
        start = self._pos
        self._pos += 1
        entries: list[tuple[str, int, int, JsonValue]] = []
        self._skip_space()
        while self._text[self._pos] != "}":
            name_start = self._pos
            name_end = self._skip_string()
            name = self._string_at(name_start)
            self._skip_space()
            self._pos += 1  # the colon
            self._skip_space()
            entries.append((name, name_start, name_end, self._value()))
            self._skip_space()
            if self._text[self._pos] == ",":
                self._pos += 1
                self._skip_space()
        self._pos += 1
        return JsonValue("object", start, self._pos, entries=tuple(entries))

    def _list(self) -> JsonValue:
        start = self._pos
        self._pos += 1
        items: list[JsonValue] = []
        self._skip_space()
        while self._text[self._pos] != "]":
            items.append(self._value())
            self._skip_space()
            if self._text[self._pos] == ",":
                self._pos += 1
                self._skip_space()
        self._pos += 1
        return JsonValue("array", start, self._pos, items=tuple(items))
