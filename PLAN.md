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
| Contributions | Before v0.1: issues and discussion only. Since 0.1.0 was released, pull requests are open (owner, 2026-12-11): a fix can come straight as one, a change to the language needs an issue first |
| Licence | MIT (already in the repo) |

Defaults chosen without asking; change any of them freely:

| Decision | Choice |
|---|---|
| Project config file | `beacon.toml` |
| `beacon.toml` keys | `namespace` (required), `description` (default: empty), `output` (the build folder; default `build`), `target`, `mod_commands` (a list of the commands mods add; default: none), `modules` (the modules switched on; default: none) and the table `[origins]` (the Origins module's settings). `output` is relative to the project or an absolute path, so it can point into a world's `datapacks` folder. Any other key is an error |
| Where the examples build | Each example sets `output = "build/<namespace>"` (owner, 2026-12-08), so the folder that goes into a world's `datapacks` folder already has a name of its own. The default, and what `beaconmc init` writes, is still `build` |
| Namespace | Follows the rule for file names (`a-z`, `0-9`, `_`, starts with a letter). `minecraft` is refused |
| Output folder | Cannot be the project folder, a folder around it, or inside `src/` or `data/` |
| Stale files | The build writes `.beacon-manifest.json` into the output folder, listing its files. The next build removes the listed files it no longer makes. A file in the way that is not on the list and has different content stops the build; Beacon never overwrites or deletes a file it did not write |
| Features planned for later | `recursive` is a build error that says it is kept for later. `const` and `import` were too, until milestone 5 built them. Nothing the compiler does not build yet is passed through as text |
| No source files | A project without `.bcon` files builds (its `data/` folder is copied) with a warning |
| Commands | `beaconmc build [path]`, `beaconmc watch [path]` and `beaconmc init [path] [--namespace NAME] [--module origins]`. Without a path each works on the current folder. `beaconmc lsp` is the language server, which an editor starts |
| `beaconmc init` | Writes `beacon.toml`, `src/main.bcon` and a `.gitignore` that leaves out `build/`. The `beacon.toml` shows `mod_commands` as a comment. The namespace is made from the folder's name (`My Pack` gives `my_pack`) unless `--namespace` gives one. It refuses a folder that already has a `beacon.toml`, never changes a file that is already there, and writes no `src/main.bcon` when `src/` already holds `.bcon` files. `--module origins` switches the module on, makes the first program a power and an origin, and writes `data/origins/origin_layers/origin.json`, but only with that program |
| `beaconmc watch` | Builds, then looks at `beacon.toml`, `src/` and `data/` four times a second and builds again when a file was changed, added or removed. It waits until the files have stopped changing, keeps running after a build that failed, and stops on Ctrl+C. It is written with the standard library alone, so there is still no runtime dependency |
| Exit codes | 0 built, `init` finished or `watch` stopped; 1 the build failed; 2 wrong usage, no `beacon.toml`, or `init` refused. `beaconmc lsp` ends with 0 after the editor's `shutdown` and `exit`, and with 1 when the editor went away without them |
| What one build reports | Every mistake it can find in `beacon.toml` and the source files. The hand-written `data/` folder is only read, and the output folder only written, once those have no errors, so a problem there is reported by a later build |
| A file that cannot be read or written | A build error like any other, at line 1 of the file, with the reason the system gave. For the output folder it points at `output` in `beacon.toml` and says that part of the pack may have been written |
| Message format | `file:line:column: error: message`, then the source line with a marker under the problem, then an optional hint. Paths are relative to the project folder |
| Packaging | Hatchling build backend; version `0.2.0` (`0.1.0` was the first release); no runtime dependencies. The source archive carries `src/`, `tests/`, `examples/` and `docs/`. `pip install -e ".[release]"` adds `build` and `twine`, which make and check the files for PyPI |
| Editor support, as built | The language server is part of the compiler: `beaconmc lsp` reports what a build reports for the text in the editor, and answers go to definition, hover and completion. `editors/vscode/` is the Visual Studio Code extension: a TextMate grammar, and a few files of plain JavaScript that find `beaconmc` and start the server through Microsoft's `vscode-languageclient`. It has tests of its own (`npm test` there) and is not part of the Python package. `tests/test_vscode.py` fails when a reserved word is missing from the grammar, or when the extension's settings, command, files and page stop agreeing with each other |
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
| Types at v0.1 | `int` and `bool` only. `string`, which only a constant can be, came with milestone 5. `float`, a number with three decimal places, came with milestone 7 |
| Entry points | `on load { ... }` and `on tick { ... }` blocks; several are allowed |
| Order of entry points | Top to bottom within a file, then files in alphabetical path order |
| In-game loops | `while (cond) { ... }` and C-style `for (int i = 0; i < 10; i += 1) { ... }`, both with parentheses |
| Inserting values into commands | `${name}`, which can also hold an expression such as `${i * 2}`. Constants are pasted in at build time (a number, `true` or `false` written out, a `const`, or a calculation on those); in-game values use Minecraft macros behind the scenes. The compiler warns when it sees Minecraft's own `$(name)` form in a command |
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
| Calling Beacon functions from commands | By the generated path, `/function <namespace>:<file path>/<name>`. The compiler does not check names inside raw commands, also now that it checks their shape |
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

### Settled for milestone 5 (2026-12-11)

The design round for the build-time features (task 5.1). The owner chose each
of these from options that were shown with code.

| Decision | Choice |
|---|---|
| What a constant is worked out from | Numbers, `true`, `false`, text in quotes, other constants and the operators. Nothing from the game: no variable, per-entity value, function call or Minecraft test |
| `const if` | `const if (...) { ... } else { ... }` picks one block while building and leaves the other out of the pack. Both blocks are checked for mistakes first, so a typo in the block that is left out is still a build error |
| Build-time text | A third type, `string`, written in quotes. `${...}` inside the quotes pastes a constant in, the same as in a command: `const string segment = "${TAG}_${i}"`. For now a `string` can only be a constant |
| Inline JSON | `json <folder> <name> { ... }` at the top level of a file. `<folder>` is the datapack folder for that kind of file: `predicate`, `tags/block`, or one a mod adds, such as `powers`. The file goes where a function would, so `json predicate is_sneaking` in `src/main.bcon` is `<namespace>:main/is_sneaking`. `${...}` pastes constants into the JSON |
| `import` | `import game.players` lets a file write `players.` for `game.players.`, and `import game.players as p` gives the file a name of the writer's choosing. The full path keeps working |
| `${...}` outside commands | Works in the header of a block, in a Minecraft test, in a selector and in the move of a loop. A constant is pasted in while building. An in-game value turns the `execute` line into a macro, the way a command with `${...}` is built today |

The smaller points that had to be filled in to build these are items 27 to
82 in section 10 of `docs/language.md`.

### Settled for tasks 8.1, 9.1 and 9.2 (2026-12-11)

The owner chose each of these from options, before the work on the check of
raw commands and on the language server began.

| Decision | Choice |
|---|---|
| Where the list of commands comes from | The file `commands/data.min.json` of [misode/mcmeta](https://github.com/misode/mcmeta) at the tag `<version>-summary`. It is what Minecraft's own data generator writes. The file is kept in the package, unchanged, as `targets/<version>.commands.json` (125 KB for 1.21.1), so a build needs neither the network nor Java. The other options were to run the data generator on each machine, and to write the tree by hand |
| Its licence | mcmeta has no `LICENSE` file and states no licence. Its README says the data was made with Mojang's data generator and public API. The owner was told this and chose to ship the file. Not read: the Minecraft EULA, whose page did not load on three tries. Mecha, which is MIT, ships a file of the same kind in its package. PrismarineJS/minecraft-data is MIT but has no command tree for 1.21.1 |
| A raw command the game would refuse | A build error, not a warning: Minecraft does not load a function file with one such line in it |
| Commands of mods | A project lists them in `beacon.toml`: `mod_commands = ["power", "origin", "resource"]`. A command that starts with a listed word, at the start of a line or after `run`, is not read. The other options were a warning for every unknown command, and a marker on each line |
| Language server | Written with the standard library alone: the message loop is hand-written, and the server is started with `beaconmc lsp`. The other option was the library pygls, which would have been the first runtime dependency |

The smaller points of the command check are items 83 to 93 in section 10 of
`docs/language.md`.

Chosen while the language server and the extension were built, and not put
to the owner one by one. Each can be changed without touching the others.

| Point | Choice |
|---|---|
| What is checked together | A file under `src/` of the nearest folder with a `beacon.toml` is checked with that whole project, exactly as a build checks it, with the editor's unsaved text in place of the files on disk. Any other `.bcon` file is checked on its own, as the only file of a project with no `beacon.toml`: it cannot reach other files and no command of a mod is known for it |
| When it is checked | After a change, once no further message from the editor is waiting. The whole project is checked again each time; nothing is kept from the check before |
| What the editor sends | The whole text of a file after each change, not the changed part. Places are counted in UTF-16 units, or in characters when the editor offers UTF-32 |
| Where the messages go | To every file that has one, open or not, also `beacon.toml` and files under `data/`. The hint is the second line of the message |
| Completion | Names that can be used at the place: variables and parameters in reach, what the file declares, short names from `import`, the files and folders of `src/`, what a file holds after a path such as `game.round.`, per-entity values after a selector and its dot, and the reserved words but `recursive`. Inside a raw command these only within `${...}`; the rest of a command is completed from the command tree, see the next table |
| The client library | `vscode-languageclient` 12.0.0, MIT, from Microsoft. It needs Visual Studio Code 1.91, so the extension asks for that now (it was 1.75). The library and what it needs are packed into the `.vsix` as they are, with no bundler, which takes the package from 8 KB to about 850 KB |
| Finding `beaconmc` | The setting `beacon.server.path` when it is filled in, else the folders of the `PATH`. The folder that is open is never searched, and a folder that is not trusted cannot set the path. Before the server is started, `beaconmc lsp --help` is run once: a version from before the language server ends that with a usage error, and the extension then says to update |
| In a browser | The extension has an entry for the web that does nothing, so that the colours still load on vscode.dev. This was not tried |

### Chosen for tasks 8.2, 8.3 and 9.1.5 (2026-12-12)

The owner asked on 2026-12-12 whether the editor follows the Minecraft
version a pack is built for and completes commands, and said to do the
tasks that were missing. That `beacon.toml` and the command line name the
version with `target` is task 8.3.1. The points below were chosen while it
was built and were not put to the owner one by one. Items 94 to 99 in
section 10 of `docs/language.md` are the ones someone using Beacon meets.

| Point | Choice |
|---|---|
| Where the version comes from | `target` in `beacon.toml`, the version in full: `target = "1.21.1"`. Not a `pack.mcmeta`: a Beacon project has none, the build writes it from the target's pack format. `--target` on `build` and `watch` wins for that run |
| A version without data | An error at the setting, or a usage error (exit code 2) for `--target`, that lists the versions there is data for. Nothing is rounded to the nearest version |
| No `target` | 1.21.1, as before. `beaconmc init` writes the line, so that a project keeps its version when the default moves or more versions come |
| The capability table | `targets/features.toml`: one row for each thing a built pack needs from the game, with the first release that has it. Five rows: the 1.13 commands, command storage (1.15), `return` (1.20), macro functions (1.20.2), `return run` (1.20.3). `commands.py` says which rows the line of each instruction needs. Folder names and the pack format are not rows: they are in each version's own data file |
| Something the target lacks | A build error, once for each row, at the first function that needs it, naming the first version that has it. It runs after lowering, on the IR. Task 8.5 replaces these errors with another way to write the same thing, one row at a time. With the data of 1.21.1 alone nobody can meet the error |
| The editor | Follows `beacon.toml` as the build does, also unsaved: it checks and completes for the project's `target`. A file outside a project gets 1.21.1. The extension has no setting for the version |
| Completion in a raw command | From the command tree of the target, by the same walk that checks a command, following every way the command can be read. Offered: the commands, with those of `mod_commands`; the fixed words that can follow; values that are one word from a list; selectors, their tests with the `=`, and the words of `sort=` and `gamemode=`; `~ ~ ~` and `^ ^ ^` for what is left of a position; the project's functions where a function is named. Only what starts with the piece being typed is offered, and it takes the place of that piece |
| What it does not offer | Blocks, items, entities, objectives, tags: Beacon has no registry data. Nothing after the command of a mod, inside NBT or JSON text, or for a piece with a `${...}` in it. A `${...}` earlier in the command is read as a value |
| When the editor asks | After a dot anywhere, as before. After a space, `@`, `[`, `,` and `=` only on a command line: elsewhere the server answers with nothing and does not check the files for it |

### Chosen for Minecraft 1.20.1 (task 8.5.2.1, 2026-12-15)

The owner asked on 2026-12-15 to "add 1.20.1 compatibility". 1.20.1 is the
newest version without macro functions (task 8.5.2 named it with 1.20). The
points below were chosen while it was built and were not put to the owner
one by one. Items 221 to 224 in section 10 of `docs/language.md` are the ones
someone using Beacon meets.

| Point | Choice |
|---|---|
| What 1.20.1 lacks | From the capability table: macro functions and the `random` command (1.20.2) and `return run` (1.20.3). It has `return` (1.20). The command tree confirms it: no `random`, `tick` or `transfer`, `return` takes only a number, `function` takes no `with` |
| `return run` | Written another way, since nearly every program that leaves a block early needs it. Where the block of an `if` always leaves, the block runs under the test, then `return 0` under the same test. When the block could change what the test reads (anything but setting one score the test does not read; a test in Minecraft's words counts as reading every score but the flags of leaving), the test is first stored in a temporary score with `execute store success`, and that is tested twice. Where the function that is left is the one that sets a flag back, the flag is copied into `<flag>-was`, set back, and the copy tested: three lines for one. The built-in maths functions split their four `return run` lines the same way; each sets an answer that its test does not read |
| Macros and `random` | Still build errors for 1.20.1, with the message of task 8.3.2. Another way to write them changes what a program does in ways the owner should choose (a `float` in text, a `tp` to numbers from the game), so it is task 8.5.2.2, for a design round. A value in text came first, as task 8.5.2.5 (below) |
| Where lowering learns the target | `lower()` takes the target and asks the capability table whether it has `return_run`. Without a target it writes for a version that has everything, as before, so the tests that lower without one are unchanged |
| Folders | `targets/1.20.1.toml`: `functions` and `tags/functions`, and under `[json_folders]` the old name of each of the thirteen folders 1.21 renamed, plus `function = "functions"` so that `json function ...` is refused as for 1.21.1. No `[old_folders]`: a `json predicates ...` works for 1.20.1, and gets the warning for 1.21.1 only |
| Particles | 1.20.1 reads the options of a particle as separate words after its name. A new optional table `[particles]` in a version's data file lists, for each particle with options, what each one is: `decimal`, `integer`, `block` or `item`. With the table, the check measures a particle as its name and that many pieces, checks the numbers, and refuses options in braces. The list is the one Spyglass uses for versions before 1.20.5; the wiki's pages describe only the newer form |
| Selectors and words | `@n` is left out. The tests of a selector and the lists of words are those of 1.21.1, which the 1.20.1 tree takes the same parsers for |
| Not done | 1.20 itself (one more data file, task 8.5.2.3). The Origins module for 1.20.1, which would be Origins 1.10 and a build file of its own |

### A value from the game in text, for 1.20.1 (task 8.5.2.5, 2026-12-15)

Most examples that did not build for 1.20.1 stopped at a number written
into the text of `tellraw` or `title`. The owner was shown two options: to
write the score that holds the value into the text, which the game fills
in, or to keep it a build error. The owner chose the score ("Option A").
What was filled in while it was built was not put to the owner one by one;
items 225 to 229 in section 10 of `docs/language.md` are what someone using
Beacon meets.

| Point | Choice |
|---|---|
| Which commands | `tellraw`, `title` and `bossbar`, which fill in the scores of their text for the player or the bar. `team modify` and `scoreboard objectives` also take text, and keep it as it is, so a value in them stays an error. The list is `SHOWING` in `scoretext.py` |
| Where in the text | The words: a string where text goes, `"text"`, and the items of `"extra"` and `"with"`. Not `"color"`, an event, `"selector"`, `"nbt"` or a key: an error at the `${...}`. Finding the text uses the reading of the command against the tree (`CommandChecker.arguments`), so it works after `execute ... run` too |
| Taking the JSON apart | Read with Python's `json`, as 1.20.1 reads text strictly. A string becomes the list of its pieces; in a list or `"extra"` its pieces take its place, which means the same, since a string has no style. An object keeps its style, has `""` for its text, and has the pieces first in its `"extra"`, where they take its style. An item of `"with"` stays one item. The JSON is written again without spaces |
| Types | `int` and `bool`, as 1 or 0, as the macro line shows them. A `float` would show thousandths and a `vec3` three of them, so both are an error that names `round(...)`. Showing a `float` with its point (a score for the whole part and three for the digits) is left for the design round of task 8.5.2.2 |
| An entity's score | Copied into a temporary score set to 0 first: a score component of an entity with no score shows nothing, and the macro line of 1.21.1 shows 0 |
| Messages | In the analysis stage, at the `${...}`, for each kind: not in such text, not in its words, not JSON, not whole. A value in a header, a test, a selector or a move still reaches the target check, whose hint for macros now says "anywhere but in the words of text" |
| The IR | A new instruction, `ScoreText`, holds the command in pieces with a `Slot` for each score. `commands.py` writes each as `{"score":{"name":"#…","objective":"….vars"}}`. It needs only the row `commands` of the capability table |

### Settled for milestone 7 (2026-12-12)

The design round for the decimal type (task 7.1). The owner chose each of
these from options that were shown with code.

| Decision | Choice |
|---|---|
| The name of the type | `float`. The other options were `decimal` and `fixed`. It is not a floating-point number: it keeps a fixed number of decimal places, and the pages say so wherever the type is introduced |
| Decimal places | Three. A `float` is a score that holds the value times 1000, so `1.5` is the score 1500, as hand-written packs do with `data get entity @s Pos[0] 1000`. It runs from -2147483.648 to 2147483.647. The other options were two places and four |
| `*` and `/` | Always right when the answer fits, whatever it costs in commands. The other option was the three commands a pack written by hand uses (`*=`, then `/= 1000`), which give a wrong answer once the two numbers multiplied pass 2147 |
| Whole numbers and decimals together | An `int` can be used wherever a `float` is wanted, and becomes one by itself. The other way never happens by itself: `floor(x)`, `round(x)` or `ceil(x)` says how to round. `float(n)` turns an `int` into a `float` where that should be said outright. The build warns about `float half = 7 / 2`, where two whole numbers are divided as whole numbers first. The other options were to convert only numbers that are written out, and to convert nothing |

What was filled in while `float` was built (tasks 7.2 and 7.3). The owner
has not confirmed these one by one. They are items 100 to 121 of section 10
of `docs/language.md`, and the main ones are:

| Point | What was built |
|---|---|
| Writing a number | Digits, one point and digits again. More than three decimal places is a build error that names the nearest value, not a silent rounding |
| Rounding of `*` and `/` | Down to the third decimal place, as `/` rounds down for an `int`: `-1.0 / 3` is `-0.334` |
| `%` | Works on a `float`: `7.5 % 2` is `1.5` |
| The limit of `/` | Right for a divisor up to 214748.364 either way, because long division multiplies the remainder by ten. A fixed divisor beyond that is a build error unless it is whole. One from the game gives a wrong answer |
| `round` | A half goes up, also below zero: `round(-2.5)` is -2 |
| `floor`, `round`, `ceil` | Functions that are part of Beacon, and not reserved words: a function of the same file with that name comes first, and a variable may have the name. `float` is reserved, which is a breaking change |
| `int(x)`, `bool(x)` | Build errors that say what to write |
| `tracks` | Not on a per-entity `float` |
| Several entities at once | `*=` and `/=` on a per-entity `float` through a selector that can match several are build errors unless they come to one command |
| A `float` known while building, in `${...}` | Pasted with no more digits than it needs, a whole one without a point: `0.3`, `2` |
| A `float` from the game, in `${...}` | Stored with `double 0.001` and written by Minecraft: `.3` for 0.3, and for about one number in seven above 1 a tail of digits. Not tidied up |

What `*` and `/` cost, in commands: 1 by a whole number, an `int`, or a fixed
number that is one multiplication or one division; 7 by another fixed
number, as a fraction; 11 and 19 by a fixed number with too many digits for
that; 13 and 19 by a `float` from the game.

The design round for the maths functions (task 7.4), also on 2026-12-12.
The owner chose each of these from options that were shown with code.

| Decision | Choice |
|---|---|
| How a maths function is called | By its bare name, as `floor`, `round` and `ceil` are: `sin(angle)`, `clamp(@s.hp, 0, 20)`. The names are not reserved, and a function that a file declares under one of them is the one a call in that file means, so the `maths` example builds as before. The other options were a prefix, `math.sin(angle)`, and bare names that are reserved |
| The unit of an angle | Degrees, Minecraft's own unit: `sin(90.0)` is 1.0 and `atan2(1.0, 1.0)` is 45.0. The other option was radians |
| How `sin` and `cos` are worked out in the pack | With sums on scores, in a helper function of about twenty scoreboard commands, to within about 0.001. Nothing is added to the world. The other options were a marker entity that is turned and moved, which needs a loaded chunk, and a table in storage that a macro line reads |

What was filled in while the maths functions were built (task 7.4). The
owner has not confirmed these one by one. They are items 122 to 135 of
section 10 of `docs/language.md`, and the main ones are:

| Point | What was built |
|---|---|
| Arguments | `clamp(x, low, high)`, `lerp(a, b, t)`, `atan2(y, x)`. `min` and `max` take two |
| Types | `abs`, `min`, `max` and `clamp` give an `int` when every argument is one. Everything else is done on `float`s, and an `int` argument is used as one |
| `clamp` | `min(max(x, low), high)`. A fixed `low` above a fixed `high` is a build error |
| `lerp` | `a + (b - a) * t`, with `t` not kept between 0 and 1 |
| `sqrt` | Below zero: a build error while building, 0 in the game. Within 0.001, and exact for a root with three decimal places or fewer. About 1 answer in 100 is 0.001 above the true root rounded down |
| `sin`, `cos` | Any angle. Within 0.0006, which for about 3 angles in 100 is not the nearest thousandth |
| `atan2` | From -180 to 180, 0 for two zeros, within 0.005 of a degree |
| While building | A call with fixed arguments is worked out by running the same instructions, so it is the number the game would give, not the nearest to the true value |
| In the pack | `sqrt`, `sin`, `cos` and `atan2` are functions under `_beacon/built-in/`, with scores `#built-in:<name>.<part>`. The hyphen keeps both apart from anything a program can name |

What they cost, in commands for each use: `abs`, `min` and `max` 1, `clamp`
2, `lerp` 3 and its multiplication, `sqrt` 32, `sin` and `cos` 19 each,
`atan2` 40. The last four include putting the arguments in, the call and
taking the answer out; the functions themselves are 29, 16, 16 and 36
commands.

How the long ones work, in short. `sqrt`: a copy of the number is multiplied
by a power of 4 until it fills a score, a straight line gives a first root,
and Newton's method is done once on the copy and once on the number itself,
where the division of 1000 times the number is done in two parts. `sin` and
`cos`: the angle is brought to within 90 degrees of where the cosine is 1,
and a sum of three terms on the square of that angle follows, started from
minus the square so that every step is an addition. `atan2`: the smaller of
the two numbers is divided by the larger, both without their signs and
scaled so that the product fits, a sum of five terms gives an angle up to 45
degrees, and three steps turn it into the full angle. The constants were
fitted by a search with every step done in whole numbers, so that the
rounding of the game is part of the fit. `src/beaconmc/maths.py` has them.

Two ways that were tried first and dropped. A `sin` as an odd sum times the
angle took 20 commands and was a little less close, because the last
product has to fit in a score. A `sqrt` that repeats Newton's method until
it stops would have been exact, at about 90 commands and a function that
calls itself.

The design round for vectors (task 7.5), on 2026-12-13. The owner chose
each of these from options that were shown with code.

| Decision | Choice |
|---|---|
| The type | `vec3`, written `vec3(0.0, 1.5, -0.4)`, with the parts `.x`, `.y` and `.z`: `offset.y`, `offset.x += 0.1`. `vec3` is a reserved word. In the pack it is three scores. The other options were `vector` and `vec` |
| Sums on vectors | `+`, `-`, `*` and `/` as signs, and the rest as plain functions, called as `sin` is: `dot(a, b)`, `cross(a, b)`, `length(v)`, `normalize(v)`. The names are not reserved, and a function of the same file with one of them comes first. The other option was words after a dot, as in `v.length()` |
| An entity's position | Read and set like a per-entity value: `vec3 here = @s.position`, `@s.position = here`, `@s.position += velocity`. Beacon writes the `tp`, which works on players too. `${v}` in a command writes the three numbers of a vector, as in `/particle flame ${here}`. The other options were to set a position only with a command, and a function `position(@s)` to read one |
| An entity's rotation | Both forms: `@s.yaw` and `@s.pitch` as two numbers, read with one command each and set with a `tp`, and `@s.direction`, the direction the entity looks in as a vector of length 1, which is worked out with `sin` and `cos` and takes about ninety commands. The other options were only the two numbers, or only the direction |

What was filled in when vectors were built (2026-12-13). The owner has not
confirmed these one by one; they are points 136 to 156 of section 10 of
`docs/language.md`.

| Point | What was built |
|---|---|
| Operators | `a + b`, `a - b`, `-a`, `a * n`, `n * a`, `a / n`, and `+=`, `-=`, `*=`, `/=`. `a * b`, `n / a`, `a + n`, `%` and every comparison, `==` included, are build errors with a hint |
| `lerp` | Takes two `vec3`s and a number as well |
| `normalize` of all zeros | Gives the same vector, not an error |
| `length` | The true length rounded down, or 0.001 above, for a vector with no part beyond 2000.0. Within 8 parts in 100000 for a longer one. A fixed length that does not fit in a `float` is a build error |
| `normalize` | Within 0.0006 in each part, for a vector of any size |
| Order | Every part of a value is worked out before the first is stored, so `a = vec3(a.y, a.x, 0.0)` swaps |
| In `${...}` | Three numbers with one space between them; a list in a JSON file. A whole number has no point, as for a `float`, so a place with a whole `x` or `z` is the middle of a block to Minecraft |
| Not allowed | `tracks` on a per-entity `vec3`, and a `vec3` as the constant that counts a `const for` |
| In the pack | Three scores, the name of the variable with `.x`, `.y`, `.z`; three objectives for a per-entity value; `#return.x`, `#return.y`, `#return.z` for a result |
| `position`, `yaw`, `pitch`, `direction` | Not reserved. A per-entity value that a file declares under one of them comes first. They are the entity's `Pos` and `Rotation` as Minecraft holds them. A part can be read and stored. `direction` can only be read |
| Reading | `execute store result score ... run data get entity <selector> Pos[0] 1000`: rounded down to three places. One entity only |
| Storing | `tp` with every number after a `~`. `=`, `+=` and `-=` through any selector; `*=`, `/=` and `%=` read first and need one entity. Moving keeps the rotation, turning keeps the place, and `at @s` keeps the dimension |
| `direction` | `(-sin(yaw) * cos(pitch), -sin(pitch), cos(yaw) * cos(pitch))`, each product rounded to the nearest thousandth, each part within 0.002. One part on its own works out only what it needs |

What they cost, in commands: `a += b` 3; `a *= n` three times the `*` of a
`float` (3, 21 or 39); `dot` 44; `cross` 87; `length` 58 and `normalize` 57
for each use, the functions themselves being 53 and 50; reading `position`
3, `yaw` or `pitch` 1, `direction` 88 (22 for `.y`, 44 for `.x` or `.z`);
storing `position` 5 and an angle 3 with numbers from the game, and 1 with
numbers that are known.

How it is built. `vec3` is a type of the checked tree, with nodes of its
own (`Vector`, `Scaled`, `Part`, `Pose`, `Direction`, and `PoseTarget` for
storing). The analysis stage checks the types and works out what is known.
Lowering takes a vector apart only when it lowers it: `_split` gives the
three `float` expressions of any `vec3` expression, and each goes through
the code that lowers a `float`. So the IR and everything after it know
nothing of vectors, apart from one new instruction, `ReadData`, for the
`data get` line. A `vec3` variable stands for three `float` variables whose
names end in `.x`, `.y` and `.z`.

Why the `tp` writes every number after a `~`. The first plan was
`tp @s ${x} ${y} ${z}`. Minecraft reads a whole `x` or `z` written like
that as the middle of the block, and a macro writes a number from the game
as a whole number whenever it is one, so an entity at exactly `x` 8.0 would
have gone to 8.5. `execute at @s positioned 0.0 0.0 0.0 run tp @s ~X ~Y ~Z`
has no such case. What it costs: Minecraft moves a player by a `tp` with
`~` from where the player's own game has them, so a player who is walking
may land a little off. That is from reading how 1.21.1 works and has not
been tried in the game.

How `length` works. The squares of three scores do not fit in a score, so
the vector is first brought to a size where its largest part is between
13376 and 26752: divided by a whole number when it is long, multiplied when
it is short. The sum of the three squares then fits. Its root comes from a
straight line and two steps of Newton's method, which leave the whole root
or one above. It is brought back to the size of the vector, which is right
to about 8 parts in 100000. For a vector with no part beyond 2000.0 one
more step of Newton's method follows, on the vector itself:
`out += (x*x + y*y + z*z - out*out) / out / 2`. The four squares wrap round
in a score, but what is left of them is small, and adding and multiplying
scores wraps round in a way that keeps such a sum right. That step makes
the answer the true length rounded down or one thousandth above. Beyond
2000.0 what is left no longer fits, so the step is left out. `normalize`
brings the vector to the same size, takes the same root, and divides each
part by it with rounding to the nearest: `(part * 2000 + root) / (2 * root)`.

One saving that was seen and not taken: `a * s` with a `float` from the
game splits `s` into its whole number and its thousandths three times, once
for each part. Doing it once would take 34 commands in place of 39. Task
7.6.1 measures a whole animation, which is the place to decide.

The design round for display entities and the example (task 7.6), on
2026-12-13. The owner chose each of these from options that were shown with
code. Nothing of it is built yet.

| Decision | Choice |
|---|---|
| Size and offset of a display entity | Like a position: `@s.scale` and `@s.translation` are `vec3` values that every display entity has, read and stored the way `@s.position` is, as in `@s.scale = vec3(0.3, 0.3, 0.3)` and `@s.scale *= 1.1`. Beacon writes the data command, which was shown as `data merge entity @s {transformation:{scale:[0.3f,0.3f,0.3f]},start_interpolation:0}`. The names are Minecraft's own. The other options were a function that writes a `vec3` as an NBT list inside a command the author writes, and both |
| Turning | `@s.direction` can be stored: `@s.direction = target - @s.position` turns the entity to look along a vector of any length, with one `tp ... facing`, on every entity. The other options were that and `@s.roll` for display entities, and nothing more than `yaw` and `pitch` |
| Gliding | `teleport_duration` and `interpolation_duration` are set once, in the NBT of the `/summon` command, as the `tail` example does. Nothing new in the language. The other option was two `int` values after a selector |
| The example | A tail that sways. The owner added, in their own words: "make sure to account for the time that the tail uses for smoothing, by aiming to teleport the tail in front of the player when the player moves, proportional to player velocity, meaning the tail is always attached to the player correctly." So the example aims each segment ahead of the owner by the owner's speed times a number of ticks, to make up for `teleport_duration` |

Notes for building it, worked out and not tried in the game:

- A player's speed is not in the player's data in a useful form, so the
  example keeps where the owner was a tick ago in a per-entity `vec3` and
  takes the difference.
- With `teleport_duration` D, a display entity covers one part in D of what
  is left each tick, so behind a steady walk it trails by about D ticks of
  movement, and the game takes about one more tick to tell the client. The
  number of ticks to aim ahead is then about D + 1. It is a constant of the
  example for the owner to tune in the game.
- A store into `scale` or `translation` has to set `start_interpolation:0`,
  or a glide set with `interpolation_duration` does not start again (the
  Minecraft Wiki, page "Display"). A whole store carries it in its
  `data merge`. A store of one part is a `data modify`, which cannot, so a
  second line in the same tick sets it. That the second line does the same
  as one command would is reasoned from how the game sends an entity's data
  once a tick, and not tried.
- `tp ... facing` works out the angles from the entity's feet, and the place
  is written after `~` under `at @s`, so the direction is the vector itself.

What was filled in when it was built (2026-12-13) is points 157 to 164 of
section 10 of `docs/language.md`. The main ones:

| Point | Choice |
|---|---|
| How a store is written | `data merge entity @s {transformation:{scale:[Xf,Yf,Zf]},start_interpolation:0}`, on a macro line when a number comes from the game, as a `tp` is. Three `execute store result entity ... float 0.001` lines and one for `start_interpolation` would take four commands where the macro line takes five, and need no macro; the macro line was chosen so that a store is one line in the pack, like a move |
| Sums | `+=`, `-=`, `*=` and `/=` on `scale` and `translation` read first and need one entity, since the game has no relative form for them |
| A direction | Stored whole and with `=` only. `+=` and a part are build errors with a hint, because both would read the direction, which costs 88 commands |
| Reading | `data get` rounds down, and the game keeps these numbers in 32 bits, so a size of 0.35 reads as 0.349. Rounding to the nearest instead would take a read at scale 2000, one added and a division by two: two more commands for each number. Left as it is, and written on the pages |

The example is `examples/sway`. One tick of it runs 570 commands for one
player and a tail of six segments (task 7.6.1, measured in the stand-in by
`tests/test_sway.py`): 112 inside the seven calls of `sin` and `cos`, 102
to move and turn the segments, 3 for the wave, and 353 for the sums on the
scores of the tail. A plainer first version called `sin` and `cos` twice
each for the player's angle, multiplied all three parts of the side vector,
whose height is always 0, and worked out each segment's place from the
start of the tail; it ran 715 commands, measured the same way. The
example's comments say why it leaves out the height of the side vector.

Savings seen in the compiler and not taken, for a later task:

- A `float` from the game that is multiplied by several others is split
  into its whole number and its thousandths each time. In the example,
  `side.x * out` and `side.z * out` split `out` twice: 5 segments times 4
  commands.
- Multiplying by a constant 0 and adding the result is not left out when
  the constant comes from a `const for`. The example avoids it with
  `const if (i > 0)`.
- The same call with the same argument is not shared: `sin(turn)` written
  twice runs twice.
- Moving and turning an entity in the same tick are two `tp` lines; one
  `tp @s X Y Z facing ...` would do both. That needs a way to write it.

### Settled for `tracks data` (2026-12-13)

The owner asked for a per-entity value that follows the data of an
entity all the time, as `/execute store` would, and chose each of these
from options that were put to them (task 7.8).

| Decision | Choice |
|---|---|
| How it is written | `entity float hp tracks data Health for @a`: `tracks data`, the path as `/data get entity` takes it, then `for` and a selector. `data` was a reserved word already, as a Minecraft test. The other options were a word of its own in place of `tracks`, `reads`, which would have been reserved, and a path in quotes after `tracks` |
| When and for whom | Every tick, for the entities the selector finds and no others, in a function of Beacon's own that runs before the `on tick` blocks. The selector is required. The other options were every entity in the world, with no selector, and a `data get` at the moment the value is read, as for `@s.position`, which a raw selector or the sidebar would see out of date |
| Storing into it | A build error, with a hint to use `/data modify`. Minecraft does not let a command change a player's data. The other options were to write the value into the entity's data, with the kind of number named on the line, and to change the score only, until the next tick reads the data again |

What was filled in when it was built is points 165 to 175 of section 10
of `docs/language.md`. The main ones:

| Point | Choice |
|---|---|
| The scale | 1000 for a `float` and for each part of a `vec3`, none for an `int` and a `bool`. Without a scale `data get` rounds a number down and gives how many entries a list or a compound has, so `tracks data Inventory` counts stacks |
| `vec3` | Reads a list of three numbers, `Motion[0]` to `Motion[2]`. A per-entity `vec3` could not have `tracks` before; it still cannot track a criterion |
| The function | `_beacon/track`, first in the tick tag, before a hand-written `tick.json`, as setup is first on load. The objective is `dummy`, made by setup |
| `${...}` | Known while building only, in the path and in the selector, since the function has no variable of the program at hand |
| Mistakes | The path and the selector are checked as `execute as <selector> run data get entity @s <path>` would be. One wrong line keeps Minecraft from loading the whole function, so that every tracked value would stop. For that the command check learnt to read NBT paths, which raw commands get too |
| An entity that is not there | One that the selector stops finding keeps its last value. One whose data has nothing at the path reads 0, as a `data get` that fails stores 0. That was not tried in Minecraft |

### Settled for milestone 6 (2026-12-14)

The design round for the Origins module (tasks 6.1 and 6.2). The owner chose
from options that were shown with code, and added a list of their own.

| Decision | Choice |
|---|---|
| Which Origins build | Origins 1.13.0-pre.4 for Fabric, which comes with Apoli 2.12.0-pre.4 and Calio 1.14.0, on Minecraft 1.21.1. It is the build in the owner's Modrinth profile "Origins Development 1.21.1", and the newest Origins for 1.21.1 (18 October 2026, read from Modrinth): 1.13.0 has had no full release. A newer build gets its data added the way a Minecraft version does. The other options were every 1.13 build alike, and Origins 1.10 on 1.20.1 as well once milestone 8 brings older versions |
| Its file layout | `data/<namespace>/powers/`, `data/<namespace>/origins/` and `data/<namespace>/origin_layers/`, plural although Minecraft 1.21 made its own folders singular. A type is written `origins:<type>` or `apoli:<type>`. An origin is put on the choice screen by `data/origins/origin_layers/origin.json` with `"replace": false`. Read from the Origins jar and from the owner's packs `formless` and `roboticist` |
| Licences | Origins and Apoli are MIT: `LICENSE_Origins` and `LICENSE_Apoli` in their jars, and their GitHub repositories. The source of 1.13.0-pre.4 is commit `6e4e9066f1` of `apace100/origins-fabric` and commit `943d344b56` of `apace100/apoli`, both on the branch `1.21.x/dev`, which has no tags. The repository of the Origins documentation, `apace100/origins-docs`, states no licence |
| How a module plugs in | Modules are part of `beaconmc`. There are no modules from outside for now |
| Switching a module on | `modules = ["origins"]` in `beacon.toml`, and a table of the module's own for settings, `[origins]`, when they are wanted. Without a `version` there, the module takes the Origins build that goes with `target`. Switching it on lets `/power`, `/origin` and `/resource` through, as `mod_commands` does. The other option was a table alone |
| Starting a project | `beaconmc init --module origins` writes a `beacon.toml` with the module on, and a first source file with one power and one origin that is on the choice screen. The other options were questions while `init` runs, a line in `beacon.toml` to take the `#` off, and a command that adds a module to a project |
| What the module may add | Everything that was offered, and more that the owner listed, below. Each part gets a round on its exact syntax before it is built (task 6.7) |

What the Origins module is to add, as the owner listed it on 2026-12-14. The
first four were offered with code; the rest are the owner's own, shortened.

1. Checked JSON files: `json powers`, `json origins` and `json origin_layers`
   are checked against the Origins build. The power type exists, the names
   of fields and the kinds of their values are right, each `execute_command`
   is checked as a command, and a function it names is in the pack.
2. `on` events in a power: a block of Beacon code becomes a function of the
   pack and the sub-power that runs it.
3. Origins and layers in Beacon: `origin` and `layer` declarations, an
   origin that lists its powers by their Beacon names, and one that puts
   itself on the choice screen.
4. Resources as values: a resource bar is read and changed in Beacon code,
   as a per-entity value is.
5. Deliberate sections for Beacon code and for plain Origins content in the
   same pack.
6. Origins conditions, on resources, entities, blocks and two entities,
   put together with Beacon's syntax.
7. Toggle powers as `bool` values that Beacon reads, and maybe changes.
8. Tests in Beacon functions of whether an entity has a power or an origin.
9. `multiple` powers, and references to their sub-powers.
10. Conditions on events, which limit when an event runs, written with
    Origins conditions.
11. Origins actions that Beacon understands, used next to ordinary Beacon
    code.
12. Predictable behaviour when a power is gained and lost, at death and
    respawn, on leaving and joining again, on changing dimension, on
    reloading datapacks, and on changing origin.
13. The language server knows Origins files instead of treating them as
    plain JSON.
14. Later: importing an Origins datapack that exists.

### Chosen for tasks 6.3 to 6.5 (2026-12-14)

Choices made while building tasks 6.3 to 6.5, written down for the owner
to review. Each of these can be changed; the line says where.

| Decision | Choice |
|---|---|
| A table without its module | `[origins]` while `modules` does not list `origins` is an error, not ignored, so a project does not seem to have settings it does not use. A module listed twice is a warning. In `_read_origins` and `_read_modules` in `project.py` |
| An unknown build | `version` in `[origins]` must name a build Beacon has data for. Anything else is an error that lists the builds Beacon knows. `origins.resolve_build` also refuses a build that does not run on the `target` |
| `mod_commands` in examples | The pages, the comment `beaconmc init` writes and the hint of `mod_commands` used `power`, `origin` and `resource` as the example of a mod's commands. They use `/scale` of Pehkui now, because the module is the way for Origins. Without the module, a command of Origins gets a hint that names the module. A project that lists them in `mod_commands` still builds as before |
| Where the list of types comes from | Read from the Java source of the three commits named in `targets/origins/1.13.0-pre.4.toml` by `scripts/refresh_origins.py`, with regular expressions and a count of brackets. The documentation repository has no licence, and a list written by hand would drift. The script follows every helper that adds fields, so no type is left "open". The notices of the three MIT licences are kept in `targets/origins/LICENSES.txt`, which is in the wheel |
| How much a mistake weighs | An error for what makes the game refuse the file: an unknown type of Origins or Apoli, a missing required field, a value of the wrong kind, a sub-power that is not an object or has a name Apoli refuses. A warning for a field Origins does not read, because the game loads the file and ignores the field |
| Names that point at nothing | A power, origin or function of the pack's own namespace that the pack does not have is an error, although the game loads such a file and the name then does nothing. Making it a warning is one word in `originscheck.py` |
| Other namespaces | A type of another mod (`extramod:wings`), and a power or origin in a namespace that is not the pack's (`origins:fall_immunity`), are not checked. Beacon cannot know them, and add-on mods register types of their own |
| Kinds of values | As Minecraft's `JsonOps` reads them for Calio: a number is taken for `true` or `false` and the other way round, and a number is taken as text, but `true` and `false` are not. A field for a whole number takes `2.5`, which the game cuts to 2, without a message |
| Fields checked by name only | Items, blocks, attribute modifiers, keys, the look of a resource bar, NBT and the like: 361 fields of 1 186. Beacon knows the field is there, not what goes in it |
| Fields never reported | `$schema`, which editors use (the owner's `roboticist` has it), and `fabric:load_conditions`, which Fabric reads |
| Without the module | `json powers` is still written unchecked, with no message, as `docs/language.md` already promised. A warning that suggests the module would be a small change |
| A leading `/` | Allowed in the command of `execute_command`, because Apoli runs it with `executeWithPrefix`, which drops it. Read from Apoli's source |
| Functions a command may call | Every function declared in the source, and every `.mcfunction` under the project's `data/<namespace>/function/`. Hand-written powers and origins under `data/` count as well, and any sub-power of a hand-written power is taken, since those files are not read |
| The starter of `init --module origins` | A power `sparks` (`origins:action_over_time` every 20 ticks, running the Beacon function `sparks`), an origin `spark` with it, and `data/origins/origin_layers/origin.json` with `"replace": false`. The layer file is written only when `src/main.bcon` is, so it never names an origin the project does not have |
| Messages name the type as written | "an `origins:resource` power needs `max`", not `apoli:resource`, though Apoli reads it as that |
| Pages | A page of its own, `docs/origins.md`, linked from the README. `tests/test_docs.py` learnt `<!-- modules: origins -->`, so that the page's examples are built with the module on |

### Settled for the Origins syntax (2026-12-14)

The design round of task 6.7. Seven rounds were proposed with code in
`PROPOSALS.md`, each with a recommendation, and
the owner took every recommendation the same day. What was filled in while
building is in section 10 of `docs/language.md` and in `docs/origins.md`.

| Round | Choice |
|---|---|
| 6.7.1 Power blocks (items 2, 9, 10) | `power smoke { ... }` at the top level of a file, with settings lines (`name`, `description`, `hidden`, `loading_priority`) and `on` blocks inside. It builds one `multiple` power with a sub-power for each `on` block, and a function for each block. The events: `on tick` (with `every N`), `on gained`, `on lost`, `on added`, `on removed`, `on respawned`, `on chosen`, `on key primary` and `on key secondary` (with `cooldown N`), `on hurt`, `on kill`, `on hit`, `on land`, `on wake` and `on death`, each a power type of Apoli. Any other power type is a `json <name> { ... }` line inside, a sub-power of its own, reached as `smoke.eyes`. `when` after the event limits when it runs. The other options were an `on ... in <power>` beside a `json powers` file, and only names pasted into JSON |
| 6.7.2 Origins and layers (item 3) | `origin fox { ... }` and `layer extra { ... }`, settings blocks with a line for each field: `name`, `description`, `icon`, `impact`, `order`, `powers` (by Beacon name, or by full name with a namespace), and `choosable in <layer>`, which adds the origin to that layer with `"replace": false`. A field without a line is written in a `json { ... }` line inside, merged in. The other option was JSON with names pasted in through `${...}` |
| 6.7.3 Resources and toggles (items 4 and 7) | `resource mana 0..100 = 100 shown` declares an `origins:resource` power, read and changed as `@s.mana` like a per-entity value, through `/resource get`, `change` and `set`. `toggle flying key primary default false` is a Beacon `bool` per entity that a key flips, not an Apoli toggle. The other options were `tracks resource` and the Apoli toggle with a score that follows it |
| 6.7.4 Tests (item 8) | `power @s smoke` and `origin @s fox` (with `in <layer>`) are tests, as `entity` and `block` are, built from `/power has` and `/origin has`. The other option was functions with bare names, `has_power(@s, smoke)` |
| 6.7.5 Conditions and actions (items 6 and 11) | Conditions: both ways. A word that is an Origins condition type (`sneaking`, `resource(mana) >= 10`) builds that condition, `&&`, `||` and `!` build `and`, `or` and `inverted`, and any other Beacon test becomes `apoli:command` with a function. Built in that order, entity conditions first. Actions: a line `origins <action> { ... }` at the top level of an `on` block, with the action's fields as JSON. The other options were only `apoli:command`, only Origins words, and actions as calls with named arguments |
| 6.7.6 Plain Origins content (item 5) | The files under `data/<namespace>/powers/`, `origins/` and `origin_layers/` stay where they are and are copied as they are, and with the module on they are checked as `json` blocks are, and Beacon code can name them. `data/` is the plain section, `src/` the Beacon one. The other options were a folder `origins/` of its own, and nothing new |
| 6.7.7 The life of a power (item 12) | `on start` and `on stop`, with a promise: each runs once when the power starts or stops applying to a living entity in a loaded world, in every case of the table in `docs/origins.md`, never twice in a row. Built from the callbacks, `action_on_death`, a score, a check of the dimension and a line in the load function. The raw callbacks stay. The other option was the raw callbacks and a page |

Two questions inside round 1 had no recommendation of their own, and were
decided with it: the event names are as listed, and a power with one `on`
block is still a `multiple` power, so that every power block builds the
same shape and a sub-power has the same name whatever else the block holds.

Three details of rounds 3 and 5 were asked later the same day, and the
owner took the recommendation of each:

- `resource` and `toggle` lines go at the top level of a file, where each
  is a power of its own, and inside a `power` block, where each is a
  sub-power of it (`mypack:main/smoke_heat`). Either way the code reads and
  changes one as `@s.heat`, and its name is one of the file's names.
- A toggle starts at its `default` when its power is granted: a callback
  sub-power sets the score, so granting the power again resets it.
- In `when`, the 20 entity conditions without fields are bare words
  (`sneaking`, `on_fire`). The conditions that compare a number read as a
  comparison (`health < 6`), and `@s.mana >= 10` on a resource builds
  Apoli's `resource` condition. Anything else is a Beacon test, through
  `apoli:command` and a function. The other options were bare words only,
  and every condition as a call with named fields.

One more detail of round 7 was asked while building task 6.15 the same
day, and the owner took the recommendation:

- A player changing dimension is noticed by Minecraft's advancement
  trigger `changed_dimension`, whose reward function runs the power's
  `on stop`, then its `on start`, and takes the advancement back. Nothing
  runs each tick for it. Other entities are made anew when they change
  dimension, so Apoli's `removed` and `added` callbacks are expected to
  cover them, which the in-game check of 6.15 is to confirm. The other
  options were the length of the `Dimension` text compared each tick, and
  the exact text compared each tick through storage and a macro.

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

### Settled for the Formless port (2026-12-14)

`FORMLESS.md` plans porting the owner's Origins pack Formless (the folder
`formlesser`) to Beacon, as task 6.19. Its section 7 put five questions,
each with a recommendation, and the owner took every recommendation the
same day. The plan and the port are outside this repository, in the
`datapacks` folder of the owner's test world, beside `formlesser`.

| Question | Choice |
|---|---|
| Where the port lives | A project folder of its own, outside this repository. Formless stays the owner's to publish or not. The owner then chose the place, the same day: the project `formless` in the `datapacks` folder of the test world, which they had made with `beaconmc init --module origins`, building into `formless-pack` beside it, with `FORMLESS.md` in that folder too. The other options were `examples/formless` in this repository, and a smaller example for 6.17 drawn from it later |
| The names in the built pack | The new names that Beacon's layout gives: the origin `formless:formless` becomes `formless:formless/formless`, a power such as `formless:legs` becomes `formless:formless/legs`, and some functions move, such as `formless:legs/tick` to `formless:legs/main/tick`. A player who has the origin chooses it again. The other options were keeping the origin's file under `data/`, and a way in Beacon to name a file outside its source path |
| Random numbers | A function with a bare name, like the maths functions: `int pick = random(0, 3)`, built as `execute store result score <holder> run random value 0..3`. `random` is not a reserved word. Task 7.9 builds it and fills in the details, such as values from the game as its arguments. The other options were the answer of any command as a value, `int pick = (/random value 0..3)`, and raw commands that write into Beacon's own score names |
| The generated drawing code | `tools/legs_draw.py` keeps writing `.mcfunction` files, into the project's `data/`, which Beacon copies unchecked. It stops writing `seg/complete`, which read a score by its name, and writes the number of segments into a Beacon file as a constant. The other options were a script that writes Beacon source, and Beacon working the numbers out itself, which it cannot do today. Later the same day, with the port built, the owner asked for it to be finished, and the script writes Beacon source after all (task 6.19.10) |
| The debug function that sets the block of the segments | Asked when the port was finished. Formlesser's `debug/legs/block` took the block's name typed in chat as a macro argument, which Beacon cannot write. The owner chose to take the block from the item in the player's main hand instead, so the function is Beacon source with no macro: `/function formless:debug/material`, named so because `block` is reserved. The other options were keeping the hand-written macro function under `data/`, and keeping it until a design round on a Beacon function that takes text from chat |
| Behaviour that changes | All of section 6 of `FORMLESS.md`: the husk, the legs and Fragile go through `on start` and `on stop`; `permission_level` and the unused debug functions are left out; the styles are numbered so that 0, segments, is the one a world starts with. The other options were keeping Formlesser's behaviour exactly, and choosing one by one |

### Settled for `random` (2026-12-14)

The Formless port settled that `random(low, high)` is a function with a
bare name, like `sqrt`, built as `execute store result score ... run
random value`. Task 7.9.1 put four details to the owner, each with a
recommendation, and the owner took every recommendation the same day.
What Minecraft does was read from the command tree of 1.21.1 and from
minecraft.wiki's page on `/random` on 2026-12-14, and not tried in the
game: both ends of the range are included, the range must hold from 2 to
2147483646 numbers, and a refused command gives 0.

| Question | Choice |
|---|---|
| Is `high` one of the numbers? | Yes, as in the command: `random(0, 3)` is 0, 1, 2 or 3, like Python's `random.randint`. The other option was leaving `high` out, as `random.randrange` does |
| Can `low` and `high` be values from the game? | No: only numbers, constants and sums of them, worked out while building. A value from the game is a build error whose hint says why. Every draw in Formless is of this kind, each is one command, and values from the game can be added later, as a macro line, without changing what this builds. The other option was that macro line now, where a range the game refuses gives 0 with no message |
| A range of one number | `random(3, 3)` is 3, with no command, so that `random(0, LEGS - 1)` with `LEGS` at 1 still builds. The other option was a build error, since Minecraft refuses `random value 3..3`. A lowest number above the highest, and a range of more than 2147483646 numbers, are build errors either way |
| Decimals | A `float` when either number is one, the rule of `min` and `max`. `random(0.85, 1.1)` is one command, `random value 850..1100`, in steps of 0.001. `random(85, 110) * 0.01` still gives steps of 0.01. The other option was whole numbers only |

Filled in while building, and listed in section 10 of `docs/language.md`:
`random` cannot be used where a value is worked out while building, such
as a constant, a `const if`, a `${...}` in a JSON file or the range of
another `random`, and a `const for` copies a `random` like any other line.
`random` needs Minecraft 1.20.2, the first version with the command, which
is a row of `targets/features.toml`.

## Language decisions still open

- How an Origins datapack that exists is brought into a project: item 14
  under "Settled for milestone 6" (task 6.18).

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
is where the capability table (`targets/features.toml`, task 8.2) is
consulted: `needs` names the rows for one instruction, and `check_target`
reports a program that needs a row the target does not have. The IR itself
leans on two things older versions do not have, macro functions (1.20.2) and
`return run` (1.20.3). For a target without `return run`, which 1.20.1 is,
lowering writes leaving a block in two lines (task 8.5.2.1). Macro functions
have no other way yet, so a target without them gets the error (task 8.5.2.2).

Also for milestone 8, in the command check: what differs between versions is
read from the target's data (the tree, the selector's letters and tests, the
lists of words), but how each kind of value is measured is written in
`commandcheck.py`, as 1.21.1 reads it. A particle is one piece there
(`dust{color:[1,0,0],scale:1}`), which holds since 1.20.5. Before that its
options were separate words, and the data file of such a version lists them
under `[particles]` (1.20.1 is the first). A version that reads another kind
of value differently needs that put into its data file first.
`scripts/refresh_targets.py <version>` fetches a version's tree and compares
its pack format; the `.toml` file is still written by hand.

| Module in `src/beaconmc/` | Stage |
|---|---|
| `source.py`, `diagnostics.py` | Source files, positions, errors and how they are printed |
| `project.py`, `naming.py` | `beacon.toml`, finding `.bcon` files, the rules for names |
| `lexer.py`, `syntax.py`, `parser.py` | Tokens, the syntax tree, the parser with error recovery. The lexer reads the text of a `json` file as one token, from its `{` to the matching `}`, and splits a command, a header, a test, a move and a selector into plain text and `${...}` parts |
| `declarations.py` | The project-wide table of functions, top-level variables, constants and per-entity values; names declared twice; the short names each file gives with `import`, and the mistakes in those lines |
| `analysis.py`, `checked.py` | Name lookup, scopes and types; everything that is worked out while building (constants, text, `const for`, `const if`, the text of JSON files); the checked tree, in which every name is resolved and every expression has a type; when asked, a record of each name in the source with where it is declared, which the language server reads |
| `jsontext.py` | The check that the text of a `json` file is JSON, written by hand so that a mistake is reported in plain words at its own character |
| `floats.py` | The arithmetic of the type `float`, which is a whole number of thousandths: reading a number with a point, writing one for a message and for a command, multiplying, dividing and rounding as the game's commands do, and the fraction a fixed number comes to. The parser, the analysis stage and lowering all use it, so the three agree |
| `maths.py` | The six functions that a pack gets as functions of its own: `sqrt`, `sin`, `cos`, `atan2`, `length` and `normalize`, as instructions of the IR. It also runs those instructions, with the game's rules for a score, so that the analysis stage can work a call out while building and get the number the game would give |
| `callgraph.py` | Which function calls which; the recursion check |
| `ir.py`, `lower.py` | The IR with its text dump and its checker; checked tree to IR. A line that inserts a value from the game is put into a macro function here, or, for a target without macro functions, becomes text that shows a score (`ScoreText`) where `scoretext.py` can place it. For a target without `return run`, leaving a block is written in two lines here. A `vec3` is taken apart into three `float`s here, and the `tp` line that moves or turns an entity and the `data` line that changes how a display entity is drawn are written here |
| `commands.py` | IR instructions to command text for 1.21.1; which rows of the capability table each of those lines needs, and the error for a target that lacks one |
| `target.py`, `targets/` | Per-version data: the pack format, the function folders, the folder of each kind of JSON file, the folder names the version no longer reads, the letters and tests of a selector, the tests whose value is one word from a list, the values that are one word from a fixed list, the options of each particle in a version that reads them as words, and, in a file of its own, the version's command tree. Also the capability table, `features.toml`, and the order of versions |
| `commandtree.py` | Reading a version's command tree, as Minecraft's data generator writes it, into nodes: fixed words and values, what reads each value, where a command may end, and where a node carries on elsewhere in the tree |
| `scoretext.py` | For a target without macro functions: finds whether each value from the game in a command stands in the words of text that `tellraw`, `title` or `bossbar` shows, and takes the JSON apart so that the score that holds it goes there. The analysis stage asks it in order to report a value it cannot place, and lowering in order to write the command |
| `commandcheck.py` | Reading one raw command against that tree the way the game does, and saying where it stops fitting. `arguments` gives the values of the reading that fits, with the command each is part of. It knows what a number, a selector, a position, NBT, a name, a time and a range look like. Every other kind of value is only measured. The analysis stage calls it for each command, after the constants are pasted in. `suggest` walks the start of a command the same way and says what can be written at its end, for the language server |
| `emit.py` | The pack in memory, with the JSON files the source declares; copying `data/`, merging tags, writing and cleaning the output folder |
| `origins.py`, `targets/origins/` | The Origins module's data: for each build of Origins, a `.toml` file with the Minecraft versions it runs on, the commands it adds, its folders, how a type's namespace is read, what each event of a `power` block builds and the commits of its source, and a `.types.json` file with every type of power, action and condition and the fields each reads. `scripts/refresh_origins.py` writes the second from the source of Origins, Apoli and Calio, and `LICENSES.txt` beside them. The module code reads both, finds the build for a project, and finds a type as Apoli does |
| `originsfiles.py` | The files the blocks of the Origins module become: a `power` block's `multiple` power, with a sub-power for each `on` block from the build's `[events]` table. The compiler adds them to the JSON files after the analysis stage, before the checks of `originscheck.py`, so that a built power is checked as a written one is |
| `originscheck.py` | The checks of `json powers`, `json origins` and `json origin_layers` while the module is on: types, fields and the kinds of their values, sub-powers, the names of the pack's own powers, origins and functions, and the commands of `execute_command`. It runs after the analysis stage, on the text of each file, which `jsontext.parse_json` reads with the place of each value |
| `compiler.py`, `cli.py` | The whole pipeline, which loads the target `beacon.toml` names unless one is given; the `beaconmc` command with `--target`. `check_project` and `check_source` run it for an editor: everything a build reports, with the editor's text laid over the files, nothing written, a list of what each name in the source stands for, and the target it was checked for |
| `lsp.py` | The wire format of the Language Server Protocol, by hand: reading and writing messages, the loop that passes them to the server and lets it check once the editor is quiet, places counted as the protocol counts them, file addresses |
| `server.py` | The language server: which files are checked together, the messages for each file, go to definition, what a name is, completion of names, and completion in a raw command, for which it cuts the command off at the cursor, lexes that, and asks `commandcheck.py` |
| `scaffold.py`, `watch.py` | The files `beaconmc init` writes; noticing changed files for `beaconmc watch` |

## How constructs become commands

The names used in the built pack are in `docs/output.md`.

| Construct | Lowers to |
|---|---|
| `int` or `bool` variable | A score in the objective `<namespace>.vars`, held by a fake player named after the variable |
| Per-entity value | Its own objective, `<namespace>.<file>.<name>` |
| `tracks data` | One line of `<namespace>:_beacon/track`, the first entry of the tick tag: `execute as <selector> store result score @s <objective> run data get entity @s <path> 1000`, without the scale for an `int` or a `bool`, and three lines for a `vec3` |
| `float` variable | A score like an `int`, which holds the number of thousandths. `+`, `-`, `%` and comparisons are the commands of an `int`. Lowering writes `*` and `/` out in several commands that cannot overflow, and picks the short form when the other number is whole or fixed |
| A `float` in `${...}` | From the game: stored with `execute store result storage ... double 0.001`, and filled in by the macro. Known while building: pasted as text by the analysis stage |
| `vec3` variable | Three scores, the holder of the variable with `.x`, `.y` and `.z` added, each a `float`. A per-entity `vec3` is three objectives. Every sum is the sum on `float`s for each part, and every part is worked out before the first is stored when the value reads what it is stored into |
| `dot`, `cross`, `length`, `normalize` | `dot` and `cross`: multiplications of `float`s, added or subtracted. `length` and `normalize`: a call of `<namespace>:_beacon/built-in/<name>` with the three numbers in `#built-in:<name>.x`, `.y` and `.z`. `length` answers in `.out`, `normalize` in the same three scores |
| `@s.position`, `@s.yaw`, `@s.pitch` read | `execute store result score ... run data get entity <selector> Pos[0] 1000`, one for each number. `Rotation[0]` is the yaw and `Rotation[1]` the pitch |
| `@s.direction` | The two angles are read, and `sin` and `cos` are called: two of each for the whole vector, less for one part |
| `@s.position`, `@s.yaw`, `@s.pitch` stored | A `tp` with every number after a `~`: `execute at @s positioned 0.0 0.0 0.0 run tp @s ~X ~Y ~Z` for `=`, without `positioned` for `+=`, and `tp @s ~ ~ ~ N ~` for an angle. With numbers from the game it is a one-line macro function |
| `@s.direction` stored | `execute at @s run tp @s ~ ~ ~ facing ~X ~Y ~Z`, a one-line macro function with numbers from the game |
| `@s.scale`, `@s.translation` read | `data get entity <selector> transformation.scale[0] 1000`, one for each number |
| `@s.scale`, `@s.translation` stored | `data merge entity @s {transformation:{scale:[Xf,Yf,Zf]},start_interpolation:0}`; one part is `data modify ... transformation.scale[1] set value Nf` and a second line that sets `start_interpolation`. Another selector puts `execute as <selector> run` in front |
| A maths function | `min` and `max`: the scoreboard operations `<` and `>`. `clamp`: one of each. `abs`: a change of sign under `execute if score ... matches ..-1`. `lerp`: `(b - a) * t + a`, with `a` worked out once. `sqrt`, `sin`, `cos`, `atan2`: a call of `<namespace>:_beacon/built-in/<name>`, with the arguments in `#built-in:<name>.<argument>` and the answer in `#built-in:<name>.out`. A pack only has the ones it uses |
| Lists (not planned yet) | `data storage` |
| Constant | Nothing of its own. The analysis stage writes its value wherever the name stands, so the stages after it only see numbers |
| Text (`string`) | Nothing of its own. The analysis stage puts each piece of text together and writes it into the plain parts of the commands that use it, so the stages after it never see a text value |
| A calculation that uses nothing from the game | Worked out by the analysis stage. The checked tree holds the result |
| `const for` | The checked tree holds the body once for each step, with the counting constant as a number. Lowering sees plain statements |
| `const if` | The checked tree holds the chosen block only. The calls in the other block are kept beside it for the recursion check |
| `if` / `else` | `execute if ... run function`, condition stored once in a flag. A block of one command stays on the `execute` line |
| `&&` | The `if` parts of one `execute` |
| `\|\|`, and a function call on the right of `&&` | Worked out into a score first. A right-hand side that calls a function goes into a function of its own, which only runs when the left side has not decided the answer |
| `while` / `for` (in game) | Generated function that calls itself |
| A move in a loop | The self-call is wrapped in the move: `execute positioned ^ ^ ^0.1 if ... run function <loop>` |
| `return`, `break`, `continue` | Minecraft's `return` command leaves the generated function. When more than one function has to be left, a flag score is set first and every function on the way out tests it after its call. For 1.20.1, which has no `return run`, what 1.21.1 does on the line of `return run` comes first, then `return` under the same test |
| Function arguments and results | Copied into the called function's parameter scores; the result comes back in the score `#return`. The `return` command only leaves a function early (the `return run` form needs 1.20.3 or later) |
| `/` and `%` | Minecraft's own `scoreboard players operation` (`/=` and `%=`), with nothing added |
| `${...}` on an in-game value | The value is copied into storage, then a one-line macro function runs (1.20.2 or later) |
| `${...}` in a header, a test, a move or a selector | A constant is written into the text. An in-game value makes the line a one-line macro function: `$execute <header> run ...` for a block, `$execute <move> ... run function <loop>` for a loop, a line that stores the answer of a test in a score, and a `$scoreboard` line that reads or stores through a selector |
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
  2026-12-08 (commit `e28a0409`). The workflow passed for it: the four checks
  on Windows and Linux with Python 3.12, 3.13 and 3.14, and the job that tests
  and packages the VS Code extension, which ran there for the first time. It
  also passed for the commit that set version 0.1.0 (`1d021a71`).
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
- The release (4.10) is done, which ends milestone 4. The owner said on
  2026-12-11 that version 0.1.0 is released, and the boxes of 4.10 were
  ticked on that word.
  - It was not checked from this machine. PyPI was not asked, and no tag
    `v0.1.0` shows through `origin`, which still names the old address
    `WHYBRUHHH/Beacon` here.
  - The files that were prepared for it were built from `f10de30e` on
    `main`, the commit with the links to the new address, not from
    `1d021a71`.
- For after the release:
  - The extension's page on the Marketplace was uploaded before the
    repository moved, so its links name the old address. They change when a
    new version of the extension is uploaded; the same version number cannot
    be uploaded twice.
  - `CONTRIBUTING.md` and `README.md` said pull requests open once 0.1 is
    published. The owner opened them on 2026-12-11, and both pages say so
    now: a fix can come straight as a pull request, a change to the language
    needs an issue first.
  - `docs/language.md` and `docs/output.md` still say "draft" in their
    titles. Section 10 of the reference lists 82 details the owner has not
    confirmed one by one. Items 27 to 82 are from milestone 5.
- Milestone 5 (build-time features) was started on 2026-12-11, before the
  release of 0.1.0 and by the owner's choice, on the branch `milestone-5`.
  `main` stays at the commit the release is tagged from.
  - The design round (5.1) is done: the table "Settled for milestone 5" above.
  - Constants, `const for` and `const if` are built (5.2 to 5.4). A constant
    can stand at the top level or in a block. The analysis stage works out
    every calculation that uses nothing from the game, copies the body of a
    `const for` and chooses the block of a `const if`, so lowering and the
    stages after it did not change apart from one new node that they walk
    through. The `tail` example builds, and its pack is kept as a snapshot.
  - One change can stop a program that built with 0.1.0: a calculation on
    numbers alone that divides by zero, or whose result does not fit in an
    `int`, is now a build error. It is marked **Breaking** in the changelog.
  - Tests: the projects `constants`, `const_for` and `const_if` with their
    packs, read line by line against the sources; the error files of the
    same names and the project `constants_in_a_circle` for every new
    message; five tested examples in section 16 of `docs/guide.md`.
  - Build-time text is built (5.5): the type `string`, text in double
    quotes with `${...}` inside, `==` and `!=` on text, and text pasted into
    commands. Text never reaches the checked tree as a value: the analysis
    stage writes it into the commands that use it, so lowering did not
    change. Only a constant can be a `string`. Every other place a type is
    written reports it, in the parser, and the checker then says nothing more
    about the same declaration.
  - A second change can stop a program that built with 0.1.0: `string` is a
    reserved word. It is marked **Breaking** in the changelog too.
  - Tests for text: the project `strings` with its pack and the error file
    `strings`, both read in full; unit tests for the lexer, the parser and
    the checker; three tested examples in section 16 of `docs/guide.md`; the
    grammar of the Visual Studio Code extension colours `string` and text in
    quotes, and its own tests pass.
  - `import` is built (5.6), with and without `as`. The declarations stage
    keeps the short names of each file and reports every mistake in an
    `import` line. The analysis stage puts the file's full path in place of a
    short name when it looks a path up, so the checked tree and everything
    after it are the same as for a full path, and the pack does not change.
  - Tests for `import`: the project `imports` with its pack, read against
    the sources; the error file `imports` and the project
    `imports_with_mistakes` for every new message; unit tests for the
    parser, the declarations and the checker, one of which builds the same
    function with short and with full names and compares the result; two
    tested examples in section 12 of `docs/guide.md`; the grammar of the
    Visual Studio Code extension colours an `import` line.
  - JSON files are built (5.7): `json <folder> <name> { ... }` at the top
    level. The lexer reads the file as one token. The analysis stage fills
    in its `${...}` parts and checks the result with `jsontext.py`. The text
    then goes through the IR unchanged, and the emitter writes it into the
    folder the target's data gives for that kind of file. `json` is not a
    reserved word, so this breaks no program that built before.
  - The data file for 1.21.1 lists the thirteen folder names that Minecraft
    1.21 replaced. They were read from the Minecraft Wiki's pages for
    snapshots 24w19a and 24w21a on 2026-12-11, not taken from a run of the
    game. A `json` declaration that names one gets a warning.
  - Tests for JSON files: the project `json_files` with its pack, read
    against the sources; the error file `json_files` and the project
    `json_files_with_mistakes` for every new message; unit tests for the JSON
    check, the lexer, the parser, the checker, lowering, the emitter and the
    target data; one tested example in section 17 of `docs/guide.md`, for
    which `tests/test_docs.py` learned to compare a block marked `json` with
    a file of the built pack; the grammar of the Visual Studio Code
    extension colours a `json` file, with a test file of its own.
  - What the extension's grammar learned in milestone 5 (`string`,
    `import`, `json`) reaches people with version 0.2.0 of the extension.
    The owner said on 2026-12-11 that it is on the Marketplace, which was
    not checked from here.
  - Run in Minecraft by the owner on 2026-12-11: the `tail` pack, which
    worked as expected, and four functions of the project
    `insertion_outside_commands`: `tests`, `headers`, `moves` and
    `selectors`. Each log was what its source says. They show the macro
    lines of a test, a header and a move at work. The log of `selectors` is
    the same whether its lines work or not, because no entity had the tags.
    Not run: the functions `order` and `beside_a_macro_mark`, and JSON files
    other than a predicate. Section 7 of `docs/output.md` has the details.
  - `${...}` outside commands is built (5.9): in the header of a block, in
    a Minecraft test, in the move of a loop and in the selector of a
    per-entity value. The lexer splits those four kinds of text into plain
    text and insertions, as it does a command. The analysis stage pastes in
    what is known while building, so text with only constants reaches
    lowering as plain text and the pack is what it would be with the text
    typed out. Text with a value from the game reaches lowering as a
    template, and lowering puts the line that holds it into a macro function
    of its own. The IR check holds for these lines what it held for a macro
    command: alone in its function, called as a macro, every argument stored
    first.
  - Three choices in lowering that the pack shows. A test with a value from
    the game stores its answer in a score on its own macro line, and that
    score is tested, so `return`, `break` and `continue` stay on lines of the
    function they leave. Reading through a selector copies the value into a
    score that is set to 0 first, so a selector that finds nothing reads
    as 0. And text that holds Minecraft's own `$(` is never put on a macro
    line, where Minecraft would try to fill it in: it gets a function of its
    own.
  - A third change can stop a program that built with 0.1.0, or change its
    pack: a `${` in one of those four places used to go to Minecraft as
    written and now starts an insertion. It is marked **Breaking** in the
    changelog, with `\${` as what to write for the plain characters.
  - Tests for `${...}` outside commands: the project
    `insertion_outside_commands` with its pack of 53 files, each function
    read against the source; the error file `insertions_outside_commands`
    for every new message; unit tests for the lexer, the parser, the
    checker, the call graph, the IR, the command writer and lowering; two
    tested examples in section 18 of `docs/guide.md`; a test file for the
    grammar of the Visual Studio Code extension, which already coloured a
    `${...}` in these places.
  - The tail example and the documentation pass are done (5.8). `tail` is
    now three source files and uses constants, text, `const for`,
    `const if`, `import`, a predicate declared with `json` and `${...}` on
    constants in the header of a block. Its pack of 12 files is kept as a
    snapshot and was read against the source. `README.md` has a section on
    what is worked out while building, with a tested example, and the guide
    points to section 18 from the sections on tests, loops, blocks and
    per-entity values.
  - All of milestone 5 was committed on the branch `milestone-5`, in three
    commits: the features, the note that 0.1.0 is released, and the
    preparation of 0.2.0. The owner merged the branch into `main` and
    pushed it on 2026-12-11 (`1e081c52`), and pointed `origin` at
    `Omlettuce/Beacon`.
- Prepared for the release of milestone 5 (5.10) on 2026-12-11. The owner
  chose that day to prepare the files before trying the packs in Minecraft,
  and to try them before the upload.
  - The version is `0.2.0`: in `pyproject.toml`, and for the Visual Studio
    Code extension in its `package.json` and `package-lock.json`. The
    changelog entry is headed `0.2.0 - 2026-12-11` with an empty
    "Unreleased" above it. If the upload happens on another day, change the
    date. The pages say "new in version 0.2" where they said "newer than
    version 0.1.0" and "in the next release".
  - `dist/` holds `beaconmc-0.2.0-py3-none-any.whl` and
    `beaconmc-0.2.0.tar.gz`, next to the two files of 0.1.0, which were left
    where they were. Both new files pass `twine check`. Upload only the new
    ones: `twine upload dist/beaconmc-0.2.0*`.
  - The check of 4.9.1 was run on that wheel with Python 3.12, 3.13 and
    3.14: installed into an empty environment, it built all nine examples
    into exactly their `expected/` packs. The 25 files of the package in the
    wheel are the same, byte for byte, as in `src/` and in the source
    archive. The tests in the unpacked source archive pass against its own
    copy of the compiler (1283 passed; the 54 skipped are the ones that need
    files which are only in the repository).
  - The four checks pass on the prepared tree, and the tests also pass
    under Python 3.13 and 3.14 (1336 passed, 1 skipped). The extension's
    six grammar test files pass, and `npm run package` makes
    `editors/vscode/beacon-language-0.2.0.vsix`.
  - The result of CI for the pushed commits could not be read from this
    machine.
  - After the owner's runs in the game, the pages were changed to say what
    was run and what was not (`docs/output.md` section 7, `docs/limits.md`,
    section 18 of `docs/guide.md`, `examples/README.md`). Those pages are in
    the source archive, so the two files of 0.2.0 were built again from that
    tree and every check above was run again on them, with the same
    results.
- The release of milestone 5 (5.10) is done, which ends milestone 5. The
  owner said on 2026-12-11 that version 0.2.0 is uploaded to PyPI, and the
  box of 5.10 was ticked on that word. It was not checked from this machine.
  - The first tries were refused with "403 Forbidden: Invalid or
    non-existent authentication information". The token came from
    test.pypi.org, where the trial upload of 4.8.3 went. That is a separate
    site from pypi.org, with accounts and tokens of its own. A token for
    pypi.org starts with `pypi-AgEI` and one for test.pypi.org with
    `pypi-AgEN`, which tells them apart without showing the token.
  - On this machine a token cannot be pasted at twine's prompt. What works
    is `$env:TWINE_PASSWORD = (Get-Clipboard -Raw).Trim()` with the token on
    the clipboard, then `twine upload`, then
    `Remove-Item Env:TWINE_PASSWORD`.
- On 2026-12-11, after the upload, commit `22021d3` was tagged `v0.2.0`,
  and `main` and the tag were pushed to GitHub. Before the tag was made,
  every file in the two packages in `dist/` was compared with that commit:
  the 766 files of the source archive other than `PKG-INFO`, which the build
  writes, and the 25 of the wheel are the same as in the commit.
- After the release the owner ran three more functions of
  `tests/cases/projects/insertion_outside_commands` in the game, and section
  7 of `docs/output.md` says what each log showed. Those lines are newer
  than the tag, so they are not in the files of 0.2.0.
- The owner said on 2026-12-11 that the two steps left to them were done:
  a GitHub release for the tag `v0.2.0`, and version 0.2.0 of the extension
  on the Marketplace. Neither was checked from this machine.
- Still open after the release of 0.2.0, all of it the owner's, and none of
  it in the way of other work:
  - There is no tag `v0.1.0`. The files of 0.1.0 were built from
    `f10de30e`.
  - In the game: a selector with a value from the game that finds an
    entity, and the functions `order` and `beside_a_macro_mark`. A check
    with a number to look for: attach the tail of the `tail` pack, run
    `/reload`, then `/function outside:main/selectors`. By the commands in
    the pack, the segment tagged `tail_2` should then have 10 in
    `outside.main.lives`.
  - Whether 0.1.0 is on pypi.org was never checked from here. If it was
    uploaded with a token from test.pypi.org, it is on TestPyPI only. Its
    two files are still in `dist/`.
- Version data for commands (8.1) and the check of raw commands (9.2) were
  built on 2026-12-11 and 2026-12-12, out of milestone order and by the
  owner's choice: 9.2 needs 8.1, so 8.1 was done first. The rest of
  milestone 8 is not started. Nothing of this was committed when this was
  written.
  - 8.1: the tree of 1.21.1 is `targets/1.21.1.commands.json`, 125,209
    bytes, with 83 commands. `python scripts/refresh_targets.py 1.21.1`
    fetched it, read it with the compiler's own reader, and found the pack
    format 48 of `1.21.1.toml` confirmed by mcmeta's list of versions. A
    second download with another tool gave the same bytes. The wheel was
    built once to see that the file is in it.
  - 9.2: every raw command is read against the tree in the analysis stage,
    after the constants and the text are pasted in. A mistake is reported at
    its own word in the source, also on a continued line and after a `\${`;
    one inside pasted text is reported at the `${...}`, with the finished
    command in the hint. The lexer now keeps, for each character of a
    command, where it is in the file.
  - What the check knows the form of: whole and decimal numbers with the
    limits the tree gives, `true` and `false`, selectors, positions and
    rotations, NBT, names with a namespace, times, ranges of whole numbers,
    words from a fixed list, and single words such as an objective. What it
    only measures: JSON text, blocks and items with their states and
    components, NBT paths, particles, item slots, scoreboard criteria and
    display slots, and the values of a selector's tests. Adding those is
    what is left of "added gradually" in task 9.2.2, which was ticked for
    the three kinds it names.
  - Not checked, and not planned in 9.2: headers, tests, moves and selectors
    outside raw commands, which would be read against the `execute` part of
    the same tree; whether a named thing exists; and which commands a
    function may run, which the tree does not say.
  - One change can stop a program that built with 0.2.0: a command the
    check refuses. It is marked **Breaking** in the changelog. A project
    for a modded game needs `mod_commands` from now on.
  - Where the facts about Minecraft came from. From the tree: the commands,
    their words, where a value stands, and the limits of numbers. From the
    Minecraft Wiki, read on 2026-12-11: the six selector letters and the 21
    selector tests of Java Edition, the game modes, that `^` cannot be mixed
    with `~` or plain numbers, that a block position needs whole numbers,
    the nine operations, `eyes` and `feet`, the heightmap words, the forms
    of a range, and that a function file with a line the game cannot read
    does not load. Written from memory and not looked up: the characters a
    name with a namespace may have, the 16 colours and `reset`, the units of
    a time, and the rule that a time has a least value. A wrong fact of the
    last kind would show as a command that is refused here and accepted by
    the game.
  - How it was tried: all 314 raw commands in `examples/`,
    `tests/cases/projects/`, `docs/` and the extension's test files were
    read by the check, and none was refused. About 150 commands written by
    hand for 1.21.1 are accepted and about 80 wrong ones are refused at
    the expected word; both lists are in `tests/test_commandcheck.py`. No
    command was run in Minecraft for this, so "the game accepts it" rests
    on the tree and on the sources above.
  - Tests: the error file `raw_commands` with one command for each message;
    the projects `raw_commands`, `mod_commands` and
    `mod_commands_with_mistakes`, whose packs were read against their
    sources; unit tests for the tree reader, the check, the target data,
    the setting, the lexer's positions and the refresh script; one tested
    example in section 1 of `docs/guide.md`.
- The language server (9.1) was built on 2026-12-12, with tasks 8.1 and 9.2
  ticked the same day. It was not committed when this was written, and it is
  not released: the version is still `0.2.0`.
  - What it is: `beaconmc lsp` reads the editor's messages from standard
    input and answers on standard output. `lsp.py` is the wire format and
    the loop, `server.py` the answers. For it the compiler gained
    `check_project` and `check_source`, which run everything a build reports
    without writing; `load_project` takes the text an editor holds in place
    of the files on disk; and the analysis stage records, when asked, each
    name in the source with where it is declared. The extension's own code
    is `extension.js`, `lib/` and `web.js` in `editors/vscode/`.
  - The points that were chosen while building it are in the table under
    "Settled for tasks 8.1, 9.1 and 9.2". The owner chose only that the
    server uses the standard library alone.
  - Tried in the real editor, on this machine: Visual Studio Code 1.150.0
    was started with a separate, empty profile and the extension loaded from
    `editors/vscode/`, with a script that drove it. A file with a misspelt
    function showed the build's message under the right five characters.
    Typing the correction, without saving, took the message away. Go to
    definition found the function, the text at its name was its
    declaration, and completion offered the file's names and the words of
    the language. A setting typed wrongly into `beacon.toml` was reported
    there. The restart command stopped the server and the messages came
    back. With a `PATH` that has no `beaconmc`, the extension still started,
    showed no messages, and the restart command did not fail. No server
    process was left running afterwards.
  - Not tried: the warning the extension shows when `beaconmc` is missing or
    too old was not seen on screen, only its code was run with stand-ins.
    A real `beaconmc` 0.2.0 was not put in front of the extension; what the
    extension relies on, that an unknown command ends with exit code 2 and
    `beaconmc lsp --help` with 0, is in `tests/test_cli.py`. The packaged
    `.vsix` was built (414 files, 848 KB) but not installed. Visual Studio
    Code older than 1.150, on Linux or macOS, or in a browser was not tried,
    and neither was any other editor. CI has not run any of this.
  - Tests: 1867 pass and 1 is skipped, under Python 3.12, 3.13 and 3.14 on
    this machine, with Ruff and Pyright clean. `tests/test_lsp.py` covers
    the wire format, the loop and how places are counted;
    `tests/test_server.py` each thing the server answers, and three tests
    that start the real command as a process; `tests/test_check.py` the two
    check functions and what is recorded for each kind of name. In
    `editors/vscode/`, `npm test` runs the six grammar files and 30 tests of
    the code that finds and starts the server.
  - Left for the owner at the next release: the version numbers, a new
    version of the extension on the Marketplace, and a look at the
    extension in their own editor. Until Beacon with `beaconmc lsp` is on
    PyPI, a published extension would tell everyone who has 0.2.0 to update
    to a version that does not exist yet, so the two belong in one release,
    Beacon first.
  - What could follow: completion inside raw commands from the command
    tree (done the same day, see below); rename and "find all references",
    for which the record of names is already there; one bundled file for
    the extension in place of 414; a test that starts Visual Studio Code in
    CI.
- The capability table (8.2), the target setting (8.3) and completion in
  raw commands (9.1.5, a new sub-task) were built on 2026-12-12, after the
  owner asked whether the editor follows the version a pack is built for.
  It was not committed when this was written, and nothing of it is
  released: the version is still `0.2.0`.
  - What the owner asked, and how it stood before: mistakes were already
    underlined in Beacon code and in commands, and `mod_commands` was
    already respected, in the build and in the editor. There was no
    completion in a command, and no version to follow: every pack was built
    for 1.21.1.
  - 8.2: `targets/features.toml` has five rows, and `commands.py` says
    which rows each instruction needs. The versions are from the history
    tables of the Minecraft Wiki, read on 2026-12-12: `execute` in its
    present form 1.13 (17w45a), `storage` 1.15 (19w38a), `return` 1.20
    (23w16a), macro lines 1.20.2 (23w31a), and `return run`, which was in
    the 1.20.2 snapshots, taken out in 1.20.2 Pre-release 1 and back in
    23w41a, so 1.20.3. The same pages confirm pack format 48 for 1.21 and
    1.21.1. Not looked up: when function tags and the scoreboard commands
    took their present form. They are counted with the 1.13 row.
  - 8.3: `target` in `beacon.toml`, `--target` on `build` and `watch`, the
    error for a version without data, and the error for a pack that needs
    what its target lacks. The last one is tried with versions that are
    made up in the tests (`1.20.1`, `1.20.2`, `1.12`), since only 1.21.1
    has a data file: nobody using Beacon can meet it yet. The task is
    ticked for the mechanism.
  - Still one version. `target` takes `"1.21.1"` and nothing else until
    task 8.4 adds data files. What that needs, as far as it was looked at:
    a command tree and a `.toml` for each version, which the refresh script
    fetches from mcmeta (about 125 KB each); the pack format, which the
    wiki lists as 57 for 1.21.2 and 1.21.3, 61 for 1.21.4, 71 for 1.21.5,
    80 for 1.21.6, 81 for 1.21.7 and 1.21.8, 88.0 for 1.21.9 and 1.21.10
    and 94.1 for 1.21.11, with year-numbered versions after that; and a
    new shape for `pack.mcmeta`, which since 25w31a names its format with
    `min_format` and `max_format`. The wiki page calls its own data pack
    table out of date, so these numbers are to be checked against mcmeta
    when the files are fetched. `commandcheck.py` measures each kind of
    value as 1.21.1 reads it, and newer trees name kinds it does not know.
  - Completion in commands: what is offered and what is not is in the table
    "Chosen for tasks 8.2, 8.3 and 9.1.5". The words for `sort=` are
    written from memory, in a new table `[selectors.values]` of
    `1.21.1.toml`. The build does not read that table.
  - Tried in the real editor, on this machine, as before: Visual Studio
    Code with a separate profile, the extension loaded from
    `editors/vscode/`, and a script that drove it. Asked through the
    editor's own completion command: `/sc` gave `schedule` and
    `scoreboard`, the place after `/scoreboard ` gave `objectives` and
    `players`, `/kill @e[so` gave `sort=`, `/pow` gave `power` from
    `mod_commands`, and `/function ` gave the project's function. Typed
    one character at a time, with the first entry of the list taken: a
    space after `/scoreboard` gave `/scoreboard objectives`, ` @` after
    `/kill` gave `/kill @a`, `[` after that gave `@a[advancements=]`, and
    `ch` after `/s` gave `/schedule`. A space typed in Beacon code opened
    no list. `target = "1.20.1"` typed into `beacon.toml`, not saved, was
    reported there. No server process was left running.
  - Not tried: a second real version, since there is none. That the editor
    switches lists with `target` is only shown by tests with a made-up
    version (`9.9`, one command). Nothing was run in Minecraft for this,
    and nothing needed to be: the pack a project builds is unchanged, which
    the snapshot tests show. CI has not run any of it. The packaged
    `.vsix` was not rebuilt.
  - Tests: 2036 pass and 1 is skipped under Python 3.12, 3.13 and 3.14 on
    Windows, with Ruff and Pyright clean, and the extension's 30 pass. New:
    the projects `target` and `target_with_mistakes`;
    in `tests/test_target.py` the table, the order of versions and what
    each version has; in `tests/test_commands.py` what each instruction
    needs and the error; in `tests/test_project.py` and `tests/test_cli.py`
    the setting and the flag; in `tests/test_commandcheck.py` what
    `suggest` offers; in `tests/test_server.py` completion in commands as
    the server sends it. `tests/conftest.py` has the fixture that gives
    Beacon a second, made-up version.
  - What could follow: task 8.4, data for the versions after 1.21.1;
    registry data, so that blocks, items and entities can be completed and
    checked; completion in headers and tests, which are read against the
    `execute` part of the same tree.
- The type `float` (tasks 7.2 and 7.3) was built on 2026-12-12, after the
  owner's four decisions of task 7.1, which are under "Settled for
  milestone 7". None of it is released, and none of it has been run in
  Minecraft.
  - 7.2: `float` as a type of variable, constant, parameter, return value
    and per-entity value; numbers with a point; `+`, `-`, `*`, `/`, `%`,
    the comparisons and the five `op=` forms; an `int` used as a `float`;
    `floor`, `round`, `ceil` and `float(n)`; the warning about dividing two
    `int`s; all of it worked out while building where nothing comes from
    the game, a `const for` that counts in a `float` included.
  - 7.3: a `float` in `${...}`, in a command and in a header, a test, a
    selector and a move, and pasted into text and JSON files.
  - Checked by running: `tests/scoreboard.py` is a small stand-in for the
    scoreboard that runs the IR lowering makes. `tests/test_floats.py`
    builds sums, runs them there and compares the scores with exact
    answers: `*` and `/` of two `float`s for some thousands of pairs with
    the edges of the range among them, 21 fixed numbers on either side,
    `x *= x`, per-entity targets, the three ways to round, and `int`s and
    `float`s together. The stand-in follows what is known of Minecraft's
    scores (32 bits that wrap round, `/=` and `%=` that round down, a
    division by zero that changes nothing). It is not Minecraft.
  - Checked by reading: the packs of the two new projects, `floats` and
    `float_insertion`, against their sources.
  - How Minecraft writes a decimal number into a macro line was read in the
    code of Minecraft 1.21.4, the nearest version installed here: a
    `DecimalFormat` with the pattern `#`, at most 15 decimal places and
    English number signs. The same Java calls, outside the game, gave `.3`
    for 300 thousandths, `2` for 2000, and a tail of digits such as
    `4.068000000000001` for about 14 numbers in 100 above 8, about 4 in 100
    from 1 to 8 and none below 1. The number read back is never further
    than 0.0000000005 from the exact one. Not looked at: the code of
    1.21.1 itself, and whether every reader of a command takes `.3`.
  - Not done: a way to show a `float` to a player with clean digits. It
    would take the whole part and three digits as four values, about ten
    commands for each number. `${round(x)}` is what the pages suggest.
  - A finding beside the task, not acted on: a selector such as `@r` counts
    as matching one entity, and a sum of several commands on an `int`
    per-entity value is written straight onto the selector, so each of its
    commands may pick another entity. `@r.x = a + b` is the short case. A
    `float` product or quotient of several commands is worked out on a
    temporary value and stored with one command, so it names the entity
    once: `@r.reach = speed * other`. The `int` path is as it was, and so
    is a `float` sum that adds to such a product afterwards.
  - The `tail` example's three distances are `float` constants now. They
    were text. Its pack is unchanged, file for file.
  - Tests: 2163 pass and 1 is skipped under Python 3.12, 3.13 and 3.14 on
    Windows, with Ruff and Pyright clean, and the extension's 30 pass. CI
    has not run it. New: `tests/test_floats.py`,
    `tests/scoreboard.py`, the error case `floats`, the projects `floats`
    and `float_insertion`, and tests of the lexer, the parser, the analysis
    stage, the commands, the IR and the language server.
  - The language server offers `floor`, `round` and `ceil`, and the grammar
    of the Visual Studio Code extension knows `float` and numbers with a
    point. Tried in the real editor on this machine, as before, with a
    separate profile and a script: a file with `float half = count / 2` and
    `int whole = speed` showed the warning and the error, the list of
    completions after `int n = ro` held `floor`, `round` and `ceil` as
    functions with their headers and `float` as a word, and the text shown
    at a `float` variable was `float speed`. The colours were not looked at
    in the editor: the grammar's own tests check them.
  - Next in milestone 7: the maths functions (7.4), which need a design
    round with the owner first, since `examples/maths` already declares
    functions called `abs`, `min`, `max` and `clamp`.
- The maths functions (task 7.4) were built on 2026-12-13, after the owner's
  three decisions, which are under "Settled for milestone 7" with what was
  filled in. None of it is released, and none of it has been run in
  Minecraft.
  - Where the work is: on the branch `milestone-7`, made from `main` on
    2026-12-13, and not committed. Before that the work of 7.2 and 7.3 was
    in the folder on the branch `target-setting-and-command-completion`.
    While the design questions for 7.4 were open, the branch was changed in
    GitHub Desktop, which put all of it into a stash named after that
    branch. The owner chose to have it brought back onto a new branch. The
    stash was applied, not dropped, so it is still there as a copy of the
    work of 7.2 and 7.3 as it was.
  - Built: `abs`, `min`, `max`, `clamp`, `lerp`, `sqrt`, `sin`, `cos` and
    `atan2`, called by their bare names. The checker knows how many
    arguments each takes and of which type, works a call out while building
    when its arguments are fixed, and has messages for the wrong number of
    arguments, an argument that is not a number, `sqrt` of a fixed number
    below zero and a `clamp` whose fixed values are the wrong way round.
    The checked tree has one new node, `Maths`. The IR has three more
    operations, which are Minecraft's own: `<`, `>` and `><`.
  - Checked by running: `tests/test_maths.py` runs every function on the
    scoreboard stand-in and compares the answer with the true one, for some
    thousands of numbers each. It checks the limits the documentation
    gives (0.001, 0.0006, 0.005 of a degree), the round values that have to
    be exact, the number of commands of each function and of a call, that
    the stand-in and `maths.py` agree on every answer, and that no step of
    the four long functions leaves the range of a score. The stand-in now
    counts the sums that do not fit.
  - Not checked: nothing was run in Minecraft. The operations `<`, `>` and
    `><` are in no pack that the owner has run. What stands in for that:
    the check of raw commands reads every line of a pack that uses all
    nine functions and accepts it. The command tree only says that the
    place takes a `minecraft:operation`; the nine operations themselves
    are a list in `src/beaconmc/targets/1.21.1.toml` that was written by
    hand in task 9.2, so that is one source and not two.
  - Tests: 2246 pass and 1 is skipped under Python 3.12, 3.13 and 3.14 on
    Windows, with Ruff and Pyright clean, and the extension's tests pass.
    Its grammar did not change. CI has not run any of it.
    New: `tests/test_maths.py`, the error case `maths_functions`, the
    project `maths_functions`, and tests of the checker, the IR, the
    commands and the language server. `tests/test_readable_output.py`
    knows the first line of a function under `_beacon/built-in/`.
  - Tried in the real editor on this machine, with a separate profile and a
    script: a file with a `clamp` the wrong way round, `sqrt(-4.0)` and a
    name that does not exist showed those three errors, and the list of
    completions after `float x = s` held the nine functions as functions
    with their headers.
  - Two things for later, noticed here. A square such as `dx * dx` is the
    thirteen commands of any product of two `float`s from the game, so the
    length of a line, `sqrt(dx * dx + dz * dz)`, is about sixty commands;
    vectors (7.5) will want a shorter way. And `abs` of a per-entity value
    is three commands where one would do for `@s`.
  - Next in milestone 7: vectors (7.5), which need a design round with the
    owner first.
- Vectors (task 7.5) were built on 2026-12-13, after the owner's four
  decisions, which are in the table "The design round for vectors" with
  what was filled in. None of it is released, and none of it has been run
  in Minecraft.
  - Where the work is: on the branch `milestone-7`, with the rest of the
    milestone, and not committed.
  - Built: the type `vec3` with its parts, `+`, `-`, `*` and `/`, the
    functions `dot`, `cross`, `length` and `normalize`, `lerp` on vectors,
    a `vec3` as a variable, a constant, a parameter, a result and a
    per-entity value, `${...}` on a `vec3`, and `position`, `yaw`, `pitch`
    and `direction` after a selector, read and stored. One new instruction
    of the IR, `ReadData`, and one new row of the capability table, `data`.
    The language server offers the four names after a selector and `x`,
    `y`, `z` after a `vec3`, and the grammar colours `vec3`.
  - Checked by running: `tests/test_vectors.py` runs 78 tests on the
    scoreboard stand-in, which now also holds where an entity is, runs
    macro lines with their values written in, and keeps every command that
    is passed on as text. They compare each sum with the true answer part
    by part, the functions against the limits the pages give (`length`
    exact to a thousandth up to 2000.0 and within 8 in 100000 beyond,
    `normalize` within 0.0006, `direction` within 0.002), the number of
    commands of each, the order in which calls and stores happen, and the
    exact text of every form of the `tp` line. Every line the test program
    lowers to is read by the check of raw commands and accepted.
  - Not checked: nothing was run in Minecraft. Three things about the game
    are taken on trust by the stand-in: `data get` with a scale rounds down
    (the Minecraft Wiki says so), a `data get` that finds no entity leaves 0
    in the score (not looked up), and a `~` for an angle in `tp` under
    `at @s` keeps the entity's angle (the Wiki says it is "relative to the
    execution rotation"). How a walking player is moved by a `tp` with `~`
    was not tried either. The command check accepts the `data get` and `tp`
    lines, which shows their shape is right, not what they do.
  - Tests: 2352 pass and 1 is skipped under Python 3.12, 3.13 and 3.14 on
    Windows, with Ruff and Pyright clean, and the extension's 30 tests
    pass, with cases for `vec3` in the grammar. CI has not run any of it.
    New: `tests/test_vectors.py`, the error case `vectors` with every new
    message, the projects `vectors` and `positions`, and tests of the IR,
    the commands, the capability table and the language server. Four
    examples in section 21 of the guide are built by `tests/test_docs.py`.
  - Tried in the real editor on this machine, with a separate profile and a
    script: a file with `here == home` and `@s.direction = UP` showed those
    two errors, the list after `home.`, `by.` and `@s.position.` was `x`,
    `y`, `z`, the list after `@s.` held `position`, `yaw`, `pitch` and
    `direction` beside the file's own `push`, and the text shown at a
    `vec3` variable was `vec3 here`.
  - Two things changed on the way. A check that two values would share an
    objective was written and taken out again: it can only happen with a
    file beside a folder of the same name, which is a mistake already. And
    a generated `tp` function now says in its first line which line of the
    source it is for, since that line is not a command.
  - One line of `docs/limits.md` that was wrong before this work was
    corrected: it said the editor does not complete Minecraft's commands,
    which it has done since task 9.1.5.
  - Next in milestone 7: the helpers for display entities and the example
    (7.6), which need a design round with the owner first.
- The helpers for display entities and the example (task 7.6) were built on
  2026-12-13, after the owner's four decisions, which are in the table "The
  design round for display entities and the example" with what was filled
  in. None of it is released, and none of it has been run in Minecraft.
  - Where the work is: on the branch `milestone-7`, with the rest of the
    milestone, and not committed.
  - Built: `@s.scale` and `@s.translation`, read and stored like
    `@s.position`, and storing `@s.direction`. Storing a size or an offset
    is a `data` command with `start_interpolation:0`, and a direction is a
    `tp ... facing`. No new instruction of the IR: they are lines that
    lowering writes, as the `tp` of task 7.5 is. Two new build errors, for
    a part of `direction` and for a sum on it. The language server offers
    the two new names after a selector.
  - The example `examples/sway`: a tail of six block displays behind a
    player that swings in a wave, each segment smaller than the one before
    and turned to look at it, and sent ahead by three ticks of the player's
    movement, as the owner asked, to make up for `teleport_duration:2` and
    the tick the game is behind the player's screen.
  - Checked by running: `tests/test_vectors.py` has eleven tests more,
    which check the text of every form of the new lines, what a read gives,
    and how many commands each takes. The stand-in for the scoreboard now
    runs `execute as` with one selector, with `@s` standing for it, so that
    `tests/test_sway.py` can run the example's tick: where each segment is
    sent and where it looks, for a player who stands, walks and faces
    another way, that a walking player's tail moves by three ticks of
    walking, and that a tick runs 570 commands (task 7.6.1). The test
    project `displays` and the error case `vectors` hold the new lines and
    messages, and section 22 of the guide is built by `tests/test_docs.py`.
  - Not checked: nothing was run in Minecraft, so neither the look of the
    tail nor whether three ticks ahead is the right number. The things
    taken from the Minecraft Wiki are listed in section 7 of
    `docs/output.md`. 2376 tests pass and 1 is skipped under Python 3.12,
    3.13 and 3.14 on Windows, with Ruff and Pyright clean. CI has not run
    any of it.
  - Tried in the real editor on this machine, with a separate profile and
    a script: `@s.direction += home` and `@s.direction.y = 1.0` showed the
    two new errors, the list after `@s.` held `scale` and `translation`, and
    the list after `@s.scale.` was `x`, `y`, `z`.
  - Next in milestone 7: tests, documentation and release (7.7). Before a
    release the owner may want to run `examples/sway` and the test packs of
    the milestone in Minecraft.
- The Visual Studio Code extension was brought up to date with milestone 7
  on 2026-12-13, when the owner asked whether it was.
  - Found: the grammar on the branch already coloured `float`, `vec3` and
    numbers with a point, and the language server completed the new names.
    Hover showed nothing on a function that is part of Beacon, such as
    `sin`, or on `@s.position` and the other values every entity has. The
    Marketplace's public listing, read from here, has had version 0.3.0 of
    the extension since 2026-12-11 15:53 UTC: the one that starts the
    language server, with the grammar from before milestone 7. PyPI's
    newest Beacon is still 0.2.0, which has no `beaconmc lsp`, so the
    published extension tells everyone to run `pip install --upgrade
    beaconmc`, which cannot help them yet. The entry on the language server
    above warned of exactly that.
  - Built: hover on such a name shows its header or its type, and says that
    the function is part of Beacon or that every entity has the value. A
    `Use` from the analysis has `declared` set to `None` for it, and go to
    definition gives nothing there. The extension is version 0.4.0, since
    the Marketplace does not take 0.3.0 again. Its README says what is
    completed and what hover shows. One line of `docs/limits.md` said the
    editor does not say what `position` and the rest are; it now says that
    on `here.x` it shows the whole vector.
  - Checked: grammar tests for vectors, what every entity has, calls of
    functions that are part of Beacon and a `float` `const for`, and tests
    of the analysis and the server. All tests pass under Python 3.12 on
    Windows, with Ruff and Pyright clean, and `npm test` passes; 3.13 and
    3.14 were not run. Tried in the real editor with a separate profile and
    a script: the hover texts on `sin`, `floor`, `@s.position`,
    `@s.position.y` and a declared `@s.yaw`, no definition for `sin` and
    `@s.position`, and the scopes the editor gives `float`, `vec3`, `2.5`
    and `70.5`.
  - The package `beacon-language-0.4.0.vsix` was built here and installed
    in the owner's own Visual Studio Code, in place of 0.3.0 from the
    Marketplace. It is not on the Marketplace.
- Per-entity values that track the data of an entity were built on
  2026-12-13, at the owner's request: task 7.8. The owner chose the form
  `entity float hp tracks data Health for @a`, reading every tick for the
  entities the selector finds, and that storing into such a value is a
  build error ("Settled for `tracks data`" above). The owner chose to
  ship it in 0.3.0.
  - Built: a token for the path in the lexer, which ends at a space or a
    `#` outside brackets, braces and quotes; `TrackedData` in the syntax
    and the checked tree; the analysis pastes in what is known while
    building, checks the path and the selector as a command, and refuses
    a store; lowering writes `_beacon/track`, which `Program.track`
    names and the emitter puts first in the tick tag. `ReadData` takes no
    scale for an `int` or a `bool`. An `Execute` that runs a `ReadData` is
    one command, `execute as ... store result score ... run data get`. The
    command check reads an NBT path the way Minecraft does, so
    `Inventory]` is an error in a raw command too. The grammar of the
    Visual Studio Code extension colours the path, and hover shows the
    whole declaration.
  - Checked: a test project with its pack (`tracked_data`, with a
    hand-written tick tag merged in), the 16 messages of
    `tests/cases/errors/tracked_data.bcon`, tests of each stage, and
    `tests/test_tracked_data.py`, which runs `_beacon/track` in the
    stand-in for the scoreboard for two ticks. The example in section 11
    of the guide is built by `tests/test_docs.py`. 2403 tests pass and 1
    is skipped under Python 3.12 on Windows, with Ruff and Pyright clean,
    and `npm test` passes in `editors/vscode/`. Python 3.13 and 3.14 were
    not run. The language server was not tried in the real editor; its
    code did not change, only the text hover shows.
  - Not run in Minecraft. Taken on trust: that a `data get` which finds
    nothing leaves 0 in the score, and that a list without a scale gives
    how many entries it has.
- Version 0.3.0 was prepared on 2026-12-13, at the owner's request to build
  an update for PyPI. It holds everything under "Unreleased" until then:
  the check of raw commands, `mod_commands`, `target`, the language server,
  milestone 7 up to task 7.6, and `tracks data` (7.8). Task 7.7 is not
  ticked: the upload, the tag and the GitHub release are the owner's.
  - The version is 0.3.0 in pyproject.toml, the changelog entry is dated,
    the README has a section on what is new in 0.3, and the pages say "new
    in version 0.3" where they said "newer than 0.2.0".
  - A first build was made from a separate worktree of commit `c2a6680`
    with only the version changes, while `tracks data` was still being
    built in the folder. The owner then chose to ship `tracks data` in
    0.3.0 too, so that build was set aside and never put in `dist/`.
  - The files in `dist/` were built from the folder once `tracks data` and
    its pages were in. Before that build Ruff and Pyright were clean, 2403
    tests passed and 1 was skipped under Python 3.12, 3.13 and 3.14, and
    `npm test` passed in `editors/vscode/`. `python -m build` made
    `beaconmc-0.3.0-py3-none-any.whl` and `beaconmc-0.3.0.tar.gz`, and
    `twine check` passed both. The source archive holds exactly the files
    git tracks or would add, and nothing else. The wheel was installed in
    a new virtual environment: `beaconmc --version` said 0.3.0; it built
    `examples/sway`, `examples/tail` and the test project `tracked_data`
    the same as their `expected/` folders; a broken path after
    `tracks data` failed the build with its message; `beaconmc init` and
    `build` worked; and `beaconmc lsp` reported the same message and
    answered a hover on a tracked value.
  - Left for the owner: commit, merge `milestone-7` into `main` and push,
    since the README on PyPI links to the pages on `main`; upload with
    `twine upload dist/beaconmc-0.3.0*`; tag the commit `v0.3.0` and
    publish a GitHub release. The work was not committed when the files
    were built, so the commit should hold the tree as it was then. Nothing
    of milestone 7 has been run in Minecraft, and CI has not run it.

- Milestone 6 was started on 2026-12-14, on the branch `milestone-6` from
  `main` at `0628398`, and nothing of it is committed. Tasks 6.1 and 6.2
  were decided with the owner; 6.3, 6.4 and 6.5 were built next,
  with the choices listed under "Chosen for tasks 6.3 to 6.5".
  - Checked: Ruff and Pyright are clean, and 2479 tests pass and 1 is
    skipped under Python 3.12, 3.13 and 3.14. The test projects `origins_files` and `origins_files_with_mistakes` hold a pack
    and the messages, and `tests/test_origins.py` and
    `tests/test_origins_files.py` the rest.
  - The owner's two packs in the Modrinth profile, `formless` and
    `roboticist`, were turned into Beacon projects in a scratch folder,
    every power and origin as a `json` declaration, and built with the
    module on. `roboticist` built with nothing to report once `$schema` was
    let through. `formless` built with one warning:
    `permission_level` in an `execute_command` action, which Apoli 2.12
    does not read (the level comes from Apoli's config). Those builds
    found two fields the extraction script had missed, and both were fixed.
  - Not checked: nothing of the module has been run in Minecraft; the
    built `origins_files` pack has not been loaded with Origins. The
    language server's answers were tested through `tests/test_server.py`
    and not tried in Visual Studio Code. CI has not run any of it, and
    `npm test` was not run, since the grammar did not change.
  - The syntax rounds of task 6.7 are proposed, not decided, in
    `PROPOSALS.md`, for the owner to read and decide.
- The owner took the recommendation of every round of task 6.7 on
  2026-12-14 (under "Settled for the Origins syntax"), and tasks 6.8, 6.9,
  6.10, 6.12 and 6.11 were built the same day: `power` blocks with their
  settings, `on` events and sub-powers; names of powers and sub-powers
  (`smoke.eyes`); `origin` and `layer` blocks with `choosable in`; the
  tests `power @s smoke` and `origin @s fox in extra`, built from
  `/power has` and `/origin has` with a new IR instruction, `StoreResult`;
  and `resource` and `toggle` lines, after three more questions the owner
  answered. A resource is read with `/resource get` and stored with
  `resource set`, `change` and `operation`, the last through a second new
  IR instruction, `ScoreCommand`, a command with a score in it. What was
  filled in while building is in points 176 to 202 of section 10 of
  `docs/language.md`.
  - Checked: Ruff and Pyright are clean, and 2521 tests pass and 1 is
    skipped under Python 3.12. The test projects `power_blocks`,
    `origin_blocks`, `module_tests`, `resources_and_toggles` and one with
    mistakes for each hold the packs and the messages, and the examples of
    `docs/origins.md` are built by `tests/test_docs.py`. The stand-in for
    the scoreboard runs the tick of `module_tests` with given answers of
    `/power has` and `/origin has`, and a function of
    `resources_and_toggles` with given answers of `/resource get`.
    A scratch project built the files of an origin, a layer block and
    `data/origins/origin_layers/origin.json`, which were read by hand.
  - Not checked: nothing of it has been run in Minecraft, so it is not
    known that Apoli runs the functions of the `on` blocks as
    `docs/origins.md` says, that Origins adds an origin to its layer from
    the file `choosable in` writes, that `execute store result` stores
    what `/power has` gives back, and 0 when it fails, or that a toggle's
    key and a resource's bar work as `docs/origins.md` says. The language server was tested
    through `tests/test_server.py` only. CI has not run it, and the tests
    were not run under Python 3.13 and 3.14 this time.
- Task 6.13 was built on 2026-12-14, with the owner's answer for `when`
  (under "Settled for the Origins syntax"). A word, a comparison of a word
  or of a resource of `@s` with a number, `&&`, `||` and `!` become
  Apoli's conditions in the sub-power's `condition`; the words and the
  kinds of their numbers are read from the build's types, not written in
  the code. Any other part is a function `when-<sub-power>` that gives back
  1 or 0, which Apoli's `command` condition compares with 1, and parts of
  that kind next to each other make one function. The IR `Return` got a
  `value` for it. What was filled in is in points 203 to 207 of section 10
  of `docs/language.md`.
  - Checked against the source of Apoli 2.12.0-pre.4: the `command`
    condition runs its command as the entity, where it is, and compares
    the value the command gives back, which `return` sets; every event type
    leaves out a power whose condition fails, the callbacks too; and a key
    press is sent by the client without testing the condition, which the
    server then tests.
  - Checked: Ruff and Pyright are clean, and 2528 tests pass and 1 is
    skipped under Python 3.12. The projects `event_conditions` and
    `event_conditions_with_mistakes` hold the pack and the messages, the
    stand-in for the scoreboard runs a `when-` function and reads what it
    gives back, and the example in `docs/origins.md` is built by
    `tests/test_docs.py`.
  - Not checked: nothing of it has been run in Minecraft. Hover in the
    language server on a word of a `when` was tested through
    `tests/test_server.py` only.
- Task 6.14 was built on 2026-12-14, as round 5 of 6.7 settled it: a line
  `origins <action> { <fields> }` at the top level of an `on` block. The
  block stays one unit of code, so a variable keeps its value across an
  action; lowering cuts it at each action line into functions,
  `on-key_primary`, `on-key_primary-2` and so on, and the power runs them
  and the actions in order with Apoli's `and`. The action's JSON is
  written into the power's file with the places it came from, so that a
  mistake in it is reported on its line. `return` in such a block is an
  error, since the rest would still run. While building 6.14, the header
  of an `on` block with a `when` in parentheses was found to lose its
  closing `)` in the comment of its function, a mistake of 6.13 that is
  corrected. What was filled in is in points 208 to 213 of section 10 of
  `docs/language.md`.
  - Checked: Ruff and Pyright are clean, and 2536 tests pass and 1 is
    skipped under Python 3.12. The projects `action_lines` and
    `action_lines_with_mistakes` hold the pack and the messages, the
    stand-in for the scoreboard runs the two functions of one block and
    sees a variable keep its value between them, and the example in
    `docs/origins.md` is built by `tests/test_docs.py`.
  - Not checked: nothing of it has been run in Minecraft, so it is not
    known that the player's game sees `add_velocity` at once when it runs
    between two functions. The grammar of the editor extension knows
    nothing of the module yet (power blocks, `when`, action lines), and
    colours the JSON of an action line as Beacon code; that is left for
    6.16.
- Task 6.15 was built on 2026-12-14 (6.15.1), as round 7 of 6.7 settled
  it, with the owner's answer the same day that a dimension change is
  noticed through an advancement. `on start` and `on stop` are events of a
  `power` block. A score per power, `<namespace>.<file>.<power>-started`,
  says which ran last, and each tests it first and sets it, so that
  Apoli's `gained` and `added` for one grant run `on start` once. The power
  gets three sub-powers, `start` (`gained`, `added`, `respawned`), `stop`
  (`lost`, `removed`) and `stop_death` (`action_on_death`), named in the
  build's data under `[life]`. A power with only one of the two gets the
  other with no code. The load tag runs `_beacon/restart` after setup,
  which runs `on stop` then `on start` as every entity whose score is 1,
  and the advancement `_beacon/changed_dimension` does the same for a
  player who changes dimension. Choices made while building, which the
  owner has not seen: a power has one of each block; `when` and `origins`
  lines are errors in them, since Beacon runs them itself where no event
  of Apoli is there to run an action; a non-player entity that changes
  dimension is left to Apoli's `removed` and `added`. Section 10 of
  `docs/language.md` has them as points 214 to 219. Apoli's source was
  read again for one case: a `condition` on the power itself does not
  reach its sub-powers, so the three are always active.
  - Checked: Ruff and Pyright are clean, and 2543 tests pass and 1 is
    skipped under Python 3.12. The projects `life_events` and
    `life_events_with_mistakes` hold the pack and the messages, the
    stand-in for the scoreboard runs `on start` twice and `on stop` twice
    and sees each run once, the restart run stop then start, and the
    made `on stop` let `on start` run again. The commands Beacon writes for
    it were built as raw commands and pass the check of 1.21.1, and the
    example in `docs/origins.md` is built by `tests/test_docs.py`.
  - Not checked: nothing of it has been run in Minecraft, which is
    6.15.2, the owner's. Not known: whether Apoli's `removed` runs before
    the player is saved when leaving the world; whether Fabric's unload
    and load events come for a player who changes dimension, which would
    run the pair twice in order; whether the advancement's reward runs in
    the new dimension at the place of arrival; and what changing origin
    with `/origin set` runs.
- `FORMLESS.md` was written on 2026-12-14, a plan for porting the
  owner's Origins pack Formless to Beacon, and the owner took its five
  recommendations the same day (task 6.19, "Settled for the Formless
  port"). While planning, a scratch project read the whole pack: Beacon's
  check of 1.21.1 accepts all 4,964 of its commands that are not macro
  lines, and the Origins check finds one field that Apoli does not read,
  `permission_level` in `scary.json`. It also showed that the files
  under `data/` are not checked, although round 6.7.6 settled that they
  would be. Task 6.19.1 was done the same day: the project is
  the owner's project `formless` in the test world's `datapacks` folder,
  with Formlesser's `data/` and `tools/` copied in. (It was first made in
  `C:\Users\boraf\source\repos\formless`, and moved at the owner's word.)
  - Checked: `beaconmc build` of this checkout writes Formlesser back out
    file for file, compared with `diff`, except for the two changes
    meant: `permission_level` is left out of `scary.json`, and the folder
    `data/minecraft/functions/`, which 1.21.1 does not read, is gone. The
    build warns that there are no `.bcon` files yet. Ruff and Pyright are
    clean, and 2543 tests pass and 1 is skipped under Python 3.12. Only
    Markdown files of this repository changed.
  - Not checked: nothing of the port has been run in Minecraft. The built
    pack is Formlesser's own files, so step 1 changes nothing in the game.
- Tasks 6.19.2 to 6.19.4 were done the same day: the origin, Hovering,
  Formlessness, Parasitic Sustenance, Abomination, Fragile and Insomniac
  are Beacon source in `src/formless.bcon`, the husk and the golems in
  `src/husk.bcon` and `src/golem.bcon`, and the predicates and the block
  tag in the files the legs and sounds will move to. Section 9 of
  `FORMLESS.md` lists what moved, which names changed and why.
  - Checked: the build gives no error and no warning. A script in the
    port, `tools/compare_powers.py`, compares each moved power, the origin,
    the layer, the predicates and the tag with Formlesser's, with the old
    names mapped to the new: what differs is what was meant (`on start`,
    `on stop` and `on tick` in Abomination and Fragile, Insomniac as a
    `multiple` power), and two fields of Hovering's resources that Beacon
    leaves out. Those are Apoli's defaults, read in `ResourcePowerType.java`
    at the commit of Apoli named in the build's data. The hand-written
    functions left differ from Formlesser's only where they name a
    predicate or the tag.
  - Not checked: nothing of the port has been run in Minecraft.
  - Found for Beacon: a per-entity value compared with a variable is
    copied into a temporary score first, so `if (@s.formless.owner ==
    mine)` inside an `as` block takes two commands per entity where one,
    `execute if score @s <objective> = <holder> <objective>`, would do.
- Task 7.9 was done the same day: `random(low, high)`. The owner took the
  four recommendations of 7.9.1 ("Settled for `random`"), and 7.9.2 built
  it. The analysis stage works the range out while building and checks it
  (`_random` in `analysis.py`), lowering writes the IR instruction
  `Random`, and `commands.py` writes it as `execute store result score ...
  run random value <low>..<high>`. `random` is a row of
  `targets/features.toml`, from 1.20.2, which is when the command came,
  per minecraft.wiki's history of the page.
  - Checked: Ruff and Pyright are clean, and 2562 tests pass and 1 is
    skipped under Python 3.12, 3.13 and 3.14. The project `random_numbers`
    holds the pack, and `tests/cases/errors/random_numbers` the messages
    for each mistake. `tests/test_random.py` runs the lines in the
    stand-in for the scoreboard, which now draws a number for `Random`
    from Python's own random numbers, seeded, or takes the numbers a test
    lists: every number of `random(1, 6)` comes up, and every thousandth
    of `random(0.85, 1.1)`. The examples in `docs/language.md` and
    `docs/guide.md` are built by `tests/test_docs.py`, and a version
    before 1.20.2 reports that it lacks the command.
    The language server completes `random` and shows what it takes on
    hover, from the table it shares with the analysis stage. The grammar
    of the editor extension names no function of Beacon, so it did not
    change.
  - Not checked: no `random value` line has been run in Minecraft. That
    the command includes both ends and that its result is the number
    drawn is from minecraft.wiki, read on 2026-12-14, not tried.
- Tasks 6.19.5 to 6.19.8 were done the same day, with this checkout: the
  sounds, the legs and the debug functions of Formless are Beacon source
  in `src/sound/`, `src/legs/` and `src/debug.bcon` of the port, and
  `tools/legs_draw.py` writes `src/legs/drawn.bcon` with the number of
  segments in place of `seg/complete`. Under `data/` only the generated
  drawing code and the macro `debug/legs/block` are left. Section 9 of
  `FORMLESS.md` lists the names that changed and the choices made, which
  the owner has not reviewed: a tag for each set of legs, a tag for the
  loose tips, a tick counter in place of `/time query gametime`, and
  `when health > 0` on the sounds.
  - Checked: the build gives no error and no warning.
    `tools/compare_powers.py` finds only the differences meant, in `legs`
    and `sound` too. Each built function of the legs and the sounds was
    read beside Formlesser's. Run again, the drawing script changed
    nothing in the drawing code but 47 comments, compared with `diff`.
    Nothing in this repository but Markdown changed.
  - Not checked: nothing of the port has been run in Minecraft, and the
    commands a tick have not been counted.
  - Found for Beacon: no form counts entities in one command, so counting
    132 segments runs 132 `scoreboard players add` lines where
    `execute store result ... if entity` is one; a `return` inside `at @s
    { ... }` becomes a function and a flag, four commands where
    Formlesser's `execute at @s if block ... run return run function`
    is one; and putting a score into storage takes a macro line.
- The editor extension was brought up to milestone 6 the same day, after
  the owner said it was behind. Its grammar had no rule for the Origins
  module, and coloured `on hurt` and the other events as the header of an
  `execute on` block. It now colours `power`, `origin` and `layer` blocks
  and their settings, the events with `every`, `cooldown`, `key` and
  `when`, `resource` and `toggle` lines, the tests `power @s ...` and
  `origin @s ...`, sub-powers written with `json`, and `origins` action
  lines. None of the words is reserved, so each rule needs the shape of
  the line after the word, and the word alone stays an ordinary name. The
  extension stays 0.4.0, which has not been on the Marketplace. Its README
  says what is coloured and what hover shows for the module.
  - Checked: `npm test` passes, with a new grammar test,
    `tests/origins.bcon`, which also checks that `on attacker`, and
    `name`, `order`, `resource` and `power` used as variables, keep their
    colours; it fails when one scope in it is changed. Four new tests in
    `tests/test_vscode.py` tie the grammar's events, blocks and settings
    to `POWER_EVENTS`, `SETTINGS_WORDS`, `SETTINGS` and `IMPACTS`. Ruff
    and Pyright are clean, and 2566 tests pass and 1 is skipped under
    Python 3.12. The grammar was run over the sources of the Formless
    port, the examples and the test projects, 6,602 lines, and no line at
    the top level of a file started inside a rule.
  - Not checked: the colours were not looked at in Visual Studio Code
    itself; the tests use the same library it colours with. The language
    server did not change.
- Task 6.19.10 was added and done the same day, when the owner asked for
  the Formless port to be finished: nothing of the port is under `data/`
  now. `tools/legs_draw.py` writes `src/legs/draw/curve.bcon` and
  `src/legs/draw/chain.bcon` in place of 242 `.mcfunction` files, with no
  macro in them: the segments of the leg being drawn carry a tag while it
  is drawn, in place of the macro argument `leg`, and the segments are
  summoned of air and given their block from storage by `seg.init`, in
  place of the macro argument `block`. `debug/legs/block` became
  `debug/material`, which takes the block held in the main hand, as the
  owner chose ("Settled for the Formless port"). Section 9 of
  `FORMLESS.md` says how.
  - Checked: the build gives no error and no warning, and has no macro
    line but Beacon's own. A script compared each of the 242 drawing
    functions Beacon builds with the one it replaces, with the names and
    tags mapped, and all are the same command for command. Breaking a
    `tp` and a call in a copy gave build errors. Nothing in this
    repository but Markdown changed.
  - Not checked: nothing of the port has been run in Minecraft, and the
    commands a tick have not been counted.
  - Found for Beacon: the check of raw commands let through a `/summon`
    whose NBT has a list that mixes a word with numbers,
    `[-0.0300q,-0.0300f,...]`, which Minecraft refuses. That the headers
    of context blocks and the tests are not checked is in
    `docs/limits.md` already.
- Minecraft 1.20.1 was added on 2026-12-15, when the owner asked to "add
  1.20.1 compatibility": task 8.5.2.1, a new sub-task of 8.5.2. The choices
  are under "Chosen for Minecraft 1.20.1". Nothing of it is committed or
  released.
  - Built: `targets/1.20.1.toml` and `1.20.1.commands.json`, fetched with
    `scripts/refresh_targets.py 1.20.1` from mcmeta's tag `1.20.1-summary`,
    whose list of versions gives pack format 15, as the wiki's page "Pack
    format" does. `target = "1.20.1"` and `--target 1.20.1` build a pack
    with the folders `functions`, `tags/functions` and the plural folders of
    `json` files. Lowering writes leaving without `return run` for it, the
    command check reads particles as 1.20.1 does, and the editor checks and
    completes against 1.20.1.
  - Checked: `tests/test_return_run.py` lowers the project `leaving`, a set
    of harder cases (a block that changes its own test, a test that reads
    `#return`, nested loops whose `break` share a flag, a context block)
    and the maths functions for both versions, runs both in the stand-in
    for the scoreboard from the same scores, and compares the commands and
    scores. Two deliberate mistakes in the new lowering, not storing the
    test and not setting the flag back, each made tests fail. The projects
    `older_target` and `older_target_lacks_macros` fix the pack and the
    messages; four examples in section 8 of `docs/output.md` are built for
    1.20.1 by `tests/test_docs.py`, which has a new mark
    `<!-- target: 1.20.1 -->`. Built for 1.20.1, `cooldown`, `hello`,
    `mixed` and `tail` build; `countdown`, `kill_counter`, `maths`,
    `multifile`, `raycast` and `sway` stop at the macro error, all but
    `sway` for a number written into `tellraw` or `title` text. The four
    checks passed, and the tests under Python 3.13 and 3.14 (2643 passed,
    one skipped as before).
  - Not checked: nothing has been run in Minecraft 1.20.1. That `return`
    in 1.20.1 ends only the function it is in, also after `execute ... run`
    and in a function run for several entities, is from how 1.20.1's
    function queue is remembered to work (each waiting command is marked
    with its depth, and `return` drops the rest at its own depth); the
    wiki's pages on `return` and functions give the dates but not this. The
    particle options are from Spyglass's parser, not from the game. The
    editor was not tried in Visual Studio Code for 1.20.1; the server tests
    cover it.
  - What could follow: task 8.5.2.2, another way to write a value from the
    game for 1.20.1 (a score component in JSON text, a marker entity or
    `execute store ... entity` for a `tp`) and `random`, which needs the
    owner's choices; 1.20 (task 8.5.2.3); the Origins module for 1.20.1.
- A value from the game in text, for 1.20.1, was built the same day (task
  8.5.2.5), after the owner chose to show it as a score. The details are
  under "A value from the game in text, for 1.20.1". Nothing of it is
  committed or released.
  - Built: `scoretext.py`, `CommandChecker.arguments`, the IR instruction
    `ScoreText`, the four messages in the analysis stage, and the hint of
    the target check for macros. Built for 1.20.1, `kill_counter`, `maths`,
    `multifile` and `raycast` build now too; `countdown` stops at a value
    in the position of `particle` and `summon`, and `sway` at its `tp`.
  - Checked: `tests/test_score_text.py` takes JSON apart for each kind of
    text and refuses each kind of place, and runs a program for 1.21.1 and
    for 1.20.1 in the stand-in for the scoreboard, which fills in a score
    in text as the game does, and compares the words and style a player
    would see, run by run. Putting the pieces after the old `extra`, and
    dropping the style of an object, each made it fail. The projects
    `older_target_text` and `older_target_text_with_mistakes` fix the pack
    and the messages, and an example in section 8 of `docs/output.md` is
    built for 1.20.1. The four checks passed, and the tests under Python
    3.13 and 3.14 (2686 passed, one skipped as before).
  - Not checked: nothing of it has been run in Minecraft. That `tellraw`,
    `title` and `bossbar` fill in the scores of their text, that `team
    modify` and `scoreboard objectives` do not, that a score with no number
    shows nothing, and that 1.20.1 reads text as strict JSON, are from how
    the game is remembered to work, not from its code or the wiki.
