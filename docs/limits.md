# Known limits

Beacon is young, and small on purpose. This page lists what version 0.3
cannot do, and what to do instead where there is something.

## Minecraft

- **Java Edition 1.21.1 and 1.20.1 only.** `target` in `beacon.toml` names
  the version, and 1.21.1 is the one a project gets without it. Support for
  more versions is planned.
- **1.20.1 cannot build everything.** It has neither macro functions nor
  the `random` command, which both came with 1.20.2. Text can show a
  score, so a value from the game in the words of the text of `tellraw`,
  `title` or `bossbar` works for 1.20.1, as long as it is an `int` or a
  `bool`: `/tellraw @a "Kills: ${kills}"`. A `float` cannot be shown that
  way, as a score holds a whole number; `${round(speed)}` can. Beacon has
  no other way to write a macro line or `random` yet, so a pack for 1.20.1
  cannot insert a value from the game anywhere else, which includes
  storing one into `@s.position`, `@s.yaw`, `@s.pitch`, `@s.direction`,
  `@s.scale` and `@s.translation`, and cannot use `random(low, high)`. The
  build says so: in a command at the `${...}`, and otherwise at the first
  function that needs either. A `${...}` with a constant or text in it is
  written in while building, and works for 1.20.1.
- **1.20.1 has not been run.** No pack built for 1.20.1 has been loaded in
  Minecraft 1.20.1 yet. That `return` ends only the function it is in, also
  when the function runs for several entities, and that `tellraw`, `title`
  and `bossbar` fill in a score in their text, is from reading how 1.20.1
  works, not from trying it.
- **Vanilla, and one mod.** The core language is for Minecraft without
  mods. [The Origins module](origins.md) knows the Origins mod 1.13.0-pre.4,
  on Fabric: it checks powers, origins and layers written as JSON, and
  lets the mod's commands through. Words of the language for powers and
  origins are planned. Other mods' commands can be named in `mod_commands`,
  and are not read.

## Values

- **`int`, `float`, `bool` and `vec3` are the only types of value in the
  game.** There are no lists, and no text that changes while the game runs.
  - Text is fixed when the pack is built. A `string` constant holds it, and
    `${...}` writes it into a command. A variable, a per-entity value and a
    parameter cannot be a `string`, and a function cannot give one back.
  - Pieces of text are not joined with `+`. Put `${...}` inside the quotes:
    `"${TAG}_owner"`.
- **An `int` is a Minecraft score**: a whole number from -2147483648 to
  2147483647. In the game, a result outside that range wraps round.
- **`/` and `%` round down**, as Minecraft's own scoreboard division does.
  `-7 / 2` is `-4`.
- **A `float` has three decimal places** and goes from -2147483.648 to
  2147483.647. It is a score that holds the number of thousandths. A number
  written with more decimal places is a build error, and a result is
  rounded down to the third place: `1.0 / 3` is `0.333`.
- **Dividing by a `float` from the game is right up to 214748.364** either
  way. Beyond that the answer is wrong and nothing reports it. Dividing by
  a whole number has no such limit.
- **Multiplying and dividing two `float`s from the game cost 13 and 19
  commands.** By a whole number it is one command, and by a fixed number
  such as `1.5` it is seven. Section 19 of [the guide](guide.md) has the
  table.
- **`*=` and `/=` on a `float` of several entities at once work only when
  they are one command**, as in `@a.reach *= 2`. For any other number, use
  an `as` block and change `@s` inside it.
- **A `float` from the game is put into a command as Minecraft writes it**:
  `.3` for 0.3, and for some numbers a tail of digits, as in
  `4.068000000000001`. Commands read both as the same number. In text a
  player reads they show, so round what you show: `${round(x)}`.
- **The maths functions are close, not exact.** `sqrt` is within 0.001,
  `sin` and `cos` within 0.0006, and `atan2` within 0.005 of a degree. Round
  values such as `sin(30.0)` and `sqrt(6.25)` are exact.
- **`sqrt`, `sin`, `cos` and `atan2` take many commands**: 32, 19, 19 and 40
  for each use. In a function that runs every tick for many entities that
  adds up. Work a value out once and keep it in a variable when it is used
  again.
- **`sqrt` of a number below zero gives 0 in the game.** When the number is
  known while building, it is a build error.
- **A sum inside a maths function can leave the range of a `float`.**
  `lerp(a, b, t)` works out `b - a`, and `sqrt(x * x + y * y)` works out
  two squares, so `x` and `y` have to stay below about 1000 for that one.
  Nothing stops in the game when a sum does not fit, and the result means
  nothing.
- **The range of `random` is fixed when the pack is built.** `random(1, 6)`
  and `random(0, SIZE - 1)` with a constant work, but `random(0, count)`
  with a variable does not: Minecraft's `random value` takes its range as
  it is written in the command. To draw up to a number from the game, draw
  in a large range and use `%`, as in `random(0, 9999) % count`, which
  favours the low numbers a little unless `count` divides 10000.
- **A `vec3` cannot be compared**, with `==` or with `<`. Compare a part,
  as in `a.y < b.y`, or a length, as in `length(a - b) < 0.5`. It has no
  `%` either, and two vectors are not multiplied with `*`: there are `dot`
  and `cross`.
- **A vector takes three times the commands of a `float`.** `a *= speed`
  with a `float` from the game is 39 commands, `dot` is 44 and `cross` is
  87. `length` is 58 and `normalize` is 57. Section 21 of
  [the guide](guide.md) has the table.
