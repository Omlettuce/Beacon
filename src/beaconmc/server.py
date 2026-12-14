"""The language server: what an editor is told about the Beacon files open in it.

Everything it says comes from the compiler. A project is checked the way
`beaconmc build` checks it, with the text the editor holds laid over the
files on disk, and nothing is written. So the editor shows the messages a
build would give, while the file is still being typed.

It answers four things:

- the errors and warnings of each file, sent after every change;
- where a name is declared ("go to definition");
- what a name is, when the pointer rests on it;
- which names and words can be written at a place (completion). In a raw
  command that is what Minecraft's own list of commands allows there, for
  the version the project is built for.

The messages themselves, and how a place in a file is counted, are in
`lsp.py`. `beaconmc lsp` starts the server.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from beaconmc import __version__, syntax
from beaconmc.analysis import Use, entity_shown
from beaconmc.commandcheck import (
    COMMAND,
    NAME,
    SELECTOR,
    TEST,
    UNKNOWN,
    VALUE,
    WORD,
    CommandChecker,
)
from beaconmc.compiler import CheckResult, check_project, check_source, command_checker
from beaconmc.declarations import (
    ConstantSymbol,
    EntitySymbol,
    FunctionSymbol,
    Symbol,
    VariableSymbol,
)
from beaconmc.diagnostics import Diagnostic, Diagnostics, Severity
from beaconmc.lexer import TokenKind, lex
from beaconmc.lsp import (
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    SERVER_NOT_INITIALIZED,
    UTF16,
    Message,
    answer,
    choose_encoding,
    get,
    notification,
    path_of,
    refusal,
    to_offset,
    to_range,
    uri_of,
)
from beaconmc.naming import BUILT_IN_FUNCTIONS, ENTITY_FACTS, RESERVED_WORDS, VECTOR_PARTS
from beaconmc.project import CONFIG_NAME, SOURCE_FOLDER, SOURCE_SUFFIX, Module, NoProjectError
from beaconmc.source import SourceFile, Span, text_source

SOURCE_NAME = "beacon"
"""What the editor shows as the origin of a message."""

# The kinds of completion item the protocol has numbers for.
_FUNCTION = 3
_FIELD = 5
_VARIABLE = 6
_MODULE = 9
_VALUE = 12
_KEYWORD = 14
_CONSTANT = 21

# What is offered in a raw command, as a kind of completion item.
_IN_COMMAND = {
    COMMAND: _KEYWORD,
    WORD: _KEYWORD,
    VALUE: _VALUE,
    SELECTOR: _VALUE,
    TEST: _FIELD,
    NAME: _FUNCTION,
}

# A dot asks for completion anywhere: `game.round.` and `@s.`. The others ask
# for it in a raw command only: a space comes before the next word, and the
# rest are the parts of a selector.
_COMMAND_TRIGGERS = (" ", "@", "[", ",", "=")
_TRIGGERS = (".", *_COMMAND_TRIGGERS)

_CURSOR = "\ue001"
"""Stands where someone is typing, at the end of a command that is cut off
there, so that the lexer keeps the spaces before it."""

_ERROR = 1
_WARNING = 2

# `recursive` is kept for a later version, so it is not offered.
_KEYWORDS = tuple(sorted(RESERVED_WORDS - {"recursive"}))

# A path that is being typed, at the end of the text before the cursor:
# `game.round.nu` is the files `game.round.` and the start of a name, `nu`.
# The letter of a selector is not the start of one: in `@s.`, nothing is typed yet.
_TYPED = re.compile(r"(?<![A-Za-z0-9_@])((?:[A-Za-z][A-Za-z0-9_]*\.)*)([A-Za-z][A-Za-z0-9_]*)?$")
# A selector and its dot before such a path: `@s.` or `@e[tag=a,limit=1].`.
_AFTER_SELECTOR = re.compile(r"@[a-z](\[[^\]]*\])?\.$")

type _Unit = Path | str
"""What is checked together: the folder of a project, or the address of a
document that belongs to no project and is checked on its own."""


@dataclass
class _Document:
    """A file that is open in the editor, with the text the editor holds for it."""

    uri: str
    path: Path | None
    """The file on disk, when the document is one."""
    text: str
    version: int | None


@dataclass(frozen=True)
class _Name:
    """Something a file declares, for completion and for the text shown at its name."""

    name: str
    span: Span
    kind: str
    """What it is, with its article: "a function", "a parameter"."""
    shown: str
    """Its declaration in short, as Beacon code."""
    item_kind: int


@dataclass(frozen=True)
class _Place:
    """A position the editor asks about, found in what was checked."""

    unit: _Unit
    result: CheckResult
    module: Module
    file: syntax.File
    offset: int


class Server:
    """Takes the editor's messages one at a time and says what to send back."""

    def __init__(self) -> None:
        self.exit_code: int | None = None
        self._encoding = UTF16
        self._initialized = False
        self._shutting_down = False
        self._documents: dict[str, _Document] = {}
        self._results: dict[_Unit, CheckResult] = {}
        # The addresses that were last sent messages, for each thing that was checked.
        self._published: dict[_Unit, set[str]] = {}
        self._changed: set[_Unit] = set()
        self._all_changed = False

    # --- messages ------------------------------------------------------------

    def handle(self, message: Message) -> list[Message]:
        """Take one message from the editor. The result is what to send back."""
        method = message.get("method")
        if not isinstance(method, str):
            return []  # an answer, and the server asks the editor nothing
        params = message.get("params")
        if "id" not in message:
            self._notified(method, params)
            return []
        return self._asked(message["id"], method, params)

    def _asked(self, request: Any, method: str, params: Any) -> list[Message]:
        if method == "initialize":
            return [answer(request, self._initialize(params))]
        if not self._initialized:
            return [refusal(request, SERVER_NOT_INITIALIZED, "`initialize` has to come first")]
        if method == "shutdown":
            self._shutting_down = True
            return [answer(request, None)]
        if self._shutting_down:
            return [refusal(request, INVALID_REQUEST, "the server is shutting down")]

        # An answer is about the text as it is now, so the files are checked
        # first if they changed. The messages that gives are sent ahead of it.
        match method:
            case "textDocument/definition":
                notes = self.settle()
                return [*notes, answer(request, self._definition(params))]
            case "textDocument/hover":
                notes = self.settle()
                return [*notes, answer(request, self._hover(params))]
            case "textDocument/completion":
                if self._asked_outside_a_command(params):
                    return [answer(request, [])]
                notes = self.settle()
                return [*notes, answer(request, self._completion(params))]
            case _:
                return [refusal(request, METHOD_NOT_FOUND, f"beaconmc does not answer `{method}`")]

    def _initialize(self, params: Any) -> Message:
        self._initialized = True
        self._encoding = choose_encoding(
            get(params, "capabilities", "general", "positionEncodings")
        )
        return {
            "capabilities": {
                "positionEncoding": self._encoding,
                # 1: after a change the editor sends the whole text again.
                "textDocumentSync": {"openClose": True, "change": 1, "save": True},
                "definitionProvider": True,
                "hoverProvider": True,
                "completionProvider": {"triggerCharacters": list(_TRIGGERS)},
            },
            "serverInfo": {"name": "beaconmc", "version": __version__},
        }

    def _notified(self, method: str, params: Any) -> None:
        match method:
            case "exit":
                self.exit_code = 0 if self._shutting_down else 1
            case "textDocument/didOpen":
                uri = get(params, "textDocument", "uri")
                text = get(params, "textDocument", "text")
                if isinstance(uri, str) and isinstance(text, str):
                    document = _Document(uri, path_of(uri), text, None)
                    self._documents[uri] = document
                    self._set_version(document, params)
                    # A new `beacon.toml` or source file changes what belongs together.
                    self._all_changed = True
            case "textDocument/didChange":
                document = self._document(params)
                changes = get(params, "contentChanges")
                if document is not None and isinstance(changes, list):
                    for change in cast(list[Any], changes):
                        text = get(change, "text")
                        if isinstance(text, str) and get(change, "range") is None:
                            document.text = text
                    self._set_version(document, params)
                    self._changed.add(self._unit_of(document))
            case "textDocument/didClose":
                document = self._document(params)
                if document is not None:
                    del self._documents[document.uri]
                    self._all_changed = True
            case "textDocument/didSave" | "workspace/didChangeWatchedFiles":
                # A file changed on disk. Which project it is in does not matter.
                self._all_changed = True
            case _:
                pass

    def _document(self, params: Any) -> _Document | None:
        uri = get(params, "textDocument", "uri")
        return self._documents.get(uri) if isinstance(uri, str) else None

    @staticmethod
    def _set_version(document: _Document, params: Any) -> None:
        version = get(params, "textDocument", "version")
        document.version = version if isinstance(version, int) else None

    # --- checking ------------------------------------------------------------

    def settle(self) -> list[Message]:
        """Check what changed since the last time, and say what messages each file has now."""
        if not self._initialized or not (self._changed or self._all_changed):
            return []
        everything, changed = self._all_changed, self._changed
        # Forgotten before the work, so that a check that fails is not tried
        # again until something changes.
        self._all_changed, self._changed = False, set()

        groups: dict[_Unit, list[_Document]] = {}
        for document in self._documents.values():
            groups.setdefault(self._unit_of(document), []).append(document)

        notes: list[Message] = []
        for unit in sorted({*self._results, *self._published} - set(groups), key=str):
            notes += self._forget(unit)  # none of its files is open any more
        for unit, documents in groups.items():
            if everything or unit in changed or unit not in self._results:
                notes += self._check(unit, documents)
        return notes

    def _unit_of(self, document: _Document) -> _Unit:
        """What a document is checked with: its project, or nothing but itself.

        A project is the nearest folder around the file that has a
        `beacon.toml`. Only the `beacon.toml` itself and the source files
        under `src/` are part of it. A `.bcon` file anywhere else is checked
        on its own, as a build would never read it.
        """
        path = document.path
        if path is None:
            return document.uri
        if path.name == CONFIG_NAME:
            return path.parent
        open_paths = {other.path for other in self._documents.values()}
        for folder in path.parents:
            config = folder / CONFIG_NAME
            if config in open_paths or config.is_file():
                in_sources = folder / SOURCE_FOLDER in path.parents
                if in_sources and path.suffix.lower() == SOURCE_SUFFIX:
                    return folder
                return document.uri
        return document.uri

    def _check(self, unit: _Unit, documents: list[_Document]) -> list[Message]:
        if isinstance(unit, Path):
            unsaved = {
                document.path: document.text
                for document in self._documents.values()
                if document.path is not None
            }
            try:
                result = check_project(unit, unsaved)
            except NoProjectError:
                return self._forget(unit)  # its `beacon.toml` is gone
        else:
            document = documents[0]
            name = document.path.name if document.path is not None else f"untitled{SOURCE_SUFFIX}"
            result = check_source(text_source(name, document.text))
        self._results[unit] = result

        # Every open document is told, also that it has no messages.
        found: dict[str, list[Message]] = {document.uri: [] for document in documents}
        for item in result.diagnostics:
            found.setdefault(self._uri_of(unit, item.span.file), []).append(self._diagnostic(item))
        for uri in self._published.get(unit, set()) - set(found):
            found[uri] = []  # a file that had messages the last time and has none now
        self._published[unit] = {uri for uri, items in found.items() if items}
        # The files without messages go first. An editor may know one file by
        # two addresses, the one it opened it with and the one made here from
        # its path, and then the empty list must not be the last word.
        ordered = sorted(found.items(), key=lambda entry: (bool(entry[1]), entry[0]))
        return [self._publish(uri, items) for uri, items in ordered]

    def _forget(self, unit: _Unit) -> list[Message]:
        """Take back the messages of something that is no longer checked."""
        self._results.pop(unit, None)
        return [self._publish(uri, []) for uri in sorted(self._published.pop(unit, set()))]

    def _publish(self, uri: str, items: list[Message]) -> Message:
        params: Message = {"uri": uri, "diagnostics": items}
        document = self._documents.get(uri)
        if document is not None and document.version is not None:
            params["version"] = document.version
        return notification("textDocument/publishDiagnostics", params)

    def _uri_of(self, unit: _Unit, file: SourceFile) -> str:
        """The address of a file the compiler names, as the editor knows it."""
        if isinstance(unit, str):
            return unit
        path = unit / file.name
        for document in self._documents.values():
            if document.path == path:
                return document.uri
        return uri_of(path)

    def _diagnostic(self, item: Diagnostic) -> Message:
        return {
            "range": to_range(item.span, self._encoding),
            "severity": _ERROR if item.severity is Severity.ERROR else _WARNING,
            "source": SOURCE_NAME,
            "message": item.message if item.hint is None else f"{item.message}\n{item.hint}",
        }

    # --- a place the editor asks about ---------------------------------------

    def _place(self, params: Any) -> _Place | None:
        document = self._document(params)
        if document is None:
            return None
        unit = self._unit_of(document)
        result = self._results.get(unit)
        if result is None:
            return None
        for module, file in result.files:
            if isinstance(unit, str) or unit / module.source.name == document.path:
                offset = to_offset(file.source, get(params, "position"), self._encoding)
                if offset is None:
                    return None
                return _Place(unit, result, module, file, offset)
        return None

    @staticmethod
    def _uses_at(place: _Place) -> list[Use]:
        """The name at a place, when the compiler found what it stands for.

        A name can sit inside another, as the `i` in `@e[tag=t_${i}].lives`
        does. The innermost one is meant. It comes more than once when it is
        in the body of a `const for`, which is checked once for each copy.
        """
        found: list[Use] = []
        for use in place.result.uses:
            span = use.span
            if span.file is not place.file.source or not span.start <= place.offset <= span.end:
                continue
            if found and span.end - span.start > found[0].span.end - found[0].span.start:
                continue
            if found and span != found[0].span:
                found = []
            found.append(use)
        return found

    @staticmethod
    def _import_at(place: _Place) -> tuple[syntax.ImportDecl, Module] | None:
        """The `import` line at a place, with the file it names."""
        for item in place.file.items:
            if not isinstance(item, syntax.ImportDecl):
                continue
            if item.span.start <= place.offset <= item.span.end:
                module = place.result.declarations.modules.get(item.parts)
                return (item, module) if module is not None else None
        return None

    def _location(self, unit: _Unit, span: Span) -> Message:
        return {"uri": self._uri_of(unit, span.file), "range": to_range(span, self._encoding)}

    # --- go to definition ----------------------------------------------------

    def _definition(self, params: Any) -> Message | None:
        place = self._place(params)
        if place is None:
            return None
        uses = self._uses_at(place)
        if uses:
            declared = uses[0].declared
            # A name that is part of Beacon, such as `sin`, is declared nowhere.
            return None if declared is None else self._location(place.unit, declared)
        imported = self._import_at(place)
        if imported is not None:
            return self._location(place.unit, imported[1].source.start())
        return None

    # --- what a name is ------------------------------------------------------

    def _hover(self, params: Any) -> Message | None:
        place = self._place(params)
        if place is None:
            return None
        uses = self._uses_at(place)
        if uses:
            use = uses[0]
            declared = use.declared
            shown = use.shown
            if declared is None:
                return self._hover_at(use.span, f"{_code(shown)}\n{_sentence(use.kind)}.")
            if any(other.shown != shown for other in uses):
                # A constant with another value in each copy of a `const for`
                # body. Its declaration is shown as it is written.
                written = [n.shown for n in _declared(place.file, None) if n.span == declared]
                shown = written[0] if written else shown
            where = f"on line {declared.line}"
            if declared.file is not place.file.source:
                where = f"in `{declared.file.name}`, {where}"
            text = f"{_code(shown)}\n{_sentence(use.kind)}, declared {where}."
            return self._hover_at(use.span, text)
        for name in _declared(place.file, None):
            if name.span.start <= place.offset <= name.span.end:
                return self._hover_at(name.span, f"{_code(name.shown)}\n{_sentence(name.kind)}.")
        imported = self._import_at(place)
        if imported is not None:
            item, module = imported
            text = f"{_code(f'import {item.dotted}')}\nThe file `{module.source.name}`"
            if item.renamed:
                text += f", which this file calls `{item.name}`"
            return self._hover_at(item.span, text + ".")
        return None

    def _hover_at(self, span: Span, text: str) -> Message:
        return {
            "contents": {"kind": "markdown", "value": text},
            "range": to_range(span, self._encoding),
        }

    # --- completion ----------------------------------------------------------

    def _asked_outside_a_command(self, params: Any) -> bool:
        """Whether a character that only matters in a raw command was typed somewhere else.

        The editor asks for completion after each such character. Outside a
        command there is nothing to offer then, and the files are not
        checked for it.
        """
        if get(params, "context", "triggerCharacter") not in _COMMAND_TRIGGERS:
            return False
        document = self._document(params)
        if document is None:
            return True
        source = text_source("", document.text)
        offset = to_offset(source, get(params, "position"), self._encoding)
        if offset is None:
            return True
        line, column = source.position(offset)
        return not _in_command_text(source, line, source.line_text(line)[: column - 1])

    def _completion(self, params: Any) -> list[Message]:
        place = self._place(params)
        if place is None:
            return []
        source = place.file.source
        line, column = source.position(place.offset)
        before = source.line_text(line)[: column - 1]
        if before.lstrip().startswith("#"):
            return []  # a comment
        if _in_command_text(source, line, before):
            return self._command_completion(place, line)

        typed = _TYPED.search(before)
        files = tuple(typed[1].split(".")[:-1]) if typed is not None else ()
        start = len(before) - (len(typed[0]) if typed is not None else 0)
        after_selector = _AFTER_SELECTOR.search(before[:start]) is not None

        declarations = place.result.declarations
        items: dict[str, Message] = {}

        def offer(label: str, kind: int, detail: str | None = None) -> None:
            if label not in items:
                items[label] = {"label": label, "kind": kind}
                if detail is not None:
                    items[label]["detail"] = detail

        def offer_symbols(path: tuple[str, ...]) -> None:
            """What the file at a path declares that can be written here."""
            for found, symbol in declarations.symbols.items():
                if found[:-1] == path and isinstance(symbol, EntitySymbol) == after_selector:
                    offer(found[-1], *_symbol_item(symbol))

        def offer_files(inside: tuple[str, ...]) -> None:
            """The files and folders straight under a folder of `src/`."""
            for path in declarations.modules:
                if len(path) > len(inside) and path[: len(inside)] == inside:
                    offer(path[len(inside)], _MODULE, "src/" + "/".join(path[: len(inside) + 1]))

        if files:
            if _is_vector(place, files, after_selector):
                # After the name of a `vec3`: its three parts.
                for part in VECTOR_PARTS:
                    offer(part, _FIELD, f"float {part}")
                return list(items.values())
            # After `game.round.`: what that file declares, and what is under that folder.
            imported = declarations.imported(place.module, files[0])
            base = (*imported, *files[1:]) if imported else files
            offer_symbols(base)
            offer_files(base)
            return list(items.values())

        if not after_selector:
            # Nearest first: a variable of the function hides one of the file.
            for name in reversed(list(_declared(place.file, place.offset))):
                offer(name.name, name.item_kind, name.shown)
        offer_symbols(place.module.path)
        if after_selector:
            # What every entity has. A value this file declares under the
            # same name comes first, and is the one the name means.
            for name, shown in ENTITY_FACTS.items():
                offer(name, _FIELD, shown)
        for short, path in declarations.imports.get(place.module.path, {}).items():
            if path is not None:
                offer(short, _MODULE, "src/" + "/".join(path) + SOURCE_SUFFIX)
        offer_files(())
        if not after_selector:
            for name, header in BUILT_IN_FUNCTIONS.items():
                # `float` is a reserved word too, and is offered as one.
                if name not in RESERVED_WORDS:
                    offer(name, _FUNCTION, header)
            for word in _KEYWORDS:
                offer(word, _KEYWORD)
        return list(items.values())

    def _command_completion(self, place: _Place, line: int) -> list[Message]:
        """What Minecraft's list of commands allows where someone is typing in a raw command.

        The list is the one of the version the project is built for. The
        commands of mods that `beacon.toml` names are offered as commands,
        and nothing is offered after one. Where a function is named, the
        functions of the project are offered.
        """
        result = place.result
        source = place.file.source
        typed = _typed_command(source, line, place.offset)
        if typed is None or result.target.commands is None:
            return []
        text, places = typed
        config = None if result.project is None else result.project.config
        checker = command_checker(config, result.target) or CommandChecker(result.target)
        names: dict[str, list[tuple[str, str | None]]] = {}
        if config is not None:
            names["minecraft:function"] = [
                (f"{config.namespace}:{'/'.join(path)}", symbol.decl.header)
                for path, symbol in result.declarations.symbols.items()
                if isinstance(symbol, FunctionSymbol)
            ]

        items: list[Message] = []
        for found in checker.suggest(text, names):
            start = places[found.start] if found.start < len(places) else place.offset
            if place.offset - start != len(text) - found.start:
                # What is typed of it is not in one stretch: there is a
                # `${...}` in it, or the end of a line.
                continue
            item: Message = {"label": found.text, "kind": _IN_COMMAND[found.kind]}
            if found.detail is not None:
                item["detail"] = found.detail
            item["textEdit"] = {
                "range": to_range(source.span(start, place.offset), self._encoding),
                "newText": found.text,
            }
            items.append(item)
        return items


