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
| Contributions before v0.1 | Issues and discussion only; pull requests open after v0.1 |
| Licence | MIT (already in the repo) |

Defaults chosen without asking; change any of them freely:

| Decision | Choice |
|---|---|
| Project config file | `beacon.toml` |
| `beacon.toml` keys | `namespace` (required), `description` (default: empty) and `output` (the build folder; default `build`). `output` is relative to the project or an absolute path, so it can point into a world's `datapacks` folder. Any other key is an error |
| Namespace | Follows the rule for file names (`a-z`, `0-9`, `_`, starts with a letter). `minecraft` is refused |
| Output folder | Cannot be the project folder, a folder around it, or inside `src/` or `data/` |
| Stale files | The build writes `.beacon-manifest.json` into the output folder, listing its files. The next build removes the listed files it no longer makes. A file in the way that is not on the list and has different content stops the build; Beacon never overwrites or deletes a file it did not write |
| `${` before milestone 3 | A `${` in a command is a build error until inserting values is built, so no pack is ever built with one left in as text. `\${` already works |
| No source files | A project without `.bcon` files builds (its `data/` folder is copied) with a warning |
| Exit codes | 0 built, 1 the build failed, 2 wrong usage or no `beacon.toml` |
| Message format | `file:line:column: error: message`, then the source line with a marker under the problem, then an optional hint. Paths are relative to the project folder |
| Packaging | Hatchling build backend; version `0.1.0.dev0` until the first release; no runtime dependencies |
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
| Comments | `#` starts a comment and runs to the end of the line. Inside a command line, parentheses or selector brackets `#` is not a comment, so Minecraft tags such as `#minecraft:logs` work |
| Per-entity values | Declared with `entity int cooldown`, used as `@s.cooldown` |
| Parameters and locals | Fixed scoreboard slots; the compiler rejects recursion. An opt-in `recursive` marker using a call stack comes after v0.1 |
| Types at v0.1 | `int` and `bool` only; fixed-point decimals are the next milestone |
| Entry points | `on load { ... }` and `on tick { ... }` blocks; several are allowed |
| Order of entry points | Top to bottom within a file, then files in alphabetical path order |
| In-game loops | `while (cond) { ... }` and C-style `for (int i = 0; i < 10; i += 1) { ... }`, both with parentheses |
| Inserting values into commands | `${name}`, which can also hold an expression such as `${i * 2}`. Constants are pasted in at build time; in-game values use Minecraft macros behind the scenes. The compiler warns when it sees Minecraft's own `$(name)` form in a command |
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
| Names | Files, folders and functions use `a-z`, `0-9` and `_` and start with a letter. Variables, constants and per-entity values may also use capitals |
| Calling Beacon functions from commands | By the generated path, `/function <namespace>:<file path>/<name>`. The compiler does not check names inside raw commands |
| `${...}` on in-game values | May hold any `int` or `bool` expression in v0.1. A `bool` is inserted as `1` or `0` |
| Long commands | A command continues on the next line only after a backslash at the end of the line. An open `{` or `[` does not continue a command; that rule was agreed first and then dropped. A command line cannot end with a comment |
| Plain text in commands | `\${` means the two characters `${`, not the start of an insertion |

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
source -> lexer -> parser -> AST -> analysis (names, types)
       -> IR (version-neutral) -> lowering (per target version) -> datapack files
```

- The IR keeps everything above it unaware of Minecraft versions.
- Lowering consults a capability table for the target version.
- Version data (pack formats, command trees) comes from data files, not hardcoded.

As built in milestone 2, following the task names in `TASKS.md`: the stage
called *lowering* (`lower.py`) turns syntax trees into the IR, and the
*emitter* (`emit.py`) turns the IR into files, reading the pack format and
folder names from the target data file (`targets/1.21.1.toml`). The diagram
above puts lowering after the IR. Which stage turns IR instructions into
command text is still to be settled, when the IR gets real instructions in
task 3.9.

| Module in `src/beaconmc/` | Stage |
|---|---|
| `source.py`, `diagnostics.py` | Source files, positions, errors and how they are printed |
| `project.py`, `naming.py` | `beacon.toml`, finding `.bcon` files, the rules for names |
| `lexer.py`, `syntax.py`, `parser.py` | Tokens, the syntax tree, the parser with error recovery |
| `declarations.py` | The table of functions; duplicate names |
| `ir.py`, `lower.py` | The IR with its text dump; syntax trees to IR |
| `target.py`, `targets/` | Per-version data |
| `emit.py` | The pack in memory, copying `data/`, merging tags, writing and cleaning the output folder |
| `compiler.py`, `cli.py` | The whole pipeline; the `beaconmc` command |

## How constructs become commands

The names used in the built pack are in `docs/output.md`.

| Construct | Lowers to |
|---|---|
| `int` or `bool` variable | A score in the objective `<namespace>.vars`, held by a fake player named after the variable |
| Per-entity value | Its own objective, `<namespace>.<file>.<name>` |
| Strings, floats, lists (after v0.1) | `data storage` |
| `if` / `else` | `execute if ... run function`, condition stored once in a flag |
| `while` / `for` (in game) | Generated function that calls itself |
| A move in a loop | The self-call is wrapped in the move: `execute positioned ^ ^ ^0.1 if ... run function <loop>` |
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
  of the maths demo afterwards (`-7 / 2` and `-7 % 2`); those have not been
  run in the game. `docs/output.md` lists what has and has not been tried.
- Milestone 2 (walking skeleton) is finished except for task 2.15, the owner's
  check of the built Hello pack in Minecraft. `beaconmc build` compiles `void`
  functions without parameters and `on load` / `on tick` blocks that contain
  raw commands into a 1.21.1 datapack, copies the project's `data/` folder,
  and merges hand-written load and tick tags. The `hello` and `mixed` examples
  build, and their packs are checked by snapshot tests.
- Decided by the owner at the start of milestone 2 (2026-12-07): the package,
  the command and the Python import are all named `beaconmc`; and in a merged
  load or tick tag the hand-written entries run before Beacon's blocks.
- Not verified: `beaconmc` has not been checked for being free on PyPI. The
  GitHub Actions workflow has not run, because nothing has been pushed; the
  same checks pass locally on Windows with Python 3.12, 3.13 and 3.14. No pack
  built by the compiler has been loaded in Minecraft yet.
- Every generated function already starts with the comment naming its source
  line, which task 4.2.1 asks for. That task stays open until the blocks
  generated in milestone 3 have it too.
- Milestone 3 (core language) is next, starting with task 3.1.
