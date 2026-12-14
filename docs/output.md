# How Beacon output is laid out (draft)

This document fixes the names Beacon uses inside the datapack it builds:
functions, scoreboard objectives, score holders and storage. It describes
packs for Minecraft Java Edition 1.21.1 (data pack format 48). Section 8 says
how a pack for 1.20.1 differs.

The conventions come from three datapacks written by hand in milestone 1
(`examples/cooldown/expected/`, `examples/maths/expected/` and
`examples/raycast/expected/`). The compiler now builds those three packs
itself, and the tests compare what it builds with them file by file. Section 7
says which parts have been run in the game and which have not.

The language itself is defined in `docs/language.md`.

For a short version of this page, see "Where things end up" in
[commands and settings](commands.md).

## 1. The pack

```
<output>/
  pack.mcmeta
  data/
    minecraft/tags/function/load.json
    minecraft/tags/function/tick.json
    <namespace>/function/...            one function for each Beacon function
    <namespace>/function/_beacon/...    everything else the compiler makes
    <namespace>/<folder>/...            one file for each `json` declaration
    ...                                 the project's own data/ folder, copied
```

- `pack.mcmeta` holds `"pack_format": 48` and the description from
  `beacon.toml`. For 1.20.1 the pack format is 15 and the folders are
  `functions` and `tags/functions` (section 8).
- Every file the compiler makes is UTF-8 without a byte-order mark, with LF
  line endings. Files from the project's `data/` folder are copied byte for
  byte.
- A tag file is only written when it has at least one entry.
- A `power` block, with the Origins module, becomes one file in
  `data/<namespace>/powers/`, named as a `json powers` file of the same name
  would be: `power smoke` in `src/main.bcon` is
  `data/<namespace>/powers/main/smoke.json`. Beacon lays it out, two spaces
  for each level, with the lines of a sub-power written as `json` kept as
  they are written, from the indentation of their `json` line. While the
  block of `on hit` runs, the entity that was hit has the tag
  `<namespace>.target`, which is taken off again afterwards.
- An `origin` and a `layer` block go in `data/<namespace>/origins/` and
  `data/<namespace>/origin_layers/` the same way, with an entry for each
  line in the order of the lines, and the entries of `json { ... }` where
  that line is. `choosable in origins:origin` writes
  `data/origins/origin_layers/origin.json`, which is outside the pack's
  namespace and holds every origin of the pack that is choosable in that
  layer. A hand-written file of that name under `data/` is a build error.
- A test `power @s smoke` stores what `power has @s <namespace>:main/smoke`
  gives back in a temporary score, with `execute store result`, and tests
  that score with `matches 1..`. `origin @s fox` does the same with
  `origin has @s origins:origin <namespace>:main/fox`. With a value from the
  game in the selector, the first command is on a macro line.
- A `resource` line at the top level of a file is the power file
  `data/<namespace>/powers/<file>/<name>.json`, and a `toggle` line one with
  the sub-powers `key` and `gained`. In a `power` block, they are entries
  of its file. A toggle's value has an objective, `<namespace>.<file>.<name>`,
  like any per-entity value, but a resource has none: it is read with
  `resource get` into a temporary score, and stored with `resource set`,
  `resource change` or `resource operation`.
- A power with `on start` or `on stop` has the sub-powers `start`, `stop`
  and `stop_death`, which run their functions (`docs/origins.md`). The pack
  then also has the advancement
  `data/<namespace>/advancement/_beacon/changed_dimension.json`, whose
  trigger is `minecraft:changed_dimension` and whose reward is the function
  of the same name (section 5).
- A `json` declaration becomes one file. `json predicate is_sneaking { ... }`
  in `src/game/checks.bcon` is
  `data/<namespace>/predicate/game/checks/is_sneaking.json`: the folder that
  was written, then the path a function of that source file would have. The
  file holds the text from `{` to `}` as it stands in the source, with the
  `${...}` parts filled in and one line end after it. The compiler does not
  lay it out again.
- A hand-written file with the same name as a file the compiler makes is a
  build error, also when the names differ only in capital letters. That
  holds for a function and for a JSON file. The load and tick tags are the
  exception: they are merged (section 5).
- The folder of a kind of JSON file is looked up in the data of the Minecraft
  version, like the function folder. For 1.21.1 it is the name that was
  written. A folder name that 1.21 replaced, such as `predicates`, gets a
  warning, and the file is written into the folder that was asked for.

**The output folder.** Next to `pack.mcmeta` the build writes
`.beacon-manifest.json`, a list of the files it wrote. Minecraft ignores it.

- The next build removes the files on the list that it no longer makes, and
  the folders that leaves empty. This is how a renamed function's old file
  goes away.
- A file that is not on the list is never changed or removed. Notes, or a
  pack icon, can be kept in the output folder.
- If a file the build needs to write already exists, is not on the list, and
  has different content, the build stops and writes nothing. This protects a
  hand-made datapack from an `output` setting that points at it by mistake.
- A file whose content has not changed is not written again.

## 2. Function names

| Source | Function | Example |
|---|---|---|
| Function `name` in `src/<path>.bcon` | `<namespace>:<path>/<name>` | `cooldown:main/dash` |
| Setup | `<namespace>:_beacon/setup` | `cooldown:_beacon/setup` |
| Tracking, when a per-entity value tracks data | `<namespace>:_beacon/track` | `mypack:_beacon/track` |
| `sqrt`, `sin`, `cos`, `atan2`, `length` or `normalize`, when the pack uses it | `<namespace>:_beacon/built-in/<name>` | `tail:_beacon/built-in/sin` |
| An `on load` block | `<namespace>:_beacon/<path>/load-<n>` | `cooldown:_beacon/main/load-0` |
| An `on tick` block | `<namespace>:_beacon/<path>/tick-<n>` | `cooldown:_beacon/main/tick-0` |
| A block inside a function | `<namespace>:_beacon/<path>/<function>/<kind>-<n>` | `cooldown:_beacon/main/dash/else-0` |
| A block inside an entry block | `<namespace>:_beacon/<path>/<entry>/<kind>-<n>` | `cooldown:_beacon/main/tick-0/execute-0` |
| An `on` block of a `power` (Origins module) | `<namespace>:_beacon/<path>/<power>/on-<sub-power>` | `mypack:_beacon/main/smoke/on-tick` |
| A test in the `when` of one | `<namespace>:_beacon/<path>/<power>/when-<sub-power>` | `mypack:_beacon/main/smoke/when-tick` |
| A block inside one of those | `<namespace>:_beacon/<path>/<power>/on-<sub-power>/<kind>-<n>` | `mypack:_beacon/main/smoke/on-tick/if-0` |
| `on stop` then `on start` of a power, when it has either | `<namespace>:_beacon/<path>/<power>/restart` | `mypack:_beacon/main/legs/restart` |
| Restart on load, when a power has `on start` or `on stop` | `<namespace>:_beacon/restart` | `mypack:_beacon/restart` |
| Restart on changing dimension, the same | `<namespace>:_beacon/changed_dimension` | `mypack:_beacon/changed_dimension` |

Rules:

- The name of a function the user wrote never changes between builds, so it is
  safe to call from chat, command blocks and hand-written files.
- Everything the compiler makes is under `_beacon/`. A Beacon name always
  starts with a letter, so no source folder can be called `_beacon`. A
  hand-written function under `data/<namespace>/function/_beacon/` is a build
  error.
- Every generated name contains a hyphen. A Beacon name cannot, so a generated
  name can never match one the user wrote. For the maths functions the
  hyphen is in the folder, `built-in`.
- `<n>` counts from 0 in source order. `load-<n>` and `tick-<n>` count the
  blocks of that kind in one file. The other kinds count inside one function
  or entry block, each kind on its own.
- The `on` blocks of a power have the hyphen after `on`, and the name of
  the sub-power each one becomes: `on-tick`, `on-key_primary`, and
  `on-tick_2` for the second `on tick` of the same power. A test in the
  `when` of one is `when-` and the same name, beside it: `when-tick`, then
  `when-tick-2` for a second test of the same `when`. An `on` block that
  has an action line is a function for each run of code between the
  actions: `on-tick`, then `on-tick-2` and so on. `on start` and `on stop`
  are `on-start` and `on-stop`, and a power with one of them has both.
