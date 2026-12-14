"""Turning the text of a source file into tokens.

The rules are in section 2 of `docs/language.md`. Three things make this more
than splitting on spaces:

- A line that starts with `/` is a command. It runs to the end of the line,
  joins the lines it continues onto, and is split into plain text and the
  `${...}` parts, whose insides are tokens of their own.
- Text in double quotes is one token, split into plain text and `${...}`
  parts in the same way.
- Some text is passed to Minecraft as it is written: a selector, the header
  of a context block (`as @a at @s`), a move in a loop header, a Minecraft
  test inside parentheses, and the criterion or the data path after
  `tracks`. Each of those is one token. All but the criterion are split into
  plain text and `${...}` parts as well.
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
from beaconmc.naming import MODIFIER_WORDS, RESERVED_WORDS, SETTINGS_WORDS, TEST_WORDS
from beaconmc.source import SourceFile, Span


class TokenKind(Enum):
    NAME = "a name"
    KEYWORD = "a reserved word"
    NUMBER = "a number"
    STRING = "text in quotes"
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
    DATA_PATH = "a data path"
    JSON = "`json`"
    RESOURCE = "a folder or the name of a file"
    FULL_NAME = "a full name"
    """A name with a namespace, such as `origins:no_shield`."""
    JSON_TEXT = "the text of a JSON file"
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
    with continued lines joined."""
    span: Span
    parts: tuple[str | Insertion, ...] = ()
    """For a command, a header, a move, a test, a selector, text in quotes
    and the text of a JSON file: the plain text and the `${...}` parts, in
    order. The plain text is as it goes into the pack, with `\\${` already
    `${`. In text in quotes, `\\"` and `\\\\` are already `"` and `\\`."""
    reported: bool = False
    """Whether the lexer has already reported a mistake inside this token, so
    that the parser can leave the statement without a second message."""
    origins: tuple[tuple[int, ...], ...] = ()
    """For a command: one entry for each part. For plain text it says where
    each of its characters is in the file, which is not one stretch when the
    command runs over several lines. For a `${...}` it is empty."""


SELECTOR_LETTERS = "spraen"

