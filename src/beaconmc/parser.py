"""Turning tokens into a syntax tree.

The grammar is in sections 3 and 4 of `docs/language.md`. This is a
recursive-descent parser: one method for each rule of the grammar.

After a mistake the parser skips to the next statement or closing brace and
carries on, so one build reports every statement that is wrong. A method that
finds a mistake reports it and raises `_ParseError`; the loop that reads statements
catches that and skips the rest of the statement.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NoReturn

from beaconmc.diagnostics import Diagnostics
from beaconmc.lexer import Token, TokenKind, lex
from beaconmc.naming import (
    MODIFIER_WORDS,
    PATH_NAME_RULE,
    TEST_WORDS,
    TYPE_WORDS,
    VALUE_NAME_RULE,
    is_path_name,
    is_value_name,
    reserved_word_use,
    suggest_path_name,
    suggest_value_name,
)
from beaconmc.source import SourceFile, Span
from beaconmc.syntax import (
    Assign,
    Binary,
    Block,
    BoolLiteral,
    Break,
    Call,
    CallStatement,
    Command,
    Context,
    Continue,
    EntityDecl,
    EntityRef,
    EntryBlock,
    EntryKind,
    Expression,
    File,
    For,
    FunctionDecl,
    If,
    Insert,
    IntLiteral,
    Local,
    Move,
    Name,
    Parameter,
    Return,
    Statement,
    Test,
    TopItem,
    Type,
    Unary,
    VariableDecl,
    While,
)

INT_MAX = 2147483647

_ASSIGN_OPERATORS = frozenset({"=", "+=", "-=", "*=", "/=", "%="})
_STATEMENT_WORDS = frozenset({"if", "else", "while", "for", "break", "continue", "return"})

_TOP_HINT = "Statements go inside a function or an `on load` / `on tick` block."
_STATEMENT_HINT = (
    "A command starts with `/`. Other lines set a variable, call a function, "
    "or start a block such as `if (...) {`."
)
_LINE_HINT = "Each statement has a line to itself."
_FOR_HINT = "A `for` header has three parts: `for (int i = 0; i < 10; i += 1)`."
_CONST_MESSAGE = "`const` is not part of this version of Beacon"
_CONST_HINT = "Build-time constants and `const for` are planned for a later version."
_LATER_HINT = "This word is kept for a later version of Beacon."
_BLOCK_HINT = (
    "A block starts with `{` at the end of the line and ends with `}` on a line of its own."
)
_OUTSIDE_HINT = (
    "If it belongs to the function above, check that a `}` does not end that function too early."
)
_PARAMETER_HINT = "A parameter is written with its type first, as in `int speed`."


class _ParseError(Exception):
    """A mistake was reported. Leave the statement it is in."""


def parse(file: SourceFile, diagnostics: Diagnostics) -> File:
    """Lex and parse one source file."""
    return _Parser(file, lex(file, diagnostics), diagnostics).file()


def _reserved_word(token: Token) -> tuple[str, Span] | None:
    """The reserved word a token is, or starts with, and where that word is."""
    match token.kind:
        case TokenKind.KEYWORD:
            return token.text, token.span
        case TokenKind.MOVE | TokenKind.TEST | TokenKind.HEADER:
            # The token is the word and the text for Minecraft that follows it.
            word = token.text.split()[0]
            start = token.span.start
            return word, Span(token.span.file, start, start + len(word))
        case _:
            return None


def _shown(text: str) -> str:
    return text if len(text) <= 40 else text[:37] + "..."


def _error_hint(token: Token, *, inserted: bool) -> str | None:
    """What to say about a piece of text that is not Beacon code.

    `inserted` says that the text is inside the `${...}` of a command.
    """
    if token.kind is not TokenKind.ERROR:
        return None
    text = token.text
    if text[0].isdigit():
        if "." in text:
            return "Beacon has whole numbers only. Decimal numbers are planned for a later version."
        return "A name starts with a letter."
    if text[0] in "&|":
        return "Write `&&` for and, `||` for or."
    if text[0] in "\"'":
        if inserted:
            return (
                "A `${...}` holds a value, such as a variable. Text goes straight in the command."
            )
        return "Text in quotes can only be used inside a command."
    return None


class _Parser:
    def __init__(
        self,
        file: SourceFile,
        tokens: Sequence[Token],
        diagnostics: Diagnostics,
        *,
        inserted: bool = False,
    ) -> None:
        self._file = file
        self._tokens = tokens
        self._diagnostics = diagnostics
        self._pos = 0
        self._inserted = inserted  # the tokens are the inside of a `${...}` in a command
        # What to say when the tokens run out.
        self._ends = "the `${...}` ends here" if inserted else "the line ends here"

    # --- tokens --------------------------------------------------------------

    @property
    def _token(self) -> Token:
        return self._tokens[self._pos]

    def _at(self, *kinds: TokenKind) -> bool:
        return self._token.kind in kinds

    def _at_keyword(self, *words: str) -> bool:
        return self._token.kind is TokenKind.KEYWORD and self._token.text in words

    def _at_operator(self, *operators: str) -> bool:
        return self._token.kind is TokenKind.OPERATOR and self._token.text in operators

    def _peek(self) -> Token:
        """The token after this one."""
        return self._tokens[min(self._pos + 1, len(self._tokens) - 1)]

    def _advance(self) -> Token:
        token = self._token
        if token.kind is not TokenKind.EOF:
            self._pos += 1
        return token

    def _next_after_blank_lines(self) -> Token:
        """The first token from here on that is not a line end."""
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

    # --- reporting -----------------------------------------------------------

    def _report_unexpected(self, expected: str, hint: str | None = None) -> None:
        """Report the current token as not being what was expected."""
        token = self._token
        match token.kind:
            case TokenKind.NEWLINE | TokenKind.EOF:
                message = f"{expected}, but {self._ends}"
            case _:
                message = f"{expected}, not `{_shown(token.text)}`"
        found = _error_hint(token, inserted=self._inserted)
        self._diagnostics.error(message, token.span, found or hint)

    def _fail(self, expected: str, hint: str | None = None) -> NoReturn:
        self._report_unexpected(expected, hint)
        raise _ParseError

    def _error(self, message: str, span: Span, hint: str | None = None) -> NoReturn:
        self._diagnostics.error(message, span, hint)
        raise _ParseError

    def _name(self, what: str, after: str | None = None, hint: str | None = None) -> Token:
        """Read the name of something that is being declared.

        `hint` shows how the declaration is written, for when the name is missing.
        """
        token = self._token
        if token.kind is TokenKind.NAME:
            return self._advance()
        reserved = _reserved_word(token)
        if reserved is not None:
            word, span = reserved
            self._error(
                f"`{word}` is a reserved word and cannot be the name of {what}",
                span,
                f"{reserved_word_use(word)} Choose another name.",
            )
        self._fail(f"expected the name of {what}" + (f" after {after}" if after else ""), hint)

    def _check_value_name(self, name: Token, what: str) -> None:
        if not is_value_name(name.text):
            suggestion = suggest_value_name(name.text)
            self._diagnostics.error(
                f"`{name.text}` cannot be the name of {what}",
                name.span,
                f"A name must {VALUE_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )

    def _end_statement(self) -> None:
        """A statement is over, so its line must be too."""
        if self._at(TokenKind.NEWLINE):
            self._advance()
        elif not self._at(TokenKind.EOF):
            self._report_unexpected("expected the end of the line", _LINE_HINT)
            self._skip_statement()

    def _end_block(self) -> None:
        """A closing brace was read, so its line must be over."""
        if self._at(TokenKind.NEWLINE):
            self._advance()
        elif not self._at(TokenKind.EOF):
            self._report_unexpected("expected a new line after `}`", _LINE_HINT)
            self._skip_statement()

    # --- declarations --------------------------------------------------------

    def file(self) -> File:
        items: list[TopItem] = []
        while not self._at(TokenKind.EOF):
            if self._at(TokenKind.NEWLINE):
                self._advance()
                continue
            try:
                item = self._top_item()
            except _ParseError:
                self._skip_statement()
                continue
            if item is not None:
                items.append(item)
        return File(self._file, tuple(items))

    def _top_item(self) -> TopItem | None:
        token = self._token
        match token:
            case Token(TokenKind.KEYWORD, "void" | "int" | "bool"):
                return self._function_or_variable()
            case Token(TokenKind.KEYWORD, "entity"):
                return self._entity_value()
            case Token(TokenKind.KEYWORD, "on"):
                return self._entry_block()
            case Token(TokenKind.KEYWORD, "const"):
                self._error(_CONST_MESSAGE, token.span, _CONST_HINT)
            case Token(TokenKind.KEYWORD, "recursive" | "import"):
                self._error(f"`{token.text}` cannot be used yet", token.span, _LATER_HINT)
            case Token(TokenKind.KEYWORD, word) if word in _STATEMENT_WORDS | MODIFIER_WORDS:
                self._error(
                    f"`{word}` must be inside a function or an `on load` / `on tick` block",
                    token.span,
                    _OUTSIDE_HINT,
                )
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
                    "To run it when the pack loads, put it inside an `on load { ... }` block. "
                    + _OUTSIDE_HINT,
                )
                self._advance()
            case _:
                self._fail(
                    "expected a function, a variable or an `on load` / `on tick` block", _TOP_HINT
                )
        return None

    def _function_or_variable(self) -> FunctionDecl | VariableDecl:
        first = self._advance()
        type_ = None if first.text == "void" else Type(first.text)
        if type_ is None or self._peek().kind is TokenKind.LPAREN:
            name = self._name(
                "a function",
                f"`{first.text}`",
                f"A function is written `{first.text} name() {{ ... }}`.",
            )
            return self._function(first, type_, name)
        name = self._name(
            "a variable", f"`{first.text}`", f"A variable is written `{first.text} name = ...`."
        )
        return self._variable(first, type_, name)

    def _function(self, first: Token, return_type: Type | None, name: Token) -> FunctionDecl:
        if not is_path_name(name.text):
            suggestion = suggest_path_name(name.text)
            self._diagnostics.error(
                f"`{name.text}` cannot be the name of a function",
                name.span,
                "A function name becomes part of a Minecraft function name, "
                f"so it must {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )

        shape = f"A function is written `{first.text} {name.text}() {{ ... }}`."
        if not self._at(TokenKind.LPAREN):
            self._fail("expected `(` after the name of the function", shape)
        self._advance()
        parameters: list[Parameter] = []
        if not self._at(TokenKind.RPAREN):
            while True:
                parameters.append(self._parameter())
                if not self._at(TokenKind.COMMA):
                    break
                self._advance()
        if not self._at(TokenKind.RPAREN):
            self._fail(
                "expected `,` or `)` after the parameter",
                "Parameters are separated by commas, as in `int a, int b`.",
            )
        close = self._advance()

        written = ", ".join(f"{item.type.value} {item.name}" for item in parameters)
        body = self._block(f"`{first.text} {name.text}({written})`")
        self._end_block()
        return FunctionDecl(
            return_type, name.text, name.span, tuple(parameters), body, first.span.to(close.span)
        )

    def _parameter(self) -> Parameter:
        token = self._token
        if not self._at_keyword(*TYPE_WORDS):
            if token.kind is TokenKind.NAME:
                self._fail("expected the type of the parameter, `int` or `bool`", _PARAMETER_HINT)
            self._fail("expected a parameter, or `)`", _PARAMETER_HINT)
        self._advance()
        name = self._name("a parameter", hint=_PARAMETER_HINT)
        self._check_value_name(name, "a parameter")
        return Parameter(Type(token.text), name.text, name.span)

    def _variable(self, first: Token, type_: Type, name: Token) -> VariableDecl:
        self._check_value_name(name, "a variable")
        value: IntLiteral | BoolLiteral | None = None
        if self._at_operator("="):
            self._advance()
            written = self._expression()
            if not isinstance(written, IntLiteral | BoolLiteral):
                self._error(
                    "the starting value of a top-level variable must be a plain number, "
                    "`true` or `false`",
                    written.span,
                    "To start from a calculation, set the variable in an `on load` block.",
                )
            value = written
        self._end_statement()
        return VariableDecl(type_, name.text, name.span, value, first.span.to(name.span))

    def _entity_value(self) -> EntityDecl:
        first = self._advance()
        token = self._token
        if not self._at_keyword(*TYPE_WORDS):
            self._fail(
                "expected `int` or `bool` after `entity`",
                "A per-entity value is written `entity int cooldown`.",
            )
        self._advance()
        name = self._name(
            "a per-entity value", hint="A per-entity value is written `entity int cooldown`."
        )
        self._check_value_name(name, "a per-entity value")

        criterion: str | None = None
        if self._at_keyword("tracks"):
            self._advance()
            if not self._at(TokenKind.CRITERION):
                self._fail(
                    "expected a scoreboard criterion after `tracks`",
                    "For example: `tracks deathCount` or "
                    "`tracks minecraft.killed:minecraft.zombie`.",
                )
            criterion = self._advance().text
        elif self._at_operator("="):
            self._error(
                "a per-entity value cannot have a starting value",
                self._token.span,
                "It reads as 0 for every entity until something is stored. "
                "To give it a value, set it in a function, as in `@a.lives = 3`.",
            )
        self._end_statement()
        return EntityDecl(
            Type(token.text), name.text, name.span, criterion, first.span.to(name.span)
        )

    def _entry_block(self) -> EntryBlock:
        on = self._advance()
        word = self._token
        if word.kind is not TokenKind.NAME or word.text not in ("load", "tick"):
            self._fail(
                "expected `load` or `tick` after `on`",
                "`on load { ... }` runs when the pack loads, and `on tick { ... }` runs every "
                "game tick.",
            )
        self._advance()
        body = self._block(f"`on {word.text}`")
        self._end_block()
        return EntryBlock(EntryKind(word.text), body, on.span.to(word.span))

    # --- blocks and statements -----------------------------------------------

    def _block(self, after: str) -> Block:
        """A block, up to and including its closing brace.

        `after` names what the block belongs to, for the message when it is missing.
        """
        if not self._at(TokenKind.LBRACE):
            if self._next_after_blank_lines().kind is TokenKind.LBRACE and self._at(
                TokenKind.NEWLINE
            ):
                # The brace is there, on a later line. Say so and carry on from it.
                self._diagnostics.error(
                    f"the `{{` must be on the same line as {after}",
                    self._token.span,
                    f"Move it up to the end of that line, as in {after[:-1]} {{`.",
                )
                while self._at(TokenKind.NEWLINE):
                    self._advance()
            else:
                self._fail(f"expected `{{` after {after}", _BLOCK_HINT)
        opening = self._advance()

        if self._at(TokenKind.RBRACE):  # an empty block written `{ }`
            return Block((), opening.span.to(self._advance().span))
        if not self._at(TokenKind.NEWLINE, TokenKind.EOF):
            self._report_unexpected("expected a new line after `{`", _LINE_HINT)
            self._skip_statement()

        statements: list[Statement] = []
        while True:
            if self._at(TokenKind.NEWLINE):
                self._advance()
            elif self._at(TokenKind.RBRACE):
                closing = self._advance()
                return Block(tuple(statements), opening.span.to(closing.span))
            elif self._at(TokenKind.EOF):
                self._diagnostics.error(
                    "this `{` is never closed",
                    opening.span,
                    "Add a `}` on a line of its own where the block ends.",
                )
                return Block(tuple(statements), opening.span)
            else:
                try:
                    statements.append(self._statement())
                except _ParseError:
                    self._skip_statement()

    def _statement(self) -> Statement:
        token = self._token
        match token.kind:
            case TokenKind.COMMAND:
                self._advance()
                return self._command(token)
            case TokenKind.HEADER:
                return self._context()
            case TokenKind.NAME:
                target = self._name_expression()
                if self._at(TokenKind.LPAREN):
                    call = self._call(target)
                    self._end_statement()
                    return CallStatement(call, call.span)
                statement = self._assignment(target)
                self._end_statement()
                return statement
            case TokenKind.SELECTOR:
                statement = self._assignment(self._entity_ref())
                self._end_statement()
                return statement
            case TokenKind.KEYWORD:
                return self._keyword_statement(token)
            case _:
                self._fail("expected a statement", _STATEMENT_HINT)

    def _keyword_statement(self, token: Token) -> Statement:
        match token.text:
            case "int" | "bool":
                local = self._local()
                self._end_statement()
                return local
            case "if":
                return self._if()
            case "while":
                return self._while()
            case "for":
                return self._for()
            case "break":
                self._advance()
                self._end_statement()
                return Break(token.span)
            case "continue":
                self._advance()
                self._end_statement()
                return Continue(token.span)
            case "return":
                self._advance()
                value = None if self._at(TokenKind.NEWLINE, TokenKind.EOF) else self._expression()
                self._end_statement()
                return Return(value, token.span)
            case "void":
                self._error(
                    "a function cannot be declared inside a block",
                    token.span,
                    "Check whether a `}` is missing above this line.",
                )
            case "else":
                self._error(
                    "this `else` does not follow an `if`",
                    token.span,
                    "An `else` goes on the same line as the `}` that ends the `if` block, "
                    "as in `} else {`.",
                )
            case "entity":
                self._error(
                    "a per-entity value must be declared outside functions and blocks",
                    token.span,
                    "Move this line to the top level of the file.",
                )
            case "const":
                self._error(_CONST_MESSAGE, token.span, _CONST_HINT)
            case "recursive" | "import":
                self._error(f"`{token.text}` cannot be used yet", token.span, _LATER_HINT)
            case _:
                # `on load {` in a block is not here: at the start of a line
                # in a block the lexer reads `on` as the header of a context block.
                self._fail("expected a statement", _STATEMENT_HINT)

    def _command(self, token: Token) -> Command:
        parts: list[str | Insert] = []
        failed = False
        for part in token.parts:
            if isinstance(part, str):
                parts.append(part)
                continue
            inside = _Parser(self._file, part.tokens, self._diagnostics, inserted=True)
            try:
                parts.append(Insert(inside.insertion(), part.span))
            except _ParseError:
                failed = True
        if failed:
            raise _ParseError

        inserts = any(isinstance(part, Insert) for part in parts)
        if inserts and any(isinstance(part, str) and "$(" in part for part in parts):
            self._error(
                "a command that inserts a value with `${...}` cannot also contain `$(`",
                token.span,
                "Minecraft would try to fill in the `$(...)` as well, and the command would "
                "fail. Remove it, or put that part in a command of its own.",
            )
        return Command(token.text, token.span, tuple(parts))

    def insertion(self) -> Expression:
        """The expression inside a `${...}`, which is all the tokens there are."""
        if self._at(TokenKind.EOF):
            self._fail("expected a value inside `${...}`", "For example: `${steps}`.")
        value = self._expression()
        if not self._at(TokenKind.EOF):
            self._fail(
                "expected `}` after the value",
                "A `${...}` holds one value, such as `${steps}` or `${steps + 1}`.",
            )
        return value

    def _local(self) -> Local:
        first = self._advance()
        start = "0" if first.text == "int" else "false"
        name = self._name(
            "a variable", f"`{first.text}`", f"A variable is written `{first.text} name = {start}`."
        )
        if self._at(TokenKind.LPAREN):
            self._error(
                "a function cannot be declared inside a block",
                first.span,
                "Check whether a `}` is missing above this line.",
            )
        self._check_value_name(name, "a variable")
        if not self._at_operator("="):
            if self._at(TokenKind.NEWLINE, TokenKind.EOF, TokenKind.SEMICOLON):
                self._error(
                    "a variable inside a function needs a starting value",
                    name.span,
                    f"For example: `{first.text} {name.text} = {start}`.",
                )
            self._fail(
                "expected `=` after the name of the variable",
                f"The starting value follows a `=`, as in `{first.text} {name.text} = {start}`.",
            )
        self._advance()
        value = self._expression()
        return Local(Type(first.text), name.text, name.span, value, first.span.to(value.span))

    def _assignment(self, target: Name | EntityRef) -> Assign:
        token = self._token
        if token.kind is TokenKind.OPERATOR and token.text in _ASSIGN_OPERATORS:
            self._advance()
            value = self._expression()
            return Assign(target, token.text, value, target.span.to(value.span))

        written = (
            target.dotted if isinstance(target, Name) else f"{target.selector}.{target.dotted}"
        )
        following = self._peek()
        if (
            self._at_operator("+", "-")
            and following.kind is TokenKind.OPERATOR
            and following.text == token.text
            and following.span.start == token.span.end
        ):
            self._error(
                f"Beacon has no `{token.text}{token.text}`",
                token.span.to(following.span),
                f"Write `{written} {token.text}= 1`.",
            )
        if self._at_operator("=="):
            self._fail(
                f"expected `=` after `{written}`",
                "A single `=` stores a value. `==` compares two values.",
            )
        if isinstance(target, EntityRef):
            self._fail(
                f"expected `=` after `{written}`",
                "A line that starts with a per-entity value stores something in it, "
                "as in `@s.cooldown = 100`.",
            )
        self._fail(
            f"expected `=` or `(` after `{written}`",
            f"To store a value write `{written} = ...`, and to call a function write "
            f"`{written}()`. A command starts with `/`.",
        )

    def _if(self) -> If:
        first = self._advance()
        condition, close = self._condition("if")
        then = self._block("`if (...)`")

        if not self._at_keyword("else"):
            late = self._next_after_blank_lines()
            if (
                self._at(TokenKind.NEWLINE)
                and late.kind is TokenKind.KEYWORD
                and late.text == "else"
            ):
                self._diagnostics.error(
                    "`else` must be on the same line as the `}` before it",
                    late.span,
                    "Write `} else {`.",
                )
                while self._at(TokenKind.NEWLINE):
                    self._advance()
            else:
                self._end_block()
                return If(condition, then, None, first.span.to(close.span), None)

        word = self._advance()
        otherwise: Block | If
        if self._at_keyword("if"):
            otherwise = self._if()
        else:
            otherwise = self._block("`else`")
            self._end_block()
        return If(condition, then, otherwise, first.span.to(close.span), word.span)

    def _condition(self, word: str) -> tuple[Expression, Token]:
        """`( expression )` after `if`. The second result is the closing parenthesis."""
        if not self._at(TokenKind.LPAREN):
            self._fail(
                f"expected `(` after `{word}`",
                f"The condition goes in parentheses, as in `{word} (steps < 10) {{`.",
            )
        self._advance()
        condition = self._expression()
        if not self._at(TokenKind.RPAREN):
            self._fail(
                "expected `)` after the condition",
                f"The condition ends with `)`, as in `{word} (steps < 10) {{`.",
            )
        return condition, self._advance()

    def _while(self) -> While:
        first = self._advance()
        if not self._at(TokenKind.LPAREN):
            self._fail(
                "expected `(` after `while`",
                "The condition goes in parentheses, as in `while (steps < 10) {`.",
            )
        self._advance()
        condition = self._expression()
        change: tuple[Assign | Move, ...] = ()
        if self._at(TokenKind.SEMICOLON):
            self._advance()
            change = self._change()
        if not self._at(TokenKind.RPAREN):
            self._fail(
                "expected `)` at the end of the `while` header",
                "The header ends with `)`, as in `while (steps < 10) {`.",
            )
        close = self._advance()
        body = self._block("`while (...)`")
        self._end_block()
        return While(condition, change, body, first.span.to(close.span))

    def _for(self) -> For:
        first = self._advance()
        if not self._at(TokenKind.LPAREN):
            self._fail("expected `(` after `for`", _FOR_HINT)
        self._advance()

        start: Local | Assign
        if self._at_keyword(*TYPE_WORDS):
            start = self._local()
        elif self._at(TokenKind.NAME):
            start = self._assignment(self._name_expression())
        elif self._at(TokenKind.SELECTOR):
            start = self._assignment(self._entity_ref())
        else:
            self._fail("expected where the loop starts, such as `int i = 0`", _FOR_HINT)
        if not self._at(TokenKind.SEMICOLON):
            self._fail("expected `;` after the first part of the `for` header", _FOR_HINT)
        self._advance()
        condition = self._expression()
        if not self._at(TokenKind.SEMICOLON):
            self._fail("expected `;` after the condition of the `for` header", _FOR_HINT)
        self._advance()
        change = self._change()
        if not self._at(TokenKind.RPAREN):
            self._fail("expected `)` at the end of the `for` header", _FOR_HINT)
        close = self._advance()
        body = self._block("`for (...)`")
        self._end_block()
        return For(start, condition, change, body, first.span.to(close.span))

    def _change(self) -> tuple[Assign | Move, ...]:
        """The last part of a loop header: assignments and moves, separated by commas."""
        hint = "The last part of a loop header sets variables or moves, as in `i += 1` or "
        hint += "`positioned ^ ^ ^0.1`."
        items: list[Assign | Move] = []
        while True:
            token = self._token
            if token.kind is TokenKind.MOVE:
                self._advance()
                self._check_has_arguments(token)
                items.append(Move(token.text, token.span))
            elif token.kind is TokenKind.NAME:
                target = self._name_expression()
                if self._at(TokenKind.LPAREN):
                    self._error("a call cannot be part of a loop header", target.span, hint)
                items.append(self._assignment(target))
            elif token.kind is TokenKind.SELECTOR:
                items.append(self._assignment(self._entity_ref()))
            else:
                self._fail("expected what changes before the loop repeats", hint)
            if not self._at(TokenKind.COMMA):
                return tuple(items)
            self._advance()

    def _check_has_arguments(self, token: Token) -> None:
        """A header, a move or a test is more than its first word."""
        words = token.text.split()
        if len(words) < 2:
            self._error(
                f"`{words[0]}` needs something after it",
                token.span,
                f"Write what would follow `{words[0]}` in a Minecraft `/execute` command.",
            )

    def _context(self) -> Context:
        header = self._advance()
        self._check_has_arguments(header)
        words = header.text.split()
        if words[0] == "on" and words[1:] in (["load"], ["tick"]):
            self._error(
                f"an `{header.text}` block must be outside functions and blocks",
                header.span,
                "Check whether a `}` is missing above this line.",
            )
        body = self._block(f"`{_shown(header.text)}`")
        self._end_block()
        return Context(header.text, body, header.span)

    # --- expressions ---------------------------------------------------------

    def _expression(self) -> Expression:
        return self._binary(0)

    # Operators that join two values, lowest precedence first. The levels marked
    # `False` do not chain: `a < b < c` is a mistake.
    _LEVELS: tuple[tuple[frozenset[str], bool], ...] = (
        (frozenset({"||"}), True),
        (frozenset({"&&"}), True),
        (frozenset({"==", "!="}), False),
        (frozenset({"<", "<=", ">", ">="}), False),
        (frozenset({"+", "-"}), True),
        (frozenset({"*", "/", "%"}), True),
    )

    def _binary(self, level: int) -> Expression:
        if level == len(self._LEVELS):
            return self._unary()
        operators, chains = self._LEVELS[level]
        left = self._binary(level + 1)
        while self._at_operator(*operators):
            operator = self._advance()
            right = self._binary(level + 1)
            left = Binary(operator.text, left, right, operator.span, left.span.to(right.span))
            if not chains:
                if self._at_operator(*operators):
                    self._error(
                        "comparisons cannot be chained",
                        self._token.span,
                        "Join two comparisons with `&&`, as in `a < b && b < c`.",
                    )
                break
        return left

    def _unary(self) -> Expression:
        token = self._token
        if self._at_operator("!"):
            self._advance()
            operand = self._unary()
            return Unary("!", operand, token.span.to(operand.span))
        if self._at_operator("-"):
            self._advance()
            if self._at(TokenKind.NUMBER):
                number = self._advance()
                return self._number(number, negative=True, span=token.span.to(number.span))
            operand = self._unary()
            return Unary("-", operand, token.span.to(operand.span))
        return self._primary()

    def _number(self, token: Token, *, negative: bool, span: Span) -> IntLiteral:
        value = int(token.text)
        if value > (INT_MAX + 1 if negative else INT_MAX):
            self._error(
                "this number is too big for an `int`",
                span,
                "An `int` holds whole numbers from -2147483648 to 2147483647.",
            )
        return IntLiteral(-value if negative else value, span)

    def _primary(self) -> Expression:
        token = self._token
        match token.kind:
            case TokenKind.NUMBER:
                self._advance()
                return self._number(token, negative=False, span=token.span)
            case TokenKind.NAME:
                name = self._name_expression()
                return self._call(name) if self._at(TokenKind.LPAREN) else name
            case TokenKind.SELECTOR:
                return self._entity_ref()
            case TokenKind.LPAREN:
                self._advance()
                inside = self._expression()
                if not self._at(TokenKind.RPAREN):
                    self._fail("expected `)`")
                self._advance()
                return inside
            case TokenKind.TEST:
                self._advance()
                self._check_has_arguments(token)
                return Test(token.text, token.span)
            case TokenKind.MOVE:
                word = token.text.split()[0]
                self._error(
                    f"`{word}` cannot be used as a value",
                    token.span,
                    "It is a reserved word. Inside parentheses it starts a move, which belongs "
                    "in the last part of a loop header.",
                )
            case TokenKind.KEYWORD if token.text in ("true", "false"):
                self._advance()
                return BoolLiteral(token.text == "true", token.span)
            case TokenKind.KEYWORD if token.text in TEST_WORDS:
                self._error(
                    "a Minecraft test must be inside parentheses",
                    token.span,
                    "For example: `bool near = (entity @e[type=zombie,distance=..5])`.",
                )
            case TokenKind.KEYWORD:
                self._error(
                    f"`{token.text}` is a reserved word and cannot be used as a value",
                    token.span,
                    reserved_word_use(token.text),
                )
            case _:
                self._fail("expected a value")

    def _name_expression(self) -> Name:
        """A name, or a path such as `game.round.number`."""
        first = self._advance()
        parts = [first.text]
        span = first.span
        while self._at(TokenKind.DOT):
            self._advance()
            part = self._path_part()
            parts.append(part.text)
            span = span.to(part.span)
        return Name(tuple(parts), span)

    def _path_part(self) -> Token:
        """The name after a `.`."""
        token = self._token
        if token.kind is TokenKind.NAME:
            return self._advance()
        reserved = _reserved_word(token)
        if reserved is not None:
            word, span = reserved
            self._error(
                f"`{word}` is a reserved word and cannot be part of a path",
                span,
                reserved_word_use(word),
            )
        self._fail(
            "expected a name after `.`",
            "A path is names joined by dots, as in `game.round.number`.",
        )

    def _entity_ref(self) -> EntityRef:
        selector = self._advance()
        if selector.reported:
            raise _ParseError
        if not self._at(TokenKind.DOT):
            self._fail(
                f"expected `.` and the name of a per-entity value after `{selector.text}`",
                "For example: `@s.cooldown`. A command starts with `/`.",
            )
        self._advance()
        first = self._path_part()
        parts = [first.text]
        span = selector.span.to(first.span)
        while self._at(TokenKind.DOT):
            self._advance()
            part = self._path_part()
            parts.append(part.text)
            span = span.to(part.span)
        return EntityRef(selector.text, selector.span, tuple(parts), span)

    def _call(self, name: Name) -> Call:
        self._advance()  # the opening parenthesis
        arguments: list[Expression] = []
        if not self._at(TokenKind.RPAREN):
            while True:
                arguments.append(self._expression())
                if not self._at(TokenKind.COMMA):
                    break
                self._advance()
        if not self._at(TokenKind.RPAREN):
            self._fail(
                "expected `,` or `)` after the argument",
                "Arguments are separated by commas, as in `add(1, 2)`.",
            )
        close = self._advance()
        return Call(name.parts, name.span, tuple(arguments), name.span.to(close.span))