- The restart on changing dimension is run by an advancement of the same
  name, `<namespace>:_beacon/changed_dimension`, in the folder
  `advancement`.

Kinds of generated block:

| Kind | Made for |
|---|---|
| `if-<n>` | The body of the `if` statement numbered n. An `else if` counts as its own `if`. |
| `else-<n>` | The `else` body of `if` number n |
| `while-<n>`, `for-<n>` | One repeat of a loop; the function calls itself to repeat |
| `body-<n>` | The body of a loop that has a `continue` in it (section 6) |
| `repeat-<n>` | The test that repeats a loop, when the loop moves and its condition has to be worked out first (section 6) |
| `execute-<n>` | The body of a context block |
| `and-<n>`, `or-<n>` | The right-hand side of `&&` or `||`, when it calls a function (section 6) |
| `macro-<n>` | One line that has `${...}` on an in-game value: a command, or the line of a header, a test, a move or a selector (sections 4 and 6) |

More kinds may be added as the compiler grows. They will keep the
`<kind>-<n>` shape.

A function is only made when something runs it. The body of `if (false)`, or
of a loop whose condition is always false, makes nothing; its number is still
used up, so the names after it do not move. Lines that follow a `return`,
`break` or `continue` in the same block are left out altogether, with a
warning, and are not counted.

**Blocks that stay inline.** A block that comes to exactly one command is not
given a function. Its command is written after `run` in the parent. For
example

```
as @a {
    if (@s.cooldown > 0) {
        @s.cooldown -= 1
    }
}
```

becomes the single line

```
execute as @a if score @s cooldown.main.cooldown matches 1.. run scoreboard players remove @s cooldown.main.cooldown 1
```

**Header comment.** Every generated function starts with a comment naming the
source file, line and text it came from:

```
# src/main.bcon:11  void dash()
```

For a block, the text is its header as it was written (`if (n > 0)`,
`as @a at @s`, `else`). The kinds that have no header of their own say what
they are:

| Kind | Text in the comment |
|---|---|
| `body-<n>` | `the body of while (n > 0)` |
| `repeat-<n>` | `the test that repeats while (n > 0; positioned ^ ^ ^1)` |
| `and-<n>`, `or-<n>` | ``the right-hand side of `&&` `` |
| `macro-<n>` | `command with inserted values`, or `header`, `test`, `move` or `selector` in place of `command` |
| `macro-<n>` that moves or turns an entity | ``the `tp` for `@s.position = home` ``, with the line as it was written |
| `macro-<n>` that changes how a display entity is drawn | ``the `data` command for `@s.scale = size` ``, with the line as it was written |

The header of a block is shown as it was written, so a `${...}` in it is
shown as `${...}`, not as the value that was put in.

The setup function has no place in the source, so its comment is always

```
# Setup: runs first on load. It creates the objectives and the starting values.
```

Neither has the tracking function (section 5), whose comment is always

```
# Tracking: runs first every tick. It reads the per-entity values that track data.
```

## 3. Scores

### 3.1 Variables

Every variable, parameter and temporary value of a project is a score in one
objective, `<namespace>.vars`, with criterion `dummy`. The holder name says
which variable it is. Holder names start with `#`, so Minecraft never shows
them in the sidebar.

| Value | Holder | Example |
|---|---|---|
| Top-level variable | `#<file>:<name>` | `#game.round:number` |
| Parameter or local variable of a function | `#<file>:<function>.<name>` | `#helpers:gcd.rest` |
| Local variable of an entry block | `#<file>:<entry>.<name>` | `#main:tick-0.seconds` |
| Flag holding the condition of `if` number n | `#<file>:<function>.if-<n>` | `#main:dash.if-0` |
| Temporary value | `#<file>:<function>.tmp-<n>` | `#helpers:is_even.tmp-0` |
| Flag set by a `return`, `break` or `continue` that has more than one function to leave (section 6) | `#<file>:<function>.return`, `.break`, `.continue` | `#main:look.return` |
| Copy of such a flag while it is set back, in a pack for 1.20.1 (section 8) | `#<file>:<function>.return-was`, `.break-was`, `.continue-was` | `#main:look.return-was` |
| One part of a `vec3`, whatever kind of value it is | the holder of the value, then `.x`, `.y` or `.z` | `#main:home.x`, `#main:dash.speed.z` |
| Result of the function called last | `#return` | |
| Result of the function called last, when it is a `vec3` | `#return.x`, `#return.y`, `#return.z` | |
| Argument, answer or working value of `sqrt`, `sin`, `cos`, `atan2`, `length` or `normalize` | `#built-in:<function>.<name>` | `#built-in:sin.x`, `#built-in:sin.out` |
| A number that a command needs as a score | `#<number>` | `#2`, `#-1` |

`<file>` is the file's path with dots: `src/game/round.bcon` is `game.round`.
In an entry block, `<function>` is the name of the block: `#main:tick-0.tmp-0`.

Two local variables of one function that share a name (allowed when the first
has ended before the second starts) share a holder.

None of the generated holders can be the name of a variable: `if-0`,
`tmp-0`, `return-was` and `built-in` contain a hyphen, and `return`,
`break` and `continue` are reserved words.

A number only gets a score when a command needs one: a number on the
right-hand side of `*`, `/` or `%`, and `#-1` to make a worked-out value
negative. `x = 7`, `x += 7` and `x > 7` are written with the number itself.
(The one other case is adding or subtracting -2147483648, which
`scoreboard players add` and `remove` cannot take.)

A constant declared with `const` has no score of its own. Its value is a
number like any other: `x = SEGMENTS` is written with the number, and
`x * SEGMENTS` uses the holder `#6` when `SEGMENTS` is 6. A `string` constant
has no score and no storage either: its text is written into the commands
that use it.

A `float` is a score like any other. The score is the number times 1000, so
a `float` that is 1.5 has the score 1500, and one that is -0.25 has -250. A
`float` constant is written as that number too: `x = GAP` with
`const float GAP = 0.3` is `scoreboard players set ... 300`.

To read a variable from a raw command or while debugging:

```
/scoreboard players get #game.round:number arena.vars
```

For a `float` this shows the number of thousandths.

A `vec3` is three such scores, one for each part: `vec3 home` in
`src/main.bcon` is `#main:home.x`, `#main:home.y` and `#main:home.z`. No
other holder can have one of those names, because a file cannot have a
function and a variable of the same name.

### 3.2 Per-entity values

Each per-entity value has its own objective, named
`<namespace>.<file>.<name>`. The entity itself is the holder.

| Declaration | Objective | Criterion |
|---|---|---|
| `entity int cooldown` in `src/main.bcon`, namespace `cooldown` | `cooldown.main.cooldown` | `dummy` |
| `entity int deaths tracks deathCount` in `src/game/players.bcon`, namespace `arena` | `arena.game.players.deaths` | `deathCount` |
| `entity float hp tracks data Health for @a` in `src/main.bcon`, namespace `mypack` | `mypack.main.hp` | `dummy` |

This is the name to use in a raw command, for example
`@a[scores={cooldown.main.cooldown=1..}]`.

A per-entity `vec3` has three objectives, one for each part:
`entity vec3 push` in `src/main.bcon` of the namespace `tail` is
`tail.main.push.x`, `tail.main.push.y` and `tail.main.push.z`. Each holds
thousandths, as a `float` does.

### 3.3 Arguments and results

Arguments are passed in scores, not in storage.

- Before a call, each argument is put into the called function's parameter
  holder, left to right. An argument that itself calls a function could use
  the same holders, so every argument up to the last such one is worked out
  first (into a temporary value where needed), and those are copied in
  together.
- A function with a return type leaves its result in `#return`. The caller
  copies it out straight after the call.
- A `vec3` parameter is three holders, and a `vec3` result is left in
  `#return.x`, `#return.y` and `#return.z`.
- A call could change any top-level variable or per-entity value. When one of
  those is read before a call in the same expression, as in `x + f()`, its
  value is copied into a temporary first. Local variables and parameters need
  no copy: no other function can reach them.
