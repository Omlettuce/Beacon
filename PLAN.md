# Beacon plan

Beacon is a compiler for a small programming language that produces Minecraft
datapacks (`.mcfunction` files plus JSON). It is a modern successor to mcScript
and Minity Script.

## Goals

- Write datapack logic in one readable source language, in an ordinary editor.
- Compile to a valid datapack, first for Minecraft 1.21.1, later for other versions.
- Make in-game logic (if/else, loops, functions, maths) first-class, not a
  build-time trick.
- Be a public tool for the datapack community from the first release.
- Support the Origins mod through an optional add-on module.
- Give clear error messages that point at the source line.

## Why not just use Bolt

Bolt (on Beet) is the closest existing tool. Beacon exists to fix gaps found
while testing it:

- `while` on a score runs at build time and hangs instead of compiling to a loop.
- A variable named `score` is parsed as a command word.
- Commands are checked against a generic "1.21", not a specific version.
- No knowledge of Origins power types.
- Build-time and in-game code look the same, so it is easy to confuse them.

## Project decisions

Decided by the owner on 2026-12-07.

| Decision | Choice |
|---|---|
| Audience | Public tool from day one |
| Compiler written in | Python 3.12+ |
| Kind of tool | Standalone language with its own compiler |
| Edition | Java Edition only |
| First target | Minecraft 1.21.1 (data pack format 48, singular folder names) |
| Other versions | Start after the core language works; eventual floor is 1.13 |
| Origins mod | Optional add-on module; the core language is vanilla only |
| First release (v0.1) | Core language on vanilla, compiling to a 1.21.1 datapack |
| Editor support at v0.1 | VS Code syntax highlighting only; language server later |
| Install method | Python package on PyPI; standalone program later |
| Package name | `beaconmc`: one name for the PyPI package, the command and the Python import. Chosen by the owner at the start of milestone 2; it replaces `beacon-mc` with the command `beacon` |
| Source file extension | `.bcon` |
| Documentation | Markdown in the repo: README plus a `docs/` folder |
| Documentation pages | For people who write datapacks: `docs/getting-started.md`, `docs/guide.md`, `docs/commands.md` and `docs/limits.md`. The exact rules stay in `docs/language.md` and `docs/output.md`. An example on a page is a whole source file, marked so that `tests/test_docs.py` builds it and compares the output and messages the page shows with the compiler's |
| Contributions before v0.1 | Issues and discussion only; pull requests open after v0.1 |
| Licence | MIT (already in the repo) |

Defaults chosen without asking; change any of them freely:

