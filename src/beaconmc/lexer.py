"""Turning the text of a source file into tokens.

The rules are in section 2 of `docs/language.md`. Three things make this more
than splitting on spaces:

- A line that starts with `/` is a command. It runs to the end of the line,
  joins the lines it continues onto, and is split into plain text and the
  `${...}` parts, whose insides are tokens of their own.
- Some text is passed to Minecraft as it is written: a selector, the header
  of a context block (`as @a at @s`), a move in a loop header, a Minecraft
  test inside parentheses, and the criterion after `tracks`. Each of those is
  one token.
- `#` starts a comment, except in a command, inside parentheses, inside the
  brackets of a selector, and in the header of a context block before its
  `{`.

The lexer reports only what it alone can see, such as a `${` that is never
closed. Text that is not Beacon code comes out as an `ERROR` token, which the
parser reports, so that one statement gives one message.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from beaconmc.diagnostics import BOM_HINT, BOM_MESSAGE, Diagnostics
from beaconmc.naming import MODIFIER_WORDS, RESERVED_WORDS, TEST_WORDS
from beaconmc.source import SourceFile, Span


class TokenKind(Enum):
    NAME = "a name"
    KEYWORD = "a reserved word"
    NUMBER = "a number"
    SELECTOR = "a selector"
    OPERATOR = "an operator"
    LBRACE = "`{`"
    RBRACE = "`}`"
    LPAREN = "`(`"
    RPAREN = "`)`"
    COMMA = "`,`"
    SEMICOLON = "`;`"
    DOT = "`.`"
    COMMAND = "a command"
    HEADER = "the start of a block"
    MOVE = "a move"
    TEST = "a Minecraft test"
    CRITERION = "a scoreboard criterion"
    NEWLINE = "the end of the line"
    ERROR = "text that is not Beacon code"
    EOF = "the end of the file"


@dataclass(frozen=True)
class Insertion:
    """A `${...}` in a command."""

    tokens: tuple[Token, ...]
    """The tokens between the braces. The last one is always `EOF`."""
    span: Span
    """From the `$` to the closing brace."""


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    text: str
    """What was written. For a command: the command without the slash and
    with continued lines joined. For a header, a move or a test: the text
    that goes to Minecraft."""
    span: Span
    parts: tuple[str | Insertion, ...] = ()
    """For a command only: the plain text and the `${...}` parts, in order.
    The plain text is as it goes into the pack, with `\\${` already `${`."""
    reported: bool = False
    """Whether the lexer has already reported a mistake inside this token, so
    that the parser can leave the statement without a second message."""


SELECTOR_LETTERS = "spraen"

_SPACE = " \t"
_DIGITS = frozenset("0123456789")
_NAME_START = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
_NAME_REST = _NAME_START | _DIGITS
_QUOTES = "\"'"
_PUNCTUATION = {
    "{": TokenKind.LBRACE,
    "}": TokenKind.RBRACE,
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
    ",": TokenKind.COMMA,
    ";": TokenKind.SEMICOLON,
    ".": TokenKind.DOT,
}
_OPERATORS_2 = frozenset({"+=", "-=", "*=", "/=", "%=", "==", "!=", "<=", ">=", "&&", "||"})
_OPERATORS_1 = frozenset("+-*/%=<>!")


def lex(file: SourceFile, diagnostics: Diagnostics) -> tuple[Token, ...]:
    """Every token of a file. The last one is always `EOF`."""
    return _Lexer(file, diagnostics, file.text, None).run()


class _Lexer:
    """Lexes a whole file, or the inside of one `${...}`.

    For a file, `origins` is `None` and an offset into `text` is an offset
    into the file. For a `${...}`, `text` is what is between the braces,
    after continued lines were joined, and `origins[i]` is the offset in the
    file of character `i`; one more entry gives the offset of the closing
    brace.
    """

    def __init__(
        self,
        file: SourceFile,
        diagnostics: Diagnostics,
        text: str,
        origins: Sequence[int] | None,
    ) -> None:
        self._file = file
        self._text = text
        self._origins = origins
        self._diagnostics = diagnostics
        self._tokens: list[Token] = []
        self._parens = 0  # open parentheses on this line; inside them `#` is not a comment
        self._depth = 0  # open blocks; a context block can only start inside one

    @property
    def _in_command(self) -> bool:
        return self._origins is not None

    def _span(self, start: int, end: int) -> Span:
        if self._origins is None:
            return self._file.span(start, end)
        if end <= start:
            return self._file.span(self._origins[start])
        return self._file.span(self._origins[start], self._origins[end - 1] + 1)

    def _add(self, kind: TokenKind, start: int, end: int, text: str | None = None) -> None:
        shown = self._text[start:end] if text is None else text
        self._tokens.append(Token(kind, shown, self._span(start, end)))

    def run(self) -> tuple[Token, ...]:
        text = self._text
        if not self._in_command and self._file.has_bom:
            self._diagnostics.error(BOM_MESSAGE, self._file.start(), BOM_HINT)

        pos = 0
        at_line_start = True  # nothing but spaces so far on this line
        while pos < len(text):
            char = text[pos]
            if char in _SPACE:
                pos += 1
            elif char == "\n":
                self._add(TokenKind.NEWLINE, pos, pos + 1)
                pos += 1
                at_line_start = True
                self._parens = 0
            elif char == "#" and self._parens == 0 and not self._in_command:
                pos = self._line_end(pos)
            elif char == "/" and at_line_start and not self._in_command:
                pos = self._command(pos)
                at_line_start = False
            else:
                pos = self._token(pos, first_on_line=at_line_start)
                at_line_start = False

        self._add(TokenKind.EOF, len(text), len(text))
        return tuple(self._tokens)

    def _line_end(self, pos: int) -> int:
        """The offset of the line end that follows `pos`, or the end of the text."""
        found = self._text.find("\n", pos)
        return len(self._text) if found == -1 else found

    def _token(self, pos: int, *, first_on_line: bool) -> int:
        """Lex the token that starts at `pos`. The result is the offset after it."""
        text = self._text
        char = text[pos]
        if char in _PUNCTUATION:
            if char == "(":
                self._parens += 1
            elif char == ")":
                self._parens = max(0, self._parens - 1)
            elif char == "{":
                self._depth += 1
            elif char == "}":
                self._depth = max(0, self._depth - 1)
            self._add(_PUNCTUATION[char], pos, pos + 1)
            return pos + 1
        if char in _NAME_START:
            return self._word(pos, first_on_line=first_on_line)
        if char in _DIGITS:
            return self._number(pos)
        if char == "@":
            return self._selector(pos)
        if text[pos : pos + 2] in _OPERATORS_2:
            self._add(TokenKind.OPERATOR, pos, pos + 2)
            return pos + 2
        if char in _OPERATORS_1:
            self._add(TokenKind.OPERATOR, pos, pos + 1)
            return pos + 1
        return self._unknown(pos)

    # --- words -----------------------------------------------------------------

    def _word(self, start: int, *, first_on_line: bool) -> int:
        text = self._text
        end = start + 1
        while end < len(text) and text[end] in _NAME_REST:
            end += 1
        word = text[start:end]

        if word not in RESERVED_WORDS:
            self._add(TokenKind.NAME, start, end)
        elif word == "tracks":
            self._add(TokenKind.KEYWORD, start, end)
            return self._criterion(end)
        elif word in MODIFIER_WORDS and self._parens > 0:
            return self._raw(start, TokenKind.MOVE, stops=",", pairs=())
        elif word in TEST_WORDS and self._parens > 0:
            return self._raw(start, TokenKind.TEST, stops=";", pairs=("&&", "||"))
        elif word in MODIFIER_WORDS and first_on_line and self._depth > 0 and not self._in_command:
            return self._header(start)
        else:
            self._add(TokenKind.KEYWORD, start, end)
        return end

    def _criterion(self, pos: int) -> int:
        """The word after `tracks`, which is written as Minecraft writes it."""
        text = self._text
        while pos < len(text) and text[pos] in _SPACE:
            pos += 1
        end = pos
        while end < len(text) and text[end] not in _SPACE and text[end] != "\n":
            end += 1
        if end > pos:
            self._add(TokenKind.CRITERION, pos, end)
        return end

    def _skip_quoted(self, pos: int) -> int:
        """The offset after the quoted text that starts at `pos`, staying on the line."""
        text = self._text
        quote = text[pos]
        pos += 1
        while pos < len(text) and text[pos] != "\n":
            if text[pos] == "\\":
                pos += 2
            elif text[pos] == quote:
                return pos + 1
            else:
                pos += 1
        return min(pos, len(text))

    def _raw(self, start: int, kind: TokenKind, *, stops: str, pairs: tuple[str, ...]) -> int:
        """A move or a test: text for Minecraft, up to something that ends it.

        It ends at a closing parenthesis, at one of the characters in `stops`
        or at one of `pairs`, when that is not inside brackets or quotes.
        """
        text = self._text
        depth = 0
        pos = start
        while pos < len(text) and text[pos] != "\n":
            char = text[pos]
            if char in _QUOTES:
                pos = self._skip_quoted(pos)
                continue
            if char in "([{":
                depth += 1
            elif char in ")]}":
                if depth == 0:
                    break
                depth -= 1
            elif depth == 0 and (char in stops or text.startswith(pairs, pos)):
                break
            pos += 1
        end = pos
        while end > start and text[end - 1] in _SPACE:
            end -= 1
        self._add(kind, start, end)
        return pos

    def _block_is_open(self, start: int, pos: int) -> bool:
        """Whether the text from `start` to `pos` ends, spaces aside, with `{` or `{ }`."""
        text = self._text
        end = pos
        while end > start and text[end - 1] in _SPACE:
            end -= 1
        if end > start and text[end - 1] == "}":
            end -= 1
            while end > start and text[end - 1] in _SPACE:
                end -= 1
        return end > start and text[end - 1] == "{"

    def _header(self, start: int) -> int:
        """The header of a context block: everything up to the `{` that ends the line.

        A `#` before that brace is part of the header, so that a tag such as
        `#minecraft:logs` can be written there. A comment may follow the brace.
        """
        text = self._text
        line_end = self._line_end(start)
        depth = 0
        pos = start
        stop = line_end
        first_brace: int | None = None
        hashes: list[int] = []  # each `#` that is not a comment, outside brackets and quotes
        while pos < line_end:
            char = text[pos]
            if char in _QUOTES:
                pos = self._skip_quoted(pos)
                continue
            if char in "([":
                depth += 1
            elif char in ")]":
                depth = max(0, depth - 1)
            elif char == "{" and depth == 0 and first_brace is None:
                first_brace = pos
            elif char == "#" and depth == 0:
                if self._block_is_open(start, pos):
                    # The brace that opens the block is behind it, so this is a comment.
                    stop = pos
                    break
                hashes.append(pos)
            pos += 1

        end = stop
        while end > start and text[end - 1] in _SPACE:
            end -= 1
        # An empty block may be written on the line: `as @a { }`.
        closing: int | None = None
        if text[end - 1] == "}":
            before = end - 1
            while before > start and text[before - 1] in _SPACE:
                before -= 1
            if text[before - 1] == "{":
                closing = end - 1
                end = before
        brace = end - 1 if text[end - 1] == "{" else None
        if brace is None and closing is None and first_brace is not None:
            # Something follows the `{` on its line, as in `as @a { /say hi }`.
            # The header ends at that brace, and the parser reports the rest.
            brace = first_brace
            stop = first_brace + 1
        header_end = end if brace is None else brace
        while header_end > start and text[header_end - 1] in _SPACE:
            header_end -= 1
        self._add(TokenKind.HEADER, start, header_end)
        for at in hashes:
            # A tag or a score holder has its name straight after the `#`. One
            # that stands alone was most likely meant to start a comment.
            if at < header_end and (at + 1 == header_end or text[at + 1] in _SPACE):
                self._diagnostics.warning(
                    "this `#` does not start a comment: it is part of the header of the block",
                    self._span(at, at + 1),
                    "Everything before the `{` goes to Minecraft as it is written. "
                    "A comment can follow the `{`.",
                )
                break
        if brace is not None:
            self._add(TokenKind.LBRACE, brace, brace + 1)
            self._depth += 1
        if closing is not None:
            self._add(TokenKind.RBRACE, closing, closing + 1)
            self._depth = max(0, self._depth - 1)
        return stop

    # --- numbers, selectors and everything else ------------------------------------

    def _number(self, start: int) -> int:
        text = self._text
        end = start + 1
        while end < len(text) and text[end] in _DIGITS:
            end += 1
        decimal = end + 1 < len(text) and text[end] == "." and text[end + 1] in _DIGITS
        if decimal or (end < len(text) and text[end] in _NAME_START):
            # `0.5` or `2fast`: one piece of text that is not a number, for the parser to report.
            while end < len(text) and (text[end] in _NAME_REST or text[end] == "."):
                end += 1
            self._add(TokenKind.ERROR, start, end)
        else:
            self._add(TokenKind.NUMBER, start, end)
        return end

    def _selector(self, start: int) -> int:
        """`@s`, or `@e[...]` with everything up to the bracket that closes it."""
        text = self._text
        end = start + 1
        while end < len(text) and text[end] in _NAME_REST:
            end += 1
        word = text[start:end]
        if len(word) == 1:
            self._add(TokenKind.ERROR, start, end)
            return end
        if len(word) != 2 or word[1] not in SELECTOR_LETTERS:
            self._diagnostics.error(
                f"`{word}` is not a selector",
                self._span(start, end),
                "The selectors are `@s`, `@p`, `@r`, `@a`, `@e` and `@n`.",
            )

        if end < len(text) and text[end] == "[":
            opening = end
            depth = 0
            while end < len(text) and text[end] != "\n":
                char = text[end]
                if char in _QUOTES:
                    end = self._skip_quoted(end)
                    continue
                if char in "[{":
                    depth += 1
                elif char in "]}":
                    depth -= 1
                end += 1
                if depth == 0:
                    break
            if depth != 0:
                self._diagnostics.error(
                    "this `[` is never closed",
                    self._span(opening, opening + 1),
                    "A selector's brackets must close on the same line: `@e[type=zombie]`.",
                )
                span = self._span(start, end)
                self._tokens.append(Token(TokenKind.SELECTOR, text[start:end], span, reported=True))
                return end
        self._add(TokenKind.SELECTOR, start, end)
        return end

    def _unknown(self, start: int) -> int:
        """A run of text that is not Beacon code, up to the next space or bracket.

        Nothing is reported here. The parser reports an `ERROR` token when it
        meets one, which gives one message for each statement instead of one
        for each stray character.
        """
        text = self._text
        pos = start + 1
        while pos < len(text):
            char = text[pos]
            if char in _SPACE or char == "\n" or char in "{}(),;":
                break
            if char == "#" and self._parens == 0 and not self._in_command:
                break
            pos += 1
        self._add(TokenKind.ERROR, start, pos)
        return pos

    # --- commands ----------------------------------------------------------------

    def _command(self, slash: int) -> int:
        """Lex a command line, whose slash is at `slash`. The result is the offset after it.

        A line whose last character, spaces aside, is a backslash carries on
        onto the next line: the backslash goes, the spaces at the start of
        the next line go, and the two are joined.
        """
        text = self._text
        chars: list[str] = []
        origins: list[int] = []  # where each character of `chars` is in the file
        pos = slash + 1
        while True:
            line_end = self._line_end(pos)
            stop = line_end
            while stop > pos and text[stop - 1] in _SPACE:
                stop -= 1
            continues = stop > pos and text[stop - 1] == "\\"
            if continues:
                stop -= 1
            chars.extend(text[pos:stop])
            origins.extend(range(pos, stop))
            if not continues:
                break
            if line_end + 1 >= len(text):
                self._diagnostics.error(
                    "this backslash ends the last line of the file, so there is no line to join",
                    self._file.span(stop, stop + 1),
                    "Remove the backslash, or write the rest of the command on the next line.",
                )
                break
            pos = line_end + 1
            while pos < len(text) and text[pos] in _SPACE:
                pos += 1

        # Spaces around the command are dropped.
        first = 0
        while first < len(chars) and chars[first] in _SPACE:
            first += 1
        last = len(chars)
        while last > first and chars[last - 1] in _SPACE:
            last -= 1
        chars, origins = chars[first:last], origins[first:last]

        if not chars:
            self._diagnostics.error(
                "this command is empty",
                self._file.span(slash, slash + 1),
                "Write the Minecraft command after the slash, such as `/say hello`.",
            )
        parts, written = self._command_parts(chars, origins)
        self._tokens.append(Token(TokenKind.COMMAND, written, self._file.span(slash, stop), parts))
        return line_end

    def _command_parts(
        self, chars: list[str], origins: list[int]
    ) -> tuple[tuple[str | Insertion, ...], str]:
        """Split a command into plain text and `${...}` parts.

        `\\${` is the plain characters `${`. The second result is the whole
        command as text, for messages.
        """
        parts: list[str | Insertion] = []
        plain: list[str] = []
        written: list[str] = []
        macros: list[int] = []  # where each `$(` is in the file
        index = 0
        while index < len(chars):
            if chars[index : index + 3] == ["\\", "$", "{"]:
                plain.append("${")
                written.append("${")
                index += 3
                continue
            if chars[index : index + 2] == ["$", "{"]:
                close = _closing_brace(chars, index + 2)
                if close is not None:
                    if plain:
                        parts.append("".join(plain))
                        plain = []
                    inside = "".join(chars[index + 2 : close])
                    tokens = _Lexer(
                        self._file,
                        self._diagnostics,
                        inside,
                        [*origins[index + 2 : close], origins[close]],
                    ).run()
                    parts.append(
                        Insertion(tokens, self._file.span(origins[index], origins[close] + 1))
                    )
                    written.append("${" + inside + "}")
                    index = close + 1
                    continue
                self._diagnostics.error(
                    "this `${` has no closing `}`",
                    self._file.span(origins[index], origins[index] + 2),
                    "Close it, as in `${steps}`, or write `\\${` "
                    "if the command needs the plain characters `${`.",
                )
            elif chars[index : index + 2] == ["$", "("]:
                macros.append(origins[index])
            plain.append(chars[index])
            written.append(chars[index])
            index += 1
        if plain:
            parts.append("".join(plain))
        if not any(isinstance(part, Insertion) for part in parts):
            # Next to a `${...}` it is a mistake, which the parser reports.
            for start in macros:
                self._diagnostics.warning(
                    "Beacon does not fill in Minecraft's own `$(...)`",
                    self._file.span(start, start + 2),
                    "To insert a value, write `${...}`. "
                    "This text goes into the pack exactly as it is written.",
                )
        return tuple(parts), "".join(written)


def _closing_brace(chars: list[str], start: int) -> int | None:
    """The index of the `}` that closes a `${` whose inside starts at `start`."""
    depth = 0
    index = start
    while index < len(chars):
        char = chars[index]
        if char in _QUOTES:
            index += 1
            while index < len(chars) and chars[index] != char:
                index += 2 if chars[index] == "\\" else 1
        elif char == "{":
            depth += 1
        elif char == "}":
            if depth == 0:
                return index
            depth -= 1
        index += 1
    return None
