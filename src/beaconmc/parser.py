"""Turning tokens into a syntax tree.

This is the parser for the walking skeleton (milestone 2). The grammar it
accepts is the part of section 3 of `docs/language.md` that needs no
expressions:

    file        = { top_item }
    top_item    = function | entry_block
    function    = "void" NAME "(" ")" block
    entry_block = "on" ( "load" | "tick" ) block
    block       = "{" { statement } "}"
    statement   = command

After a mistake the parser skips to the next statement or closing brace and
carries on, so one build reports every statement that is wrong.
"""

from __future__ import annotations

from collections.abc import Sequence

from beaconmc.diagnostics import Diagnostics
from beaconmc.lexer import Token, TokenKind, lex
from beaconmc.naming import PATH_NAME_RULE, is_path_name, suggest_path_name
from beaconmc.source import SourceFile
from beaconmc.syntax import Block, Command, EntryBlock, EntryKind, File, FunctionDecl, Statement

_SKELETON_HINT = (
    "This version of the compiler builds `void` functions without parameters and "
    "`on load` / `on tick` blocks, with commands inside them."
)
_COMMAND_HINT = "A command starts with `/` and has a line to itself."


def parse(file: SourceFile, diagnostics: Diagnostics) -> File:
    """Lex and parse one source file."""
    return _Parser(file, lex(file, diagnostics), diagnostics).file()