| Decision | Choice |
|---|---|
| Project config file | `beacon.toml` |
| `beacon.toml` keys | `namespace` (required), `description` (default: empty) and `output` (the build folder; default `build`). `output` is relative to the project or an absolute path, so it can point into a world's `datapacks` folder. Any other key is an error |
| Where the examples build | Each example sets `output = "build/<namespace>"` (owner, 2026-12-08), so the folder that goes into a world's `datapacks` folder already has a name of its own. The default, and what `beaconmc init` writes, is still `build` |
| Namespace | Follows the rule for file names (`a-z`, `0-9`, `_`, starts with a letter). `minecraft` is refused |
| Output folder | Cannot be the project folder, a folder around it, or inside `src/` or `data/` |
| Stale files | The build writes `.beacon-manifest.json` into the output folder, listing its files. The next build removes the listed files it no longer makes. A file in the way that is not on the list and has different content stops the build; Beacon never overwrites or deletes a file it did not write |
| Features planned for later | `const`, `import` and `recursive` are build errors that say they are planned. Nothing the compiler does not build yet is passed through as text |
| No source files | A project without `.bcon` files builds (its `data/` folder is copied) with a warning |
| Commands | `beaconmc build [path]`, `beaconmc watch [path]` and `beaconmc init [path] [--namespace NAME]`. Without a path each works on the current folder |
| `beaconmc init` | Writes `beacon.toml`, `src/main.bcon` and a `.gitignore` that leaves out `build/`. The namespace is made from the folder's name (`My Pack` gives `my_pack`) unless `--namespace` gives one. It refuses a folder that already has a `beacon.toml`, never changes a file that is already there, and writes no `src/main.bcon` when `src/` already holds `.bcon` files |
| `beaconmc watch` | Builds, then looks at `beacon.toml`, `src/` and `data/` four times a second and builds again when a file was changed, added or removed. It waits until the files have stopped changing, keeps running after a build that failed, and stops on Ctrl+C. It is written with the standard library alone, so there is still no runtime dependency |
| Exit codes | 0 built, `init` finished or `watch` stopped; 1 the build failed; 2 wrong usage, no `beacon.toml`, or `init` refused |
| What one build reports | Every mistake it can find in `beacon.toml` and the source files. The hand-written `data/` folder is only read, and the output folder only written, once those have no errors, so a problem there is reported by a later build |
| A file that cannot be read or written | A build error like any other, at line 1 of the file, with the reason the system gave. For the output folder it points at `output` in `beacon.toml` and says that part of the pack may have been written |
| Message format | `file:line:column: error: message`, then the source line with a marker under the problem, then an optional hint. Paths are relative to the project folder |
| Packaging | Hatchling build backend; version `0.1.0` (it was `0.1.0.dev0` until the first release was prepared); no runtime dependencies. The source archive carries `src/`, `tests/`, `examples/` and `docs/`. `pip install -e ".[release]"` adds `build` and `twine`, which make and check the files for PyPI |
| Editor support, as built | `editors/vscode/`: a TextMate grammar with tests of its own (`npm test` there). It is not part of the Python package. `tests/test_vscode.py` fails when a reserved word is missing from the grammar |
| Stability before 1.0 | Breaking changes allowed, each listed in a changelog |
| Parser | Hand-written lexer and recursive descent |
| Dependencies on Beet/Mecha | None in the core |
| Python tooling | `pyproject.toml`, Pyright strict, Ruff, `pytest` |
| Layout of an example | A whole project in `examples/<name>/`; a hand-written expected datapack, where there is one, in `examples/<name>/expected/` |
| Names in the built pack | Functions, scores and storage are named as set out in `docs/output.md` |

## Language decisions

Decided by the owner on 2026-12-07. The full definition, with the grammar, is
in `docs/language.md`. This section is the summary.

### Shape of the language

| Decision | Choice |
|---|---|
| Blocks | Curly braces |
| Raw commands | A line starting with `/` is a Minecraft command |
| Variable declarations | Type first: `int angle = 0` |
| Function declarations | Return type first: `int double(int x) { ... }`, `void dash() { ... }` |
| Execute contexts | Bare modifiers as block headers: `as @a at @s { ... }` |
| `if` conditions | Always in parentheses, the same as `while` and `for`: `if (@s.cooldown > 0) { ... }` |
| Minecraft tests | Ordinary `if` statements that can have `else`, with the test inside the parentheses: `if (entity @e[type=zombie,distance=..5]) { ... } else { ... }` |
| Build time or in game | Everything runs in game unless marked `const` (`const int N = 4`, `const for ...`) |
| Build-time loops | `const for` takes the same C-style header as the in-game `for`: `const for (int i = 0; i < N; i += 1) { ... }` |
| Comments | `#` starts a comment and runs to the end of the line. Inside a command line, parentheses or selector brackets, and in a block header before its `{`, `#` is not a comment, so Minecraft tags such as `#minecraft:logs` work |
| Per-entity values | Declared with `entity int cooldown`, used as `@s.cooldown` |
| Parameters and locals | Fixed scoreboard slots; the compiler rejects recursion. An opt-in `recursive` marker using a call stack comes after v0.1 |
| Types at v0.1 | `int` and `bool` only; fixed-point decimals are the next milestone |
| Entry points | `on load { ... }` and `on tick { ... }` blocks; several are allowed |
| Order of entry points | Top to bottom within a file, then files in alphabetical path order |
| In-game loops | `while (cond) { ... }` and C-style `for (int i = 0; i < 10; i += 1) { ... }`, both with parentheses |
| Inserting values into commands | `${name}`, which can also hold an expression such as `${i * 2}`. Constants are pasted in at build time (in v0.1 that is a number, `true` or `false` written out; `const` comes later); in-game values use Minecraft macros behind the scenes. The compiler warns when it sees Minecraft's own `$(name)` form in a command |
| Statement endings | End of line; no semicolons (except inside a loop header) |
| Using other files | The whole project is visible from every file, by folder path: `tail.anim.swing()` |
| Namespaces | One namespace per project, set in `beacon.toml`; folder and file names become the function path (`src/tail/anim.bcon` + `swing` -> `mypack:tail/anim/swing`) |
| Hand-written files | A normal `data/` folder in the project is copied into the output; a collision with a generated file is an error |
| Hand-written load and tick tags | Merged with the tags Beacon generates. The hand-written entries run first, then Beacon's `on load` / `on tick` blocks; on load, Beacon's setup function still runs before everything. Other keys in the hand-written file, such as `replace`, are kept |