- Minecraft's `return` command is used only to leave a function early. Its
  value is not used.

```
# int d = helpers.gcd(84, 36)
scoreboard players set #helpers:gcd.a maths.vars 84
scoreboard players set #helpers:gcd.b maths.vars 36
function maths:helpers/gcd
scoreboard players operation #main:demo.d maths.vars = #return maths.vars
```

Because parameters live in fixed scores, a function cannot call itself. The
compiler rejects that.

## 4. Storage

Storage is used for one thing: inserting in-game values into commands, and
into the other text that goes to Minecraft (section 6).

- Storage name: `<namespace>:_beacon`
- The values for one line go under `macro`, as `v0`, `v1`, and so on,
  numbered left to right in the line.
- The line itself becomes a one-line macro function, `macro-<n>`.

```
# /tellraw @s "Hit a block after ${steps} steps"
execute store result storage raycast:_beacon macro.v0 int 1 run scoreboard players get #main:look.steps raycast.vars
function raycast:_beacon/main/look/macro-0 with storage raycast:_beacon macro
```

`macro-0.mcfunction`:

```
$tellraw @s "Hit a block after $(v0) steps"
```

A `bool` is stored, and so inserted, as `1` or `0`.

A `float` is stored as a decimal number: the score times 0.001.

```
# /tp @s ~ ~${height} ~
execute store result storage mypack:_beacon macro.v0 double 0.001 run scoreboard players get #main:height mypack.vars
function mypack:_beacon/main/lift/macro-0 with storage mypack:_beacon macro
```

Minecraft then writes that number into the macro line, with up to fifteen
decimal places and no zeros at the end. It writes no zero before the point
either, so 0.3 goes in as `.3`. The score times 0.001 is not always the
exact number: for 4068 the storage holds 4.068000000000001, and that is what
goes into the line. Section 2.7 of `docs/language.md` says what this means
for a command.

A number or `true`/`false` written out inside `${...}` needs none of this. It
is put straight into the command text: `/say ${5}` becomes `say 5`, and
`/tp @s ~ ~${0.5} ~` becomes `tp @s ~ ~0.5 ~`. A command
whose insertions are all of that kind is an ordinary line, not a macro.

Everything else in the command is passed on as it was written, except that
`\${` becomes `${`. In a macro line Minecraft only fills in `$(name)`, so a
`$` or `${` in the rest of the command is safe there.

## 5. Setup, load and tick

`<namespace>:_beacon/setup` is the first entry of the `minecraft:load` function
tag, so it runs before any `on load` block, on every load and `/reload`. It is
only generated when it has something to do, and each step below is left out
when the project has nothing for it. In this order it:

1. creates the objective `<namespace>.vars`, when anything in the pack uses a
   score in it
2. creates the objective of every per-entity value, with criterion `dummy` or
   the criterion it tracks (`dummy` for a value that tracks data), then the
   objective `<namespace>.<file>.<power>-started` of every power with
   `on start` or `on stop`, which is 1 for an entity once `on start` has run
3. sets every number that a command needs as a score (section 3.1), smallest
   first: `scoreboard players set #2 <namespace>.vars 2`
4. sets every top-level variable that has a starting value
5. for every top-level variable without a starting value, runs
   `scoreboard players add <holder> <namespace>.vars 0`, which creates the
   score at 0 the first time and leaves it alone afterwards

Steps 4 and 5 go through the files in alphabetical order of path, top to
bottom, the same order as entry blocks.

Creating an objective that already exists does nothing, so running setup again
is safe.

`<namespace>:_beacon/restart` comes next in the load tag, in a project
with a power that has `on start` or `on stop` (Origins module). For each
such power it runs `on stop`, then `on start`, as each entity whose
objective `-started` is 1, at it:

```
# Restart: runs on load, after setup. It runs `on stop`, then `on start`, for each entity whose powers have started.
execute as @e[scores={mypack.main.legs-started=1}] at @s run function mypack:_beacon/main/legs/restart
```

`@e` with no position in it finds entities in every dimension. The
advancement `<namespace>:_beacon/changed_dimension` runs the function of
the same name as a player who changes dimension. It takes the advancement
away again, so that the next change runs it too, then does the same for
that player, at where it arrived:

```
# Changed dimension: an advancement runs it as a player who changed dimension. It runs `on stop`, then `on start`, for each of the player's powers that has started.
advancement revoke @s only mypack:_beacon/changed_dimension
execute if score @s mypack.main.legs-started matches 1 at @s run function mypack:_beacon/main/legs/restart
```

`<namespace>:_beacon/track` reads the per-entity values that track data
(`docs/language.md`, section 3.1). It is the first entry of the
`minecraft:tick` function tag, so those values are new before anything
else in the tick runs, and it is only generated when the project declares
such a value. It has one line for each value and three for a `vec3`, in
the order of the files and from the top. For
`entity float hp tracks data Health for @a`,
`entity int stacks tracks data Inventory for @a` and
`entity vec3 speed tracks data Motion for @e[type=arrow]` it is

```
# Tracking: runs first every tick. It reads the per-entity values that track data.
execute as @a store result score @s mypack.main.hp run data get entity @s Health 1000
execute as @a store result score @s mypack.main.stacks run data get entity @s Inventory
execute as @e[type=arrow] store result score @s mypack.main.speed.x run data get entity @s Motion[0] 1000
execute as @e[type=arrow] store result score @s mypack.main.speed.y run data get entity @s Motion[1] 1000
execute as @e[type=arrow] store result score @s mypack.main.speed.z run data get entity @s Motion[2] 1000
```

A `float` and each part of a `vec3` are read with the scale 1000, and an
`int` or a `bool` with none.

Order of the tag entries (confirmed by the owner on 2026-12-07, when the
emitter was built):

| Tag | Entries, in order |
|---|---|
| `load` | `_beacon/setup`; then the entries of a hand-written `load.json` in the project's `data/` folder; then every `on load` block |
| `tick` | `_beacon/track`; then the entries of a hand-written `tick.json`; then every `on tick` block |

`_beacon/track` was put first in the tick tag on 2026-12-13, when values
that track data were built. The owner confirmed the rest of the order.

When the project's `data/` folder has its own
`data/minecraft/tags/function/load.json` or `tick.json`:

- If Beacon has entries for that tag, the two are merged into one file in the
  order above. Everything else in the hand-written file is kept: other keys
  such as `"replace"`, and entries written as objects
  (`{"id": "...", "required": false}`). The merged file is written with
  two-space indentation.
- If Beacon has nothing to add to that tag, the hand-written file is copied
  byte for byte, like any other file in `data/`.
- A hand-written tag that is not valid JSON, or is not an object with a
  `values` list, is a build error when it has to be merged.

Known limits:

- Minecraft cannot change the criterion of an objective that exists. After
  changing what a value `tracks`, remove the old objective by hand
  (`/scoreboard objectives remove <name>`) and reload.
- Beacon never removes an objective. One that is no longer declared stays in
  worlds where it was created.
- A value that tracks data is read for the entities its selector finds
  that tick. One that the selector no longer finds keeps its last value.

## 6. How some constructs are written

**Constants, `const for` and `const if`.** Nothing in the pack is named after
them, and they add no function. A constant is written as its value. The body
of a `const for` is written once for each step, in the function the
`const for` stands in, one copy after the other. Of a `const if`, only the
chosen block is written, where the `const if` stood. A calculation on numbers
and constants alone is written as its result.

**Text.** A `string` is written into each command that uses it, as if it had
been typed there. No macro is used for it: `/tag @s add ${TAG}` with
`const string TAG = "tail"` is the plain command `tag @s add tail`. When the
same command also inserts a value from the game, the text is part of the
macro line and only the value from the game is filled in when it runs.

**`${...}` in a header, a test, a move or a selector.** A value that is
known while building is written into the text, and the line is an ordinary
one: `as @e[tag=${TAG}_${i}]` is `execute as @e[tag=tail_2] run ...`. A value
from the game makes the line a macro. It goes into a `macro-<n>` function,
alone, and is called with the values in storage, as a command is (section 4).
The values are stored just before the call, left to right.

The header of a context block is the `execute` line that runs the block:

```
# as @e[type=item,distance=..${reach}] at @s { ... }
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:reach mypack.vars
function mypack:_beacon/main/pull/macro-0 with storage mypack:_beacon macro
```

`macro-0.mcfunction`:

```
$execute as @e[type=item,distance=..$(v0)] at @s run function mypack:_beacon/main/pull/execute-0
```

A block that comes to one command has that command after `run` on the macro
line, as on any other `execute` line. The exception is text that holds `$(`,
which Minecraft would try to fill in: a command, a test or a selector with
one in it is given a function of its own and the macro line calls that.

A test is not put on the `execute` line of its `if` or loop. Its macro line
stores the answer in a temporary score, and the score is tested where the
test stood. That keeps `return run` and the flags of section 6 on lines of
the function they belong to:

```
# if (entity @e[type=item,distance=..${reach}]) { ... }
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:reach mypack.vars
function mypack:_beacon/main/look/macro-0 with storage mypack:_beacon macro
execute if score #main:look.tmp-0 mypack.vars matches 1 run say an item is close
```

`macro-0.mcfunction`:

```
$execute store success score #main:look.tmp-0 mypack.vars if entity @e[type=item,distance=..$(v0)]
```

A move makes the line that repeats the loop a macro. The body ends by storing
the values and calling it:

```
$execute positioned ^ ^ ^$(v0) if score #main:ray.n mypack.vars matches ..7 run function mypack:_beacon/main/ray/for-0
```

When the condition has to be worked out first, the macro line calls the
`repeat-<n>` function, as the plain line does (see "Loops" below).

Storing through a selector is one macro line. The value is worked out first,
into a temporary score when it is more than a number or one score:

```
# @e[type=item,distance=..${reach}].glow = 40
$scoreboard players set @e[type=item,distance=..$(v0)] mypack.main.glow 40
```

Reading through a selector copies the value into a temporary score, which is
set to 0 first. When the selector finds no entity the copy fails and the 0
stays:

```
# /say ${@e[tag=boss_${team},limit=1].lives} lives left
scoreboard players set #main:show.tmp-0 mypack.vars 0
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:team mypack.vars
function mypack:_beacon/main/show/macro-0 with storage mypack:_beacon macro
```

`macro-0.mcfunction`:

```
$scoreboard players operation #main:show.tmp-0 mypack.vars = @e[tag=boss_$(v0),limit=1] mypack.main.lives
```

`+=` and the other compound forms are one macro line too. Two cases need
more. When the right-hand side reads an entity that the selector on the left
might also match, that value is copied into a temporary score first, so that
every entity gets the same amount. When the right-hand side calls a function,
the old value is read through one macro line before the call and the result
is stored through a second.

**`if` and `else`.** The condition is stored once in a flag, so the `else`
branch cannot run after the `if` branch changed something.

```
execute store success score #main:dash.if-0 cooldown.vars if score @s cooldown.main.cooldown matches 1..
execute if score #main:dash.if-0 cooldown.vars matches 1 run tellraw @s {"text":"Dash is not ready","color":"red"}
execute if score #main:dash.if-0 cooldown.vars matches 0 run function cooldown:_beacon/main/dash/else-0
```

An `if` without `else` needs no flag.

**`&&`.** Comparisons joined by `&&` become a chain of `if` in one `execute`.
The chain stops at the first test that fails, which is what `&&` requires.

**`||`.** One `execute` cannot say "or", so the answer is worked out into a
score first: the left side is stored, and the right side sets the score to 1
when it holds.

```
# if (p || q) { /say or }
scoreboard players operation #main:conditions.tmp-0 logic.vars = #main:p logic.vars
execute if score #main:q logic.vars matches 1 run scoreboard players set #main:conditions.tmp-0 logic.vars 1
execute if score #main:conditions.tmp-0 logic.vars matches 1 run say or
```

**A call on the right-hand side.** In `p && check(n)` the function must not
run when `p` is false, and in `p || check(n)` not when `p` is true. The left
side is stored, and the right side goes into a function (`and-<n>` or
`or-<n>`) that only runs when the answer is still open:

```
# bool r = p && check(n)
scoreboard players operation #main:with_calls.r logic.vars = #main:p logic.vars
execute if score #main:with_calls.r logic.vars matches 1 run function logic:_beacon/main/with_calls/and-0
```

`and-0.mcfunction`:

```
scoreboard players operation #main:check.x logic.vars = #main:n logic.vars
function logic:main/check
scoreboard players operation #main:with_calls.r logic.vars = #return logic.vars
```

**A condition that is always the same.** `if (true)` runs its block without a
test, and `if (false)` writes nothing. The same goes for a comparison no
number can pass or fail, such as `x < -2147483648`.

**Loops.** The body is a function. Its last line tests the condition and calls
itself. The change part of the header runs just before that line; a move is
written into it:

```
execute positioned ^ ^ ^0.1 if score #main:look.steps raycast.vars matches ..99 if score #main:look.hit raycast.vars matches 0 run function raycast:_beacon/main/look/while-0
```

The move is applied first, so the condition is tested at the new position.
When the condition needs commands of its own before it can be tested (a sum,
`||`, a call), those must run at the new position too, so they go into a
function with the test, `repeat-<n>`:

```
# while (n * 2 < 10; n += 1, positioned ^ ^ ^1)
particle minecraft:flame ~ ~ ~
scoreboard players add #main:n loops.vars 1
execute positioned ^ ^ ^1 run function loops:_beacon/main/move_then_work/repeat-0
```

`repeat-0.mcfunction`:

```
scoreboard players operation #main:move_then_work.tmp-0 loops.vars = #main:n loops.vars
scoreboard players operation #main:move_then_work.tmp-0 loops.vars *= #2 loops.vars
execute if score #main:move_then_work.tmp-0 loops.vars matches ..9 run function loops:_beacon/main/move_then_work/while-0
```

A loop whose body has a `continue` in it keeps the body in a function of its
own, `body-<n>`. `continue` leaves that function, and the change part and the
test still run:

```
# for (int i = 0; i < 5; i += 1), with a `continue` in the body
function demo:_beacon/main/continue_the_loop_around/body-0
scoreboard players add #main:continue_the_loop_around.i demo.vars 1
execute if score #main:continue_the_loop_around.i demo.vars matches ..4 run function demo:_beacon/main/continue_the_loop_around/for-0
```

**Returning early.** When the body of an `if` always returns, the parent
leaves through `return run`:

```
execute if score #helpers:abs.x maths.vars matches ..-1 run return run function maths:_beacon/helpers/abs/if-0
```

A one-command body does the same on a single line:

```
execute if score #helpers:min.a maths.vars < #helpers:min.b maths.vars run return run scoreboard players operation #return maths.vars = #helpers:min.a maths.vars
```

**`/` and `%`.** Beacon rounds down, the same as Minecraft, so each is
Minecraft's own operation with nothing added. The left-hand value is copied
into the result, then one line does the work:

```
# int e = n / 2
scoreboard players operation #main:demo.e maths.vars = #main:demo.n maths.vars
scoreboard players operation #main:demo.e maths.vars /= #2 maths.vars
```

```
# int f = n % 2
scoreboard players operation #main:demo.f maths.vars = #main:demo.n maths.vars
scoreboard players operation #main:demo.f maths.vars %= #2 maths.vars
```

**A `float`.** Adding, subtracting, `%`, a minus sign and comparing are the
commands of an `int`, on scores that hold thousandths: `x += 0.5` is
`scoreboard players add ... 500`, and `x > 2.5` is `matches 2501..`. An
`int` that is used as a `float` is multiplied by `#1000`.

Multiplying two scores of thousandths gives millionths, and dividing them
gives a whole number, so `*` and `/` take more. The short forms are one
command: by a whole number or an `int` it is the command of an `int`, and by
a fixed number that comes to one step it is that step. `x * 0.5` is
`/= #2`, and `x / 0.25` is `*= #4`.

Any other fixed number is written as a fraction, and the score is split in
two so that nothing overflows. This is `x *= 1.5`, as three halves:

```
scoreboard players operation #main:f.tmp-0 mypack.vars = #main:f.x mypack.vars
scoreboard players operation #main:f.tmp-0 mypack.vars %= #2 mypack.vars
scoreboard players operation #main:f.tmp-0 mypack.vars *= #3 mypack.vars
scoreboard players operation #main:f.tmp-0 mypack.vars /= #2 mypack.vars
scoreboard players operation #main:f.x mypack.vars /= #2 mypack.vars
scoreboard players operation #main:f.x mypack.vars *= #3 mypack.vars
scoreboard players operation #main:f.x mypack.vars += #main:f.tmp-0 mypack.vars
```

Two `float`s from the game are multiplied in parts: each is split into its
whole number and its thousandths, and the parts are multiplied and added.
That is thirteen commands with three temporary values. Dividing is long
division, as on paper: the whole part first, then three more digits from
the remainder, which is nineteen commands with two temporary values. The
remainder is multiplied by ten for each digit, which is why the number
divided by has to stay within 214748.364 either way.

When the place the answer goes to is a per-entity value, the sum is done on
a temporary value and stored with one command at the end, so the entity
never holds a half-finished number.

`floor(x)` is `/= #1000`. `round(x)` and `ceil(x)` look at what the division
drops:

```
# n = round(x)
scoreboard players operation #main:f.n mypack.vars = #main:f.x mypack.vars
scoreboard players operation #main:f.tmp-0 mypack.vars = #main:f.n mypack.vars
scoreboard players operation #main:f.tmp-0 mypack.vars %= #1000 mypack.vars
scoreboard players operation #main:f.n mypack.vars /= #1000 mypack.vars
execute if score #main:f.tmp-0 mypack.vars matches 500.. run scoreboard players add #main:f.n mypack.vars 1
```

For `ceil` the last line says `matches 1..`.

**Maths functions.** `min` and `max` are the scoreboard operations `<` and
`>`, which keep the smaller or the larger of two scores. `clamp` is one of
each, and `abs` changes the sign of a score that is below zero.

```
# speed = clamp(speed, 0, 10)
scoreboard players operation #main:speed mypack.vars > #0 mypack.vars
scoreboard players operation #main:speed mypack.vars < #10000 mypack.vars

# float size = abs(speed)
scoreboard players operation #main:f.size mypack.vars = #main:speed mypack.vars
execute if score #main:f.size mypack.vars matches ..-1 run scoreboard players operation #main:f.size mypack.vars *= #-1 mypack.vars
```

`lerp(a, b, t)` is `(b - a) * t + a`, with `a` worked out once. When the
answer goes back into `a`, the way to go is worked out apart and added:

```
# pos = lerp(pos, target, 0.1)
scoreboard players operation #main:f.tmp-0 mypack.vars = #main:target mypack.vars
scoreboard players operation #main:f.tmp-0 mypack.vars -= #main:pos mypack.vars
scoreboard players operation #main:f.tmp-0 mypack.vars /= #10 mypack.vars
scoreboard players operation #main:pos mypack.vars += #main:f.tmp-0 mypack.vars
```

`sqrt`, `sin`, `cos` and `atan2` are too long to write out at every place
that uses them. A pack that uses one gets it once, as the function
`<namespace>:_beacon/built-in/<name>`, and each use calls it. The arguments
go into scores that belong to the function, and it leaves its answer in
`#built-in:<name>.out`. Every argument is worked out before any of them is
put in, so an argument can use the same function.

```
# float angle = atan2(up, along)
scoreboard players operation #built-in:atan2.y mypack.vars = #main:f.up mypack.vars
scoreboard players operation #built-in:atan2.x mypack.vars = #main:f.along mypack.vars
function mypack:_beacon/built-in/atan2
scoreboard players operation #main:f.angle mypack.vars = #built-in:atan2.out mypack.vars
```

The first line of each of these functions says which one it is. They use
scores and nothing else: no entity, no storage, and nothing of the world.

| Function | Commands | How it works |
|---|---|---|
| `sqrt` | 29 | A copy of the number is scaled up until it fills a score, a straight line gives a first root, and Newton's method, `(root + number / root) / 2`, is done once on the copy and once on the number itself |
| `sin` | 16 | The angle is brought into half a turn, with a flag for the other half. The rest is a sum of three terms on the square of the angle from 90 degrees |
| `cos` | 16 | As `sin`, on the angle from 0 or from 180 degrees |
| `atan2` | 36 | The smaller of the two numbers is divided by the larger, without their signs. A sum of five terms gives an angle up to 45 degrees, and three steps turn that into the full angle |

The constants in these sums were fitted with every step done on whole
numbers, as the game does it. `src/beaconmc/maths.py` has the sums and says
where each constant comes from.

`random(low, high)` is one `random value` command, whose result is stored
in the score. The range is written into the command as the build worked it
out, and for a `float` it is in thousandths, as the score is:

```
# int die = random(1, 6)
execute store result score #main:f.die mypack.vars run random value 1..6

# float pitch = random(0.85, 1.1)
execute store result score #main:f.pitch mypack.vars run random value 850..1100

# @s.roll = random(1, 6)
execute store result score @s mypack.main.roll run random value 1..6
```

`random value` with no sequence named needs no permission level above 0,
and the draws come from the game's own random source. A range of one
number writes no command: the score is set to it.

**Vectors.** A `vec3` is three `float`s, and every sum on one is the sum on
`float`s done for each part. Nothing in the pack knows that the three scores
belong together.

```
# velocity += home
scoreboard players operation #main:velocity.x mypack.vars += #main:home.x mypack.vars
scoreboard players operation #main:velocity.y mypack.vars += #main:home.y mypack.vars
scoreboard players operation #main:velocity.z mypack.vars += #main:home.z mypack.vars
```

- `a * n` and `a / n` are the `*` and `/` of a `float`, three times. The
  number is worked out once, before the first part.
- `dot(a, b)` is three multiplications that are added up, and `cross(a, b)`
  is six multiplications and three subtractions.
- `lerp` on vectors is `lerp` on each part.
- When a value reads the vector it is stored into, every part is worked out
  into a temporary value first, and the three are stored at the end:

```
# velocity = vec3(velocity.y, velocity.x, 0.0)
scoreboard players operation #main:f.tmp-0 mypack.vars = #main:velocity.y mypack.vars
scoreboard players operation #main:f.tmp-1 mypack.vars = #main:velocity.x mypack.vars
scoreboard players operation #main:velocity.x mypack.vars = #main:f.tmp-0 mypack.vars
scoreboard players operation #main:velocity.y mypack.vars = #main:f.tmp-1 mypack.vars
scoreboard players set #main:velocity.z mypack.vars 0
```

`length` and `normalize` are functions under `_beacon/built-in/`, as `sqrt`
is. `length` leaves its answer in `#built-in:length.out`, and `normalize`
leaves its three numbers in the scores its arguments came in:

```
# velocity = normalize(velocity)
scoreboard players operation #built-in:normalize.x mypack.vars = #main:velocity.x mypack.vars
scoreboard players operation #built-in:normalize.y mypack.vars = #main:velocity.y mypack.vars
scoreboard players operation #built-in:normalize.z mypack.vars = #main:velocity.z mypack.vars
function mypack:_beacon/built-in/normalize
scoreboard players operation #main:velocity.x mypack.vars = #built-in:normalize.x mypack.vars
scoreboard players operation #main:velocity.y mypack.vars = #built-in:normalize.y mypack.vars
scoreboard players operation #main:velocity.z mypack.vars = #built-in:normalize.z mypack.vars
```

| Function | Commands | How it works |
|---|---|---|
| `length` | 53 | The squares of three big numbers do not fit in a score. So the vector is first brought to a size where they do: divided when it is long, multiplied when it is short. The root of the sum of those squares comes from a straight line and two steps of Newton's method, and is brought back to the size of the vector. For a vector with no part beyond 2000.0, one more step of Newton's method on the vector itself makes the answer exact to 0.001 |
| `normalize` | 50 | The vector is brought to the same size, the root is worked out the same way, and each part is divided by it, rounded to the nearest thousandth |

The last step of `length` works out `x*x + y*y + z*z - root*root`. Each of
those four squares can be too big for a score, but what is left of them is
small. Minecraft's scores wrap round when a sum is too big, and wrap back
when the next one brings it down again, so what is left is right. No other
part of a built pack counts on that.