# --- helpers -----------------------------------------------------------------


def _code(text: str) -> str:
    """Beacon code as the editor shows it in a box, coloured."""
    return f"```beacon\n{text}\n```"


def _sentence(kind: str) -> str:
    """ "a function" as the start of a sentence: "A function"."""
    return kind[:1].upper() + kind[1:]


def _symbol_item(symbol: Symbol) -> tuple[int, str]:
    """The kind of completion item a top-level name is, and its declaration in short."""
    match symbol:
        case FunctionSymbol(decl=function):
            return _FUNCTION, function.header
        case VariableSymbol(decl=variable):
            return _VARIABLE, f"{variable.type.value} {variable.name}"
        case ConstantSymbol(decl=constant):
            return _CONSTANT, _constant_shown(constant)
        case EntitySymbol(decl=entity):
            return _FIELD, entity_shown(entity)


def _constant_shown(decl: syntax.ConstantDecl) -> str:
    """A constant as its declaration reads, with its value as it is written."""
    value = decl.value.span
    return f"const {decl.type.value} {decl.name} = {value.file.text[value.start : value.end]}"


def _command_start(source: SourceFile, line: int) -> int:
    """The line a command starts on that `line` may be part of.

    A command carries on onto the next line after a backslash.
    """
    while line > 1 and source.line_text(line - 1).rstrip().endswith("\\"):
        line -= 1
    return line