### Settled from the examples (task 1.4)

| Decision | Choice |
|---|---|
| Operators | C-style symbols and precedence: `!` and unary `-`, then `* / %`, then `+ -`, then `< <= > >=`, then `== !=`, then `&&`, then `\|\|`. Assignments (`=`, `+=`, `-=`, `*=`, `/=`, `%=`) are statements. No `++` or `--` |
| Division and remainder | Round down, exactly as Minecraft's own operations do (and Python's `//` and `%`): `-7 / 2` is `-4`, `-7 % 2` is `1`. Rounding toward zero was chosen first and then dropped, so the compiler adds nothing |
| `else if` | Allowed |
| `break` and `continue` | Both are in v0.1 |
| `return` | Always leaves the whole function, also from inside a loop or an `as` block (the remaining entities are skipped) |
| Loops that move | The last part of a loop header is the change: assignments and moves separated by commas. `while (steps < 100 && !hit; positioned ^ ^ ^0.1) { ... }` and `for (int i = 0; i < 100; i += 1, positioned ^ ^ ^0.1) { ... }`. The change runs before each repeat, and moves add up |
| Combining tests | A Minecraft test counts as a `bool`, so `!`, `&&` and `\|\|` work on tests and mix them with values: `if (!block ~ ~ ~ #minecraft:air && @s.cooldown == 0)` |
| Top-level variables on load | A variable with a starting value is set back to it on every load and `/reload`. One without a starting value keeps its value and reads 0 at first |
| Local variables | Live until the closing brace of their block and must have a starting value |
| Reusing names | Inside one function a new variable cannot take a name still in use there. It may share a name with a top-level variable, which it then hides |
| Parameters | May be assigned to. Only the function's own copy changes |
| Unset per-entity values | Read as 0 (`false` for a `bool`) everywhere |
| Values fed by a statistic | `entity int zombie_kills tracks minecraft.killed:minecraft.zombie`. Writable unless Minecraft itself forbids it (`health`, `xp`, `level`, `food`, `air`, `armor`), which is a build error |
| Reading through a selector | Needs a selector that matches one entity (`@s`, `@p`, `@r`, `@n`, or `limit=1`); anything else is a build error. Writing may go through any selector: `@a.rewards = 0` |
| Values in other files | By folder path, like functions: `game.round.number`, and after the selector for per-entity values: `@s.game.players.lives` |
| Names | Files, folders and functions use `a-z`, `0-9` and `_` and start with a letter. Variables, constants and per-entity values may also use capitals. None of them can be a reserved word |
| Calling Beacon functions from commands | By the generated path, `/function <namespace>:<file path>/<name>`. The compiler does not check names inside raw commands |
| `${...}` on in-game values | May hold any `int` or `bool` expression in v0.1. A `bool` is inserted as `1` or `0` |
| Long commands | A command continues on the next line only after a backslash at the end of the line. An open `{` or `[` does not continue a command; that rule was agreed first and then dropped. A command line cannot end with a comment |
| Plain text in commands | `\${` means the two characters `${`, not the start of an insertion |

### Settled after milestone 3 (2026-12-08)

Two questions came up while the compiler for the whole language was built.
The owner decided both.

