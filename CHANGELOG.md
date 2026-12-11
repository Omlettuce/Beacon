# Changelog

Every change to Beacon that someone using it would notice is listed here,
newest first.

Before version 1.0, a release may stop a program from building that built with
the release before it, or change the datapack it builds. Each change of that
kind is marked **Breaking** and says what to do.

The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

### Added

- The build checks Minecraft commands. Every line that starts with `/` is
  read against the list of commands of Minecraft 1.21.1, the one the game's
  own data generator writes, and a command the game would refuse is reported
  with its place and a hint: a misspelt command or word, a command that
  stops early or runs on too long, a number outside what the command takes,
  a selector, position or piece of NBT that is put together wrongly. The
  check does not look up what a command names, and it leaves JSON text,
  blocks and items with their states, NBT paths and particles to Minecraft.
  [Known limits](docs/limits.md#commands) has the list.
- `mod_commands` in `beacon.toml` names the commands that mods add, as in
  `mod_commands = ["power", "origin"]`. A command that starts with one of
  them, at the start of a line or after `run`, goes into the pack without
  being read. `beaconmc init` writes the line as a comment.
- `target` in `beacon.toml` names the Minecraft version a pack is built for,
  as in `target = "1.21.1"`, and `beaconmc build --target 1.21.1` builds for
  a version whatever the file says. `watch` takes `--target` too. The
  version decides the pack format, the names of the folders and the list of
  commands a command is read against. Beacon has the data of 1.21.1 only so
  far, so that is the one value both take: another version is refused with
  a message that lists what there is. `beaconmc init` writes the line.
- `beaconmc lsp`, a language server. An editor that runs it shows the errors
  and warnings of a build while you type, for the text as it is in the
  editor, saved or not. It also jumps to where a name is declared, says what
  a name is, and completes names. It speaks the Language Server Protocol
  over standard input and output and writes nothing to disk.
- The language server completes Minecraft commands on a line that starts
  with `/`: the commands and the words that can follow, values that are one
  word from a list, selectors and their tests, `~ ~ ~` where a position
  goes, and the functions of the project where a function is named. It
  takes the list of commands of the version `target` names and offers the
  commands in `mod_commands` as well. It does not offer blocks, items,
  entities, objectives or tags.
- The Visual Studio Code extension starts the language server by itself
  when `beaconmc` is installed: mistakes are underlined in `.bcon` files and
  in `beacon.toml`, "Go to Definition" and the text shown at a name work,
  and names and commands are completed. Two settings,
  `beacon.server.enabled` and `beacon.server.path`, turn it off or say where
  `beaconmc` is, and the command "Beacon: Restart Language Server" starts it
  again. Without `beaconmc` the extension colours as before and says what is
  missing.

### Changed

- **Breaking:** a command that Minecraft 1.21.1 would refuse stops the
  build. 0.2.0 wrote every command into the pack as it was. Correct the
  command. If it is a command of a mod, name it in `mod_commands`. If
  Minecraft does accept it, that is a bug in the check: please report it,
  and list the command's first word in `mod_commands` until it is fixed.
- A setting in `beacon.toml` that Beacon does not know is still an error,
  and its hint now lists `target` and `mod_commands` among the settings.
- The Visual Studio Code extension needs Visual Studio Code 1.91 or newer.
  It was 1.75.

## 0.2.0 - 2026-12-11

What can be worked out while the pack is built: constants, text, loops and
choices that leave only their result in the pack, shorter names across files,
JSON files in the source, and `${...}` in more places.

### Added

- Constants: `const int SEGMENTS = 6`, at the top level of a file or inside a
  block. A constant is worked out while building, from numbers, `true`,
  `false`, other constants and the operators. Wherever its name is used the
  pack holds the value, so `${SEGMENTS}` in a command needs no macro.
- `const for (int i = 0; i < SEGMENTS; i += 1) { ... }` writes its body into
  the pack once for each step, with `i` as a number in each copy.
- `const if (DEBUG) { ... } else { ... }` chooses a block while building and
  leaves the other out of the pack. Both blocks are checked for mistakes.
- Text constants: `const string TAG = "tail"`. Text is written in double
  quotes, and `${...}` inside the quotes pastes in a constant or a
  calculation: `"${TAG}_${i}"`. `${TAG}` in a command writes the text into
  it. Two pieces of text can be compared with `==` and `!=` in a `const if`.
  Text exists only while the pack is built, so only a constant can be a
  `string`.
- `import game.players` lets a file write `players.reset()` for
  `game.players.reset()`, and `import game.players as p` chooses the short
  name. The full path keeps working, and the pack is the same either way.
  A path that leaves the folders out now gets a hint that names the import
  to add.
- JSON files in a source file: `json predicate is_sneaking { ... }` at the
  top level writes the predicate `<namespace>:<source file>/is_sneaking` into
  the pack. The word after `json` is the datapack folder for that kind of
  file, such as `loot_table` or `tags/block`, or a folder a mod reads, such
  as `powers`. `${...}` pastes a constant or a calculation into the file, and
  the build checks that the result is JSON. A folder name from before
  Minecraft 1.21, such as `predicates`, gets a warning. `json` is not a
  reserved word, so a name called `json` still works.
- `${...}` outside commands: in the header of a block, in a Minecraft test,
  in the selector of a per-entity value and in the move of a loop, as in
  `as @e[tag=${TAG}_${i}] at @s { ... }`. A number, a constant or text is
  written in while building. A value from the game is filled in when the
  line runs: Beacon builds the line as a macro function and calls it with
  the value.
- The starting value of a top-level variable can be a calculation on numbers
  and constants: `int ticks_left = 90 * TICKS_PER_SECOND`.
- The `tail` example builds. It is a chain of block displays that follows a
  player, written with everything in this list.

### Changed

- A calculation that uses nothing from the game is worked out while building:
  `x = 1 + 2 * 3` is one command that stores 7. The pack does what it did
  before, with fewer commands.
- **Breaking:** such a calculation is a build error when it divides by zero,
  or when its result does not fit in an `int`. `x = 10 / 0` and
  `x = 2147483647 + 1` built with 0.1.0 and do not build now. Correct the
  calculation, or write the number that was meant.
- **Breaking:** `string` is a reserved word. A variable, function, file or
  folder called `string` has to be renamed.
- **Breaking:** `${` in the header of a block, in a test, in a selector or in
  the move of a loop now starts an insertion. 0.1.0 passed it to Minecraft as
  it was written. For the plain characters, write `\${`.
- Minecraft's own `$(name)` in one of those four places now gets the warning
  it gets in a command. The pack is the same.
- Text in quotes outside a command is now a value. `int x = "hello"` used to
  be reported as "expected a value", and is now reported as a `string` stored
  in an `int`.
- The same message at the same place is shown once.

## 0.1.0 - 2026-12-11

The first release. It builds datapacks for Minecraft Java Edition 1.21.1
(data pack format 48).

### Added

The language, defined in [docs/language.md](docs/language.md):

- `int` and `bool` variables, at the top level of a file and inside functions.
- Arithmetic, comparisons, `&&`, `||` and `!`, with C-style precedence. `/` and
  `%` round down, as Minecraft's own scoreboard operations do.
- `if`, `else if` and `else`. A Minecraft test such as
  `if (entity @e[type=zombie,distance=..5])` is a condition like any other and
  can be combined with `!`, `&&` and `||`.
- `while` and `for` loops that run in the game, with `break` and `continue`.
  The last part of a loop header can move the loop each repeat:
  `while (steps < 100; positioned ^ ^ ^0.1)`.
- Functions with parameters and a result. Every file can call every other
  file's functions by folder path: `game.round.start()`.
- Context blocks headed by `execute` modifiers: `as @a at @s { ... }`.
- Per-entity values: `entity int cooldown`, used as `@s.cooldown`. A value can
  follow a scoreboard criterion with `tracks`.
- `${...}` puts the value of an expression into a command.
- `on load` and `on tick` blocks.
- Raw commands on lines that start with `/`. A backslash at the end of a line
  continues a long command on the next line.

The `beaconmc` command:

- `beaconmc build` builds a project into a datapack.
- `beaconmc watch` builds, then builds again each time a file of the project
  changes. It keeps running after a build that failed.
- `beaconmc init` starts a project: a `beacon.toml`, a first source file and a
  `.gitignore`.
- `output` in `beacon.toml` can be any folder, including one inside a world's
  `datapacks` folder.
- The project's hand-written `data/` folder is copied into the pack. Its
  `load` and `tick` function tags are joined with the ones Beacon makes.
- A build only replaces and removes files that an earlier build wrote. A file
  it did not write is never changed.

Messages:

- Every error and warning names the file, line and column, shows the source
  line, and says what was expected. Most add a hint that says what to do.
- A name that is nearly right gets a suggestion, such as "Did you mean
  `steps`?".
- One build reports every mistake it can find, not only the first.

The built pack:

- Each generated function starts with a comment that names the source file
  and line it was made from.
- The names of functions, scores and storage are the same from one build to
  the next. They are set out in [docs/output.md](docs/output.md).

Editor support:

- Syntax highlighting for Visual Studio Code. The extension is on the
  Marketplace as "Beacon Datapack Language", and its source is in
  `editors/vscode/`.

Documentation, in `docs/`:

- [Getting started](docs/getting-started.md), [the language
  guide](docs/guide.md), [commands and settings](docs/commands.md) and
  [known limits](docs/limits.md). Every example in them is built by the
  tests.

### Not in this release

- `const`, `import` and `recursive` are reserved. Using one is a build error
  that says the feature is planned.
- Decimal numbers, text values and vectors.
- Minecraft versions other than 1.21.1.

### Decided differently before the first release

Nothing was published while these changed, so no program is affected. They
are listed because the hand-written examples in the repository changed with
them.

- The package, the command and the Python import are all `beaconmc`. The
  first plan was a package `beacon-mc` with the command `beacon`.
- `/` and `%` round down. Rounding toward zero was agreed first and then
  dropped, so `-7 / 2` is `-4`, not `-3`.
- A command continues on the next line only after a backslash. An open `{` or
  `[` at the end of a line was agreed first as another way and then dropped.
- In the header of a context block, a `#` before the `{` is part of the
  header, so `as @a if block ~ ~-1 ~ #minecraft:logs {` works. A comment goes
  after the `{`.
- A file or a folder under `src/` cannot be named with a reserved word.
