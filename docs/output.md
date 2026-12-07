# How Beacon output is laid out (draft)

This document fixes the names Beacon uses inside the datapack it builds:
functions, scoreboard objectives, score holders and storage. It targets
Minecraft Java Edition 1.21.1 (data pack format 48).

The conventions come from three datapacks written by hand in milestone 1
(`examples/cooldown/expected/`, `examples/maths/expected/` and
`examples/raycast/expected/`). Section 7 says which parts have been run in the
game and which have not.

The language itself is defined in `docs/language.md`.

## 1. The pack

```
<output>/
  pack.mcmeta
  data/
    minecraft/tags/function/load.json
    minecraft/tags/function/tick.json
    <namespace>/function/...            one function for each Beacon function
    <namespace>/function/_beacon/...    everything else the compiler makes
    ...                                 the project's own data/ folder, copied
```

- `pack.mcmeta` holds `"pack_format": 48` and the description from
  `beacon.toml`.
- Every file the compiler makes is UTF-8 without a byte-order mark, with LF
  line endings. Files from the project's `data/` folder are copied byte for
  byte.
- A tag file is only written when it has at least one entry.
- A hand-written file with the same name as a file the compiler makes is a
  build error, also when the names differ only in capital letters. The load
  and tick tags are the exception: they are merged (section 5).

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
| An `on load` block | `<namespace>:_beacon/<path>/load-<n>` | `cooldown:_beacon/main/load-0` |
| An `on tick` block | `<namespace>:_beacon/<path>/tick-<n>` | `cooldown:_beacon/main/tick-0` |
| A block inside a function | `<namespace>:_beacon/<path>/<function>/<kind>-<n>` | `cooldown:_beacon/main/dash/else-0` |
| A block inside an entry block | `<namespace>:_beacon/<path>/<entry>/<kind>-<n>` | `cooldown:_beacon/main/tick-0/execute-0` |

Rules:

- The name of a function the user wrote never changes between builds, so it is
  safe to call from chat, command blocks and hand-written files.
- Everything the compiler makes is under `_beacon/`. A Beacon name always
  starts with a letter, so no source folder can be called `_beacon`. A
  hand-written function under `data/<namespace>/function/_beacon/` is a build
  error.
- Every generated name contains a hyphen. A Beacon name cannot, so a generated
  name can never match one the user wrote.
- `<n>` counts from 0 in source order. `load-<n>` and `tick-<n>` count the
  blocks of that kind in one file. The other kinds count inside one function
  or entry block, each kind on its own.

Kinds of generated block:

| Kind | Made for |
|---|---|
| `if-<n>` | The body of the `if` statement numbered n. An `else if` counts as its own `if`. |
| `else-<n>` | The `else` body of `if` number n |
| `while-<n>`, `for-<n>` | One repeat of a loop; the function calls itself to repeat |
| `execute-<n>` | The body of a context block |
| `macro-<n>` | One command that has `${...}` on an in-game value |

More kinds may be added as the compiler grows. They will keep the
`<kind>-<n>` shape.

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
| Result of the function called last | `#return` | |
| A constant number | `#<number>` | `#2`, `#-1` |

`<file>` is the file's path with dots: `src/game/round.bcon` is `game.round`.

Two local variables of one function that share a name (allowed when the first
has ended before the second starts) share a holder.

To read a variable from a raw command or while debugging:

```
/scoreboard players get #game.round:number arena.vars
```

### 3.2 Per-entity values

Each per-entity value has its own objective, named
`<namespace>.<file>.<name>`. The entity itself is the holder.

| Declaration | Objective | Criterion |
|---|---|---|
| `entity int cooldown` in `src/main.bcon`, namespace `cooldown` | `cooldown.main.cooldown` | `dummy` |
| `entity int deaths tracks deathCount` in `src/game/players.bcon`, namespace `arena` | `arena.game.players.deaths` | `deathCount` |

This is the name to use in a raw command, for example
`@a[scores={cooldown.main.cooldown=1..}]`.

### 3.3 Arguments and results

Arguments are passed in scores, not in storage.

- Before a call, each argument is copied into the called function's parameter
  holder. All arguments are worked out first, then copied.
- A function with a return type leaves its result in `#return`. The caller
  copies it out straight after the call.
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

Storage is used for one thing in v0.1: inserting in-game values into commands.

- Storage name: `<namespace>:_beacon`
- The values for one command go under `macro`, as `v0`, `v1`, and so on,
  numbered left to right in the command.
- The command itself becomes a one-line macro function, `macro-<n>`.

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

## 5. Setup, load and tick

`<namespace>:_beacon/setup` is the first entry of the `minecraft:load` function
tag, so it runs before any `on load` block, on every load and `/reload`. It is
only generated when it has something to do. In this order it:

1. creates the objective `<namespace>.vars`
2. creates the objective of every per-entity value, with criterion `dummy` or
   the criterion it tracks
3. sets every constant: `scoreboard players set #2 <namespace>.vars 2`
4. sets every top-level variable that has a starting value
5. for every top-level variable without a starting value, runs
   `scoreboard players add <holder> <namespace>.vars 0`, which creates the
   score at 0 the first time and leaves it alone afterwards

Steps 4 and 5 go through the files in alphabetical order of path, top to
bottom, the same order as entry blocks.

Creating an objective that already exists does nothing, so running setup again
is safe.

Order of the tag entries (confirmed by the owner on 2026-12-07, when the
emitter was built):

| Tag | Entries, in order |
|---|---|
| `load` | `_beacon/setup`; then the entries of a hand-written `load.json` in the project's `data/` folder; then every `on load` block |
| `tick` | The entries of a hand-written `tick.json`; then every `on tick` block |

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

## 6. How some constructs are written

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

**Loops.** The body is a function. Its last line tests the condition and calls
itself. The change part of the header runs just before that line; a move is
written into it:

```
execute positioned ^ ^ ^0.1 if score #main:look.steps raycast.vars matches ..99 if score #main:look.hit raycast.vars matches 0 run function raycast:_beacon/main/look/while-0
```

The move is applied first, so the condition is tested at the new position.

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

**Leaving nested blocks.** A `return`, `break` or `continue` inside a nested
block that does not always leave will set a flag score. Each generated
function on the way out checks the flag after its call and stops with
Minecraft's `return` command. A context block that contains one starts with a
check of the same flag, so the remaining entities are skipped. The exact
holder names are fixed when this is built in milestone 3.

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

Not run in the game yet:

- `/=`. It first appears in the two lines added to the end of the maths demo
  after the test (`-7 / 2` and `-7 % 2`); running `/function maths:main/demo`
  again checks them. `%=` was already covered by `gcd` and `is_even`.
- the `unless` forms for values that may be missing
- objectives made with `tracks`
- setup lines for top-level variables
- `||`, `break`, `continue`, and `return` out of a loop or context block
- merging hand-written tag files. The compiler builds the merged tag for
  `examples/mixed` and tests compare it with the expected file, but the built
  pack has not been loaded in the game.
- any pack built by the compiler. The three packs above were written by hand.
  Task 2.15 is the first in-game check of compiler output, with
  `examples/hello`.