| Decision | Choice |
|---|---|
| Files and folders named with a reserved word | A build error with a hint to rename: `src/data.bcon`, `src/items/sword.bcon`. Other files could not reach them, because `data.bump()` starts with a reserved word. Allowing a reserved word inside a path was the other option; it can still be added later without breaking anything |
| `#` in the header of a context block | Part of the header up to the `{` that opens the block, so `as @a at @s if block ~ ~-1 ~ #minecraft:logs {` works. A comment can follow the `{`, but cannot sit between the header and its `{`. A `#` that stands alone there gets a warning |

Illustration of the decisions above (full programs are in `examples/`):

```
const int SEGMENTS = 4
entity int cooldown

void dash() {
    if (@s.cooldown > 0) {
        /tellraw @s "Not ready"
    } else {
        @s.cooldown = 100
        /effect give @s speed 2 3
    }
}

int double(int x) {
    return x * 2
}

void sparkle() {
    const for (int i = 0; i < SEGMENTS; i += 1) {
        /particle flame ~ ~${i} ~
    }
}

on tick {
    as @a at @s {
        if (@s.cooldown > 0) {
            @s.cooldown -= 1
        }
    }
}
```

The reference draft also had to fill in some smaller points that nobody
decided one by one, such as which words are reserved. They are listed in
section 10 of `docs/language.md` for the owner to review.

## Language decisions still open

- How add-on modules (such as Origins) plug into the compiler (after v0.1).
- The build-time features of milestone 5, including whether `${...}` works
  inside a selector in a block header (task 5.1).

## Architecture

```
source -> lexer -> parser -> syntax tree
       -> declarations -> analysis (names, types) -> checked tree -> call graph check
       -> lowering -> IR (version-neutral) -> command text (per target version)
       -> datapack files
```

- The IR keeps everything above it unaware of Minecraft versions.
- Version data (pack formats, command trees) comes from data files, not hardcoded.
- The checking stages (parser, declarations, analysis, call graph) all run
  even when an earlier one reported errors, on what could be read, so one
  build shows the mistakes of all of them. Lowering only runs when there were
  none.

As built in milestones 2 and 3, following the task names in `TASKS.md`: the
stage called *lowering* (`lower.py`) turns the checked tree into the IR.
`commands.py` turns each IR instruction into the command text of 1.21.1, and
the *emitter* (`emit.py`) puts the files together, reading the pack format and
folder names from the target data file (`targets/1.21.1.toml`).

For milestone 8: `commands.py` is the only place that spells commands, so it
is where a capability table will be consulted. The IR itself leans on two
things older versions do not have, macro functions (1.20.2) and `return run`
(1.20.3). Lowering will need another way to write those for older targets.

| Module in `src/beaconmc/` | Stage |
|---|---|
| `source.py`, `diagnostics.py` | Source files, positions, errors and how they are printed |
| `project.py`, `naming.py` | `beacon.toml`, finding `.bcon` files, the rules for names |
| `lexer.py`, `syntax.py`, `parser.py` | Tokens, the syntax tree, the parser with error recovery |
| `declarations.py` | The project-wide table of functions, top-level variables and per-entity values; names declared twice |
| `analysis.py`, `checked.py` | Name lookup, scopes and types; the checked tree, in which every name is resolved and every expression has a type |
| `callgraph.py` | Which function calls which; the recursion check |
| `ir.py`, `lower.py` | The IR with its text dump and its checker; checked tree to IR |
| `commands.py` | IR instructions to command text for 1.21.1 |
| `target.py`, `targets/` | Per-version data |
| `emit.py` | The pack in memory, copying `data/`, merging tags, writing and cleaning the output folder |
| `compiler.py`, `cli.py` | The whole pipeline; the `beaconmc` command |
| `scaffold.py`, `watch.py` | The files `beaconmc init` writes; noticing changed files for `beaconmc watch` |

## How constructs become commands

The names used in the built pack are in `docs/output.md`.

