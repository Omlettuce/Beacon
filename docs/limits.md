# Known limits

Beacon is young, and small on purpose. This page lists what version 0.2
cannot do, and what to do instead where there is something.

## Minecraft

- **Java Edition 1.21.1 only.** Every pack is written for that version: data
  pack format 48. Other versions have not been tried. Support for more
  versions is planned, newer ones first. `target` in `beacon.toml` names the
  version, and `"1.21.1"` is the only one it takes so far.
- **Vanilla only.** There is nothing for mods yet. An add-on for the Origins
  mod is planned.

## Values

- **`int` and `bool` are the only types of value in the game.** There are no
  decimal numbers, no lists and no positions, and no text that changes while
  the game runs.
  - For a decimal, keep the number in a smaller unit: ticks in place of
    seconds, hundredths of a block in place of blocks.
  - Text is fixed when the pack is built. A `string` constant holds it, and
    `${...}` writes it into a command. A variable, a per-entity value and a
    parameter cannot be a `string`, and a function cannot give one back.
  - Pieces of text are not joined with `+`. Put `${...}` inside the quotes:
    `"${TAG}_owner"`.
- **An `int` is a Minecraft score**: a whole number from -2147483648 to
  2147483647. In the game, a result outside that range wraps round.
- **`/` and `%` round down**, as Minecraft's own scoreboard division does.
  `-7 / 2` is `-4`.
- **Dividing by zero is not caught in the game.** Nothing stops, and the
  result means nothing.
- **A calculation on numbers and constants alone is done while building**,
  and there it has to have an answer. `10 / 0` is a build error, and so is a
  result that does not fit in an `int`.
- **A constant is an `int`, a `bool` or a `string`.** It cannot hold a decimal
  number or a list.
- **The starting value of a variable at the top of a file cannot use the
  game.** It can be a number, `true`, `false`, a constant or a calculation on
  those. For a value that is read in the game, set the variable in an
  `on load` block.
- **A per-entity value has no starting value.** It reads as 0 for an entity
  that never had one stored.
- **Reading a per-entity value needs a selector that matches one entity**:
  `@s`, `@p`, `@r`, `@n`, or one with `limit=1`. To read it for many, use an
  `as` block and read `@s` inside it.

## Functions

- **A function cannot call itself**, directly or through other functions.
  Each parameter and variable is one fixed score, so a second call would
  overwrite the first. The build says which functions are involved. Use a
  `while` or `for` loop.
- **A function with parameters is awkward to run from chat.** It reads its
  parameters from scores, which you would have to set first.
  [What the built datapack looks like](output.md) says which. Functions
  without parameters are the ones to run with `/function`.

## Loops

- **A loop runs inside one tick.** It does not wait between repeats. To
  spread work over time, count ticks in an `on tick` block; section 8 of
  [the guide](guide.md) has an example.
- **Minecraft stops a tick's commands after 65,536** by default, the
  `maxCommandChainLength` game rule. A loop with very many repeats is cut
  short there.
- **A `const for` writes at most 10,000 copies of its body** in one function.
  Every copy is a set of commands in the pack. A loop that long belongs in
  the game: write `for` without `const`.
- **`break` and `continue` do not work on a `const for`.** It is not a loop
  in the game. Inside one they act on the `while` or `for` loop around it.

## Commands

- **A command is checked, but not all of it.** A line that starts with `/`
  is read against the list of commands of Minecraft 1.21.1: its words, its
  numbers, selectors, positions and NBT. These parts are not looked into,
  and a mistake in one shows up when Minecraft loads the pack. Look in
  `logs/latest.log`.
  - JSON text, as in `tellraw` and `title`.
  - A block or an item with its states and components, as in
    `minecraft:chest[facing=north]`.
  - An NBT path, a particle with its options, an item slot, a scoreboard
    criterion and a display slot.
  - The values of the tests in a selector. `@e[distance=near]` builds. The
    names of the tests are checked.
- **Nothing that is named is looked up.** Whether a function, an objective,
  a tag, an item, a block or an effect exists is not checked.
  `/function mypack:main/dsah` builds.
- **Headers, tests and moves are not checked.** The header of an `as` or
  `at` block, a test such as `entity @e[type=zombie]` and the move of a loop
  go to Minecraft as you wrote them.
- **A command for server operators builds.** Minecraft's list does not say
  which commands a function may run. `/op` and `/stop` are on it, and
  Minecraft refuses them in a function.
- **The editor completes the words of a command, not what it names.** It
  offers commands, their fixed words, selectors and their tests, and the
  functions of the project. Beacon has no list of the game's blocks, items,
  entities, objectives or tags, so those are typed by hand.
