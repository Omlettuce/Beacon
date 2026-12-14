"""Turning tokens into a syntax tree.

The grammar is in sections 3 and 4 of `docs/language.md`. This is a
recursive-descent parser: one method for each rule of the grammar.

After a mistake the parser skips to the next statement or closing brace and
carries on, so one build reports every statement that is wrong. A method that
finds a mistake reports it and raises `_ParseError`; the loop that reads statements
catches that and skips the rest of the statement.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import NoReturn

from beaconmc import floats
from beaconmc.diagnostics import Diagnostics
from beaconmc.lexer import Token, TokenKind, lex
from beaconmc.naming import (
    MODIFIER_WORDS,
    PATH_NAME_RULE,
    POWER_EVENTS,
    TEST_WORDS,
    TYPE_WORDS,
    VALUE_NAME_RULE,
    is_folder_name,
    is_path_name,
    is_value_name,
    listed,
    reserved_word_use,
    suggest_path_name,
    suggest_value_name,
)
from beaconmc.source import SourceFile, Span
from beaconmc.syntax import (
    ActionLine,
    Assign,
    Binary,
    Block,
    BoolLiteral,
    Break,
    Call,
    CallStatement,
    Command,
    ConstantDecl,
    ConstFor,
    ConstIf,
    Context,
    Continue,
    EntityDecl,
    EntityRef,
    EntryBlock,
    EntryKind,
    EventBlock,
    Expression,
    File,
    FloatLiteral,
    For,
    FunctionDecl,
    HasTest,
    If,
    ImportDecl,
    Insert,
    IntLiteral,
    JsonDecl,
    JsonPart,
    LayerDecl,
    Local,
    Move,
    Name,
    OriginDecl,
    Parameter,
    PowerDecl,
    PowerItem,
    Resource,
    ResourceDecl,
    Return,
    Setting,
    Statement,
    StringLiteral,
    Test,
    ToggleDecl,
    TopItem,
    TrackedData,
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
_CONST_FOR_HINT = "A `const for` header has three parts: `const for (int i = 0; i < 4; i += 1)`."
_CONSTANT_HINT = "A constant is written `const int SEGMENTS = 6`."
_TEXT_HINT = (
    "Text exists only while the pack is built, so only a constant can hold it, "
    'as in `const string TAG = "tail"`.'
)
_EXAMPLE_VALUES = {
    "int": "0",
    "float": "0.0",
    "bool": "false",
    "string": '"tail"',
    "vec3": "vec3(0.0, 0.0, 0.0)",
}
_LATER_HINT = "This word is kept for a later version of Beacon."
_JSON_HINT = (
    "A JSON file is written `json predicate is_sneaking { ... }`: the datapack folder "
    "it goes in, the name of the file, then the file itself from `{` to `}`."
)
_IMPORT_HINT = (
    "An `import` names a file by its path from `src/`: `import game.players` is "
    "`src/game/players.bcon`, and lets this file write `players.` for `game.players.`."
)
_IMPORT_AS_HINT = (
    "The name this file uses for the other file comes after `as`: `import game.players as p`."
)
_BLOCK_HINT = (
    "A block starts with `{` at the end of the line and ends with `}` on a line of its own."
)
_OUTSIDE_HINT = (
    "If it belongs to the function above, check that a `}` does not end that function too early."
)
_PARAMETER_HINT = "A parameter is written with its type first, as in `int speed`."
_POWER_HINT = (
    "A power is written `power smoke {`, then its settings and its `on` blocks, each on a "
    "line of its own, then `}`."
)
_EVENT_HINT = (
    f"The events are {listed(POWER_EVENTS)}. `on tick every 20 {{ ... }}` runs every 20 ticks."
)
_COOLDOWN_EVENTS = tuple(event for event, takes in POWER_EVENTS.items() if "cooldown" in takes)
_MORE_FIELDS_HINT = (
    "Here `json { ... }` holds the fields of the file that have no line of their own, "
    'such as `json { "unchoosable": true }`. Only a power has sub-powers with names.'
)
_RESOURCE_HINT = (
    "A resource is written `resource mana 0..100`: its name, its lowest and highest values, "
    "then `= 100` for the value it starts at and `shown` for a bar on the screen, which can "
    "be left out."
)
_TOGGLE_HINT = (
    "A toggle is written `toggle flying key primary`: its name and the key that flips it, "
    "`primary` or `secondary`, then `default true` to start it on, which can be left out."
)
_SUB_POWER_HINT = (
    "A sub-power is written `json eyes { ... }`: its name, then its JSON from `{` to `}`, "
    'with its `"type"`.'
)
_BOOL_HINT = "To turn a number into a yes or no, compare it, as in `x != 0`."
_ROUND_HINT = (
    "To make an `int` of a `float`, say how to round it: `floor(x)` rounds down, `round(x)` "
    "goes to the nearest whole number and `ceil(x)` rounds up."
)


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


def _a_type(word: str) -> str:
    """A type with its article: "an `int`", "a `bool`"."""
    return f"{'an' if word == 'int' else 'a'} `{word}`"


def _error_hint(token: Token, *, inserted: bool) -> str | None:
    """What to say about a piece of text that is not Beacon code.

    `inserted` says that the text is inside the `${...}` of a command.
    """
    if token.kind is not TokenKind.ERROR:
        return None
    text = token.text
    if text[0].isdigit():
        if "." in text:
            return (
                "A number with a decimal point is digits, one point and digits again, "
                "as in `0.5`. Nothing follows it."
            )
        return "A name starts with a letter."
    if text[0] in "&|":
        return "Write `&&` for and, `||` for or."
    if text[0] == "'":
        return 'Text is written in double quotes, as in `"tail"`.'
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
        # Whether `..` ends the expression being read: the lowest value of a resource.
        self._before_range = False

    # --- tokens --------------------------------------------------------------

    @property
    def _token(self) -> Token:
        return self._tokens[self._pos]

    def _at(self, *kinds: TokenKind) -> bool:
        return self._token.kind in kinds

    def _at_word(self, word: str) -> bool:
        """Whether the next token is a name that is this word, which means something
        here although it is not reserved."""
        return self._token.kind is TokenKind.NAME and self._token.text == word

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
        found = _error_hint(token, inserted=self._inserted) or self._half_a_number()
        self._diagnostics.error(message, token.span, found or hint)

    def _half_a_number(self) -> str | None:
        """What to say about a point with digits on one side only: `.5` or `5.`."""
        token = self._token
        if token.kind is not TokenKind.DOT:
            return None
        before = self._tokens[self._pos - 1] if self._pos > 0 else None
        after = self._peek()
        if after.kind is TokenKind.NUMBER and after.span.start == token.span.end:
            wrong, right = f".{after.text}", f"0.{after.text}"
        elif (
            before is not None
            and before.kind is TokenKind.NUMBER
            and before.span.end == token.span.start
            and "." not in before.text
        ):
            wrong, right = f"{before.text}.", f"{before.text}.0"
        else:
            return None
        return (
            "A number with a decimal point has a digit on both sides of the point: "
            f"write `{right}`, not `{wrong}`."
        )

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

    def _json_file(self) -> JsonDecl:
        """`json`, a folder, a name, and the text of the file."""
        keyword = self._advance()
        words: list[Token] = []
        while self._at(TokenKind.RESOURCE):
            words.append(self._advance())
        if not words:
            if self._at(TokenKind.JSON_TEXT):
                span = self._token.span
                self._error(
                    f"expected the folder of the JSON file after `json`, "
                    f"not `{self._token.text[0]}`",
                    Span(span.file, span.start, span.start + 1),
                    _JSON_HINT,
                )
            self._fail("expected the folder of the JSON file after `json`", _JSON_HINT)
        if len(words) == 1:
            self._error(
                f"`json` needs a folder and then a name, and only `{_shown(words[0].text)}` "
                "is here",
                words[0].span,
                _JSON_HINT,
            )
        if len(words) > 2:
            self._error(
                f"expected `{{` after the name `{_shown(words[1].text)}`, "
                f"not `{_shown(words[2].text)}`",
                words[2].span,
                "The name of the file is one word. A folder inside a folder is written "
                "with a slash, as in `tags/block`.",
            )
        folder, name = words
        if not self._at(TokenKind.JSON_TEXT):
            self._fail(
                "expected `{` after the name of the JSON file",
                f"The file starts on the same line: `json {folder.text} {name.text} {{`.",
            )
        body = self._advance()

        if not is_folder_name(folder.text):
            self._diagnostics.error(
                f"`{_shown(folder.text)}` cannot be the folder of a JSON file",
                folder.span,
                "A folder is written as a datapack names it, in small letters: `predicate`, "
                "`loot_table`, `tags/block`. It can hold `a-z`, `0-9`, `_`, `-`, `.` and `/`.",
            )
        if not is_path_name(name.text):
            suggestion = suggest_path_name(name.text)
            self._diagnostics.error(
                f"`{_shown(name.text)}` cannot be the name of a JSON file",
                name.span,
                f"The name becomes part of the file's name in the pack, so it must "
                f"{PATH_NAME_RULE}." + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )
        if body.reported:
            raise _ParseError
        if body.text.startswith("["):
            self._error(
                "a JSON file written with `json` starts with `{`",
                Span(body.span.file, body.span.start, body.span.start + 1),
                "A file that is a list at the top cannot be written this way yet. Put it in "
                "the project's `data/` folder, which is copied into the pack as it is.",
            )
        return JsonDecl(
            folder.text,
            folder.span,
            name.text,
            name.span,
            self._parts(body),
            body.span,
            keyword.span.to(name.span),
        )

    def _parts(self, token: Token) -> tuple[str | Insert, ...]:
        """The plain text and the `${...}` parts of a token that holds both."""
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
        return tuple(parts)

    def _import(self) -> ImportDecl:
        """`import game.players`, with `as p` after it or not."""
        keyword = self._advance()
        if not self._at(TokenKind.NAME):
            reserved = _reserved_word(self._token)
            if reserved is not None:
                word, span = reserved
                self._error(
                    f"`{word}` is a reserved word and cannot be part of a path",
                    span,
                    reserved_word_use(word),
                )
            self._fail("expected the path of a file after `import`", _IMPORT_HINT)
        parts = [self._advance()]
        while self._at(TokenKind.DOT):
            self._advance()
            parts.append(self._path_part())
        path_span = parts[0].span.to(parts[-1].span)
        name = parts[-1]
        renamed = self._at_keyword("as")
        if renamed:
            self._advance()
            name = self._name("the imported file", "`as`", _IMPORT_AS_HINT)
        return ImportDecl(
            tuple(part.text for part in parts),
            path_span,
            name.text,
            name.span,
            renamed,
            keyword.span.to(name.span),
        )

    def _top_item(self) -> TopItem | None:
        token = self._token
        match token:
            case Token(TokenKind.KEYWORD, word) if word == "void" or word in TYPE_WORDS:
                return self._function_or_variable()
            case Token(TokenKind.KEYWORD, "entity"):
                return self._entity_value()
            case Token(TokenKind.KEYWORD, "on"):
                return self._entry_block()
            case Token(TokenKind.KEYWORD, "const"):
                following = self._peek()
                if following.kind is TokenKind.KEYWORD and following.text in ("for", "if"):
                    self._error(
                        f"`const {following.text}` must be inside a function or an "
                        "`on load` / `on tick` block",
                        token.span.to(following.span),
                        _OUTSIDE_HINT,
                    )
                constant = self._constant()
                self._end_statement()
                return constant
            case Token(TokenKind.KEYWORD, "import"):
                found = self._import()
                self._end_statement()
                return found
            case Token(TokenKind.JSON):
                file = self._json_file()
                self._end_statement()
                return file
            case Token(TokenKind.NAME, "json"):
                self._advance()
                self._fail("expected the folder of the JSON file after `json`", _JSON_HINT)
            case Token(TokenKind.NAME, "power"):
                return self._power()
            case Token(TokenKind.NAME, "origin" | "layer"):
                return self._origin_or_layer()
            case Token(TokenKind.NAME, "resource" | "toggle") if self._peek().kind in (
                TokenKind.NAME,
                TokenKind.KEYWORD,
            ):
                return self._value_power()
            case Token(TokenKind.KEYWORD, "recursive"):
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
            self._no_text(first, "a function cannot return a `string`")
            return self._function(first, type_, name)
        name = self._name(
            "a variable", f"`{first.text}`", f"A variable is written `{first.text} name = ...`."
        )
        self._no_text(first, "a variable cannot be a `string`")
        return self._variable(first, type_, name)

    def _no_text(self, token: Token, message: str, hint: str = _TEXT_HINT) -> None:
        """Report the type `string` where only `int` and `bool` can be used."""
        if token.text == "string":
            self._diagnostics.error(message, token.span, hint)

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
                self._fail(
                    "expected the type of the parameter: `int`, `float`, `bool` or `vec3`",
                    _PARAMETER_HINT,
                )
            self._fail("expected a parameter, or `)`", _PARAMETER_HINT)
        self._advance()
        self._no_text(
            token,
            "a parameter cannot be a `string`",
            "Text exists only while the pack is built, so it cannot be passed to a function "
            "in the game. A constant can hold it, and every function can use the constant.",
        )
        name = self._name("a parameter", hint=_PARAMETER_HINT)
        self._check_value_name(name, "a parameter")
        return Parameter(Type(token.text), name.text, name.span)

    def _variable(self, first: Token, type_: Type, name: Token) -> VariableDecl:
        self._check_value_name(name, "a variable")
        value: Expression | None = None
        if self._at_operator("="):
            self._advance()
            value = self._expression()
        self._end_statement()
        return VariableDecl(type_, name.text, name.span, value, first.span.to(name.span))

    def _constant(self) -> ConstantDecl:
        """`const int SEGMENTS = 6`, at the top level or inside a block."""
        first = self._advance()
        token = self._token
        if not self._at_keyword(*TYPE_WORDS):
            self._fail(
                "expected `int`, `float`, `bool`, `string`, `vec3`, `for` or `if` after `const`",
                _CONSTANT_HINT,
            )
        self._advance()
        example = {
            "int": "6",
            "float": "0.5",
            "bool": "true",
            "vec3": "vec3(0.0, 1.0, 0.0)",
        }.get(token.text, '"tail"')
        name = self._name("a constant", f"`const {token.text}`", _CONSTANT_HINT)
        self._check_value_name(name, "a constant")
        if not self._at_operator("="):
            if self._at(TokenKind.NEWLINE, TokenKind.EOF):
                self._error(
                    "a constant needs a value",
                    name.span,
                    f"For example: `const {token.text} {name.text} = {example}`.",
                )
            self._fail(
                "expected `=` after the name of the constant",
                f"The value follows a `=`, as in `const {token.text} {name.text} = {example}`.",
            )
        self._advance()
        value = self._expression()
        return ConstantDecl(
            Type(token.text), name.text, name.span, value, first.span.to(value.span)
        )

    def _entity_value(self) -> EntityDecl:
        first = self._advance()
        token = self._token
        if not self._at_keyword(*TYPE_WORDS):
            self._fail(
                "expected `int`, `float`, `bool` or `vec3` after `entity`",
                "A per-entity value is written `entity int cooldown`.",
            )
        self._advance()
        self._no_text(
            token,
            "a per-entity value cannot be a `string`",
            "A per-entity value is a score, which holds a whole number. Text exists only "
            "while the pack is built.",
        )
        name = self._name(
            "a per-entity value", hint="A per-entity value is written `entity int cooldown`."
        )
        self._check_value_name(name, "a per-entity value")

        criterion: str | None = None
        data: TrackedData | None = None
        if self._at_keyword("tracks"):
            self._advance()
            if self._at_keyword("data"):
                data = self._tracked_data()
            elif not self._at(TokenKind.CRITERION):
                self._fail(
                    "expected a scoreboard criterion or `data` after `tracks`",
                    "For example: `tracks deathCount`, "
                    "`tracks minecraft.killed:minecraft.zombie` or `tracks data Health for @a`.",
                )
            else:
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
            Type(token.text), name.text, name.span, criterion, first.span.to(name.span), data
        )

    def _tracked_data(self) -> TrackedData:
        """`data Health for @a` after `tracks`: a path in the data of each entity, and which."""
        self._advance()
        if not self._at(TokenKind.DATA_PATH):
            self._fail(
                "expected a data path after `tracks data`",
                "Write where in the data of the entity the value is, as `/data get entity` "
                "takes it, and which entities to read: `tracks data Health for @a`.",
            )
        path = self._advance()
        path_parts = self._minecraft_text(path, "data path")
        if not self._at_keyword("for"):
            self._fail(
                "expected `for` and a selector after the data path",
                "Name the entities whose data is read every tick, as in "
                f"`tracks data {path.text} for @a`.",
            )
        self._advance()
        if not self._at(TokenKind.SELECTOR):
            self._fail(
                "expected a selector after `for`",
                f"For example: `tracks data {path.text} for @a` or "
                f"`tracks data {path.text} for @e[type=zombie]`.",
            )
        selector = self._advance()
        selector_parts = self._minecraft_text(selector, "selector")
        return TrackedData(
            path.text, path_parts, path.span, selector.text, selector_parts, selector.span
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

    # --- blocks of the Origins module -----------------------------------------

    def _power(self) -> PowerDecl:
        """`power`, a name, and a block of settings, `on` blocks and sub-powers."""
        keyword = self._advance()
        name = self._name("the power", "`power`", _POWER_HINT)
        if not is_path_name(name.text):
            suggestion = suggest_path_name(name.text)
            self._diagnostics.error(
                f"`{name.text}` cannot be the name of a power",
                name.span,
                "The name of a power becomes part of a file name in the pack, "
                f"so it must {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )
        items: list[PowerItem] = []
        self._settings_block(f"`power {name.text}`", lambda: items.append(self._power_item()))
        return PowerDecl(name.text, name.span, tuple(items), keyword.span.to(name.span))

    def _origin_or_layer(self) -> OriginDecl | LayerDecl:
        """`origin` or `layer`, a name, and a block of settings."""
        keyword = self._advance()
        what = f"the {keyword.text}"
        shape = (
            f"An {keyword.text} is written `{keyword.text} fox {{`, then its settings, each on "
            "a line of its own, then `}`."
            if keyword.text == "origin"
            else "A layer is written `layer extra {`, then its settings, each on a line of "
            "its own, then `}`."
        )
        name = self._name(what, f"`{keyword.text}`", shape)
        if not is_path_name(name.text):
            suggestion = suggest_path_name(name.text)
            self._diagnostics.error(
                f"`{name.text}` cannot be the name of "
                + ("an origin" if keyword.text == "origin" else "a layer"),
                name.span,
                f"The name becomes part of a file name in the pack, so it must {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )
        items: list[Setting | JsonPart] = []

        def item() -> None:
            token = self._token
            match token:
                case Token(TokenKind.JSON):
                    items.append(self._json_part(named=False))
                case Token(TokenKind.NAME):
                    items.append(self._setting())
                case Token(TokenKind.KEYWORD, "on"):
                    self._error(
                        f"an {keyword.text} has no `on` blocks"
                        if keyword.text == "origin"
                        else "a layer has no `on` blocks",
                        token.span,
                        "Code that runs when something happens goes in a `power` block, which "
                        "the origin lists in its `powers` line.",
                    )
                case _:
                    self._fail("expected a setting", shape)

        self._settings_block(f"`{keyword.text} {name.text}`", item)
        span = keyword.span.to(name.span)
        if keyword.text == "origin":
            return OriginDecl(name.text, name.span, tuple(items), span)
        return LayerDecl(name.text, name.span, tuple(items), span)

    def _settings_block(self, after: str, item: Callable[[], None]) -> None:
        """A block of lines that are not statements, up to and including its `}`.

        `item` reads one line of it. `after` names what the block belongs to,
        for the message when its `{` is missing.
        """
        if not self._at(TokenKind.LBRACE):
            if self._at(TokenKind.NEWLINE) and self._next_after_blank_lines().kind is (
                TokenKind.LBRACE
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
            self._advance()
            self._end_block()
            return
        if not self._at(TokenKind.NEWLINE, TokenKind.EOF):
            self._report_unexpected("expected a new line after `{`", _LINE_HINT)
            self._skip_statement()
        while True:
            if self._at(TokenKind.NEWLINE):
                self._advance()
            elif self._at(TokenKind.RBRACE):
                self._advance()
                self._end_block()
                return
            elif self._at(TokenKind.EOF):
                self._diagnostics.error(
                    "this `{` is never closed",
                    opening.span,
                    "Add a `}` on a line of its own where the block ends.",
                )
                return
            else:
                try:
                    item()
                except _ParseError:
                    self._skip_statement()

    def _power_item(self) -> PowerItem:
        """One line of a `power` block: a setting, an `on` block or a sub-power."""
        token = self._token
        match token:
            case Token(TokenKind.KEYWORD, "on"):
                return self._event()
            case Token(TokenKind.JSON):
                return self._json_part(named=True)
            case Token(TokenKind.NAME, "json"):
                self._advance()
                self._fail("expected the name of the sub-power after `json`", _SUB_POWER_HINT)
            case Token(TokenKind.NAME, "resource" | "toggle") if self._peek().kind in (
                TokenKind.NAME,
                TokenKind.KEYWORD,
            ):
                return self._value_power()
            case Token(TokenKind.NAME, "origins") if self._peek().kind is TokenKind.RESOURCE:
                self._error(
                    "an `origins` line goes in an `on` block of the power",
                    token.span.to(self._peek().span),
                    "An action runs when an event comes, as in "
                    '`on gained { origins heal { "amount": 2 } }`. A power of its own is '
                    "written as a sub-power, `json name { ... }`.",
                )
            case Token(TokenKind.NAME):
                return self._setting()
            case Token(TokenKind.COMMAND):
                self._error(
                    "a command in a power must be inside an `on` block",
                    token.span,
                    "`on gained { ... }` runs its commands when the power is gained, and "
                    "`on tick { ... }` runs them every tick.",
                )
            case _:
                self._fail("expected a setting, an `on` block or a sub-power", _POWER_HINT)

    def _value_power(self) -> ResourceDecl | ToggleDecl:
        """A line `resource mana 0..100 = 100 shown` or `toggle flying key primary default
        false`, at the top level of a file or in a `power` block."""
        keyword = self._advance()
        resource = keyword.text == "resource"
        hint = _RESOURCE_HINT if resource else _TOGGLE_HINT
        name = self._name(f"the {keyword.text}", f"`{keyword.text}`", hint)
        if not is_path_name(name.text):
            suggestion = suggest_path_name(name.text)
            self._diagnostics.error(
                f"`{name.text}` cannot be the name of a {keyword.text}",
                name.span,
                f"The name becomes part of a file name in the pack, so it must {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )
        if resource:
            self._before_range = True
            try:
                lowest = self._expression()
            finally:
                self._before_range = False
            dots = self._token
            if not (
                dots.kind is TokenKind.DOT
                and self._peek().kind is TokenKind.DOT
                and self._peek().span.start == dots.span.end
            ):
                self._fail("expected `..` and the highest value after the lowest", hint)
            self._advance()
            self._advance()
            highest = self._expression()
            last = highest.span
            start: Expression | None = None
            if self._at_operator("="):
                self._advance()
                start = self._expression()
                last = start.span
            shown = self._at_word("shown")
            if shown:
                last = self._advance().span
            if not self._at(TokenKind.RBRACE):
                self._end_statement()
            return ResourceDecl(
                name.text, name.span, lowest, highest, start, shown, keyword.span.to(last)
            )
        if not self._at_word("key"):
            self._fail("expected `key` after the name of the toggle", hint)
        self._advance()
        key = self._token
        if not (key.kind is TokenKind.NAME and key.text in ("primary", "secondary")):
            self._fail("expected `primary` or `secondary` after `key`", hint)
        self._advance()
        last = key.span
        default: Expression | None = None
        if self._at_word("default"):
            self._advance()
            default = self._expression()
            last = default.span
        if not self._at(TokenKind.RBRACE):
            self._end_statement()
        return ToggleDecl(name.text, name.span, key.text, key.span, default, keyword.span.to(last))

    def _setting(self) -> Setting:
        """A word, and the values after it up to the end of the line: `name "Smoke"`."""
        word = self._advance()
        if word.text == "choosable":
            if not self._at_keyword("in"):
                self._fail(
                    "expected `in` after `choosable`",
                    "`choosable in origins:origin` puts the origin on the screen where a "
                    "player chooses one.",
                )
            self._advance()
        values: list[Expression | Resource] = []
        while not self._at(TokenKind.NEWLINE, TokenKind.EOF, TokenKind.RBRACE):
            if self._at(TokenKind.FULL_NAME):
                found = self._advance()
                values.append(Resource(found.text, found.span))
            else:
                values.append(self._expression())
            if not self._at(TokenKind.COMMA):
                break
            self._advance()
        end = values[-1].span if values else word.span
        if not self._at(TokenKind.RBRACE):
            self._end_statement()
        return Setting(word.text, word.span, tuple(values), word.span.to(end))

    def _event(self) -> EventBlock:
        """`on`, an event, what limits it, and its block: `on tick every 20 { ... }`."""
        on = self._advance()
        word = self._token
        if word.kind is not TokenKind.NAME or word.text not in POWER_EVENTS:
            self._fail("expected an event after `on`", _EVENT_HINT)
        self._advance()
        options = POWER_EVENTS[word.text]
        last = word.span
        key: str | None = None
        if word.text == "key":
            if not (self._at(TokenKind.NAME) and self._token.text in ("primary", "secondary")):
                self._fail(
                    "expected `primary` or `secondary` after `on key`",
                    "`on key primary { ... }` runs when the player presses the key of the "
                    "primary active power, and `on key secondary` the key of the secondary one.",
                )
            found = self._advance()
            key, last = found.text, found.span
        numbers: dict[str, Expression] = {}
        while self._at(TokenKind.NAME) and self._token.text in ("every", "cooldown"):
            option = self._advance()
            if option.text not in options:
                self._error(
                    f"`on {word.text}` cannot have `{option.text}`",
                    option.span,
                    "`every` goes with `on tick`, and `cooldown` with "
                    + listed(f"on {event}" for event in _COOLDOWN_EVENTS)
                    + ".",
                )
            if option.text in numbers:
                self._error(f"`{option.text}` is here twice", option.span)
            numbers[option.text] = self._expression()
            last = numbers[option.text].span
        condition: Expression | None = None
        when: Span | None = None
        if self._at(TokenKind.NAME) and self._token.text == "when":
            when = self._advance().span
            condition = self._expression()
            # The last token read: a condition in parentheses ends at the `)`.
            last = self._tokens[self._pos - 1].span
        header = f"`on {word.text}`" if key is None else f"`on key {key}`"
        body = self._block(header)
        self._end_block()
        return EventBlock(
            word.text,
            word.span,
            key,
            numbers.get("every"),
            numbers.get("cooldown"),
            condition,
            when,
            body,
            on.span.to(last),
        )

    def _json_part(self, *, named: bool) -> JsonPart:
        """`json`, a name and JSON, inside a block of settings: `json eyes { ... }`.

        With `named` false, as in an `origin` or a `layer` block, there is no
        name: `json { ... }` holds more fields of the block's file.
        """
        keyword = self._advance()
        words: list[Token] = []
        while self._at(TokenKind.RESOURCE):
            words.append(self._advance())
        if not named:
            if words:
                self._error(
                    f"expected `{{` after `json`, not `{_shown(words[0].text)}`",
                    words[0].span,
                    _MORE_FIELDS_HINT,
                )
            if not self._at(TokenKind.JSON_TEXT):
                self._fail("expected `{` after `json`", _MORE_FIELDS_HINT)
            body = self._advance()
            if body.reported:
                raise _ParseError
            if body.text.startswith("["):
                self._error(
                    "the fields after `json` are a group of entries in `{ }`",
                    Span(body.span.file, body.span.start, body.span.start + 1),
                    _MORE_FIELDS_HINT,
                )
            if not self._at(TokenKind.RBRACE):
                self._end_statement()
            return JsonPart(None, None, self._parts(body), body.span, keyword.span)
        if not words:
            if self._at(TokenKind.JSON_TEXT):
                span = self._token.span
                self._error(
                    f"expected the name of the sub-power after `json`, not `{self._token.text[0]}`",
                    Span(span.file, span.start, span.start + 1),
                    _SUB_POWER_HINT,
                )
            self._fail("expected the name of the sub-power after `json`", _SUB_POWER_HINT)
        if len(words) > 1:
            self._error(
                f"expected `{{` after the name `{_shown(words[0].text)}`, "
                f"not `{_shown(words[1].text)}`",
                words[1].span,
                "Inside a power, `json` is followed by the name of a sub-power and its JSON. "
                "Its folder is the power's.",
            )
        name = words[0]
        if not self._at(TokenKind.JSON_TEXT):
            self._fail(
                "expected `{` after the name of the sub-power",
                f"The JSON starts on the same line: `json {name.text} {{`.",
            )
        body = self._advance()
        if not is_path_name(name.text):
            suggestion = suggest_path_name(name.text)
            self._diagnostics.error(
                f"`{_shown(name.text)}` cannot be the name of a sub-power",
                name.span,
                f"Apoli makes the name part of the sub-power's own, so it must {PATH_NAME_RULE}."
                + (f" Try `{suggestion}`." if suggestion is not None else ""),
            )
        if body.reported:
            raise _ParseError
        if body.text.startswith("["):
            self._error(
                "a sub-power is a group of entries in `{ }`",
                Span(body.span.file, body.span.start, body.span.start + 1),
                _SUB_POWER_HINT,
            )
        if not self._at(TokenKind.RBRACE):
            self._end_statement()
        return JsonPart(
            name.text, name.span, self._parts(body), body.span, keyword.span.to(name.span)
        )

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
            case TokenKind.NAME if token.text == "origins" and (
                self._peek().kind is TokenKind.RESOURCE
            ):
                return self._action_line()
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
            case TokenKind.JSON:
                self._error(
                    "a JSON file must be at the top level of a file",
                    token.span,
                    "Move it out of the block. A `json` declaration writes a file into the "
                    "pack while it is built. Nothing runs it.",
                )
            case _:
                self._fail("expected a statement", _STATEMENT_HINT)

    def _action_line(self) -> ActionLine:
        """`origins`, the name of an action of the Origins module, and its fields as JSON."""
        keyword = self._advance()
        name = self._advance()
        if not self._at(TokenKind.JSON_TEXT):
            self._fail(
                f"expected `{{` after the name of the action `{_shown(name.text)}`",
                "The fields of the action are written as JSON, starting on the same line: "
                f'`origins {_shown(name.text)} {{ "field": ... }}`. An action without fields '
                "is written with `{ }`.",
            )
        body = self._advance()
        if body.reported:
            raise _ParseError
        if body.text.startswith("["):
            self._error(
                "the fields of an action are a group of entries in `{ }`",
                Span(body.span.file, body.span.start, body.span.start + 1),
                'For example: `origins add_velocity { "y": 1.2 }`.',
            )
        if not self._at(TokenKind.RBRACE):
            self._end_statement()
        return ActionLine(
            name.text, name.span, self._parts(body), body.span, keyword.span.to(name.span)
        )

    def _keyword_statement(self, token: Token) -> Statement:
        match token.text:
            case word if word in TYPE_WORDS:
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
                following = self._peek()
                if following.kind is TokenKind.KEYWORD and following.text == "for":
                    return self._const_for()
                if following.kind is TokenKind.KEYWORD and following.text == "if":
                    return self._if()
                constant = self._constant()
                self._end_statement()
                return constant
            case "import":
                self._error(
                    "`import` must be at the top level of a file",
                    token.span,
                    "Move this line out of the block, to the top of the file. "
                    "An `import` holds for the whole file.",
                )
            case "recursive":
                self._error(f"`{token.text}` cannot be used yet", token.span, _LATER_HINT)
            case _:
                # `on load {` in a block is not here: at the start of a line
                # in a block the lexer reads `on` as the header of a context block.
                self._fail("expected a statement", _STATEMENT_HINT)

    def _command(self, token: Token) -> Command:
        parts = self._parts(token)
        self._check_no_macro(
            token, parts, "command", "it, or put that part in a command of its own"
        )
        return Command(token.text, token.span, parts, token.origins)

    def _check_no_macro(
        self, token: Token, parts: tuple[str | Insert, ...], what: str, remove: str
    ) -> None:
        """Text for Minecraft that has a `${...}` cannot hold Minecraft's own `$(` as well."""
        inserts = any(isinstance(part, Insert) for part in parts)
        if inserts and any(isinstance(part, str) and "$(" in part for part in parts):
            self._error(
                f"a {what} that inserts a value with `${{...}}` cannot also contain `$(`",
                token.span,
                "Minecraft would try to fill in the `$(...)` as well, and the command would "
                f"fail. Remove {remove}.",
            )

    def _minecraft_text(self, token: Token, what: str) -> tuple[str | Insert, ...]:
        """The parts of a header, a move, a test or a selector, which `what` names."""
        if token.reported:
            raise _ParseError
        parts = self._parts(token) or (token.text,)
        self._check_no_macro(token, parts, what, "the `$(`")
        return parts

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

    def _local(self, *, counts: bool = False) -> Local:
        """A local variable. With `counts` it is the first part of a `const for` header."""
        first = self._advance()
        if counts:
            self._no_text(
                first,
                "the constant that counts the steps of a `const for` cannot be a `string`",
                "It is an `int`, a `float` or a `bool`, as in "
                "`const for (int i = 0; i < 4; i += 1)`.",
            )
            if first.text == "vec3":
                self._diagnostics.error(
                    "the constant that counts the steps of a `const for` cannot be a `vec3`",
                    first.span,
                    "Count with a number, and make the vector from it in the body, as in "
                    "`const for (int i = 0; i < 4; i += 1)` and `vec3(i, 0.0, 0.0)`.",
                )
        else:
            self._no_text(first, "a variable cannot be a `string`")
        start = _EXAMPLE_VALUES[first.text]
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

    def _if(self) -> If | ConstIf:
        """An `if` statement, or a `const if`, with everything that follows its `else`."""
        first = self._advance()
        constant = first.text == "const"
        if constant:
            self._advance()
        word = "const if" if constant else "if"
        condition, close = self._condition(word)
        then = self._block(f"`{word} (...)`")
        span = first.span.to(close.span)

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
                if constant:
                    return ConstIf(condition, then, None, span, None)
                return If(condition, then, None, span, None)

        otherwise_word = self._advance()
        otherwise: Block | If | ConstIf
        following = self._peek()
        if self._at_keyword("if") or (
            self._at_keyword("const")
            and following.kind is TokenKind.KEYWORD
            and following.text == "if"
        ):
            otherwise = self._if()
        elif self._at_keyword("const"):
            self._advance()
            self._fail(
                "expected `if` after `else const`",
                "The next test is written `} else const if (...) {`, and the block for "
                "everything else is `} else {`.",
            )
        else:
            otherwise = self._block("`else`")
            self._end_block()
        if constant:
            return ConstIf(condition, then, otherwise, span, otherwise_word.span)
        return If(condition, then, otherwise, span, otherwise_word.span)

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

    def _const_for(self) -> ConstFor:
        first = self._advance()
        self._advance()  # `for`
        if not self._at(TokenKind.LPAREN):
            self._fail("expected `(` after `const for`", _CONST_FOR_HINT)
        self._advance()
        if not self._at_keyword(*TYPE_WORDS):
            self._fail(
                "expected the constant that counts the steps, such as `int i = 0`",
                _CONST_FOR_HINT,
            )
        start = self._local(counts=True)
        if not self._at(TokenKind.SEMICOLON):
            self._fail(
                "expected `;` after the first part of the `const for` header", _CONST_FOR_HINT
            )
        self._advance()
        condition = self._expression()
        if not self._at(TokenKind.SEMICOLON):
            self._fail(
                "expected `;` after the condition of the `const for` header", _CONST_FOR_HINT
            )
        self._advance()
        change: list[Assign] = []
        for item in self._change():
            if isinstance(item, Move):
                self._error(
                    "a `const for` cannot move",
                    item.span,
                    "Its body is copied out while building, and a move happens in the game. "
                    "Put the move in a block inside the body, as in "
                    f"`{item.text} {{ ... }}`, or use a `for` loop without `const`.",
                )
            change.append(item)
        if not self._at(TokenKind.RPAREN):
            self._fail("expected `)` at the end of the `const for` header", _CONST_FOR_HINT)
        close = self._advance()
        body = self._block("`const for (...)`")
        self._end_block()
        return ConstFor(start, condition, tuple(change), body, first.span.to(close.span))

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
                items.append(Move(token.text, token.span, self._minecraft_text(token, "move")))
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
        parts = self._minecraft_text(header, "header")
        body = self._block(f"`{_shown(header.text)}`")
        self._end_block()
        return Context(header.text, body, header.span, parts)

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

    def _number(self, token: Token, *, negative: bool, span: Span) -> IntLiteral | FloatLiteral:
        if "." in token.text:
            return self._decimal_number(token, negative=negative, span=span)
        value = int(token.text)
        if value > (INT_MAX + 1 if negative else INT_MAX):
            self._error(
                "this number is too big for an `int`",
                span,
                "An `int` holds whole numbers from -2147483648 to 2147483647.",
            )
        return IntLiteral(-value if negative else value, span)

    def _decimal_number(self, token: Token, *, negative: bool, span: Span) -> FloatLiteral:
        """A number written with a decimal point, as its number of thousandths."""
        value = floats.thousandths(token.text)
        if value is None:
            close = floats.nearest(token.text)
            self._error(
                f"a `float` keeps {floats.PLACES} decimal places, and this number has more",
                span,
                f"The nearest it can hold is `{floats.written(-close if negative else close)}`.",
            )
        if value > (INT_MAX + 1 if negative else INT_MAX):
            self._error("this number is too big for a `float`", span, floats.RANGE_HINT)
        return FloatLiteral(-value if negative else value, span)

    def _primary(self) -> Expression:
        token = self._token
        match token.kind:
            case TokenKind.NUMBER:
                self._advance()
                return self._number(token, negative=False, span=token.span)
            case TokenKind.NAME if token.text in ("power", "origin") and (
                self._peek().kind is TokenKind.SELECTOR
            ):
                return self._has_test()
            case TokenKind.NAME:
                name = self._name_expression()
                return self._call(name) if self._at(TokenKind.LPAREN) else name
            case TokenKind.STRING:
                self._advance()
                return self._text(token)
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
                return Test(token.text, token.span, self._minecraft_text(token, "test"))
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
            case TokenKind.KEYWORD if token.text in ("float", "vec3") and (
                self._peek().kind is TokenKind.LPAREN
            ):
                # `float(n)` and `vec3(x, y, z)` read as calls. They are built
                # in, like `floor(x)`.
                self._advance()
                return self._call(Name((token.text,), token.span))
            case TokenKind.KEYWORD if token.text in ("int", "bool") and (
                self._peek().kind is TokenKind.LPAREN
            ):
                self._error(
                    f"`{token.text}(...)` does not turn a value into {_a_type(token.text)}",
                    token.span,
                    _ROUND_HINT if token.text == "int" else _BOOL_HINT,
                )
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

    def _has_test(self) -> HasTest:
        """`power @s smoke`, or `origin @s fox` with `in` and a layer after it."""
        word = self._advance()
        selector = self._advance()
        selector_parts = self._minecraft_text(selector, "selector")
        what = "a power" if word.text == "power" else "an origin"
        example = (
            "`power @s smoke`, or `power @s origins:no_shield`"
            if word.text == "power"
            else "`origin @s fox`, or `origin @s fox in origins:origin`"
        )
        name = self._block_name(
            f"expected the name of {what} after `{word.text} {selector.text}`", example
        )
        layer = None
        if word.text == "origin" and self._at_keyword("in"):
            self._advance()
            layer = self._block_name("expected the name of a layer after `in`", example)
        end = (layer or name).span
        return HasTest(
            word.text,
            word.span,
            selector.text,
            selector.span,
            selector_parts,
            name,
            layer,
            word.span.to(end),
        )

    def _block_name(self, message: str, example: str) -> Name | Resource:
        """The name of a power, origin or layer: a Beacon name or a full name."""
        if self._at(TokenKind.FULL_NAME):
            found = self._advance()
            return Resource(found.text, found.span)
        if self._at(TokenKind.NAME):
            return self._name_expression()
        self._fail(message, f"It is written {example}.")

    def _text(self, token: Token) -> StringLiteral:
        """Text in quotes, with the `${...}` parts inside it."""
        if token.reported:
            raise _ParseError
        return StringLiteral(self._parts(token), token.span)

    def _name_expression(self) -> Name:
        """A name, or a path such as `game.round.number`."""
        first = self._advance()
        parts = [first.text]
        span = first.span
        # A path stops before `..` after the lowest value of a resource.
        while self._at(TokenKind.DOT) and not (
            self._before_range and self._peek().kind is TokenKind.DOT
        ):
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
        selector_parts = self._minecraft_text(selector, "selector")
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
        return EntityRef(selector.text, selector.span, tuple(parts), span, selector_parts)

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
