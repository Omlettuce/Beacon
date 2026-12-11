# Beacon

Beacon is a compiler, written in Python, for a small language that produces
Minecraft datapacks. Read `PLAN.md` first: it holds the goals, decisions,
architecture and milestones. Keep it current when a decision changes.

## Current state

Milestones 1 (design by example), 2 (walking skeleton) and 3 (core language)
are finished; only the box of task 2.15 is still open, and the owner's check
in task 3.18.2 covered the same pack. Milestone 4 (release readiness) is
finished: the error message pass, readable output, `beaconmc init`,
`beaconmc watch`, the documentation, the changelog and contributing files,
the packaging, the VS Code extension, which is on the Marketplace as
"Beacon Datapack Language", the release check (4.9) and the release of
version `0.1.0` (4.10). The owner said on 2026-12-11 that 0.1.0 is released;
that was not checked from here. The "Status" section of `PLAN.md` says what
was checked.

Milestone 5 (build-time features) is finished. The
owner merged the branch `milestone-5` into `main` and pushed it on
2026-12-11. Done: the design round (5.1), constants,
`const for` and `const if` (5.2 to 5.4), build-time text, the type `string`
(5.5), `import` (5.6), JSON files declared with `json` (5.7), and `${...}`
in block headers, tests, selectors and loop moves (5.9). The analysis stage
works the build-time parts out before lowering: text is written into the
commands that use it, a short name from an `import` is replaced by the
file's full path, and the text of a JSON file is filled in and checked to be
JSON. The emitter writes each JSON file into the folder the target's data
gives for its kind. A header, test, selector or move that inserts a value
from the game reaches lowering as a template, and lowering makes its line a
one-line macro function. The `tail` example uses all of it but values from
the game in a header (5.8). The version is `0.2.0`, and the owner said on
2026-12-11 that it is uploaded to PyPI (5.10), which was not checked from
here. Commit `2589d7e` is tagged `v0.2.0`, and `main` and the tag were
pushed to GitHub on 2026-12-11. The owner said the same day that the
GitHub release for the tag is published and that version 0.2.0 of the
extension is on the Marketplace; neither was checked from here. In
Minecraft the owner ran the `tail` pack and four functions
of the test project `insertion_outside_commands` (`tests`, `headers`,
`moves` and `selectors`), and each did what its source says. That shows the
macro lines of a test, a header and a move at work. A selector with a value
from the game has not been seen to find an entity.
`recursive` is still a build error that says it is
kept for later. Pull requests are open since 0.1.0 was released.

Three tasks of milestones 8 and 9 are finished, out of order and by the
owner's choice (2026-12-11 and 12): version data for commands (8.1), the
check of raw commands (9.2) and the language server (9.1). The rest of those
milestones is not started. Every raw command is read against the command
tree of Minecraft 1.21.1, which is in the package as
`src/beaconmc/targets/1.21.1.commands.json`, and a command the game would
refuse is a build error. `mod_commands` in `beacon.toml` names the commands
of mods, which are not read. `beaconmc lsp` is the language server:
`lsp.py` is the wire format, `server.py` the answers, and the Visual Studio
Code extension starts it. That was tried in Visual Studio Code 1.150 on the
owner's machine with the extension loaded from its folder.

Three more were done on 2026-12-12, after the owner asked whether the editor
follows the version a pack is built for: the capability table (8.2), the
target setting (8.3) and completion inside raw commands (9.1.5). `target` in
`beacon.toml` and `--target` on `build` and `watch` name the Minecraft
version, and the build, the check of commands and the language server all
use it. Only 1.21.1 has data, so it is the one value `target` takes until
task 8.4 adds more. `targets/features.toml` is the capability table: what a
built pack needs from the game and the first version that has each thing.
`commands.py` says which of those each instruction needs, and a target that
lacks one is a build error, which nobody can meet yet. The language server
completes a raw command from the target's command tree. It has no list of
blocks, items or entities.

None of this is released: the version is still `0.2.0`, and the extension on
the Marketplace only colours. The last "Status" entries of `PLAN.md` say
what was checked and what was not.

The agreed syntax is defined in `docs/language.md` and summarised under
"Language decisions" in `PLAN.md`. Do not invent syntax beyond that in code or
docs without the owner agreeing first.

## Layout

- `PLAN.md`: the plan and decision log.
- `TASKS.md`: the numbered task checklist with dependencies. Tick a task when
  it is finished, never renumber, and only start a task once everything it
  "needs" is ticked.
- `docs/language.md`: the language reference draft. Section 10 lists details
  the owner has not confirmed one by one.
- `docs/output.md`: how functions, scores and storage are named in the built
  pack, and which parts have been run in Minecraft.
- `docs/getting-started.md`, `docs/guide.md`, `docs/commands.md` and
  `docs/limits.md`: the pages for people who use Beacon. `README.md` is the
  front page, on GitHub and on PyPI, so it links by full address.
- `examples/`: the programs the language is designed against, one project per
  folder. `examples/README.md` lists what each one shows and how to try the
  hand-written expected datapacks in Minecraft.
- `src/beaconmc/`: the compiler. The table under "Architecture" in `PLAN.md`
  says which module is which stage.
- `tests/`: `test_*.py`, plus `tests/cases/` with source files that must fail
  with given messages (`errors/`) and whole projects (`projects/`).
  `tests/test_cases.py` explains the layout. Every part of the language has a
  project there with the pack it builds, and every message the compiler can
  give has a test. A new feature or message gets one too.
- `editors/vscode/`: the Visual Studio Code extension: a TextMate grammar,
  and plain JavaScript that finds `beaconmc` and starts the language server.
  It has tests of its own. Its `README.md` says how it is laid out. It needs
  Node.js and is not part of the Python package.
