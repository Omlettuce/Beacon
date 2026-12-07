"""Turning the text of a source file into tokens.

This is the lexer for the walking skeleton (milestone 2). It knows names,
reserved words, braces, parentheses, comments, line ends and command lines.
Numbers, operators and selectors come with the full language in milestone 3;
until then they come out as `ERROR` tokens, which the parser reports.

The rules are in section 2 of `docs/language.md`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from beaconmc.diagnostics import BOM_HINT, BOM_MESSAGE, Diagnostics
from beaconmc.naming import RESERVED_WORDS
from beaconmc.source import SourceFile, Span


class TokenKind(Enum):
    NAME = "a name"
    KEYWORD = "a reserved word"
    LBRACE = "`{`"
    RBRACE = "`}`"
    LPAREN = "`(`"
    RPAREN = "`)`"
    COMMAND = "a command"
    NEWLINE = "the end of the line"
    ERROR = "text that is not Beacon code"
    EOF = "the end of the file"


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    text: str
    """What was written. For a command: the command as it goes into the pack,
    without the slash and with continued lines joined."""
    span: Span


_SPACE = " \t"
_NAME_START = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
_NAME_REST = _NAME_START | frozenset("0123456789")
_PUNCTUATION = {
    "{": TokenKind.LBRACE,
    "}": TokenKind.RBRACE,
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
}


def lex(file: SourceFile, diagnostics: Diagnostics) -> tuple[Token, ...]:
    """Every token of a file. The last one is always `EOF`."""
    return _Lexer(file, diagnostics).run()


class _Lexer:
    def __init__(self, file: SourceFile, diagnostics: Diagnostics) -> None:
        self._file = file
        self._text = file.text
        self._diagnostics = diagnostics
        self._tokens: list[Token] = []

    def _add(self, kind: TokenKind, start: int, end: int, text: str | None = None) -> None:
        shown = self._text[start:end] if text is None else text
        self._tokens.append(Token(kind, shown, self._file.span(start, end)))

    def run(self) -> tuple[Token, ...]:
        text = self._text
        if self._file.has_bom:
            self._diagnostics.error(BOM_MESSAGE, self._file.start(), BOM_HINT)

        pos = 0
        at_line_start = True  # nothing but spaces so far on this line
        open_parens = 0  # a `#` inside parentheses is not a comment
        while pos < len(text):
            char = text[pos]
            if char in _SPACE:
                pos += 1
            elif char == "\n":
                self._add(TokenKind.NEWLINE, pos, pos + 1)
                pos += 1
                at_line_start = True
                open_parens = 0
            elif char == "#" and open_parens == 0:
                pos = self._line_end(pos)
            elif char == "/" and at_line_start:
                pos = self._command(pos)
                at_line_start = False
            else:
                at_line_start = False
                if char in _PUNCTUATION:
                    if char == "(":
                        open_parens += 1
                    elif char == ")":
                        open_parens = max(0, open_parens - 1)
                    self._add(_PUNCTUATION[char], pos, pos + 1)
                    pos += 1
                elif char in _NAME_START:
                    pos = self._name(pos)
                else:
                    pos = self._unknown(pos, in_parens=open_parens > 0)

        self._add(TokenKind.EOF, len(text), len(text))
        return tuple(self._tokens)

    def _line_end(self, pos: int) -> int:
        """The offset of the line end that follows `pos`, or the end of the file."""
        found = self._text.find("\n", pos)
        return len(self._text) if found == -1 else found

    def _name(self, start: int) -> int:
        text = self._text
        pos = start + 1
        while pos < len(text) and text[pos] in _NAME_REST:
            pos += 1
        kind = TokenKind.KEYWORD if text[start:pos] in RESERVED_WORDS else TokenKind.NAME
        self._add(kind, start, pos)
        return pos

    def _unknown(self, start: int, *, in_parens: bool) -> int:
        """A run of text the skeleton does not know, up to the next space, brace or parenthesis.

        Nothing is reported here. The parser reports an `ERROR` token when it
        meets one, which gives one message for each statement instead of one
        for each stray character.
        """
        text = self._text
        pos = start + 1
        while pos < len(text):
            char = text[pos]
            if char in _SPACE or char == "\n" or char in _PUNCTUATION:
                break
            if char == "#" and not in_parens:
                break
            pos += 1
        self._add(TokenKind.ERROR, start, pos)
        return pos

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

        command = self._plain_text(chars, origins).strip(_SPACE)
        if not command:
            self._diagnostics.error(
                "this command is empty",
                self._file.span(slash, slash + 1),
                "Write the Minecraft command after the slash, such as `/say hello`.",
            )
        self._add(TokenKind.COMMAND, slash, stop, command)
        return line_end

    def _plain_text(self, chars: list[str], origins: list[int]) -> str:
        """Turn `\\${` into `${`, and report a `${` that starts an insertion.

        Inserting values is part of milestone 3. Until then it is an error,
        so that no pack is built with a `${...}` left in a command as text.
        """
        out: list[str] = []
        reported = False
        index = 0
        while index < len(chars):
            if chars[index : index + 3] == ["\\", "$", "{"]:
                out.append("${")
                index += 3
            elif chars[index : index + 2] == ["$", "{"]:
                if not reported:
                    reported = True
                    self._diagnostics.error(
                        "inserting a value with `${...}` is not supported yet",
                        self._file.span(origins[index], origins[index] + 2),
                        "Write `\\${` if the command needs the plain characters `${`.",
                    )
                out.append("${")
                index += 2
            else:
                out.append(chars[index])
                index += 1
        return "".join(out)