def _in_command(source: SourceFile, line: int) -> bool:
    """Whether a line is part of a raw command, which can run over several lines."""
    return source.line_text(_command_start(source, line)).lstrip().startswith("/")


def _in_command_text(source: SourceFile, line: int, before: str) -> bool:
    """Whether a place is in the text of a raw command and not in a `${...}` of it.

    `before` is what is written on the line before the place.
    """
    return _in_command(source, line) and before.rfind("${") <= before.rfind("}")


def _typed_command(source: SourceFile, line: int, offset: int) -> tuple[str, list[int]] | None:
    """The command on a line, as far as it is written before `offset`.

    The first result is its text as the pack would have it: without the
    slash, with continued lines joined, and with one stand-in character for
    each `${...}`, whose value is not known here. The second says where each
    of its characters is in the file. `None` when the lexer does not read
    the line as a command.
    """
    start = source.offset(_command_start(source, line), 1)
    cut = text_source(source.name, source.text[start:offset] + _CURSOR)
    token = lex(cut, Diagnostics())[0]
    if token.kind is not TokenKind.COMMAND or len(token.origins) != len(token.parts):
        return None
    pieces: list[str] = []
    places: list[int] = []
    for part, origins in zip(token.parts, token.origins, strict=True):
        if isinstance(part, str):
            pieces.append(part)
            places += [start + origin for origin in origins]
        else:
            pieces.append(UNKNOWN)
            places.append(start + part.span.start)
    text = "".join(pieces)
    if not text.endswith(_CURSOR):
        return None
    return text[:-1], places[:-1]