| Construct | Lowers to |
|---|---|
| `int` or `bool` variable | A score in the objective `<namespace>.vars`, held by a fake player named after the variable |
| Per-entity value | Its own objective, `<namespace>.<file>.<name>` |
| Strings, floats, lists (after v0.1) | `data storage` |
| `if` / `else` | `execute if ... run function`, condition stored once in a flag. A block of one command stays on the `execute` line |
| `&&` | The `if` parts of one `execute` |
| `\|\|`, and a function call on the right of `&&` | Worked out into a score first. A right-hand side that calls a function goes into a function of its own, which only runs when the left side has not decided the answer |
| `while` / `for` (in game) | Generated function that calls itself |
| A move in a loop | The self-call is wrapped in the move: `execute positioned ^ ^ ^0.1 if ... run function <loop>` |
| `return`, `break`, `continue` | Minecraft's `return` command leaves the generated function. When more than one function has to be left, a flag score is set first and every function on the way out tests it after its call |
| Function arguments and results | Copied into the called function's parameter scores; the result comes back in the score `#return`. The `return` command only leaves a function early (the `return run` form needs 1.20.3 or later) |
| `/` and `%` | Minecraft's own `scoreboard players operation` (`/=` and `%=`), with nothing added |
| `${...}` on an in-game value | The value is copied into storage, then a one-line macro function runs (1.20.2 or later) |
| `as` / `at` blocks | `execute as ... at ... run function` |
| Load and tick entry points | Function tags, with a generated setup function first in the load tag |

## Milestones

The task-level checklist, with numbered tasks, subtasks and dependencies, is in
`TASKS.md`. This section is the summary.

### Towards v0.1

1. **Design by example.** Write 8 to 10 real programs in candidate syntax
   (kill counter, cooldown, raycast, a procedural-animation tail). Settle the
   open language decisions from them.
2. **Walking skeleton.** Functions containing raw commands compile to a valid
   1.21.1 datapack through `beaconmc build`. Load and tick tags work.
3. **Core language.** Integer and boolean variables, expressions, `if`/`else`,
   in-game loops, function calls, `as`/`at` blocks, per-entity values, and
   inserting in-game values into commands with `${...}`.
4. **Release readiness.** Errors with source positions, watch mode, VS Code
   syntax highlighting, README and `docs/` language guide, changelog, published
   to PyPI as `beaconmc`. Ship v0.1.

### After v0.1

5. **Build-time features.** Constants, build-time loops, imports, inline JSON
   resources.
6. **Origins module.** Typed powers and origins as an optional add-on.
7. **Maths for animation.** Fixed-point numbers, vectors, trigonometry helpers.
8. **More versions.** Capability table; newer versions first, then back to 1.13.
9. **Polish.** Language server, command validation, optimiser, standard
   library, standalone program.

## Status

- Milestone 1 (design by example) is finished. The nine example programs are
  in `examples/`, the language reference draft is `docs/language.md`, and the
  output conventions are in `docs/output.md`.
- Three hand-written expected datapacks (cooldown, maths, raycast) ran
  correctly in Minecraft 1.21.1 on 2026-12-07. Two lines were added to the end
  of the maths demo afterwards (`-7 / 2` and `-7 % 2`). `docs/output.md` lists
  what has and has not been tried.
- The owner loaded the packs the compiler builds from the eight v0.1 examples
  in Minecraft 1.21.1 and checked them against the table in
  `examples/README.md`: task 3.18.2, ticked on 2026-12-08, and task 3.18 with
  it. That table includes the Hello pack, which is what task 2.15 asks for,
  but the box of 2.15 itself has not been ticked.
- Milestone 2 (walking skeleton) is finished, apart from the box of task 2.15
  (see the line above). `beaconmc build` compiles `void`
  functions without parameters and `on load` / `on tick` blocks that contain
  raw commands into a 1.21.1 datapack, copies the project's `data/` folder,
  and merges hand-written load and tick tags. The `hello` and `mixed` examples
  build, and their packs are checked by snapshot tests.
- Decided by the owner at the start of milestone 2 (2026-12-07): the package,
  the command and the Python import are all named `beaconmc`; and in a merged
  load or tick tag the hand-written entries run before Beacon's blocks.
