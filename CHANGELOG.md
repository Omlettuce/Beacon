# Changelog

Every change to Beacon that someone using it would notice is listed here,
newest first.

Before version 1.0, a release may stop a program from building that built with
the release before it, or change the datapack it builds. Each change of that
kind is marked **Breaking** and says what to do.

The layout follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

### Added

- A module for the Origins mod, switched on with `modules = ["origins"]` in
  `beacon.toml`. It knows Origins 1.13.0-pre.4 for Minecraft 1.21.1. With
  it, the powers, origins and layers written with `json powers`,
  `json origins` and `json origin_layers` are read the way Origins reads
  them: an unknown type, a missing field or a value of the wrong kind stops
  the build, and a field Origins does not read gets a warning. A power,
  origin or function of the pack's own namespace that one of them names
  must be in the pack, and the command of an `execute_command` action is
  checked like a raw command. `/power`, `/origin` and `/resource` build
  without a line in `mod_commands`. An `[origins]` table can name the build
  of Origins with `version`. [The Origins module](docs/origins.md) says
  what is checked and what is not.
- `beaconmc init --module origins` starts a project with the module
  switched on, a power, an origin and the file that puts the origin on the
  screen where a player chooses one.
- `power` blocks, with the Origins module: a power with its name and
  description, an `on` block of Beacon code for each event it reacts to
  (`on tick every 20`, `on gained`, `on key primary cooldown 40`, `on hit`
  and ten more), and sub-powers written as `json eyes { ... }`. The block
  becomes one `multiple` power, and each `on` block a function and the
  sub-power that runs it. `power` is still an ordinary name everywhere else.
- `origin` and `layer` blocks, with the Origins module. An origin's lines
  are `name`, `description`, `icon minecraft:sweet_berries`, `impact low`,
  `order`, `powers smoke, smoke.eyes, origins:no_shield` and
  `choosable in origins:origin`, which puts the origin on the screen where
  a player chooses one without a hand-written file. A layer's lines are
  `name`, `order`, `origins` and `hidden`. Powers and origins are named by
  their Beacon names, `smoke.eyes` being a sub-power, or by their full
  names, and any other field goes in a `json { ... }` line inside the block.
- `resource mana 0..100 = 100 shown` and `toggle flying key primary`, with
  the Origins module: a number that Origins keeps per entity, and a `bool`
  that a key flips. Code reads and stores both like any per-entity value,
  `@s.mana -= 10`. At the top level of a file each is a power of its own,
  and in a `power` block part of that power.
- The tests `power @s smoke` and `origin @s fox in extra`, with the Origins
  module, built from `/power has` and `/origin has`. They combine with `!`,
  `&&` and `||` like any test.
- `when` after an event of a `power` block, as in
  `on key primary when (sneaking && health > 6 && @s.mana >= 10)`. Words
  such as `sneaking`, comparisons such as `health > 6` and a resource
  compared with a number become the conditions of Origins, and any other
  part a function that the `command` condition of Apoli runs.
- Action lines in the `on` blocks of a power, with the Origins module:
  `origins add_velocity { "y": 1.2 }` runs an action of Origins between
  the code above it and the code below it, which become a function each.
  The JSON is checked like the rest of the power.
- `on start` and `on stop` in a `power` block, with the Origins module. Each
  runs once whenever the power starts or stops applying to an entity, and
  neither runs twice in a row. The pack runs `on stop` then `on start`
  again after `/reload` and when a player changes dimension, through an
  advancement of its own.
- `random(low, high)`, a number from `low` to `high`, both included, that
  the game draws each time the line runs: `random(1, 6)` is a die. It is
  one `random value` command. `low` and `high` must be known while
  building. With a decimal among them the answer is a `float`, drawn in
  steps of 0.001. Like `sqrt`, the name is not reserved, and a function of
  the file's own called `random` comes first. It needs Minecraft 1.20.2 or
  newer.
- The Visual Studio Code extension colours the lines of the Origins module:
  `power`, `origin` and `layer` blocks and their settings, the events of a
  power with `every`, `cooldown`, `key` and `when`, `resource` and `toggle`
  lines, the tests `power @s ...` and `origin @s ...`, and the JSON of a
  sub-power and of an `origins` action line. Before, `on hurt` and the
  other events were coloured as the header of an `execute on` block.
