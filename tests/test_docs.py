"""The examples in the documentation are real.

Every code block in `README.md` and `docs/*.md` that is marked as Beacon
source is built here, and what a page says about it is compared with what the
compiler does. A page marks its blocks with the word after the opening fence:

- `bcon`: a whole source file. It is `src/main.bcon`, unless its first line
  is a comment that names another file, such as `# src/game/round.bcon`.
  Blocks that follow each other are the files of one project. A new project
  starts when a file name comes round again, or after the page has shown what
  the project builds.
- `bcon error`: a source file with a mistake in it. Its project must not
  build.
- `mcfunction`: lines of a function the project above it builds. They must be
  in one of its function files, next to each other, exactly as shown.
- `files`: every file of the pack the project above it builds, one path on
  each line.
- `json`: a JSON file the project above it builds, from its first line to
  its last. One of the pack's `.json` files must be exactly this.
- `messages`: what `beaconmc build` reports for the project above it, with or
  without the `Build failed` line that ends it. Without a block of this kind,
  the project must build with nothing to report.

`<!-- namespace: name -->` sets the namespace for the examples after it,
`<!-- modules: origins -->` switches modules on for them (`<!-- modules: -->`
switches them off again), `<!-- target: 1.20.1 -->` builds them for that
version (`<!-- target: -->` goes back to the default), and
`<!-- example -->` starts a new project where the rules above would not.
A block with any other word, or none, is not looked at.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from beaconmc.compiler import compile_project
from beaconmc.diagnostics import render_all
from beaconmc.scaffold import MAIN_NAME, create_project
from harness import REPO, write_project

DOCUMENTS = [REPO / "README.md", *sorted((REPO / "docs").glob("*.md"))]

DEFAULT_NAMESPACE = "mypack"
NEW_EXAMPLE = "<!-- example -->"
KINDS = ("bcon", "mcfunction", "files", "messages", "json")
MAIN = "src/main.bcon"

_FENCE = re.compile(r"```\s*([a-z]*)\s*([a-z]*)\s*")
_NAMESPACE = re.compile(r"<!-- namespace: ([a-z][a-z0-9_]*) -->")
_MODULES = re.compile(r"<!-- modules:([a-z, ]*)-->")
_TARGET = re.compile(r"<!-- target:([0-9. ]*)-->")
_FILE_NAME = re.compile(r"# (src/[a-z0-9_/]+\.bcon)\s*")


@dataclass
class Example:
    """One project shown on a page, with what the page says about it."""

    document: Path
    line: int
    """The line of the page its first block starts on."""
    namespace: str
    modules: tuple[str, ...] = ()
    target: str | None = None
    files: dict[str, str] = field(default_factory=dict[str, str])
    fails: bool = False
    functions: list[tuple[int, list[str]]] = field(default_factory=list[tuple[int, list[str]]])
    """The lines of each `mcfunction` block, with the line of the page it starts on."""
    messages: str | None = None
    listed: list[str] | None = None
    """The paths in its `files` block."""
    json_files: list[tuple[int, list[str]]] = field(default_factory=list[tuple[int, list[str]]])
    """The lines of each `json` block, with the line of the page it starts on."""

    @property
    def name(self) -> str:
        return f"{self.document.name}:{self.line}"

    @property
    def config(self) -> str:
        """Its `beacon.toml`."""
        listed = ", ".join(f'"{module}"' for module in self.modules)
        return (
            f'namespace = "{self.namespace}"\n'
            + (f"modules = [{listed}]\n" if self.modules else "")
            + (f'target = "{self.target}"\n' if self.target else "")
        )


def examples(document: Path) -> Iterator[Example]:
    """The projects a page shows, top to bottom."""
    namespace = DEFAULT_NAMESPACE
    modules: tuple[str, ...] = ()
    target: str | None = None
    current: Example | None = None
    lines = document.read_text(encoding="utf-8").splitlines()
    at = 0
    while at < len(lines):
        line = lines[at]
        at += 1
        opened = _FENCE.fullmatch(line)
        if opened is None:
            named = _NAMESPACE.fullmatch(line.strip())
            if named is not None:
                namespace = named[1]
            switched = _MODULES.fullmatch(line.strip())
            if switched is not None:
                modules = tuple(word.strip() for word in switched[1].split(",") if word.strip())
            aimed = _TARGET.fullmatch(line.strip())
            if aimed is not None:
                target = aimed[1].strip() or None
            marked = (
                named is not None
                or switched is not None
                or aimed is not None
                or line.strip() == NEW_EXAMPLE
            )
            if marked and current is not None:
                yield current
                current = None
            continue

        start = at
        while at < len(lines) and lines[at] != "```":
            at += 1
        body = lines[start:at]
        at += 1

        kind, note = opened[1], opened[2]
        if kind == "bcon":
            first = _FILE_NAME.fullmatch(body[0]) if body else None
            file = first[1] if first is not None else MAIN
            said = current is not None and (
                current.functions
                or current.json_files
                or current.messages is not None
                or current.listed is not None
            )
            if current is None or file in current.files or said:
                if current is not None:
                    yield current
                current = Example(document, start, namespace, modules, target)
            current.files[file] = "\n".join(body) + "\n"
            current.fails = current.fails or note == "error"
        elif kind in ("mcfunction", "messages", "files", "json"):
            assert current is not None, f"{document.name}:{start}: no Beacon source above this"
            if kind == "mcfunction":
                current.functions.append((start, body))
            elif kind == "json":
                current.json_files.append((start, body))
            elif kind == "files":
                current.listed = [line.strip() for line in body if line.strip()]
            else:
                current.messages = "\n".join(body)
    if current is not None:
        yield current


EXAMPLES = [example for document in DOCUMENTS for example in examples(document)]


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda example: example.name)
def test_an_example_does_what_its_page_says(example: Example, tmp_path: Path) -> None:
    files = {"beacon.toml": example.config, **example.files}
    result = compile_project(write_project(tmp_path, files))
    reported = render_all(result.diagnostics).rstrip("\n")

    shown = example.messages or ""
    if example.fails:
        assert result.pack is None, "the page says this has a mistake in it, and it built"
        assert example.messages is not None, "a mistake is shown without its message"
        # The command ends a failed build with one more line, which a page may show too.
        count = "1 error" if result.errors == 1 else f"{result.errors} errors"
        shown = shown.removesuffix(f"\n\nBuild failed: {count}.")
    else:
        assert result.pack is not None, reported
    assert reported == shown

    if example.listed is not None:
        assert result.pack is not None
        assert sorted(example.listed) == sorted(result.pack.files)

    built = (
        {}
        if result.pack is None
        else {
            name: data.decode("utf-8").splitlines()
            for name, data in result.pack.files.items()
            if name.endswith(".mcfunction")
        }
    )
    for line, shown in example.functions:
        assert any(
            lines[at : at + len(shown)] == shown
            for lines in built.values()
            for at in range(len(lines) - len(shown) + 1)
        ), f"{example.document.name}:{line}: no function of this example has these lines"

    written = (
        []
        if result.pack is None
        else [
            data.decode("utf-8").splitlines()
            for name, data in result.pack.files.items()
            if name.endswith(".json")
        ]
    )
    for line, shown in example.json_files:
        assert shown in written, (
            f"{example.document.name}:{line}: no JSON file of this example is exactly this"
        )


@pytest.mark.parametrize(
    ("page", "least"),
    [("README.md", 1), ("docs/getting-started.md", 2), ("docs/guide.md", 12)],
)
def test_the_pages_that_teach_have_examples_that_are_built(page: str, least: int) -> None:
    """A block with a misspelt mark would be skipped without anyone noticing."""
    found = [example for example in EXAMPLES if example.document == REPO / page]
    assert len(found) >= least


def test_getting_started_shows_the_file_that_init_writes(tmp_path: Path) -> None:
    project = create_project(tmp_path / "first_pack")
    written = (project.root / MAIN_NAME).read_text(encoding="utf-8")
    first = next(example for example in EXAMPLES if example.document.name == "getting-started.md")

    assert first.namespace == project.namespace
    assert first.files == {MAIN: written}


_LINK = re.compile(r"\]\(([^)\s]+)\)")
_ON_GITHUB = re.compile(r"https://github\.com/Omlettuce/Beacon/(?:blob|tree)/main/([^#]*)")


# The source archive on PyPI carries the pages, but not everything they link to.
@pytest.mark.skipif(
    not (REPO / "CONTRIBUTING.md").is_file(), reason="some linked files are only in the repository"
)
@pytest.mark.parametrize(
    "document",
    [*DOCUMENTS, REPO / "CONTRIBUTING.md", REPO / "examples" / "README.md"],
    ids=lambda path: path.name,
)
def test_a_link_to_a_file_of_the_project_leads_somewhere(document: Path) -> None:
    for target in _LINK.findall(document.read_text(encoding="utf-8")):
        on_github = _ON_GITHUB.fullmatch(target)
        if on_github is not None:
            file = REPO / on_github[1]
        elif "://" in target or target.startswith(("#", "mailto:")):
            continue
        else:
            file = document.parent / target.split("#")[0]
        assert file.exists(), f"{document.name} links to `{target}`, which is not there"


def test_every_marked_block_is_one_this_file_knows() -> None:
    known = {"", *KINDS, "toml", "powershell", "sh", "text"}
    for document in DOCUMENTS:
        inside = False
        for number, line in enumerate(document.read_text(encoding="utf-8").splitlines(), 1):
            if not line.startswith("```"):
                continue
            inside = not inside
            if inside:
                word = line.removeprefix("```").split()[0] if line.strip("`").strip() else ""
                assert word in known, f"{document.name}:{number}: unknown kind of block `{word}`"