- Milestone 3 (core language) is finished. The compiler builds the whole
  v0.1 language in `docs/language.md`. All eight v0.1 examples build
  (`cooldown`, `countdown`, `hello`, `kill_counter`, `maths`, `mixed`,
  `multifile`, `raycast`) and their packs are kept as snapshots; `tail` needs
  `const`, which is milestone 5, and stops with a build error that says so.
- For `cooldown`, `maths` and `raycast` the compiler builds the same commands
  as the packs written by hand in milestone 1. The only line that differs is
  the comment at the top of the setup function.
- Tests: one project per part of the language under `tests/cases/projects/`,
  each with the pack it builds, and every error and warning the compiler can
  give has a test. The packs were read line by line against their sources
  when they were first made.
- On GitHub: the work of milestones 3 and 4 was merged into `main` on
  2026-12-08 (commit `a6e885dc`). The workflow passed for it: the four checks
  on Windows and Linux with Python 3.12, 3.13 and 3.14, and the job that tests
  and packages the VS Code extension, which ran there for the first time. It
  also passed for the commit that set version 0.1.0 (`8f87827b`).
- The repository is at `https://github.com/Omlettuce/Beacon`. It was at
  `WHYBRUHHH/Beacon` until 2026-12-11. GitHub sends the old address on to the
  new one, but that stops if someone else takes the old account name, so
  every link in the pages, in `pyproject.toml` and in the extension's
  `package.json` names the new address. The owner also changed the name the
  project is published under: the author in `pyproject.toml` and the
  copyright line in the two `LICENSE` files say `Omlettuce`, where they said
  `WHYBRUHH`.
- Not verified: the owner reports that the name `beaconmc` is free on PyPI;
  it was not checked from here. The parts of the language that no example
  uses (`continue`, and a `return`, `break` or `continue` that has more than
  one function to leave, among others) have not been run in the game; section
  7 of `docs/output.md` lists them.
- Every generated function starts with the comment naming its source line,
  the blocks generated in milestone 3 included, which is what task 4.2.1 asks
  for.
- Two questions about syntax came up during milestone 3. The owner decided
  both on 2026-12-08 and both are built (task 3.19); they are under "Settled
  after milestone 3" above. The smaller points the compiler had to settle are
  items 17 to 26 in section 10 of `docs/language.md`.
- Milestone 4 (release readiness) was started on 2026-12-08. Finished:
  the error message pass (4.1), readable output (4.2), `beaconmc init` (4.3),
  `beaconmc watch` (4.4), the documentation (4.6), the changelog,
  `CONTRIBUTING.md` and issue templates (4.7), and the package metadata with
  a trial build (4.8.1, 4.8.2). The VS Code extension is written, tested and
  packaged, and the owner has looked at it in the editor (4.5.1 to 4.5.4).
- What was checked in milestone 4, and how:
  - Every message was read again. Each one that could say what to do now has
    a hint, a name or a path that is nearly right gets "Did you mean ...?",
    and a file that cannot be read or written is an error with a position
    instead of a Python traceback. Each has a test.
  - `init` and `watch` have unit tests and were also run as the installed
    command: a new project built at once, and `watch` rebuilt after a failed
    build, after the fix, and after a new file in `data/`.
  - The wheel and the source archive were built and passed `twine check`.
    Installed into clean environments with Python 3.12 and 3.14 on Windows,
    the command built all eight v0.1 examples into exactly the packs kept in
    `expected/`.
  - Readable output (4.2) needed no change to the compiler. It is now held
    in place by `tests/test_readable_output.py`: every generated function of
    every test project and example (271 of them) starts with a comment whose
    file, line and text are really in the source; a build run as a separate
    process under another `PYTHONHASHSEED` writes the same pack, so no name
    depends on the order Python gives a set; and code added to a project
    does not rename or change the functions that were there. The snapshot
    tests were also run once under five hash seeds.
  - The documentation (4.6) is the README and four new pages in `docs/`:
    `getting-started.md`, `guide.md`, `commands.md` and `limits.md`. Every
    example in them is a whole source file that `tests/test_docs.py` builds,
    and each piece of output or message a page shows is compared with what
    the compiler gives. The test was checked by changing a page in five ways;
    it failed each time. What the pages say about Minecraft itself (where
    the `datapacks` folder is, what `/reload` does, the command limit of a
    tick) is not something a test here can check.
  - The grammar of the VS Code extension has tests for each part of the
    language, and was run over all 46 `.bcon` files in `examples/` and
    `tests/cases/projects/`: no reserved word turned up where the grammar did
    not expect one, and every `#` was a comment exactly where the language
    says it is. The packaged `.vsix` installs into an empty VS Code 1.149
    profile. The owner installed it on 2026-12-08, looked at the colours in
    the editor and found nothing wrong (4.5.4).