- Packs for Minecraft 1.20.1: `target = "1.20.1"` in `beacon.toml`, or
  `--target 1.20.1` on `build` and `watch`. The pack gets pack format 15 and
  the folders 1.20.1 reads, such as `functions`, `tags/functions` and, for
  `json predicate ...`, `predicates`. Raw commands are read against the
  commands of 1.20.1, in the build and in the editor, including the options
  of a particle written as separate words, as in
  `particle dust 1.0 0.0 0.0 1.0 ~ ~ ~`. Leaving a block early is written
  without `return run`, which 1.20.1 does not have. 1.20.1 has no macro
  functions either, so a value from the game in `${...}` in the words of the
  text of `tellraw`, `title` or `bossbar` becomes the score that holds it,
  which the game fills in: `/tellraw @a "Kills: ${kills}"` is built as
  `tellraw @a ["Kills: ",{"score":{...}}]`. A `float` or a `vec3` cannot be
  shown that way. A value from the game anywhere else, and
  `random(low, high)`, cannot be built for 1.20.1 yet, and the build says
  so, in a command at the `${...}`. Nothing built for 1.20.1 has been run in
  Minecraft yet.

### Changed

- A raw command of the Origins mod, such as `/power grant`, in a project
  without the module now has a hint that says how to switch the module on,
  in place of the line for `mod_commands`. The line for `mod_commands`
  still works.

## 0.3.0 - 2026-12-13

Maths for animation: numbers with decimal places, maths functions, vectors,
and where an entity is, how it is turned and how a display entity is drawn.
A value for each entity can follow the entity's data. The Minecraft
commands in a program are checked, the Minecraft version is a setting, and
an editor gets help from a language server.

### Added

- Numbers with decimal places: the type `float`. A number with a point, such
  as `0.5`, is a `float`, and a variable, a constant, a parameter, the value
  a function gives back and a value for each entity can be one. It has three
  decimal places and goes from -2147483.648 to 2147483.647, kept as a score
  of thousandths. `+`, `-`, `%` and the comparisons cost what they cost for
  an `int`. `*` and `/` give the right answer to three decimal places
  whenever it fits: in one command by a whole number, seven by a fixed
  number such as `1.5`, and 13 and 19 for two `float`s from the game.
  Section 19 of [the guide](docs/guide.md) shows it.
- An `int` can be used wherever a `float` is wanted. The other way round
  takes `floor(x)`, `round(x)` or `ceil(x)`, which are part of Beacon, and
  `float(n)` makes a `float` of an `int` in words. The build warns when two
  `int`s are divided and the result is used as a `float`, as in
  `float half = 7 / 2`, because that division rounds down first.
- `${...}` takes a `float` and puts it into a command, a header, a test, a
  selector or a move as a decimal number, so it can be a coordinate or a
  distance: `/tp @s ~ ~${height} ~`. A `float` constant is pasted in while
  building, also into text and JSON files.
- The counting constant of a `const for` can be a `float`:
  `const for (float t = 0.0; t <= 1.0; t += 0.25)`.
- Maths functions that are part of Beacon: `abs(x)`, `min(a, b)`,
  `max(a, b)`, `clamp(x, low, high)`, `lerp(a, b, t)`, `sqrt(x)`,
  `sin(angle)`, `cos(angle)` and `atan2(y, x)`. You call them by name and
  declare nothing. An angle is in degrees: `sin(30.0)` is 0.5 and
  `atan2(1.0, 1.0)` is 45.0. `abs`, `min`, `max` and `clamp` give an `int`
  when every argument is one, and the others give a `float`. With arguments
  that are known while building they are worked out by the build, so a
  constant can use them. Section 20 of [the guide](docs/guide.md) shows
  them.
- What the maths functions cost in the game: `abs`, `min` and `max` are one
  command, `clamp` is two and `lerp` is four with a share such as `0.1`.
  `sqrt`, `sin`, `cos` and `atan2` become functions of their own under
  `_beacon/built-in/`, which a pack only gets when it uses them, and take
  32, 19, 19 and 40 commands for each use. They use scores and nothing
  else. `sqrt` is within 0.001, `sin` and `cos` within 0.0006, and `atan2`
  within 0.005 of a degree, and round values such as `sqrt(6.25)` and
  `sin(90)` are exact.
- A function that a file declares under the name of a maths function comes
  first in that file, so a pack with its own `abs` or `clamp` builds as it
  did.
- Vectors: the type `vec3`, three `float`s kept together, written
  `vec3(0.0, 1.5, -0.4)` with the parts `.x`, `.y` and `.z`. A variable, a
  constant, a parameter, the value a function gives back and a value for
  each entity can be one. `+` and `-` work on two vectors, `*` and `/` on a
  vector and a number, and `+=`, `-=`, `*=` and `/=` change one. Each is the
  sum on `float`s done for each part. Section 21 of
  [the guide](docs/guide.md) shows it.