def _declared(file: syntax.File, offset: int | None) -> Iterator[_Name]:
    """What a file declares, outermost first.

    With an offset, only what can be named at that place: the parameters and
    variables of the function around it that are declared before it and whose
    block has not ended. Without one, everything, top-level names included.
    """
    for item in file.items:
        match item:
            case syntax.FunctionDecl():
                if offset is None:
                    yield _Name(item.name, item.name_span, "a function", item.header, _FUNCTION)
                if offset is None or item.span.start <= offset <= _end(item.body):
                    for parameter in item.parameters:
                        yield _Name(
                            parameter.name,
                            parameter.name_span,
                            "a parameter",
                            f"{parameter.type.value} {parameter.name}",
                            _VARIABLE,
                        )
                    yield from _in_block(item.body, offset)
            case syntax.EntryBlock():
                yield from _in_block(item.body, offset)
            case syntax.VariableDecl():
                if offset is None:
                    shown = f"{item.type.value} {item.name}"
                    yield _Name(item.name, item.name_span, "a variable", shown, _VARIABLE)
            case syntax.ConstantDecl():
                if offset is None:
                    yield _constant_name(item)
            case syntax.EntityDecl():
                if offset is None:
                    shown = entity_shown(item)
                    yield _Name(item.name, item.name_span, "a per-entity value", shown, _FIELD)
            case syntax.PowerDecl():
                if offset is None:
                    shown = f"power {item.name}"
                    yield _Name(item.name, item.name_span, "a power", shown, _MODULE)
                for part in item.items:
                    if isinstance(part, syntax.EventBlock):
                        yield from _in_block(part.body, offset)
                    elif (
                        isinstance(part, syntax.ResourceDecl | syntax.ToggleDecl) and offset is None
                    ):
                        yield _value_power_name(part)
            case syntax.ResourceDecl() | syntax.ToggleDecl():
                if offset is None:
                    yield _value_power_name(item)
            case syntax.OriginDecl():
                if offset is None:
                    shown = f"origin {item.name}"
                    yield _Name(item.name, item.name_span, "an origin", shown, _MODULE)
            case syntax.LayerDecl():
                if offset is None:
                    shown = f"layer {item.name}"
                    yield _Name(item.name, item.name_span, "a layer", shown, _MODULE)
            case syntax.ImportDecl() | syntax.JsonDecl():
                pass


