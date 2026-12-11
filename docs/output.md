# How Beacon output is laid out (draft)

This document fixes the names Beacon uses inside the datapack it builds:
functions, scoreboard objectives, score holders and storage. It targets
Minecraft Java Edition 1.21.1 (data pack format 48).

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
  `beacon.toml`.
- Every file the compiler makes is UTF-8 without a byte-order mark, with LF
  line endings. Files from the project's `data/` folder are copied byte for
  byte.
- A tag file is only written when it has at least one entry.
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

The header of a block is shown as it was written, so a `${...}` in it is
shown as `${...}`, not as the value that was put in.

The setup function has no place in the source, so its comment is always

```
# Setup: runs first on load. It creates the objectives and the starting values.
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
| Result of the function called last | `#return` | |
| A number that a command needs as a score | `#<number>` | `#2`, `#-1` |

`<file>` is the file's path with dots: `src/game/round.bcon` is `game.round`.
In an entry block, `<function>` is the name of the block: `#main:tick-0.tmp-0`.

Two local variables of one function that share a name (allowed when the first
has ended before the second starts) share a holder.

None of the generated holders can be the name of a variable: `if-0` and
`tmp-0` contain a hyphen, and `return`, `break` and `continue` are reserved
words.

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

- Before a call, each argument is put into the called function's parameter
  holder, left to right. An argument that itself calls a function could use
  the same holders, so every argument up to the last such one is worked out
  first (into a temporary value where needed), and those are copied in
  together.
- A function with a return type leaves its result in `#return`. The caller
  copies it out straight after the call.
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

A number or `true`/`false` written out inside `${...}` needs none of this. It
is put straight into the command text: `/say ${5}` becomes `say 5`. A command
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
   the criterion it tracks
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

The commands for all of these are fixed by the snapshot packs under
`tests/cases/projects/`, one project for each part of the language, so a
change in what the compiler writes shows up in a test. That checks that the
output stays the same, not that Minecraft runs it as intended.