- **`length` is exact to 0.001 only for a vector with no part beyond
  2000.0** either way. For a longer one it is within 8 parts in 100000: a
  length of 10000 is within 0.8. A length beyond 2147483.647 does not fit,
  and the number that comes out means nothing.
- **`normalize` of a vector that is all zeros gives that vector**, which
  has no length. Check `length(v) > 0.0` first when that matters.
- **A vector that is written into a command as a place can land in the
  middle of a block.** `${v}` writes a whole number without a point, and
  Minecraft reads a whole `x` or `z` of a place as the middle of that
  block: `tp @s 8 64 -3` goes to 8.5 64 -2.5. To put an entity at a
  vector, write `@s.position = v`, which is exact. After a `~` or a `^` a
  whole number is exact too.
- **Where Minecraft wants the place of a block, it wants whole numbers.**
  Write the parts rounded: `${floor(v.x)} ${floor(v.y)} ${floor(v.z)}`.
- **Where an entity is and how it is turned are rounded down to three
  decimal places when they are read.** `@s.position = @s.position` can
  move an entity by up to a thousandth of a block.
- **Reading `@s.direction` costs 88 commands**, because it takes two sines
  and two cosines, and each part is within 0.002. Storing it is a `tp` and
  costs 5, but it takes `=` and the whole vector only: write
  `@s.direction = @s.direction + turn`, or turn by an angle with
  `@s.yaw += 10`.
- **`*=`, `/=` and `%=` on `position`, `yaw` and `pitch` need one entity.**
  `=`, `+=` and `-=` work for every entity a selector finds. On `scale` and
  `translation` everything but `=` needs one entity, because Minecraft can
  only set them.
- **`@s.scale` and `@s.translation` are for display entities.** On another
  entity reading them gives 0 and storing them does nothing. The other
  parts of a display entity's `transformation`, its two turns, have no
  name in Beacon: change them with a `/data` command.
- **An angle, a size or an offset can read back a thousandth low.**
  Minecraft keeps them less exactly than a `float`, and reading rounds
  down: a scale of 0.35 reads as 0.349. Keep a value that changes every
  tick in a variable of your own and store it from there.
- **How long a display entity takes to glide is set in `/summon`**, with
  `teleport_duration` and `interpolation_duration`. Beacon has no names
  for them.
- **A player may land a little beside the place.** Beacon moves an entity
  with `tp` and numbers after `~`. Minecraft moves a player by such a
  command from where the player's own game has them, so a player who is
  walking keeps their speed and may end up a little off. This is from how
  Minecraft 1.21.1 is known to work and has not been tried. Other entities
  go exactly where the vector says.
- **Nothing of a `float`, of the maths functions, of a `vec3`, of
  `position`, `yaw`, `pitch`, `direction`, `scale` and `translation`, or
  of `tracks data` has been run in Minecraft yet**, and neither has the
  example `examples/sway`. The tests run their commands in a stand-in for the
  scoreboard.
- **Dividing by zero is not caught in the game.** Nothing stops, and the
  result means nothing.
- **A calculation on numbers and constants alone is done while building**,
  and there it has to have an answer. `10 / 0` is a build error, and so is a
  result that does not fit in an `int`, or in a `float` for a `float`.
- **A constant is an `int`, a `float`, a `bool`, a `vec3` or a `string`.**
  It cannot hold a list.
- **The starting value of a variable at the top of a file cannot use the
  game.** It can be a number, `true`, `false`, a constant or a calculation on
  those. For a value that is read in the game, set the variable in an
  `on load` block.
- **A per-entity value has no starting value.** It reads as 0 for an entity
  that never had one stored.
- **Reading a per-entity value needs a selector that matches one entity**:
  `@s`, `@p`, `@r`, `@n`, or one with `limit=1`. To read it for many, use an
  `as` block and read `@s` inside it.
- **A value that tracks data cannot be stored into.** Beacon reads
  `entity float hp tracks data Health for @a` from the entity every tick.
  Change the entity with `/data modify` instead, which Minecraft does not
  allow on a player.
- **A value that tracks data is read every tick, for every entity its
  selector finds.** Each value is one command, and a `vec3` three, run
  for each of those entities. Keep the selector narrow: `@e[type=arrow]`,
  not `@e`. An entity that the selector stops finding keeps the value it
  had last, and one whose data has nothing at the path reads 0.
- **The path and the selector after `tracks data` cannot use the game.**
  A `${...}` in them has to be a number, a constant, text or a
  calculation on those.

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
  is read against the list of commands of the target version: its words, its
  numbers, selectors, positions, NBT and NBT paths. These parts are not looked into,
  and a mistake in one shows up when Minecraft loads the pack. Look in
  `logs/latest.log`.
  - JSON text, as in `tellraw` and `title`.
  - A block or an item with its states and components, as in
    `minecraft:chest[facing=north]`.
  - A particle with its options, an item slot, a scoreboard criterion and
    a display slot. For 1.20.1, where the options of a particle follow its
    name as separate words, how many there are and that the numbers are
    numbers is checked, and options in braces are refused.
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

1. Words of the language for the Origins mod: powers, events and
   resources written in Beacon, not only as JSON.
2. More Minecraft versions.
3. Functions that may call themselves, and checking of more of each
   command.

## Editor support

The Visual Studio Code extension colours `.bcon` files. With Beacon
installed it also shows the mistakes a build would report while you type,
jumps to where a name is declared, says what a name is and completes names.

- It completes the words of a Minecraft command ("Commands" above) and
  does not explain them. Inside a command, the names of a Beacon file are
  completed only in a `${...}`.
- With the pointer on a part of a vector, such as `here.x` or
  `@s.position.y`, it says what the whole vector is, not the part.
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