def _value_power_name(decl: syntax.ResourceDecl | syntax.ToggleDecl) -> _Name:
    """A `resource` or `toggle` line, which declares a per-entity value."""
    what = "a resource" if isinstance(decl, syntax.ResourceDecl) else "a toggle"
    return _Name(decl.name, decl.name_span, what, entity_shown(decl), _FIELD)


def _is_vector(place: _Place, names: tuple[str, ...], after_selector: bool) -> bool:
    """Whether the names before a dot are a `vec3`, which has the parts `.x`, `.y` and `.z`."""
    declarations = place.result.declarations
    imported = declarations.imported(place.module, names[0])
    symbol = declarations.symbols.get((*imported, *names[1:]) if imported else names)
    if symbol is None and len(names) == 1:
        symbol = declarations.symbols.get((*place.module.path, *names))
    if after_selector:
        if isinstance(symbol, EntitySymbol):
            return symbol.decl.type is syntax.Type.VEC3
        return len(names) == 1 and ENTITY_FACTS.get(names[0], "").startswith("vec3 ")
    if len(names) == 1:
        # Nearest first: a variable of the function hides one of the file.
        for name in reversed(list(_declared(place.file, place.offset))):
            if name.name == names[0]:
                return name.shown.removeprefix("const ").startswith("vec3 ")
    if isinstance(symbol, (VariableSymbol, ConstantSymbol)):
        return symbol.decl.type is syntax.Type.VEC3
    return False