_SPACE = " \t"
_DIGITS = frozenset("0123456789")
_NAME_START = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
_NAME_REST = _NAME_START | _DIGITS
# What the name of a thing of Minecraft or of a mod is made of, after its namespace.
_ID_CHARACTERS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789_-./")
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
        # A `power` block holds lines of settings and `on` blocks, not
        # statements, so `on` there starts an event rather than a context
        # block. `_settings_depth` is the depth inside such a block, and
        # `_settings_next` says that the next `{` opens one.
        self._settings_depth: int | None = None
        self._settings_next = False
        self._settings_word: str | None = None  # `power`, `origin` or `layer`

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
                if self._settings_next:
                    self._settings_depth = self._depth
                    self._settings_next = False
            elif char == "}":
                self._depth = max(0, self._depth - 1)
                if self._settings_depth is not None and self._depth < self._settings_depth:
                    self._settings_depth = None
            self._add(_PUNCTUATION[char], pos, pos + 1)
            return pos + 1
        if char in _NAME_START:
            return self._word(pos, first_on_line=first_on_line)
        if char in _DIGITS:
            return self._number(pos)
        if char == "@":
            return self._selector(pos)
        if char == '"':
            return self._string(pos)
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

        if end + 1 < len(text) and text[end] == ":" and text[end + 1] in _ID_CHARACTERS:
            # A thing of Minecraft or of a mod named by its full name:
            # `icon minecraft:sweet_berries`. Outside commands and JSON, a `:`
            # has no other use.
            end += 1
            while end < len(text) and text[end] in _ID_CHARACTERS:
                end += 1
            self._add(TokenKind.FULL_NAME, start, end)
            return end
        if word not in RESERVED_WORDS:
            if word == "json" and first_on_line and self._starts_json(end):
                return self._json(start, end)
            if word == "origins" and first_on_line and self._starts_action(end):
                return self._action(start, end)
            if word in SETTINGS_WORDS and first_on_line and self._depth == 0:
                self._settings_next = not self._in_command
                self._settings_word = word
            self._add(TokenKind.NAME, start, end)
        elif word == "tracks":
            self._add(TokenKind.KEYWORD, start, end)
            return self._criterion(end)
        elif word in MODIFIER_WORDS and self._parens > 0 and not self._after_name():
            return self._raw(start, TokenKind.MOVE, stops=",", pairs=())
        elif word in TEST_WORDS and self._parens > 0:
            return self._raw(start, TokenKind.TEST, stops=";", pairs=("&&", "||"))
        elif (
            word in MODIFIER_WORDS
            and first_on_line
            and self._depth > 0
            and self._depth != self._settings_depth
            and not self._in_command
        ):
            return self._header(start)
        else:
            self._add(TokenKind.KEYWORD, start, end)
        return end

    def _after_name(self) -> bool:
        """Whether the last token is a name. A move never starts there, so a word
        such as `in` after one is a word of the language: `origin @s fox in extra`."""
        return bool(self._tokens) and self._tokens[-1].kind in (TokenKind.NAME, TokenKind.FULL_NAME)

    # --- JSON files --------------------------------------------------------------

    def _starts_json(self, end: int) -> bool:
        """Whether the word `json` that ends at `end` starts a JSON file.

        `json` is not a reserved word. It starts a JSON file when it is the
        first word on a line and a folder, a name or the file itself follows.
        """
        if self._in_command:
            return False
        text = self._text
        pos = end
        while pos < len(text) and text[pos] in _SPACE:
            pos += 1
        return end < pos < len(text) and (text[pos] in _NAME_REST or text[pos] in '{["')

    def _json(self, start: int, end: int) -> int:
        """`json`, the words after it, and the text of the file when it starts on the line."""
        text = self._text
        self._add(TokenKind.JSON, start, end)
        pos = end
        while True:
            while pos < len(text) and text[pos] in _SPACE:
                pos += 1
            if pos >= len(text) or text[pos] in "\n{[#":
                break
            word = pos
            while pos < len(text) and text[pos] not in _SPACE and text[pos] not in "\n{[":
                pos += 1
            self._add(TokenKind.RESOURCE, word, pos)
        if pos < len(text) and text[pos] in "{[":
            return self._json_text(pos)
        return pos

    def _starts_action(self, end: int) -> bool:
        """Whether the word `origins` that ends at `end` starts the line of an action
        of the Origins module: `origins add_velocity { "y": 1.2 }`.

        `origins` is not a reserved word. It starts an action when it is the
        first word on a line of code, and a name follows it after a space.
        In the block of a layer, `origins` is the line that lists its origins.
        In a `power` block it is read too, for the parser to say where it goes.
        """
        if self._in_command or self._depth == 0:
            return False
        if self._depth == self._settings_depth and self._settings_word != "power":
            return False
        text = self._text
        pos = end
        while pos < len(text) and text[pos] in _SPACE:
            pos += 1
        return end < pos < len(text) and text[pos] in _NAME_START

    def _action(self, start: int, end: int) -> int:
        """`origins`, the name of the action, and its JSON when it starts on the line."""
        text = self._text
        self._add(TokenKind.NAME, start, end)
        pos = end
        while pos < len(text) and text[pos] in _SPACE:
            pos += 1
        word = pos
        while pos < len(text) and text[pos] not in _SPACE and text[pos] not in "\n{[#":
            pos += 1
        self._add(TokenKind.RESOURCE, word, pos)
        while pos < len(text) and text[pos] in _SPACE:
            pos += 1
        if pos < len(text) and text[pos] in "{[":
            return self._json_text(pos)
        return pos

    def _json_text(self, start: int) -> int:
        """The text of a JSON file, from its first bracket to the one that closes it.

        It goes into the pack as it is written, apart from its `${...}` parts.
        """
        text = self._text
        opening = text[start]
        closing = "}" if opening == "{" else "]"
        depth = 0
        pos = start
        close: int | None = None
        quote: int | None = None  # where the text in quotes we are inside started
        open_quote: int | None = None  # the first text in quotes that did not end on its line
        while pos < len(text):
            char = text[pos]
            if char == "\\" and pos + 1 < len(text) and text[pos + 1] != "\n":
                pos += 2
            elif text.startswith("${", pos):
                pos = max(self._insertion_end(pos + 2), pos + 2)
            elif quote is not None:
                if char == "\n" and open_quote is None:
                    open_quote = quote
                if char in '"\n':
                    quote = None
                pos += 1
            elif char == '"':
                quote = pos
                pos += 1
            elif char == opening:
                depth += 1
                pos += 1
            elif char == closing:
                depth -= 1
                pos += 1
                if depth == 0:
                    close = pos
                    break
            else:
                pos += 1

        if close is None:
            end = self._json_recovery(start)
            if quote is not None and open_quote is None:
                open_quote = quote  # the file ends inside it
            if open_quote is not None and open_quote < end:
                self._diagnostics.error(
                    'this text has no closing `"`',
                    self._span(open_quote, open_quote + 1),
                    "Text in JSON ends on the line it starts on. Because of this one, "
                    f"the `{closing}` that ends the JSON file was not found.",
                )
            else:
                self._diagnostics.error(
                    f"this JSON file has no closing `{closing}`",
                    self._span(start, start + 1),
                    f"The file ends at the `{closing}` that matches this `{opening}`. "
                    f"Check that every `{opening}` in it has its `{closing}`.",
                )
            self._tokens.append(
                Token(TokenKind.JSON_TEXT, text[start:end], self._span(start, end), reported=True)
            )
            return end

        errors = self._diagnostics.error_count
        inside = range(start, close)
        parts, _, _ = self._command_parts(
            [text[index] for index in inside], list(inside), json=True
        )
        self._tokens.append(
            Token(
                TokenKind.JSON_TEXT,
                text[start:close],
                self._span(start, close),
                parts,
                reported=self._diagnostics.error_count != errors,
            )
        )
        return close

    def _json_recovery(self, start: int) -> int:
        """Where to carry on reading after a JSON file that is never closed.

        That is the next line that starts, with nothing before it, the way a
        declaration does: with a small letter or a `#`. The lines of a JSON
        file start with a space, a quote, a bracket or a number. This is a
        guess, made so that the rest of the file is still read.
        """
        text = self._text
        line = text.find("\n", start)
        while line != -1:
            following = text[line + 1 : line + 2]
            word = text[line + 1 : line + 7]
            if following == "#" or (
                following.islower()
                and following.isascii()
                and not word.startswith(("true", "false", "null"))
            ):
                return line
            line = text.find("\n", line + 1)
        return len(text)

    def _criterion(self, pos: int) -> int:
        """The word after `tracks`, which is written as Minecraft writes it.

        `data` there is the reserved word, and the path after it is one
        token: `tracks data Health for @a`. The rest of the line is read as
        usual.
        """
        text = self._text
        while pos < len(text) and text[pos] in _SPACE:
            pos += 1
        end = pos
        while end < len(text) and text[end] not in _SPACE and text[end] != "\n":
            end += 1
        if text[pos:end] == "data":
            self._add(TokenKind.KEYWORD, pos, end)
            return self._data_path(end)
        if end > pos:
            self._add(TokenKind.CRITERION, pos, end)
        return end

    def _data_path(self, pos: int) -> int:
        """The path after `tracks data`, as `/data get entity` takes it: `Inventory[0].count`.

        It ends at a space or a `#` outside brackets and quotes. A `${...}`
        in it is split off, as in a selector.
        """
        text = self._text
        while pos < len(text) and text[pos] in _SPACE:
            pos += 1
        start = pos
        opened: list[int] = []  # where each bracket that is still open is
        unclosed: int | None = None  # where a quote that does not end on the line starts
        while pos < len(text) and text[pos] != "\n":
            char = text[pos]
            after = self._skip_insertion(pos, escaped=2)
            if after is not None:
                pos = after
                continue
            if char in _QUOTES:
                after = self._skip_quoted(pos, inserts=True)
                if text[after - 1] != char or after == pos + 1:
                    unclosed = pos
                pos = after
                continue
            if char in "[{":
                opened.append(pos)
            elif char in "]}" and opened:
                opened.pop()
            elif not opened and (char in _SPACE or char == "#"):
                break
            pos += 1
        if pos == start:
            return pos
        if unclosed is None and not opened:
            self._minecraft_text(TokenKind.DATA_PATH, start, pos, "data path")
            return pos
        if unclosed is not None:
            self._diagnostics.error(
                f"this `{text[unclosed]}` is never closed",
                self._span(unclosed, unclosed + 1),
                "Text in quotes in a data path ends on the same line: "
                '`Inventory[{id:"minecraft:stone"}].count`.',
            )
        else:
            self._diagnostics.error(
                f"this `{text[opened[0]]}` is never closed",
                self._span(opened[0], opened[0] + 1),
                "The brackets of a data path close on the same line, before `for`: "
                "`Inventory[0].count`.",
            )
        span = self._span(start, pos)
        self._tokens.append(Token(TokenKind.DATA_PATH, text[start:pos], span, reported=True))
        return pos

    def _skip_quoted(self, pos: int, *, inserts: bool = False) -> int:
        """The offset after the quoted text that starts at `pos`, staying on the line.

        With `inserts`, for quotes in text for Minecraft, a `${...}` inside
        the quotes is skipped whole, so that a quote in it does not end the text.
        """
        text = self._text
        quote = text[pos]
        pos += 1
        while pos < len(text) and text[pos] != "\n":
            if text[pos] == "\\":
                pos += 2
            elif text[pos] == quote:
                return pos + 1
            elif inserts and text.startswith("${", pos):
                pos = max(self._insertion_end(pos + 2), pos + 2)
            else:
                pos += 1
        return min(pos, len(text))

    def _skip_insertion(self, pos: int, *, escaped: int) -> int | None:
        """The offset after what starts at `pos`, when that is part of an insertion.

        A whole `${...}` is skipped. A `${` that nothing closes on the line
        counts as two plain characters; it is reported when the token is
        split. Of a `\\${`, which is the plain characters `${`, the first
        `escaped` characters are skipped: all three, or two where the
        caller counts braces, so that the `{` is matched with its `}`.
        `None` means none of these starts at `pos`.
        """
        text = self._text
        if text.startswith("\\${", pos):
            return pos + escaped
        if text.startswith("${", pos):
            return max(self._insertion_end(pos + 2), pos + 2)
        return None

    def _minecraft_text(self, kind: TokenKind, start: int, end: int, place: str) -> None:
        """Add a token of text for Minecraft, split into plain text and `${...}` parts.

        `place` names it in a message: "header", "move", "test", "selector"
        or "data path".
        """
        origins = self._origins
        inside = range(start, end)
        errors = self._diagnostics.error_count
        parts, _, _ = self._command_parts(
            [self._text[index] for index in inside],
            list(inside) if origins is None else [origins[index] for index in inside],
            place=place,
        )
        # A `${` that is never closed can hide where the text ends, so the
        # parser leaves the statement without a second message.
        reported = self._diagnostics.error_count > errors
        span = self._span(start, end)
        self._tokens.append(Token(kind, self._text[start:end], span, parts, reported))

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
            after = self._skip_insertion(pos, escaped=2)
            if after is not None:
                pos = after
                continue
            if char in _QUOTES:
                pos = self._skip_quoted(pos, inserts=True)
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
        self._minecraft_text(kind, start, end, "move" if kind is TokenKind.MOVE else "test")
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
            after = self._skip_insertion(pos, escaped=3)
            if after is not None:
                pos = after
                continue
            if char in _QUOTES:
                pos = self._skip_quoted(pos, inserts=True)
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
        self._minecraft_text(TokenKind.HEADER, start, header_end, "header")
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
        if self._point_at(end):
            # `0.5`: digits, one point and digits again.
            end += 2
            while end < len(text) and text[end] in _DIGITS:
                end += 1
        if self._point_at(end) or (end < len(text) and text[end] in _NAME_START):
            # `1.2.3`, `2fast` or `0.5f`: one piece of text that is not a
            # number, for the parser to report.
            while end < len(text) and (text[end] in _NAME_REST or text[end] == "."):
                end += 1
            self._add(TokenKind.ERROR, start, end)
        else:
            self._add(TokenKind.NUMBER, start, end)
        return end

    def _point_at(self, pos: int) -> bool:
        """Whether a decimal point with a digit after it is at `pos`."""
        text = self._text
        return pos + 1 < len(text) and text[pos] == "." and text[pos + 1] in _DIGITS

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
                after = self._skip_insertion(end, escaped=2)
                if after is not None:
                    end = after
                    continue
                if char in _QUOTES:
                    end = self._skip_quoted(end, inserts=True)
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
        self._minecraft_text(TokenKind.SELECTOR, start, end, "selector")
        return end

    def _string(self, start: int) -> int:
        """Text in double quotes, which ends on the line it starts on.

        Inside it `\\"` is a quote, `\\\\` is a backslash and `\\${` is the plain
        characters `${`. A `${...}` holds tokens of its own, as in a command,
        and a quote inside one does not end the text.
        """
        text = self._text
        pos = start + 1
        close: int | None = None
        while pos < len(text) and text[pos] != "\n":
            char = text[pos]
            if char == '"':
                close = pos
                break
            if char == "\\" and pos + 1 < len(text) and text[pos + 1] != "\n":
                pos += 2
            elif text.startswith("${", pos):
                pos = self._insertion_end(pos + 2)
            else:
                pos += 1

        if close is None:
            self._diagnostics.error(
                'this text has no closing `"`',
                self._span(start, start + 1),
                'Text in quotes ends on the line it starts on, as in `"tail"`. '
                'A `"` inside the text is written `\\"`.',
            )
            span = self._span(start, pos)
            self._tokens.append(Token(TokenKind.STRING, text[start:pos], span, reported=True))
            return pos

        origins = self._origins
        inside = range(start + 1, close)
        parts, _, _ = self._command_parts(
            [text[index] for index in inside],
            list(inside) if origins is None else [origins[index] for index in inside],
            quoted=True,
        )
        span = self._span(start, close + 1)
        self._tokens.append(Token(TokenKind.STRING, text[start : close + 1], span, parts))
        return close + 1

    def _insertion_end(self, pos: int) -> int:
        """The offset after the `}` that closes a `${` whose inside starts at `pos`.

        When nothing closes it on the line, the result is `pos`: the text
        then carries on as plain text, and the `${` is reported with the rest.
        """
        text = self._text
        depth = 0
        at = pos
        while at < len(text) and text[at] != "\n":
            char = text[at]
            if char in _QUOTES:
                at = self._skip_quoted(at)
                continue
            if char == "{":
                depth += 1
            elif char == "}":
                if depth == 0:
                    return at + 1
                depth -= 1
            at += 1
        return pos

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
        parts, written, places = self._command_parts(chars, origins)
        span = self._file.span(slash, stop)
        self._tokens.append(Token(TokenKind.COMMAND, written, span, parts, origins=places))
        return line_end

    def _command_parts(
        self,
        chars: list[str],
        origins: list[int],
        *,
        quoted: bool = False,
        json: bool = False,
        place: str = "command",
    ) -> tuple[tuple[str | Insertion, ...], str, tuple[tuple[int, ...], ...]]:
        """Split a command, text in quotes or a JSON file into plain text and `${...}` parts.

        `\\${` is the plain characters `${`. With `quoted`, for text in
        quotes, `\\"` is a quote and `\\\\` is a backslash as well. With `json`,
        for the text of a JSON file, `\\\\` stays as it is, because it is how JSON
        writes a backslash, and a `$(` is nothing special. `place` names other
        text for Minecraft in a message: a header, a move, a test or a
        selector. The second result is the whole command as text, for messages.
        The third says, for each part, where each character of plain text is
        in the file. For a `${...}` it is empty.
        """
        where = "text" if quoted else "JSON file" if json else place
        parts: list[str | Insertion] = []
        places: list[tuple[int, ...]] = []  # for each part, where its plain text is in the file
        plain: list[str] = []
        plain_at: list[int] = []  # where each character of `plain` is in the file
        written: list[str] = []
        macros: list[int] = []  # where each `$(` is in the file
        index = 0
        while index < len(chars):
            if chars[index : index + 3] == ["\\", "$", "{"]:
                plain += ["$", "{"]
                plain_at += origins[index + 1 : index + 3]
                written.append("${")
                index += 3
                continue
            if json and chars[index : index + 2] == ["\\", "\\"]:
                # JSON's own backslash. The second one does not start a `\\${`.
                plain += ["\\", "\\"]
                plain_at += origins[index : index + 2]
                written += ["\\", "\\"]
                index += 2
                continue
            if quoted and chars[index] == "\\" and chars[index + 1 : index + 2] in (['"'], ["\\"]):
                plain.append(chars[index + 1])
                plain_at.append(origins[index + 1])
                written.append(chars[index + 1])
                index += 2
                continue
            if chars[index : index + 2] == ["$", "{"]:
                close = _closing_brace(chars, index + 2)
                if close is not None:
                    if plain:
                        parts.append("".join(plain))
                        places.append(tuple(plain_at))
                        plain, plain_at = [], []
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
                    places.append(())
                    written.append("${" + inside + "}")
                    index = close + 1
                    continue
                self._diagnostics.error(
                    "this `${` has no closing `}`",
                    self._file.span(origins[index], origins[index] + 2),
                    "Close it, as in `${steps}`, or write `\\${` "
                    f"if the {where} needs the plain characters `${{`.",
                )
            elif chars[index : index + 2] == ["$", "("] and not quoted and not json:
                macros.append(origins[index])
            plain.append(chars[index])
            plain_at.append(origins[index])
            written.append(chars[index])
            index += 1
        if plain:
            parts.append("".join(plain))
            places.append(tuple(plain_at))
        if not any(isinstance(part, Insertion) for part in parts):
            # Next to a `${...}` it is a mistake, which the parser reports.
            for start in macros:
                self._diagnostics.warning(
                    "Beacon does not fill in Minecraft's own `$(...)`",
                    self._file.span(start, start + 2),
                    "To insert a value, write `${...}`. "
                    "This text goes into the pack exactly as it is written.",
                )
        return tuple(parts), "".join(written), tuple(places)


def _closing_brace(chars: list[str], start: int) -> int | None:
    """The index of the `}` that closes a `${` whose inside starts at `start`.

    It has to be on the same line. Only the text of a JSON file has lines.
    """
    depth = 0
    index = start
    while index < len(chars):
        char = chars[index]
        if char == "\n":
            return None
        if char in _QUOTES:
            index += 1
            while index < len(chars) and chars[index] != char:
                if chars[index] == "\n":
                    return None
                index += 2 if chars[index] == "\\" else 1
        elif char == "{":
            depth += 1
        elif char == "}":
            if depth == 0:
                return index
            depth -= 1
        index += 1
    return None