A `vec3` in `${...}` is three values in the storage, and three numbers on
the line:

```
# /particle minecraft:flame ${home} 0 0 0 0 1
execute store result storage mypack:_beacon macro.v0 double 0.001 run scoreboard players get #main:home.x mypack.vars
execute store result storage mypack:_beacon macro.v1 double 0.001 run scoreboard players get #main:home.y mypack.vars
execute store result storage mypack:_beacon macro.v2 double 0.001 run scoreboard players get #main:home.z mypack.vars
function mypack:_beacon/main/f/macro-3 with storage mypack:_beacon macro
```

`macro-3.mcfunction`:

```
$particle minecraft:flame $(v0) $(v1) $(v2) 0 0 0 0 1
```

**Where an entity is and how it is turned.** Reading goes through the
entity's data. `data get` multiplies the number by 1000 and rounds down,
which is the score of a `float`:

```
# vec3 here = @s.position
execute store result score #main:f.here.x mypack.vars run data get entity @s Pos[0] 1000
execute store result score #main:f.here.y mypack.vars run data get entity @s Pos[1] 1000
execute store result score #main:f.here.z mypack.vars run data get entity @s Pos[2] 1000

# float turn = @s.yaw
execute store result score #main:f.turn mypack.vars run data get entity @s Rotation[0] 1000
```

`pitch` is `Rotation[1]`. When the selector finds no entity, the command
fails and the score is set to 0.

`direction` reads the two angles and calls `sin` and `cos`. The products are
rounded to the nearest thousandth: 500 is added before the division by
1000. One part on its own, as in `@s.direction.y`, reads and works out only
what it needs.

Storing is done with `tp`, on a macro line when a number comes from the
game:

```
# @s.position = home
execute store result storage mypack:_beacon macro.v0 double 0.001 run scoreboard players get #main:home.x mypack.vars
execute store result storage mypack:_beacon macro.v1 double 0.001 run scoreboard players get #main:home.y mypack.vars
execute store result storage mypack:_beacon macro.v2 double 0.001 run scoreboard players get #main:home.z mypack.vars
function mypack:_beacon/main/f/macro-0 with storage mypack:_beacon macro
```

`macro-0.mcfunction`:

```
# src/main.bcon:16  the `tp` for `@s.position = home`
$execute at @s positioned 0.0 0.0 0.0 run tp @s ~$(v0) ~$(v1) ~$(v2)
```

Every number stands after a `~`, which makes it a distance from the place
the command runs at. For `=` that place is the point where every part is 0,
so the distance is the place itself. The line could say `tp @s $(v0) $(v1)
$(v2)`, but Minecraft reads a whole `x` or `z` written like that as the
middle of the block, and writes a number from the game as a whole number
whenever it is one. After a `~` a whole number is exact.

| Source | Command |
|---|---|
| `@s.position = v` | `execute at @s positioned 0.0 0.0 0.0 run tp @s ~X ~Y ~Z` |
| `@s.position += v` | `execute at @s run tp @s ~X ~Y ~Z` |
| `@s.position.y = n` | `execute at @s positioned ~ 0.0 ~ run tp @s ~ ~N ~` |
| `@s.position.y += n` | `execute at @s run tp @s ~ ~N ~` |
| `@s.yaw = n` | `execute at @s run tp @s ~ ~ ~ N ~` |
| `@s.yaw += n` | `execute at @s run tp @s ~ ~ ~ ~N ~` |
| `@s.pitch = n` | `execute at @s run tp @s ~ ~ ~ ~ N` |
| `@s.pitch += n` | `execute at @s run tp @s ~ ~ ~ ~ ~N` |
| `@e[tag=part].position += v` | `execute as @e[tag=part] at @s run tp @s ~X ~Y ~Z` |

- `at @s` is always there, so the entity stays in its own dimension and a
  `~` for an angle means the angle the entity has.
- `-=` is `+=` with the sign of the number turned. `*=`, `/=` and `%=` read
  the old number, work out the new one and store it as `=` does.
- When every number is known while building, the line is an ordinary
  command where it stands: `@s.yaw += 5` is
  `execute at @s run tp @s ~ ~ ~ ~5 ~`.

Storing a direction is a `tp` too. It keeps where the entity is and turns it
to look at a place, written after `~` as well, so that the place is the
vector's length away from the entity's feet in the vector's direction:

| Source | Command |
|---|---|
| `@s.direction = v` | `execute at @s run tp @s ~ ~ ~ facing ~X ~Y ~Z` |
| `@e[tag=part].direction = v` | `execute as @e[tag=part] at @s run tp @s ~ ~ ~ facing ~X ~Y ~Z` |

**How a display entity is drawn.** `scale` and `translation` are two lists
of three decimal numbers in the entity's `transformation`. Reading one is a
`data get` for each number, as for a place:

```
# vec3 size = @s.scale
execute store result score #main:f.size.x mypack.vars run data get entity @s transformation.scale[0] 1000
execute store result score #main:f.size.y mypack.vars run data get entity @s transformation.scale[1] 1000
execute store result score #main:f.size.z mypack.vars run data get entity @s transformation.scale[2] 1000
```

Storing is a `data` command. Minecraft wants each number of the list with an
`f` after it, and `start_interpolation:0` starts a glide to the new value
over the entity's `interpolation_duration`:

| Source | Command |
|---|---|
| `@s.scale = v` | `data merge entity @s {transformation:{scale:[Xf,Yf,Zf]},start_interpolation:0}` |
| `@s.translation = v` | `data merge entity @s {transformation:{translation:[Xf,Yf,Zf]},start_interpolation:0}` |
| `@s.scale.y = n` | `data modify entity @s transformation.scale[1] set value Nf`, then `data modify entity @s start_interpolation set value 0` |
| `@e[tag=part].scale = v` | `execute as @e[tag=part] run data merge entity @s {...}` |

- `data merge` changes the list that is named and keeps the rest of the
  `transformation`.
- `+=`, `-=`, `*=` and `/=` read the list first and store all of it, as `=`
  does. One part reads and stores that part.
- With a number from the game, the line is a macro line of its own, as a
  `tp` is: `$data merge entity @s {transformation:{scale:[$(v0)f,$(v1)f,$(v2)f]},start_interpolation:0}`.
  A whole number is written without a point, which with the `f` is `1f`,
  a number Minecraft reads.

**Values that may never have been set.** A per-entity value reads as 0 for an
entity that has no score. Minecraft's `if score` fails for a missing score, so
the compiler picks a form that gives the answer 0 would give.

| Source | Would 0 pass? | Command |
|---|---|---|
| `@s.x > 0` | no | `execute if score @s <obj> matches 1..` |
| `@s.x == 5` | no | `execute if score @s <obj> matches 5` |
| `@s.x == 0` | yes | `execute unless score @s <obj> matches ..-1 unless score @s <obj> matches 1..` |
| `@s.x <= 5` | yes | `execute unless score @s <obj> matches 6..` |
| `@s.x != 3` | yes | `execute unless score @s <obj> matches 3` |

- When two values are compared with each other, each one that may be missing
  is first copied into a temporary with `scoreboard players operation`, which
  treats a missing score as 0.
- Arithmetic needs nothing extra: `scoreboard players add`, `remove` and
  `operation` all treat a missing score as 0.
- For `${...}`, `scoreboard players get` fails on a missing score and
  `execute store result` then stores 0.

**Leaving nested blocks.** `return`, `break` and `continue` all leave the
Minecraft function they are written in, with Minecraft's `return` command.
Often that is all there is to leave: a `return` in the function's own body, or
a `break` in the loop's own function. Then nothing else is written.

When there is more to leave, the statement first sets a flag: the score
`#<file>:<function>.return`, `.break` or `.continue` (section 3.1). Every
generated function on the way out tests the flag straight after its call and
leaves too. The last one on the way, the function where leaving is enough,
sets the flag back to 0 as it leaves. For `return` that is the Beacon function
itself, for `break` the loop's function, and for `continue` the loop's
`body-<n>` function.

A context block that has such a statement in it starts with a test of the same
flag, because its function runs once for every entity: the entities after the
one that left do nothing.