- **A command from a mod has to be named.** The build stops at a command
  that Minecraft 1.21.1 does not have, unless `mod_commands` in
  `beacon.toml` names it. Such a command is then not checked at all.
- **A macro line written by hand is not checked.** That is a command whose
  first character is `$`.
- **A value from the game in a header, a test, a selector or a move costs a
  function call.** `as @e[distance=..${reach}] { ... }` with a variable is
  built as a macro function of one line, which Minecraft has to read when
  it runs and not when the pack loads. A constant costs nothing: it is
  written in while building. Section 18 of [the guide](guide.md) shows
  both.
- **A `limit` that comes from the game does not make a selector match one
  entity.** `@e[tag=boss,limit=${n}].lives` cannot be read, even when `n` is
  always 1. Write `limit=1`.
- **Minecraft's own `$(name)` cannot stand on a line that Beacon fills in.**
  Next to a `${...}` on a value from the game it is a build error.
- **A command line cannot end with a comment.** A `#` there is part of the
  command.

## JSON files

- **A `json` file is checked to be JSON, and no further.** Beacon does not
  know what Minecraft expects in a predicate or a loot table. A misspelt
  entry builds, and Minecraft reports it when the pack loads: look in
  `logs/latest.log`.
- **It goes into the project's own namespace**, under the path of its source
  file. A file for another namespace, such as a tag under `minecraft`, is
  written by hand in the `data/` folder.
- **It starts with `{`.** A file that is a list at the top, `[ ... ]`, is
  written by hand in the `data/` folder too.
- **Only what is fixed while building can go into it.** `${...}` takes a
  number, `true`, `false`, text, a constant or a calculation on those, and
  nothing from the game.
- **Text is pasted as it is.** Beacon adds no quotes around it and no
  backslashes inside it, so text that holds a `"` breaks the JSON it is
  pasted into. The build says so.
- **There are no comments inside it.** JSON has none. Write the comment
  above the `json` line.
- **Only a predicate made with `json` has been loaded in Minecraft so
  far.** For every other kind of file, the tests fix what is written and
  where.

## How source is laid out

- **One statement on each line, and each statement on one line.** Only a
  command can continue on the next line, after a backslash, and only a JSON
  file runs on to its closing `}`.
- **`{` ends its line and `}` starts its line.** `} else {` is the one place
  where something follows a `}`.
- **Names cannot be words the language uses**, and that includes the words
  Minecraft uses after `execute`. A variable cannot be called `data`,
  `block`, `items`, `in`, `on` or `at`, among others. The build says what the
  word is for.

## In the world

- **Beacon never removes a scoreboard objective.** One that the pack no
  longer uses stays in worlds where it was made. Remove it with
  `/scoreboard objectives remove <name>`.
- **Minecraft cannot change the criterion of an objective that exists.**
  After changing what a value `tracks`, remove the old objective by hand and
  run `/reload`.

## Planned, and reserved until then

The word `recursive` is kept for a later version. Using it is a build error
that says so:

```bcon error
recursive int countdown(int n) {
    return 0
}
```

```messages
src/main.bcon:1:1: error: `recursive` cannot be used yet
    1 | recursive int countdown(int n) {
      | ^^^^^^^^^
  hint: This word is kept for a later version of Beacon.
```

What is planned, in this order:

1. An add-on for the Origins mod.
2. Decimal numbers, positions and maths for animation.
3. More Minecraft versions.
4. Functions that may call themselves, and checking of more of each
   command.

## Editor support

The Visual Studio Code extension colours `.bcon` files. With Beacon
installed it also shows the mistakes a build would report while you type,
jumps to where a name is declared, says what a name is and completes names.

- It does not complete or explain Minecraft's commands. Inside a command,
  names are completed only in a `${...}`.
- It does not rename a name everywhere, list where a name is used, or
  format a file.
- A `.bcon` file that is not under `src/` of a project is checked on its
  own. It cannot reach other files, and no command of a mod is known for it.
- Another editor can run `beaconmc lsp` for the same help. Only Visual
  Studio Code has been tried.

## How far it has been tested

Every part of the language has tests that fix the exact commands it builds.
That shows the output stays the same from one version to the next. It does
not show that Minecraft runs it as intended.

All nine example projects were also run in Minecraft 1.21.1. A few parts of
the language are in none of them and have only been checked by reading the
commands: `continue`, and leaving a function or a loop from deep inside
nested blocks, are the main ones. A value from the game in a header, a test,
a selector or a move is in no example either. In a test, a header and a
move it has been run. In a selector it has only been run where no entity
matched, which does not show that it finds one.
Section 7 of
[what the built datapack looks like](output.md) has the list. If one of them
misbehaves in the game, please
[report it](https://github.com/Omlettuce/Beacon/issues).
