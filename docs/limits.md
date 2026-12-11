# Known limits

Version 0.1 is the first release, and it is small on purpose. This page lists
what it cannot do, and what to do instead where there is something.

## Minecraft

- **Java Edition 1.21.1 only.** Every pack is written for that version: data
  pack format 48. Other versions have not been tried. Support for more
  versions is planned, newer ones first.
- **Vanilla only.** There is nothing for mods yet. An add-on for the Origins
  mod is planned.

## Values

- **`int` and `bool` are the only types.** There are no decimal numbers, no
  text values, no lists and no positions.
  - For a decimal, keep the number in a smaller unit: ticks in place of
    seconds, hundredths of a block in place of blocks.
  - Text can only be written inside a command. `${...}` puts a number into
    it, not another piece of text.
- **An `int` is a Minecraft score**: a whole number from -2147483648 to
  2147483647. A result outside that range wraps round.
- **`/` and `%` round down**, as Minecraft's own scoreboard division does.
  `-7 / 2` is `-4`.
- **Dividing by zero is not caught.** Nothing stops, and the result means
  nothing.
- **The starting value of a variable at the top of a file is a plain number,
  `true` or `false`.** For anything worked out, set it in an `on load` block.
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

## Commands

- **Beacon does not check Minecraft commands.** A line that starts with `/`,
  the header of an `as` or `at` block and a test such as
  `entity @e[type=zombie]` go to Minecraft as you wrote them. A mistake in
  one shows up when Minecraft loads the pack: look in `logs/latest.log`.
- **Function names inside commands are not checked either.**
  `/function mypack:main/dsah` builds.
- **`${...}` works in commands only**, not in the header of a block and not
  in a test. Where a value has to go into one, write the whole thing as a
  command:

```bcon
int height = 3

void mark_above() {
    /execute positioned ~ ~${height} ~ run function mypack:main/mark
}

void mark() {
    /particle minecraft:flame ~ ~ ~
}
```

- **A command line cannot end with a comment.** A `#` there is part of the
  command.

## How source is laid out

- **One statement on each line, and each statement on one line.** Only a
  command can continue on the next line, after a backslash.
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

The words `const`, `import` and `recursive` are kept for later versions.
Using one is a build error that says so:

```bcon error
const int SEGMENTS = 4
```

```messages
src/main.bcon:1:1: error: `const` is not part of this version of Beacon
    1 | const int SEGMENTS = 4
      | ^^^^^
  hint: Build-time constants and `const for` are planned for a later version.
```

What is planned, in this order:

1. Constants and loops that are worked out while building.
2. An add-on for the Origins mod.
3. Decimal numbers, positions and maths for animation.
4. More Minecraft versions.
5. Functions that may call themselves, checking of commands, and an editor
   extension that finds mistakes as you type.

## Editor support

The Visual Studio Code extension colours `.bcon` files. It does not find
mistakes or complete names. `beaconmc build` and `beaconmc watch` report
mistakes.

## How far it has been tested

Every part of the language has tests that fix the exact commands it builds.
That shows the output stays the same from one version to the next. It does
not show that Minecraft runs it as intended.

The eight example projects were also run in Minecraft 1.21.1. A few parts of
the language are in none of them and have only been checked by reading the
commands: `continue`, and leaving a function or a loop from deep inside
nested blocks, are the main ones. Section 7 of
[what the built datapack looks like](output.md) has the list. If one of them
misbehaves in the game, please
[report it](https://github.com/Omlettuce/Beacon/issues).