- `scripts/refresh_targets.py`: downloads a version's command tree again.
  It is not part of the package either.
- `CHANGELOG.md`: what someone using Beacon would notice, newest first. A
  change they would notice gets a line under "Unreleased".
- Source files for the Beacon language use the `.bcon` extension.
- The package publishes to PyPI as `beaconmc`. The command and the Python
  import name are `beaconmc` too. The language is still called Beacon.
- Project config for Beacon users is `beacon.toml`.

## Running the checks

The virtual environment is `.venv` (Python 3.12; `CONTRIBUTING.md` says how to
make it). Activate it first: Pyright only finds `pytest` when it is active.

```powershell
& .\.venv\Scripts\Activate.ps1; ruff check .; ruff format --check .; pyright; pytest -q
```

All four must pass before a task is ticked. `.github/workflows/ci.yml` runs
the same four on Windows and Linux with Python 3.12, 3.13 and 3.14, and the
extension's tests in a second job. The repository is at
`https://github.com/Omlettuce/Beacon` (it moved there from `WHYBRUHHH/Beacon`
on 2026-12-11; links name the new address). Both jobs passed on `main` for
the commit that set version 0.1.0 (`8f87827b`).

- `pytest --update-snapshots` rewrites the expected packs and messages from
  what the compiler produces now. Read every changed file before keeping it.
- An example the compiler can build gets an `expected/` folder and is added to
  `BUILDABLE_EXAMPLES` in `tests/test_cases.py`.
- `beaconmc build examples/hello` builds an example into `build/hello/` in its
  folder: `build/`, which git ignores, then the example's namespace. A new
  example sets `output` the same way.
- An example in `README.md` or `docs/` is a whole source file in a block
  marked `bcon`, and what it builds is shown in a block marked `mcfunction`,
  `json`, `files` or `messages`. `tests/test_docs.py` builds each one and
  compares.
  Its first lines explain the marks. A change to a message or to the output
  can fail there: correct the page, do not loosen the test.
- A new reserved word goes into the grammar in
  `editors/vscode/syntaxes/beacon.tmLanguage.json` too; `tests/test_vscode.py`
  fails until it does. `json` is not a reserved word: the lexer takes it as
  the start of a JSON file only as the first word on a line with a folder
  after it. After changing the grammar or the extension's code, run
  `npm test` in `editors/vscode/` (`npm install` once first). CI runs it in
  a job of its own.
- No test starts Visual Studio Code. After a change to the language server
  or to the code that starts it, try it in the editor: open
  `editors/vscode/` there and press `F5`.
- A test that needs a second Minecraft version asks for the fixture
  `another_version` in `tests/conftest.py`, which makes one up.
- A raw command in an example, a test project or a page has to be one
  Minecraft 1.21.1 accepts, or its build fails. The command tree in
  `src/beaconmc/targets/` is not edited by hand:
  `python scripts/refresh_targets.py 1.21.1` fetches it.
- `pip install -e ".[release]"` adds `build` and `twine`. `python -m build`
  then `twine check dist/*` makes and checks the files for PyPI.

## Conventions for compiler code

- Python 3.12+, managed with a virtual environment and `pyproject.toml`.
- Hand-written lexer and recursive-descent parser. No parser generators.
- AST and IR nodes are frozen dataclasses; use `match` to walk them.
- Type hints everywhere; code should pass Pyright in strict mode.
- Tests use `pytest`. Compiler output is tested with snapshot tests of the
  generated datapack.
- The core must not depend on Beet, Mecha or Bolt. The package has no
  runtime dependencies at all: the language server is written with the
  standard library.
- The core language is vanilla only. Origins support is an optional add-on
  module, planned for after v0.1.
- Beacon is a public tool: Java Edition only, MIT licensed, documented in
  Markdown (README plus `docs/`). Before v0.1, breaking changes are allowed but
  each one goes in the changelog.
- Every error shown to the user carries a source file, line and column. The
  one exception is a folder with no `beacon.toml`, where there is no file to
  point at.
- Messages are for people who write datapacks, not compilers: plain words,
  what was expected and what was found, and a hint that says what to do.
- A feature the compiler does not build yet must be a build error, never
  passed through in a way the finished feature would handle differently.

## Minecraft facts to respect

- First target is 1.21.1: data pack format 48, singular folder names
  (`function`, `tags/function`).
- Never hardcode version-specific behaviour outside the lowering stage and its
  capability table, which is `src/beaconmc/targets/features.toml`. A new
  thing the built pack needs from the game gets a row there and a line in
  `needs` in `commands.py`. Folder names are in
  `src/beaconmc/targets/<version>.toml`:
  the folder of each kind of JSON file, and the names a version no longer
  reads. The same file has the letters and tests of a selector and the
  values that are one word from a list, and `<version>.commands.json` beside
  it is the version's command tree. `commandcheck.py` reads commands against
  those, and how it measures each kind of value is written for 1.21.1.
- The owner builds Origins packs with heavy `.mcfunction` use (procedural
  animation). Origins content is JSON under `powers` and `origins` folders;
  confirm folder names against the owner's Origins build before relying on them.

## Windows notes

- Write source files as UTF-8 without a byte-order mark. PowerShell's
  `Set-Content -Encoding utf8` adds one; Mecha and most parsers reject it.
- Do not leave a shell's working directory inside a build output folder: it
  locks the folder and the next build fails.

## Working with the owner

- The owner is strong in Python, has JavaScript experience, and limited C# and Java.
- Prefer plain explanations and verified claims. Say when something was not tested.