class _Parser:
    def __init__(self, file: SourceFile, tokens: Sequence[Token], diagnostics: Diagnostics) -> None:
        self._file = file
        self._tokens = tokens
        self._diagnostics = diagnostics
        self._pos = 0

    # --- tokens --------------------------------------------------------------

    @property
    def _token(self) -> Token:
        return self._tokens[self._pos]

    def _at(self, *kinds: TokenKind) -> bool:
        return self._token.kind in kinds

    def _advance(self) -> Token:
        token = self._token
        if token.kind is not TokenKind.EOF:
            self._pos += 1
        return token

    def _next_after_blank_lines(self) -> Token:
        """The first token after this one that is not a line end."""
        pos = self._pos
        while self._tokens[pos].kind is TokenKind.NEWLINE:
            pos += 1
        return self._tokens[pos]

    def _skip_statement(self) -> None:
        """Skip the rest of a statement that has a mistake in it.

        That is the rest of the line, and any blocks the line opens. A
        closing brace that belongs to the block around the statement is left
        for the caller.
        """
        depth = 0
        while True:
            match self._token.kind:
                case TokenKind.EOF:
                    return
                case TokenKind.LBRACE:
                    depth += 1
                case TokenKind.RBRACE:
                    if depth == 0:
                        return
                    depth -= 1
                case TokenKind.NEWLINE:
                    if depth == 0:
                        self._advance()
                        return
                case _:
                    pass
            self._advance()

    def _unexpected(self, expected: str, hint: str | None = None) -> None:
        """Report the current token as not being what was expected, then skip the statement."""
        token = self._token
        match token.kind:
            case TokenKind.KEYWORD if expected == "":
                message = f"`{token.text}` is not supported yet"
                hint = _SKELETON_HINT
            case TokenKind.NEWLINE | TokenKind.EOF:
                message = f"{expected}, but the line ends here"
            case TokenKind.COMMAND:
                message = f"{expected}, not a command"
            case _:
                message = f"{expected}, not `{token.text}`"
        self._diagnostics.error(message, token.span, hint)
        self._skip_statement()

    # --- declarations --------------------------------------------------------

    def file(self) -> File:
        items: list[FunctionDecl | EntryBlock] = []
        while not self._at(TokenKind.EOF):
            if self._at(TokenKind.NEWLINE):
                self._advance()
                continue
            item = self._top_item()
            if item is not None:
                items.append(item)
        return File(self._file, tuple(items))

    def _top_item(self) -> FunctionDecl | EntryBlock | None:
        token = self._token
        match token:
            case Token(TokenKind.KEYWORD, "void"):
                return self._function()
            case Token(TokenKind.KEYWORD, "on"):
                return self._entry_block()
            case Token(TokenKind.KEYWORD):
                self._unexpected("")
            case Token(TokenKind.RBRACE):
                self._diagnostics.error(
                    "this `}` does not close anything",
                    token.span,
                    "Remove it, or check that the block above it did not end too early.",
                )
                self._advance()
            case Token(TokenKind.COMMAND):
                self._diagnostics.error(
                    "a command must be inside a function or an `on load` / `on tick` block",
                    token.span,
                )
                self._advance()
            case _:
                self._unexpected("expected a function or an `on load` / `on tick` block")
        return None

    def _function(self) -> FunctionDecl | None:
        void = self._advance()
        name = self._token
        if name.kind is TokenKind.KEYWORD:
            self._diagnostics.error(
                f"`{name.text}` is a reserved word and cannot be the name of a function", name.span
            )
            self._skip_statement()
            return None
        if name.kind is not TokenKind.NAME:
            self._unexpected("expected the name of the function after `void`")
            return None
        self._advance()
        if not is_path_name(name.text):
            suggestion = suggest_path_name(name.text)
            self._diagnostics.error(
                f"`{name.text}` cannot be the name of a function",
                name.span,
                "A function name becomes part of a Minecraft function name, "
                f"so it must {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )

        shape = f"A function is written `void {name.text}() {{ ... }}`."
        if not self._at(TokenKind.LPAREN):
            self._unexpected("expected `(` after the name of the function", shape)
            return None
        self._advance()
        if self._at(TokenKind.NAME, TokenKind.KEYWORD):
            self._diagnostics.error(
                "parameters are not supported yet", self._token.span, _SKELETON_HINT
            )
            self._skip_statement()
            return None
        if not self._at(TokenKind.RPAREN):
            self._unexpected("expected `)`", shape)
            return None
        close = self._advance()

        header = void.span.to(close.span)
        body = self._block(f"`void {name.text}()`")
        if body is None:
            return None
        return FunctionDecl(name.text, name.span, body, header)

    def _entry_block(self) -> EntryBlock | None:
        on = self._advance()
        word = self._token
        if word.kind is not TokenKind.NAME or word.text not in ("load", "tick"):
            self._unexpected("expected `load` or `tick` after `on`")
            return None
        self._advance()
        body = self._block(f"`on {word.text}`")
        if body is None:
            return None
        return EntryBlock(EntryKind(word.text), body, on.span.to(word.span))

    # --- blocks and statements -----------------------------------------------

    def _block(self, after: str) -> Block | None:
        """A block. `after` names what it belongs to, for the message when it is missing."""
        if not self._at(TokenKind.LBRACE):
            if self._next_after_blank_lines().kind is TokenKind.LBRACE:
                # The brace is there, on a later line. Say so and carry on from it.
                self._diagnostics.error(
                    f"the `{{` must be on the same line as {after}", self._token.span
                )
                while self._at(TokenKind.NEWLINE):
                    self._advance()
            else:
                self._unexpected(f"expected `{{` after {after}")
                return None
        opening = self._advance()

        statements: list[Statement] = []
        if self._at(TokenKind.RBRACE):  # an empty block written `{ }`
            closing = self._advance()
        else:
            if not self._at(TokenKind.NEWLINE, TokenKind.EOF):
                self._unexpected(
                    "expected a new line after `{`", "Each statement has a line to itself."
                )
            while True:
                if self._at(TokenKind.NEWLINE):
                    self._advance()
                elif self._at(TokenKind.RBRACE):
                    closing = self._advance()
                    break
                elif self._at(TokenKind.EOF):
                    self._diagnostics.error(
                        "this `{` is never closed",
                        opening.span,
                        "Add a `}` on a line of its own where the block ends.",
                    )
                    return Block(tuple(statements), opening.span)
                else:
                    statement = self._statement()
                    if statement is not None:
                        statements.append(statement)

        if self._at(TokenKind.NEWLINE):
            self._advance()
        elif self._at(TokenKind.KEYWORD):
            self._unexpected("")
        elif not self._at(TokenKind.EOF):
            self._unexpected("expected a new line after `}`")
        return Block(tuple(statements), opening.span.to(closing.span))

    def _statement(self) -> Statement | None:
        token = self._token
        if token.kind is TokenKind.COMMAND:
            self._advance()
            return Command(token.text, token.span)
        if token.kind is TokenKind.KEYWORD and token.text == "void":
            self._diagnostics.error(
                "a function cannot be declared inside a block",
                token.span,
                "Check whether a `}` is missing above this line.",
            )
            self._skip_statement()
        elif token.kind is TokenKind.KEYWORD:
            self._unexpected("")
        else:
            self._unexpected("expected a command", _COMMAND_HINT)
        return None