```
void stop_at_the_first() {
    as @a {
        if (entity @s[tag=stop]) {
            return
        }
        /say still going
    }
    /say nobody stopped
}
```

`stop_at_the_first.mcfunction`:

```
execute as @a run function demo:_beacon/main/stop_at_the_first/execute-0
execute if score #main:stop_at_the_first.return demo.vars matches 1 run return run scoreboard players set #main:stop_at_the_first.return demo.vars 0
say nobody stopped
```

`execute-0.mcfunction`:

```
execute if score #main:stop_at_the_first.return demo.vars matches 1 run return 0
execute if entity @s[tag=stop] run return run scoreboard players set #main:stop_at_the_first.return demo.vars 1
say still going
```

- When the test of a flag would be the last line of a function, it is left
  out, since leaving there changes nothing. If that function is the one that
  sets the flag back, the last line is just the
  `scoreboard players set ... 0`.
- A function's result is put in `#return` before the flag is set, so a
  `return` with a value works the same way from any depth.
- A flag is 0 whenever its function is not running. The one exception is a
  function that Minecraft stops half way because the tick ran out of commands
  (`maxCommandChainLength`): a flag can then be left at 1, and the next call
  of that function may leave early once, which sets it back.

## 7. What has been run in Minecraft

The owner ran the three hand-written packs in Minecraft 1.21.1 on 2026-12-07
and all three behaved as expected. That covers:

- function names, the `_beacon/` folder and names with hyphens
- the load and tick tags, and the setup function creating objectives
- per-entity objectives and reading and writing `@s` values
- `if`/`else` through a flag, and blocks that stay inline
- loops as functions that call themselves, including a loop with a move
- `&&` as a chain of `if`
- arguments and results passed in scores
- `return run` to leave a function early
- inserting values through storage and macro functions

The compiler now builds those three packs from their sources. What it builds
is the same as the hand-written files, command for command; the one line that
differs is the comment at the top of `_beacon/setup`.

The owner then loaded the packs the compiler builds from the eight v0.1
examples in Minecraft 1.21.1 and checked each against the table in
`examples/README.md`. That is task 3.18.2, which the owner ticked on
2026-12-08. Beyond the list above, those packs hold:

- `/=`, in the two lines at the end of the maths demo (`-7 / 2` and `-7 % 2`)
  and in `examples/countdown`
- the `unless` forms for values that may be missing (`examples/multifile`)
- objectives made with `tracks` (`examples/kill_counter`)
- setup lines for top-level variables (`examples/countdown`,
  `examples/multifile`)
- `||` and `break` (`examples/multifile` has one of each)
- calls into other files and per-entity values of other files
  (`examples/multifile`)
- a hand-written tick tag merged with the generated one (`examples/mixed`)

What is worked out while building (milestone 5) is newer than those runs.
The owner ran two packs with it on 2026-12-11:

- The pack of the `tail` example, which behaved as the table in
  `examples/README.md` says. It holds constants, text, `const for`,
  `const if`, `import`, a predicate declared with `json`, and `${...}` on
  constants in the header of a block. Apart from the predicate file, these
  add no new kind of command: what they write are the commands of the
  statements inside them.
- The function `tests` of the project
  `tests/cases/projects/insertion_outside_commands`. The game's log showed
  `test`, `and` and `Function outside:main/tests returned 0`, which is what
  the source says for a player with an entity tagged `tail` within two
  blocks. That is a test with a value from the game, on a macro line that
  starts with `$execute store success score`: on its own, under `!`, in
  `&&` with an `else`, and in front of a `return`. The function returns
  there, so its last two lines did not run.
- Three more functions of that project, run by a player one after the
  other: `headers`, `moves` and `selectors`.
  - `headers` showed `two values` once, said by the player. That is the
    header `positioned ~ ~${steps} ~ as @a[distance=..${steps + 1}]`: a
    macro line that starts with `$execute`, takes two values and ends in
    `run`. The four other headers find entities by a tag and said nothing.
    That is right when no entity has the tag, and the log cannot tell that
    apart from a line that did nothing.
  - `moves` showed `move` three times and `two moves, one line` eighteen
    times. Three is what the `for` loop says, and every repeat goes through
    the macro line of its move. Eighteen is what the `while` loop with two
    moves on one line gives when `steps` is 3: it goes 0.3 blocks forward
    and turns 3 degrees, until it is more than 5 blocks from the player.
    That was worked out by hand. Without the turn it is 17, and with `steps`
    at 2 it is 26 or 27. `steps` starts at 2, and the call `next()` in the
    last header of `headers` had made it 3. The third loop says nothing, so
    the log does not show what it did.
  - `selectors` showed `0`, from its last line. That is the answer when no
    entity has the tag: the function ran to its end, and the value was put
    into the `say`. It is 0 too if the lines before it did nothing, so this
    run does not show a selector with a value finding an entity.

Not run in the game:

- Anything of the type `float` (milestone 7). Its commands are scoreboard
  commands of the kinds listed above and one new one, `execute store result
  storage ... double 0.001`. Three things stand in for a run:
  - `tests/test_floats.py` runs the built commands in a small stand-in for
    the scoreboard (`tests/scoreboard.py`) and compares the scores with the
    right answers, for some thousands of pairs of numbers. The stand-in
    follows what is known of Minecraft's scores: whole numbers of 32 bits
    that wrap round, and `/=` and `%=` that round down. It is not Minecraft.
  - How Minecraft writes a decimal number into a macro line was read in the
    code of Minecraft 1.21.4, the nearest version on the machine this was
    written on, and tried with the same Java calls outside the game. That
    is where `.3` and `4.068000000000001` come from (section 4).
  - That Minecraft's commands take `.3` for 0.3 is known from how its
    command reader works, and has not been tried.
- The maths functions (milestone 7). `min` and `max` use two scoreboard
  operations that nothing else in a built pack uses, `<` and `>`, and
  `atan2` uses a third, `><`, which swaps two scores. `tests/test_maths.py`
  runs every function in the same stand-in for the scoreboard and compares
  the answers with the true ones, for some thousands of numbers each. It
  also checks that no step of `sqrt`, `sin`, `cos` or `atan2` leaves the
  range of a score.
- Vectors, and where an entity is and how it is turned (milestone 7).
  Nothing of them has been run in Minecraft: not the `data get` lines that
  read `Pos` and `Rotation`, not the `tp` lines that move and turn an
  entity, and not `length` and `normalize`. `tests/test_vectors.py` runs
  the sums in the stand-in for the scoreboard and compares them with the
  true answers, and checks the text of each `tp` line. The stand-in takes
  three things about Minecraft on trust: that `data get` with a scale
  rounds down, that a `data get` which finds no entity leaves 0 in the
  score, and that an angle written as `~` in `tp` keeps the angle of the
  entity when the command runs `at @s`. The first and the last are what
  the Minecraft Wiki says; the second was not looked up. One more thing
  was not tried: a player is moved by `tp` with `~` from where the
  player's own game has them, so a player who is walking may land a
  little beside the place and keeps their speed.
- How a display entity is drawn, and storing a direction (milestone 7).
  Neither the `data merge` and `data modify` lines on `transformation` nor
  the `tp ... facing` line has been run in Minecraft, and neither has the
  example `examples/sway`. `tests/test_vectors.py` checks the text of each
  line in the stand-in, and `tests/test_sway.py` runs the example's tick
  there and checks where each segment is sent. These are taken from the
  Minecraft Wiki and not tried: that `start_interpolation:0` starts a glide
  from the tick it is set in, that `data merge` keeps the parts of
  `transformation` it does not name, that `translation` is along the
  entity's own axes, and that `tp ... facing` turns the entity to look from
  its feet. That a `data get` of a number the game keeps in 32 bits can
  read one thousandth low follows from rounding down, and was worked out,
  not seen.
- `random` (task 7.9, 2026-12-14). No `random value` line has been run in
  Minecraft. `tests/test_random.py` runs the lines in the stand-in for the
  scoreboard, which draws from Python's random numbers in the range the
  command names, so the tests show where the number goes and not how the
  game draws it. What the stand-in takes on trust is from the Minecraft
  Wiki's page on `/random`: that both ends are included, that a range must
  have from 2 to 2147483646 numbers, and that the command's result is the
  number drawn.
