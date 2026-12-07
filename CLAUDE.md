# Beacon

Beacon is a compiler, written in Python, for a small language that produces
Minecraft datapacks. Read `PLAN.md` first: it holds the goals, decisions,
architecture and milestones. Keep it current when a decision changes.

## Current state

Milestones 1 (design by example) and 2 (walking skeleton) are finished, apart
from the owner's in-game check in task 2.15; milestone 3 (core language) is
next. The compiler in `src/beaconmc/` builds `void` functions without
parameters and `on load` / `on tick` blocks that contain raw commands. The
agreed syntax is defined in `docs/language.md` and summarised under "Language
decisions" in `PLAN.md`. Do not invent syntax beyond that in code or docs
without the owner agreeing first.

## Layout

- `PLAN.md`: the plan and decision log.
- `TASKS.md`: the numbered task checklist with dependencies. Tick a task when
  it is finished, never renumber, and only start a task once everything it
  "needs" is ticked.
- `docs/language.md`: the language reference draft. Section 10 lists details
  the owner has not confirmed one by one.
- `docs/output.md`: how functions, scores and storage are named in the built
  pack, and which parts have been run in Minecraft.
- `examples/`: the programs the language is designed against, one project per
  folder. `examples/README.md` lists what each one shows and how to try the
  hand-written expected datapacks in Minecraft.
- `src/beaconmc/`: the compiler. The table under "Architecture" in `PLAN.md`
  says which module is which stage.
- `tests/`: `test_*.py`, plus `tests/cases/` with source files that must fail
  with given messages (`errors/`) and whole projects (`projects/`).
  `tests/test_cases.py` explains the layout.
- Source files for the Beacon language use the `.bcon` extension.
- The package publishes to PyPI as `beaconmc`. The command and the Python
  import name are `beaconmc` too. The language is still called Beacon.
- Project config for Beacon users is `beacon.toml`.

## Running the checks

The virtual environment is `.venv` (Python 3.12; `README.md` says how to make
it). Activate it first: Pyright only finds `pytest` when it is active.

```powershell
& .\.venv\Scripts\Activate.ps1; ruff check .; ruff format --check .; pyright; pytest -q
```

All four must pass before a task is ticked. `.github/workflows/ci.yml` runs
the same four on Windows and Linux with Python 3.12, 3.13 and 3.14.

- `pytest --update-snapshots` rewrites the expected packs and messages from
  what the compiler produces now. Read every changed file before keeping it.
- An example the compiler can build gets an `expected/` folder and is added to
  `BUILDABLE_EXAMPLES` in `tests/test_cases.py`.
- `beaconmc build examples/hello` builds an example into its `build/` folder,
  which git ignores.

## Conventions for compiler code

- Python 3.12+, managed with a virtual environment and `pyproject.toml`.
- Hand-written lexer and recursive-descent parser. No parser generators.
- AST and IR nodes are frozen dataclasses; use `match` to walk them.
- Type hints everywhere; code should pass Pyright in strict mode.
- Tests use `pytest`. Compiler output is tested with snapshot tests of the
  generated datapack.
- The core must not depend on Beet, Mecha or Bolt.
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
  capability table.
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