- Published for trial on 2026-12-08, by the owner:
  - The extension is on the Visual Studio Marketplace as
    `Omlettuce.beacon-language`, version 0.1.0 (4.5.5). The Marketplace
    refused the display name "Beacon" because another extension has it, so
    it is shown there as "Beacon Datapack Language". In the editor the
    language is still listed as "Beacon". The Marketplace's own listing was
    read from here; installing it from the Marketplace was not tried.
  - `beaconmc 0.1.0.dev0` is on TestPyPI (4.8.3). The wheel and the source
    archive there have the same SHA-256 sums as the files in `dist/`.
    Installing it from TestPyPI with `pip` was not tried.
- The release check (4.9), started on 2026-12-08:
  - 4.9.1 is done. That same wheel was installed into empty environments
    with Python 3.12 and 3.14, with nothing else in them. The installed
    command built the eight v0.1 examples into exactly the packs kept in
    `expected/`, each into `build/<namespace>`, and a second build wrote
    nothing. `tail` stopped with the error that says `const` is planned and
    wrote no pack.
  - 4.9.2: the owner loaded the built example packs in the game before this
    check and said on 2026-12-11 that it counts. The compiler and the
    `expected/` packs had not changed in between, and the packs of 4.9.1 are
    byte for byte the ones in `expected/`. They were not loaded again.
  - 4.9.3: nothing was found that blocks the release.
- Prepared for the release (4.10) on 2026-12-11:
  - The version is `0.1.0`, the changelog entry is headed
    `0.1.0 - 2026-12-11` with an empty "Unreleased" above it, and the notes
    that said the package was not on PyPI are out of `README.md` and
    `docs/getting-started.md`. If the upload happens on another day, change
    the date in the changelog.
  - `dist/` holds `beaconmc-0.1.0-py3-none-any.whl` and
    `beaconmc-0.1.0.tar.gz` and nothing else. They were built again twice
    on 2026-12-11: once after the links changed to the repository's new
    address, and once after the author and the licence name changed to
    `Omlettuce`. Nothing had been uploaded to PyPI in between. Both pass
    `twine check`. The modules in the wheel are the same, byte for byte, as
    in the wheel on TestPyPI and as in `src/`, and no file in either archive
    names the old address or the old name.
  - The check of 4.9.1 was run again on that wheel, with Python 3.12 and
    3.14: every example built into its `expected/` pack. The tests in the
    unpacked source archive pass against its own copy of the compiler (801
    passed; the 52 skipped are the ones that need files which are only in
    the repository).
- Not done in milestone 4 yet (4.10, the owner's):
  - Upload the two files in `dist/` to PyPI, with a token from an account
    on pypi.org. A file built after any later change is another file: run
    the check again before uploading it.
  - Tag the commit the files in `dist/` were built from as `v0.1.0` and
    publish a GitHub release for it with the changelog entry. That is the
    commit with the links to the new address, not `8f87827b`.
- For after the release:
  - The extension's page on the Marketplace was uploaded before the
    repository moved, so its links name the old address. They change when a
    new version of the extension is uploaded; the same version number cannot
    be uploaded twice.
  - `CONTRIBUTING.md` is headed "Before version 0.1: issues and discussion
    only" and says pull requests open once 0.1 is published. The owner
    decides what it says from then on.
  - `docs/language.md` and `docs/output.md` still say "draft" in their
    titles. Section 10 of the reference lists 26 details the owner has not
    confirmed one by one.
  - The development environment still reports `0.1.0.dev0` for
    `beaconmc --version` until `pip install -e ".[dev]"` is run again.