- Per-entity values that track data (2026-12-13). No line of
  `_beacon/track` has been run in Minecraft. `tests/test_tracked_data.py`
  runs the function in the stand-in for the scoreboard and checks the
  scores it leaves, from tick to tick. The stand-in takes on trust what
  `data get` gives: a number rounded down after the scale, and 0 when
  the path finds nothing. The first is what the Minecraft Wiki says, as
  above; the second was not looked up. That a list gives how many entries
  it has is from how `data get` is known to work, and was not tried.
- `${...}` on a value from the game in a selector, where an entity has the
  tag (milestone 5). These are macro lines that start with `$scoreboard`.
  The run of `selectors` above had no entity for them to find. The same
  goes for a header that finds an entity by a tag with a value in it. The
  functions `order` and `beside_a_macro_mark` of
  `tests/cases/projects/insertion_outside_commands` were not run at all.
  Their pack has been read.
- JSON files other than a predicate (milestone 5). The compiler checks that
  each one is JSON and the tests fix where it is written. The names of the
  folders, and the list of the thirteen that Minecraft 1.21 renamed, come
  from the Minecraft Wiki's pages for snapshots 24w19a and 24w21a. Only the
  folder `predicate` has been confirmed by a run.
- everything that no example uses: `continue`; a `return`, `break` or
  `continue` that needs a flag (section 6); a function call on the right-hand
  side of `&&` or `||`; a loop whose test is in a `repeat-<n>` function. These
  are only in the test projects. Each of those has its built pack next to it,
  so one can be tried by copying, for example,
  `tests/cases/projects/leaving/expected` into a world's `datapacks` folder.
- anything built for Minecraft 1.20.1 (section 8). Its packs are fixed by
  `tests/cases/projects/older_target`.

The commands for all of these are fixed by the snapshot packs under
`tests/cases/projects/`, one project for each part of the language, so a
change in what the compiler writes shows up in a test. That checks that the
output stays the same, not that Minecraft runs it as intended.

## 8. Minecraft 1.20.1

A pack built with `target = "1.20.1"` follows the rules above, with these
differences.

- `pack.mcmeta` holds `"pack_format": 15`.
- The folders have the names 1.20.1 reads: `data/<namespace>/functions/`
  and `data/minecraft/tags/functions/`. A `json` declaration names its
  folder as 1.21 does, and of the thirteen folders 1.21 renamed (section 7)
  the file goes into the old one: `json predicate is_sneaking` in
  `src/main.bcon` is `data/<namespace>/predicates/main/is_sneaking.json`.
  Any other folder keeps its name.
- Raw commands are read against the list of commands of 1.20.1. It has no
  `random`, `tick` or `transfer`, no `@n`, no `return run` and no
  `function ... with`, and the options of a particle follow its name as
  separate words: `particle dust 1.0 0.0 0.0 1.0 ~ ~ ~`.

**Leaving without `return run`.** 1.20.1 has `return`, but not `return run`,
which came with 1.20.3. Where a pack for 1.21.1 leaves a function and does
one more thing on the same line, a pack for 1.20.1 does the thing first and
then leaves under the same test, in two lines:

<!-- target: 1.20.1 -->

```bcon
int sign(int n) {
    if (n < 0) {
        return -1
    }
    return 1
}
```

```mcfunction
execute if score #main:sign.n mypack.vars matches ..-1 run scoreboard players set #return mypack.vars -1
execute if score #main:sign.n mypack.vars matches ..-1 run return 0
scoreboard players set #return mypack.vars 1
```

When the block could change what its test reads, as a call or a change to a
variable the test reads can, the test is stored in a temporary score first,
and the score is tested twice:

```bcon
int count = 3

int report() {
    if (count > 2) {
        count = 0
        return 1
    }
    return 0
}
```

```mcfunction
execute store success score #main:report.tmp-0 mypack.vars if score #main:count mypack.vars matches 3..
execute if score #main:report.tmp-0 mypack.vars matches 1 run function mypack:_beacon/main/report/if-0
execute if score #main:report.tmp-0 mypack.vars matches 1 run return 0
scoreboard players set #return mypack.vars 0
```

The function where leaving is enough sets the flag of section 6 back to 0
before it leaves. Since that changes what the test reads, the flag is first
copied into the holder of the flag with `-was` added, and the copy is
tested:

```bcon
int total = 0

void count_up() {
    for (int i = 0; i < 10; i += 1) {
        if (i >= 3) {
            if (total > 20) {
                break
            }
            total += i
        }
    }
}
```

```mcfunction
execute if score #main:count_up.i mypack.vars matches 3.. run function mypack:_beacon/main/count_up/if-0
scoreboard players operation #main:count_up.break-was mypack.vars = #main:count_up.break mypack.vars
scoreboard players set #main:count_up.break mypack.vars 0
execute if score #main:count_up.break-was mypack.vars matches 1 run return 0
```

At the end of a function the copy and the test go, as in section 6, and
only the line that sets the flag back stays. The functions under
`_beacon/built-in/` leave early in the same two lines: `sqrt` of a number
that is not above zero sets its answer to 0, then leaves.

**A value from the game in text.** Macro functions came with 1.20.2, so a
pack for 1.20.1 cannot insert a value into a command. Text can show a score
instead, which the game fills in when the command runs. So where a value
from the game stands in the words of the text that `tellraw`, `title` or
`bossbar` shows, the text shows the score that holds it, and no macro line
is needed. A string becomes a list of its pieces. An object keeps its
style, has `""` for its text, and has the pieces first in its `extra`, where
they take that style:

```bcon
int kills = 0

void report() {
    /tellraw @a "Kills: ${kills}"
    /title @a actionbar {"text":"${kills} left","color":"red"}
}
```

```mcfunction
tellraw @a ["Kills: ",{"score":{"name":"#main:kills","objective":"mypack.vars"}}]
title @a actionbar {"text":"","color":"red","extra":[{"score":{"name":"#main:kills","objective":"mypack.vars"}}," left"]}
```

A value that is worked out first goes into a temporary score, as it would
for a macro line. A per-entity value is copied into one, set to 0 first, so
that an entity with no score shows 0, as the macro line of 1.21.1 does,
and not nothing. Text Beacon takes apart is written again without spaces
between the parts of its JSON.

**What 1.20.1 does not have.** Anywhere else, a value from the game in
`${...}` is a build error for 1.20.1. In a command it is reported at the
`${...}`, which can also be in text that is not its words, such as a
`"color"`, or be a `float` or a `vec3`, which a score cannot show:

```bcon error
int count = 3

void report() {
    /say there are ${count}
}
```

```messages
src/main.bcon:4:20: error: Minecraft 1.20.1 cannot insert a value from the game here
    4 |     /say there are ${count}
      |                    ^^^^^^^^
  hint: Macro functions came with Minecraft 1.20.2. Before that, Beacon can only show a value from the game in the text of `tellraw`, `title` or `bossbar`, as the score that holds it: `/tellraw @a {"text":"Kills: ${kills}"}`.
```

In the header of a block, a test, a selector or the move of a loop it is
reported at the first function that needs a macro line, and so is
`random(low, high)`, as the `random` command came with 1.20.2 too.

<!-- target: -->

**Not run.** No pack built for 1.20.1 has been loaded in Minecraft 1.20.1.
The tests run each program written for 1.20.1 and for 1.21.1 in the
stand-in for the scoreboard and compare what they do
(`tests/test_return_run.py`), and, for text, the words and style a player
would see (`tests/test_score_text.py`). That `return` in 1.20.1 ends the
function it is in and nothing more, also after `execute ... run` and in a
function that runs once for each of several entities, is from how 1.20.1 is
known to run functions: the commands still to run wait in a queue, each
marked with how deep its function was called, and `return` takes off what
is left at its own depth. No page of the Minecraft Wiki says so, and it has
not been tried. That `tellraw`, `title` and `bossbar` fill in the scores of
their text, that other commands such as `team modify` do not, and that a
score with no number shows nothing, is from how the game is known to work,
and has not been tried in 1.20.1 either.