def _constant_name(decl: syntax.ConstantDecl) -> _Name:
    return _Name(decl.name, decl.name_span, "a constant", _constant_shown(decl), _CONSTANT)


def _local_name(decl: syntax.Local, *, constant: bool = False) -> _Name:
    if constant:
        # The counter of a `const for`, which is a constant in each copy of the body.
        shown = f"const {decl.type.value} {decl.name}"
        return _Name(decl.name, decl.name_span, "a constant", shown, _CONSTANT)
    shown = f"{decl.type.value} {decl.name}"
    return _Name(decl.name, decl.name_span, "a variable", shown, _VARIABLE)


def _end(block: syntax.Block) -> int:
    """Where a block ends. One that is not closed yet reaches to the end of the file.

    The parser gives such a block only its `{` as its span. That is the
    usual state of the block someone is typing in.
    """
    span = block.span
    return span.end if span.end - span.start > 1 else len(span.file.text)


def _in_block(block: syntax.Block, offset: int | None) -> Iterator[_Name]:
    if offset is not None and not block.span.start <= offset <= _end(block):
        return
    for statement in block.statements:
        if offset is not None and statement.span.start >= offset:
            return  # this and everything after it is declared later
        yield from _in_statement(statement, offset)


def _in_statement(statement: syntax.Statement, offset: int | None) -> Iterator[_Name]:
    match statement:
        case syntax.Local():
            if offset is None or statement.span.end <= offset:
                yield _local_name(statement)
        case syntax.ConstantDecl():
            if offset is None or statement.span.end <= offset:
                yield _constant_name(statement)
        case syntax.If() | syntax.ConstIf():
            yield from _in_block(statement.then, offset)
            match statement.otherwise:
                case syntax.Block() as block:
                    yield from _in_block(block, offset)
                case syntax.If() | syntax.ConstIf() as nested:
                    yield from _in_statement(nested, offset)
                case None:
                    pass
        case syntax.While() | syntax.Context():
            yield from _in_block(statement.body, offset)
        case syntax.For() | syntax.ConstFor():
            start = statement.start
            visible = offset is None or start.span.end <= offset <= _end(statement.body)
            if visible and isinstance(start, syntax.Local):
                yield _local_name(start, constant=isinstance(statement, syntax.ConstFor))
            yield from _in_block(statement.body, offset)
        case (
            syntax.Command()
            | syntax.Assign()
            | syntax.CallStatement()
            | syntax.Break()
            | syntax.Continue()
            | syntax.Return()
            | syntax.ActionLine()
        ):
            pass