- Vector functions that are part of Beacon: `dot(a, b)`, `cross(a, b)`,
  `length(v)` and `normalize(v)`, and `lerp(a, b, t)` takes two vectors.
  `length` and `normalize` become functions of their own under
  `_beacon/built-in/` and take 58 and 57 commands for each use. `length` is
  within 0.001 for a vector with no part beyond 2000.0, and `normalize` is
  within 0.0006 in each part. With vectors that are known while building
  they are worked out by the build, so a constant can use them.
- Where an entity is and how it is turned, without a declaration:
  `@s.position` is a `vec3`, `@s.yaw` and `@s.pitch` are `float`s in
  degrees, and `@s.direction` is the vector of length 1 along which the
  entity looks. Reading needs a selector that matches one entity.
- Storing into `@s.position`, `@s.yaw` or `@s.pitch` moves or turns the
  entity: `@s.position = home`, `@s.position += velocity`,
  `@s.position.y = 70.5`, `@s.yaw += 5`. Beacon writes the `tp` command.
  `=`, `+=` and `-=` work for every entity a selector finds, as in
  `@e[tag=part].position += velocity`.
- `${...}` takes a `vec3` and writes its three numbers with a space between
  them, as a command takes a place: `/particle minecraft:flame ${home} 0 0
  0 0 1`. In a JSON file it is written as a list.
- `@s.direction` can be stored: `@s.direction = target - @s.position`
  turns an entity to look along a vector of any length, with one `tp`.
- `@s.scale` and `@s.translation` are the size and the offset of a block,
  item or text display, as `vec3`s that are read and stored like
  `@s.position`: `@s.scale = vec3(0.3, 0.3, 0.3)`. Storing one starts a
  glide over the entity's `interpolation_duration`. Section 22 of
  [the guide](docs/guide.md) shows them.
- The example `examples/sway`: a tail of block displays that swings from
  side to side behind a player and is sent ahead by the player's speed, so
  that it stays on a player who walks.
- A per-entity value that a file declares as `position`, `yaw`, `pitch`,
  `direction`, `scale` or `translation`, and a function it declares as
  `dot`, `cross`, `length` or `normalize`, come first in that file, so a
  pack that has one builds as it did.
- The language server offers `floor`, `round`, `ceil`, the maths functions
  and the vector functions where a name is completed, each with its header.
  After a selector it offers `position`, `yaw`, `pitch`, `direction`,
  `scale` and `translation`, and after the name of a `vec3` it offers `x`,
  `y` and `z`. With the pointer on one of those functions it shows the same
  header and says that the function is part of Beacon. On `@s.position` and
  the rest it shows the type and says that every entity has the value. The
  Visual Studio Code extension colours `float`, `vec3` and numbers with a
  point.
- A value for each entity can follow a piece of the entity's data, read
  every tick as `/execute store` would:
  `entity float hp tracks data Health for @a`. After `tracks data` come
  the path, as `/data get entity` takes it, then `for` and the entities
  to read. Beacon reads them first in every tick, in the function
  `_beacon/track`, before the `on tick` blocks. A `float` keeps three
  decimal places, an `int` rounds down and counts the entries of a list,
  and a `vec3` reads a list of three numbers such as `Motion`. Storing
  into such a value is a build error. Section 11 of
  [the guide](docs/guide.md) shows it. The Visual Studio Code extension
  colours the path.
- The build checks Minecraft commands. Every line that starts with `/` is
  read against the list of commands of Minecraft 1.21.1, the one the game's
  own data generator writes, and a command the game would refuse is reported
  with its place and a hint: a misspelt command or word, a command that
  stops early or runs on too long, a number outside what the command takes,
  a selector, position, piece of NBT or NBT path that is put together
  wrongly. The check does not look up what a command names, and it leaves
  JSON text, blocks and items with their states, and particles to
  Minecraft.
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

- **Breaking:** `float` is a reserved word. A variable, function, file or
  folder with that name no longer builds: give it another name.
- **Breaking:** `vec3` is a reserved word too, with the same effect.
- The messages about arithmetic say "a number" where they said "an `int`":
  "`+` needs a number on both sides".
- **Breaking:** a command that Minecraft 1.21.1 would refuse stops the
  build. 0.2.0 wrote every command into the pack as it was. Correct the
  command. If it is a command of a mod, name it in `mod_commands`. If
  Minecraft does accept it, that is a bug in the check: please report it,
  and list the command's first word in `mod_commands` until it is fixed.
- A word after `tracks` that is not a criterion is reported with
  "expected a scoreboard criterion or `data` after `tracks`".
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
