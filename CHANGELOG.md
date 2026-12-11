# Changelog

Every change to Beacon that someone using it would notice is listed here,
newest first.

Before version 1.0, a release may stop a program from building that built with
the release before it, or change the datapack it builds. Each change of that
kind is marked **Breaking** and says what to do.

The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

Nothing yet.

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
