# The Beacon language

This guide goes through the language one part at a time. It is written for
people who already write datapacks: each part shows the Beacon source and
then the commands Beacon builds from it, which are the ones you would have
written by hand.

Every example on this page is a whole source file. Put it in `src/main.bcon`
of a project whose namespace is `mypack` and it builds to what is shown.
[Getting started](getting-started.md) says how to make that project.

The exact rules, in the order a parser reads them, are in the
[language reference](language.md).

## 1. Commands

A line that starts with `/` is a Minecraft command, written as you would type
it in chat.

```bcon
void welcome() {
    /say Welcome
    /effect give @s minecraft:speed 5 1 true
    /tellraw @s {"text":"Go!","color":"green"}
}
```

Beacon writes the line into the pack without the slash:

```mcfunction
# src/main.bcon:1  void welcome()
say Welcome
effect give @s minecraft:speed 5 1 true
tellraw @s {"text":"Go!","color":"green"}
```

**A command Minecraft would refuse stops the build.** Beacon reads each
command against the list of commands of Minecraft 1.21.1, so a misspelt
word is found before the pack reaches the game:

```bcon error
void welcome() {
    /efect give @s minecraft:speed 5 1 true
    /effect give @s minecraft:speed 5 300
}
```

```messages
src/main.bcon:2:6: error: Minecraft 1.21.1 has no command `efect`
    2 |     /efect give @s minecraft:speed 5 1 true
      |      ^^^^^
  hint: Did you mean `effect`?

src/main.bcon:3:39: error: `300` is too large for `<amplifier>`: the most is `255`
    3 |     /effect give @s minecraft:speed 5 300
      |                                       ^^^
```

The check covers the words of a command, the numbers, selectors, positions
and NBT. It does not know whether the things you name exist, and it does not
look inside JSON text or the states of a block.
[Known limits](limits.md#commands) has the list. A command that a mod adds,
such as `/power` of the Origins mod, is named in `beacon.toml` so the build
lets it through: [Commands and settings](commands.md#beacontoml) shows the
line.

**A long command** carries on to the next line when its line ends with a
backslash. The spaces at the start of the next line are dropped, and the
pieces are joined with nothing in between, so put a space before the
backslash where the command needs one.

```bcon
void firework() {
    /summon minecraft:firework_rocket ~ ~1 ~ {\
        LifeTime:20,\
        FireworksItem:{id:"minecraft:firework_rocket",count:1}\
    }
    /execute as @e[type=minecraft:zombie,distance=..10] at @s \
        run particle minecraft:flame ~ ~2 ~
}
```

```mcfunction
summon minecraft:firework_rocket ~ ~1 ~ {LifeTime:20,FireworksItem:{id:"minecraft:firework_rocket",count:1}}
execute as @e[type=minecraft:zombie,distance=..10] at @s run particle minecraft:flame ~ ~2 ~
```

Everything other than a command has to fit on one line. There is one
statement on each line, a `{` ends its line, and a `}` starts its line.

## 2. Functions, load and tick

```bcon
on load {
    /say The pack has loaded
}

on tick {
    /execute as @a[tag=glowing] at @s run particle minecraft:glow ~ ~1 ~
}

void heal() {
    /effect give @s minecraft:instant_health 1 1
}

void heal_twice() {
    heal()
    heal()
}
```

**A function** becomes a Minecraft function named after the file and the
function: `heal` in `src/main.bcon` is `mypack:main/heal`. That name never
changes between builds, so you can run it from chat, from a command block or
from a hand-written `.mcfunction`:

```
/function mypack:main/heal
/execute as @a[tag=hurt] run function mypack:main/heal
```

`void` means the function gives no value back. Section 9 has functions that
take values and give one back.

**A call**, `heal()`, runs another function. The called function runs as the
same entity and in the same place as the caller.

```mcfunction
# src/main.bcon:13  void heal_twice()
function mypack:main/heal
function mypack:main/heal
```

**`on load`** runs when the pack loads, which includes every `/reload`.
**`on tick`** runs every game tick. Beacon puts them in Minecraft's `load` and
`tick` function tags for you. A project can have several of each. They run
top to bottom within a file, then file by file in alphabetical order.

## 3. Variables

```bcon
int score = 0
bool running = false
int best

void start() {
    running = true
    score = 0
}

void add_point() {
    score += 1
    if (score > best) {
        best = score
    }
}

void report() {
    int left = 10 - score
    /tellraw @s "Score ${score}, best ${best}, ${left} to go"
}
```

There are two types. An `int` is a whole number, with the same range as a
Minecraft score. A `bool` is `true` or `false`.

**At the top of a file**, a variable belongs to the whole pack.

- With a starting value (`int score = 0`), it is set back to that value every
  time the pack loads.
- Without one (`int best`), it is never reset. It keeps its value across
  `/reload` and restarts, and reads as 0 until something is stored in it.

**Inside a function**, a variable exists from its line to the closing brace
of its block, and must be given a starting value.

A variable is a score. All of a project's variables are in one objective,
`mypack.vars`, held by fake players named after the file and the variable:

```mcfunction
# src/main.bcon:10  void add_point()
scoreboard players add #main:score mypack.vars 1
execute if score #main:score mypack.vars > #main:best mypack.vars run scoreboard players operation #main:best mypack.vars = #main:score mypack.vars
```

So a variable can be read or set from chat while you are testing:

```
/scoreboard players get #main:score mypack.vars
```

The objective and the starting values are created by a setup function that
Beacon runs first on every load:

```mcfunction
scoreboard objectives add mypack.vars dummy
scoreboard players set #main:score mypack.vars 0
scoreboard players set #main:running mypack.vars 0
scoreboard players add #main:best mypack.vars 0
```

## 4. Sums and comparisons

```bcon
int total = 17

void sums() {
    int half = total / 2
    int rest = total % 5
    int scaled = (total + 3) * 4
    bool big = total > 10 && rest != 0
    /tellraw @s "${half} ${rest} ${scaled} ${big}"
}
```

| Operators | Meaning | Works on | Gives |
|---|---|---|---|
| `+` `-` `*` `/` `%` | add, subtract, multiply, divide, remainder | `int` | `int` |
| `<` `<=` `>` `>=` | comparison | `int` | `bool` |
| `==` `!=` | equal, not equal | two `int` or two `bool` | `bool` |
| `&&` `\|\|` `!` | and, or, not | `bool` | `bool` |

`*`, `/` and `%` are worked out before `+` and `-`, then comparisons, then
`&&`, then `||`. Parentheses change the order.

`=` stores a value. `x += 1` is short for `x = x + 1`, and there are `-=`,
`*=`, `/=` and `%=` as well. There is no `x++`.

**Division rounds down**, because it is Minecraft's own scoreboard division:

| Sum | Result |
|---|---|
| `7 / 2` | `3` |
| `-7 / 2` | `-4` |
| `7 % 2` | `1` |
| `-7 % 2` | `1` |

Python's `//` and `%` give the same results. JavaScript and Java round toward
zero instead, so `-7 / 2` is `-3` there.

**The two types do not mix.** A number is never used as a yes or no, and the
other way round:

```bcon error
int lives = 3

void check() {
    if (lives) {
        /say Still alive
    }
    bool done = lives - 1
}
```

```messages
src/main.bcon:4:9: error: the condition of an `if` must be a `bool`, but this is an `int`
    4 |     if (lives) {
      |         ^^^^^
  hint: To turn a number into a yes or no, compare it, as in `x != 0`.

src/main.bcon:7:17: error: `done` is a `bool`, but this value is an `int`
    7 |     bool done = lives - 1
      |                 ^^^^^^^^^
  hint: To turn a number into a yes or no, compare it, as in `x != 0`.
```

## 5. if and else

```bcon
int level = 1

void describe() {
    if (level >= 10) {
        /say Expert
    } else if (level >= 5) {
        /say Getting there
    } else {
        /say Beginner
    }
}
```

The condition is always in parentheses. `else if` and `else` are optional.

By hand, an `else` is where datapacks go wrong: the first branch changes
something, and the test for the second branch then passes too. Beacon works
the condition out once and keeps the answer in a score:

```mcfunction
# src/main.bcon:3  void describe()
execute store success score #main:describe.if-0 mypack.vars if score #main:level mypack.vars matches 10..
execute if score #main:describe.if-0 mypack.vars matches 1 run say Expert
execute if score #main:describe.if-0 mypack.vars matches 0 run function mypack:_beacon/main/describe/else-0
```

A branch that is one command stays on the `execute` line. A longer one gets a
function of its own under `_beacon/`.

## 6. Asking Minecraft a question

Inside parentheses you can write a test the way you would after `execute if`.
It is a `bool`, so it works with `!`, `&&` and `||` and can be kept in a
variable.

```bcon
void check() {
    if (entity @e[type=minecraft:zombie,distance=..5]) {
        /say A zombie is close
    }
    if (!block ~ ~-1 ~ #minecraft:logs) {
        /say Not standing on a log
    }
    bool safe = (!entity @e[type=minecraft:creeper,distance=..8])
    if (safe && block ~ ~ ~ minecraft:water) {
        /say Safe, and in water
    }
}
```

```mcfunction
# src/main.bcon:1  void check()
execute if entity @e[type=minecraft:zombie,distance=..5] run say A zombie is close
execute unless block ~ ~-1 ~ #minecraft:logs run say Not standing on a log
execute store success score #main:check.safe mypack.vars unless entity @e[type=minecraft:creeper,distance=..8]
execute if score #main:check.safe mypack.vars matches 1 if block ~ ~ ~ minecraft:water run say Safe, and in water
```

- A test starts with one of `entity`, `block`, `blocks`, `predicate`, `biome`,
  `data`, `dimension`, `loaded` or `items`. The rest goes to Minecraft as you
  wrote it.
- It ends at the next `&&`, `||` or closing parenthesis.
- It must be inside parentheses. A condition always is. Anywhere else, give
  the test a pair of its own, as `safe` has above.
- A test can hold `${...}`, as a command can (section 18).

## 7. Putting a value into a command

`${...}` in a command is replaced by a value at the moment the command runs.

```bcon
int coins = 12

void show() {
    /tellraw @s "You have ${coins} coins"
    /tellraw @s "Double would be ${coins * 2}"
    /xp add @s ${coins} points
    /say The price is written \${coins}
}
```

- It takes an `int` or a `bool`: a variable, a sum, a call. A `bool` is put
  in as `1` or `0`.
- It works anywhere in a command, also inside quotes and NBT.
- It works outside commands too: in the header of a block, in a test, in a
  selector and in the move of a loop (section 18).
- `\${` is for when you want the characters `${` themselves.
- A number that is known while building, such as a constant, is written
  straight into the command and needs none of what follows (section 16).

By hand this takes a storage, a macro function and a `with` for each command.
Beacon writes them:

```mcfunction
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:coins mypack.vars
function mypack:_beacon/main/show/macro-0 with storage mypack:_beacon macro
```

```mcfunction
# src/main.bcon:4  command with inserted values
$tellraw @s "You have $(v0) coins"
```

Minecraft's own `$(name)` is not part of Beacon. Write `${...}` and leave the
macro to the compiler.

## 8. Loops

```bcon
void countdown() {
    for (int i = 3; i > 0; i -= 1) {
        /say ${i}
    }
    /say Go
}

void pillar() {
    int height = 0
    while (height < 5) {
        /setblock ~ ~${height} ~ minecraft:stone
        height += 1
    }
}
```

`while (condition)` repeats its block for as long as the condition holds.
`for (start; condition; change)` is the same with a variable of its own: the
start runs once, and the change runs after every repeat.

A loop is a function that calls itself:

```mcfunction
# src/main.bcon:2  for (int i = 3; i > 0; i -= 1)
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:countdown.i mypack.vars
function mypack:_beacon/main/countdown/macro-0 with storage mypack:_beacon macro
scoreboard players remove #main:countdown.i mypack.vars 1
execute if score #main:countdown.i mypack.vars matches 1.. run function mypack:_beacon/main/countdown/for-0
```

**A loop runs inside one tick.** `countdown` above says 3, 2, 1 and Go in the
same instant. It does not wait. To spread something over time, count ticks in
`on tick`:

```bcon
int ticks_left = 0

void start() {
    ticks_left = 100
}

on tick {
    if (ticks_left > 0) {
        ticks_left -= 1
        if (ticks_left == 0) {
            /say Time is up
        } else if (ticks_left % 20 == 0) {
            /tellraw @a "${ticks_left / 20} seconds left"
        }
    }
}
```

**`break`** leaves the loop. **`continue`** skips the rest of this repeat and
goes on with the next.

```bcon
void evens() {
    for (int n = 0; n < 100; n += 1) {
        if (n % 2 == 1) {
            continue
        }
        if (n > 10) {
            break
        }
        /say ${n}
    }
}
```

**A loop that moves.** The last part of a loop header can also hold an
`execute` modifier, such as `positioned ^ ^ ^0.1`. Each repeat then runs a
step further on, and the steps add up. This walks forward from the player's
eyes until it meets a block:

```bcon
void look() {
    int steps = 0
    bool hit = false

    anchored eyes positioned ^ ^ ^ {
        while (steps < 100 && !hit; positioned ^ ^ ^0.1) {
            if (block ~ ~ ~ #minecraft:air) {
                steps += 1
            } else {
                hit = true
                /particle minecraft:flame ^ ^ ^-0.15 0 0 0 0 5
            }
        }
    }

    if (hit) {
        /tellraw @s "Hit a block after ${steps} steps"
    } else {
        /tellraw @s "Nothing within ten blocks"
    }
}
```

The move is wrapped around the call that repeats the loop:

```mcfunction
execute positioned ^ ^ ^0.1 if score #main:look.steps mypack.vars matches ..99 if score #main:look.hit mypack.vars matches 0 run function mypack:_beacon/main/look/while-0
```

In a `while` header the move comes after a semicolon. In a `for` header it
joins the change, after a comma:
`for (int i = 0; i < 100; i += 1, positioned ^ ^ ^0.1)`. When the loop ends,
the code after it runs where the loop began. A move can hold `${...}`, as in
`positioned ^ ^ ^${step}` (section 18).

## 9. Functions that take and give values

```bcon
int power = 0

int clamp(int x, int low, int high) {
    if (x < low) {
        return low
    }
    if (x > high) {
        return high
    }
    return x
}

void charge(int amount) {
    power = clamp(power + amount, 0, 100)
    /title @s actionbar "Power: ${power}"
}

void demo() {
    charge(30)
    charge(90)
}
```

- The type in front of the name is what the function gives back: `int`,
  `bool`, or `void` for nothing.
- A parameter is the function's own variable. Changing it does not change
  anything of the caller's.
- `return` leaves the function at once, from inside an `if`, a loop or an
  `as` block. A function that gives a value must reach a `return` with a
  value whichever way it goes.

Arguments are copied into scores before the call, and the result comes back
in a score:

```mcfunction
# src/main.bcon:18  void demo()
scoreboard players set #main:charge.amount mypack.vars 30
function mypack:main/charge
scoreboard players set #main:charge.amount mypack.vars 90
function mypack:main/charge
```

Running a function from chat with `/function` suits functions without
parameters. One with parameters reads them from those scores, which you
would have to set yourself first.

**A function cannot call itself**, directly or through other functions:

```bcon error
int factorial(int n) {
    if (n <= 1) {
        return 1
    }
    return n * factorial(n - 1)
}
```

```messages
src/main.bcon:5:16: error: `factorial` calls itself
    5 |     return n * factorial(n - 1)
      |                ^^^^^^^^^
  hint: A Beacon function cannot call itself, directly or through other functions, because its parameters and variables have one fixed place each. Use a `while` or `for` loop.
```

## 10. Blocks that run as someone, somewhere

A block can be headed by the modifiers you would put after `/execute`. Its
body runs as and where they say.

```bcon
int players = 0

void sparkle() {
    as @a[tag=vip] at @s {
        /particle minecraft:end_rod ~ ~2 ~ 0.2 0.2 0.2 0 5
        /playsound minecraft:block.note_block.chime player @s
    }
    as @e[type=minecraft:zombie] at @s if block ~ ~-1 ~ #minecraft:logs {
        /say I am a zombie on a log
    }
}

void count_players() {
    players = 0
    as @a {
        players += 1
    }
    /say ${players} players online
}
```

```mcfunction
# src/main.bcon:3  void sparkle()
execute as @a[tag=vip] at @s run function mypack:_beacon/main/sparkle/execute-0
execute as @e[type=minecraft:zombie] at @s if block ~ ~-1 ~ #minecraft:logs run say I am a zombie on a log
```

- The header starts with one of `as`, `at`, `positioned`, `rotated`,
  `facing`, `anchored`, `in`, `align` or `on`. Everything from there to the
  `{` goes to Minecraft as you wrote it, so `if` and `unless` can follow.
- When the header selects several entities, the body runs once for each.
- Variables are not per entity. `count_players` adds one for every player,
  so `players` ends up as the number of players.
- It is not a loop. `return` inside it leaves the whole function, and the
  entities that were still to come are skipped.
- A header can hold `${...}`, as in `as @e[tag=team_${team}] {`
  (section 18).

## 11. A value for each entity

```bcon
entity int cooldown
entity int zombie_kills tracks minecraft.killed:minecraft.zombie

on tick {
    as @a {
        if (@s.cooldown > 0) {
            @s.cooldown -= 1
        }
    }
}

void dash() {
    if (@s.cooldown > 0) {
        /tellraw @s "Ready in ${@s.cooldown} ticks"
    } else {
        @s.cooldown = 100
        /effect give @s minecraft:speed 2 3 true
    }
}

void reset_everyone() {
    @a.cooldown = 0
    @a.zombie_kills = 0
}
```

`entity int cooldown` gives every entity its own `cooldown`. It is used
through a selector and a dot: `@s.cooldown`. An entity that never had one
stored reads as 0.

Each per-entity value is a scoreboard objective of its own, named after the
namespace, the file and the value:

```mcfunction
# src/main.bcon:4  on tick
execute as @a if score @s mypack.main.cooldown matches 1.. run scoreboard players remove @s mypack.main.cooldown 1
```

That is the name to use in a selector in a raw command:
`@a[scores={mypack.main.cooldown=1..}]`.

**`tracks`** lets Minecraft keep the value up to date from a scoreboard
criterion, written as in `/scoreboard objectives add`. `zombie_kills` above
goes up by itself each time the player kills a zombie, and you can still set
it back.

**Writing** can go through any selector: `@a.cooldown = 0` sets it for every
player. **Reading** needs a selector that can only match one entity, which
is `@s`, `@p`, `@r`, `@n`, or one with `limit=1`:

```bcon error
entity int cooldown

void slowest() {
    int worst = @a.cooldown
    /say ${worst}
}
```

```messages
src/main.bcon:4:17: error: `@a` can match several entities, so this cannot be read
    4 |     int worst = @a.cooldown
      |                 ^^^^^^^^^^^
  hint: Add `limit=1` to the selector, or use an `as` block and read `@s.cooldown` inside it.
```

The selector can hold `${...}`, as in `@e[tag=team_${team}].cooldown = 0`
(section 18).

## 12. More than one file

Every `.bcon` file under `src/` is part of the project, and every file can
use every other file. Nothing has to be imported first. Something in another
file is reached by its folders, its file and its name, with dots.

```bcon
# src/main.bcon
void begin() {
    game.round.start()
    /tellraw @a "Round ${game.round.number}"
}

void status() {
    /tellraw @s "You have ${@s.game.round.lives} lives"
}
```

```bcon
# src/game/round.bcon
int number = 0
entity int lives

void start() {
    number += 1
    @a.lives = 3
}
```

- `game.round.start()` is the function `start` in `src/game/round.bcon`. In
  the game it is `mypack:game/round/start`.
- `game.round.number` is that file's variable.
- `@s.game.round.lives` is that file's per-entity value: the path goes after
  the selector's dot.
- Inside `round.bcon` itself the short names are enough.
- A path starts at `src/`, or at a short name the file was given with
  `import` (below).

```mcfunction
# src/main.bcon:2  void begin()
function mypack:game/round/start
```

**`import`** gives a file a shorter name for another file. It is new in
version 0.2.

```bcon
# src/main.bcon
import game.round

void begin() {
    round.start()
    /tellraw @a "Round ${round.number}"
}

void status() {
    /tellraw @s "You have ${@s.round.lives} lives"
}
```

```bcon
# src/game/round.bcon
int number = 0
entity int lives

void start() {
    number += 1
    @a.lives = 3
}
```

```mcfunction
# src/main.bcon:4  void begin()
function mypack:game/round/start
```

The pack is the same as before. Only the way the name is written changed.

- `import game.round` lets this file write `round.` for `game.round.`. The
  short name is the last part of the path.
- `import game.round as r` chooses the name: `r.start()`, `r.number`,
  `@s.r.lives`. The name `round` is then not a short name.
- The full path still works next to the short one.
- An import holds for the file it is written in, and for the whole of it.
  Other files write their own.
- Only a file can be imported, not a folder.
- The short name cannot be the name of a file or folder that sits directly in
  `src/`. With a `src/round.bcon` in the project, `import game.round` is a
  build error that tells you to pick a name with `as`.

The build says when a path uses a name that is not there:

```bcon error
# src/main.bcon
import game.round as r

void begin() {
    round.start()
}
```

```bcon
# src/game/round.bcon
void start() {
    /say a round starts
}
```

```messages
src/main.bcon:5:5: error: there is no file `src/round.bcon`
    5 |     round.start()
      |     ^^^^^^^^^^^
  hint: `src/game/round.bcon` is imported as `r` in this file, so this is written `r.start()`.
```

## 13. Comments

`#` starts a comment that runs to the end of the line.

```bcon
# A comment on a line of its own.
int logs = 0      # A comment after code.

on tick {         # A comment after a brace.
    logs = 0
    as @a at @s if block ~ ~-1 ~ #minecraft:logs {
        logs += 1
    }
}

void check() {
    if (block ~ ~-1 ~ #minecraft:logs) {
        /say standing on a log #not-a-comment
    }
}
```

Minecraft uses `#` too, for tags such as `#minecraft:logs`. So in the places
where text goes to Minecraft, a `#` is not a comment:

- anywhere on a command line
- inside parentheses
- inside the brackets of a selector
- in the header of an `as` or `at` block, before its `{`

A command line therefore cannot end with a comment. Put the comment on the
line above. A JSON file (section 17) has no comments at all.

## 14. Names

| What | Allowed |
|---|---|
| Files, folders and functions | `a-z`, `0-9` and `_`, starting with a letter |
| Variables, parameters, constants and per-entity values | the same, and capital letters |

Files, folders and functions end up in Minecraft function names, which have
to be lowercase.

A name cannot be one of the words the language uses: `int`, `bool`,
`string`, `void`,
`true`, `false`, `const`, `entity`, `tracks`, `if`, `else`, `while`, `for`,
`break`, `continue`, `return`, `recursive`, `import`, the words that start an
`execute` block (`as`, `at`, `positioned`, `rotated`, `facing`, `anchored`,
`in`, `align`, `on`) and the words that start a test (`block`, `blocks`,
`predicate`, `biome`, `data`, `dimension`, `loaded`, `items`). The build says
so when you use one, and what the word is for.

## 15. Next to hand-written files

A project can have a normal `data/` folder beside `src/`. It is copied into
the pack as it is, so anything Beacon has no syntax for can still be written
by hand: advancements, predicates, loot tables, tags, plain `.mcfunction`
files. A JSON file can also stand in a source file, where it can use
constants: [section 17](#17-json-files).

- A hand-written file calls a Beacon function by its name:
  `function mypack:main/dash`.
- Beacon calls a hand-written function with a command:
  `/function mypack:by_hand/setup`.
- A hand-written `load` or `tick` function tag is joined with Beacon's own.

[Commands and settings](commands.md) has the details, and
[what the built datapack looks like](output.md) lists every name Beacon
uses.

## 16. Constants, and what is done while building

Constants, `const for`, `const if` and text are new in version 0.2.

A **constant** is a name for a number, for `true` or `false`, or for a piece
of text, that is fixed when the pack is built.

```bcon
const int TICKS_PER_SECOND = 20
const int ROUND_SECONDS = 90
const int ROUND_TICKS = ROUND_SECONDS * TICKS_PER_SECOND
const bool LONG_ROUND = ROUND_SECONDS > 60

int ticks_left = ROUND_TICKS

void start() {
    ticks_left = ROUND_TICKS
    /say A round lasts ${ROUND_SECONDS} seconds, which is ${ROUND_TICKS} ticks
}

void halfway() {
    if (ticks_left == ROUND_TICKS / 2) {
        /say Halfway
    }
}
```

A constant is not a score. Wherever its name stands, Beacon writes the
number, and it does the sums on constants itself:

```mcfunction
# src/main.bcon:8  void start()
scoreboard players set #main:ticks_left mypack.vars 1800
say A round lasts 90 seconds, which is 1800 ticks
```

```mcfunction
# src/main.bcon:13  void halfway()
execute if score #main:ticks_left mypack.vars matches 900 run say Halfway
```

- A constant's value can use numbers, `true`, `false`, other constants and
  the operators. It cannot use a variable, a per-entity value, a function
  call or a test: those are only known in the game.
- `${...}` with a constant in it needs no macro. The number is written
  straight into the command.
- The starting value of a variable at the top of a file can be worked out the
  same way, as `ticks_left` is here.
- Constants can be declared in any order. Another file reaches one by its
  path, such as `settings.ROUND_SECONDS` for a constant in
  `src/settings.bcon`.
- A constant can also be declared inside a function. It then lasts to the
  closing brace of its block.
- A sum that Beacon does itself has to have an answer. `10 / 0` is a build
  error, and so is a result too big for an `int`.

Storing something in a constant, or giving it a value from the game, is a
build error:

```bcon error
const int SEGMENTS = 6
int steps = 0

void wrong() {
    SEGMENTS = 7
    const int HALF = steps / 2
}
```

```messages
src/main.bcon:5:5: error: `SEGMENTS` is a constant, so nothing can be stored in it
    5 |     SEGMENTS = 7
      |     ^^^^^^^^
  hint: A constant keeps the value it was given. For a value that changes in the game, declare a variable, as in `int SEGMENTS = 0`.

src/main.bcon:6:22: error: `steps` is a variable, so it cannot be used in the value of a constant
    6 |     const int HALF = steps / 2
      |                      ^^^^^
  hint: A constant is worked out while building, before the game runs. It can use numbers, `true`, `false`, text in quotes, other constants and the operators.
```

**`const for`** writes its body into the pack once for each step. It is for
commands that differ only by a number, which by hand you would copy and
edit.

```bcon
const int SEGMENTS = 3

void attach() {
    const for (int i = 0; i < SEGMENTS; i += 1) {
        /summon minecraft:marker ~ ~ ~ {Tags:["tail","tail_${i}"]}
    }
}

on tick {
    const for (int i = 1; i < SEGMENTS; i += 1) {
        /execute as @e[tag=tail_${i},limit=1] at @s \
            facing entity @e[tag=tail_${i - 1},limit=1] feet \
            run tp @s ^ ^ ^0.1
    }
}
```

```mcfunction
# src/main.bcon:3  void attach()
summon minecraft:marker ~ ~ ~ {Tags:["tail","tail_0"]}
summon minecraft:marker ~ ~ ~ {Tags:["tail","tail_1"]}
summon minecraft:marker ~ ~ ~ {Tags:["tail","tail_2"]}
```

```mcfunction
# src/main.bcon:9  on tick
execute as @e[tag=tail_1,limit=1] at @s facing entity @e[tag=tail_0,limit=1] feet run tp @s ^ ^ ^0.1
execute as @e[tag=tail_2,limit=1] at @s facing entity @e[tag=tail_1,limit=1] feet run tp @s ^ ^ ^0.1
```

Change `SEGMENTS` to 12 and the pack has twelve of each.

- The header is like that of a `for` loop, and all of it is worked out while
  building. `i` is a constant inside the body, with a different value in
  each copy.
- Nothing loops in the game, so there is no score for `i` and no macro.
- The body can hold anything a function can: variables, `if`, loops that run
  in the game, `as` blocks, another `const for`.
- `break` and `continue` do not act on a `const for`. Use a `for` loop
  without `const` when the loop has to stop early in the game.
- At most 10,000 copies can be made in one function.

**`const if`** chooses a block while building. The other block is left out of
the pack.

```bcon
const bool DEBUG = false
int round = 0

void next_round() {
    round += 1
    const if (DEBUG) {
        /say round ${round} begins
    }
    /title @a title "Next round"
}
```

```mcfunction
# src/main.bcon:4  void next_round()
scoreboard players add #main:round mypack.vars 1
title @a title "Next round"
```

With `DEBUG` set to `true` the `say` line is in the pack. Either way no test
runs in the game.

- The condition can only use what a constant can.
- `else` and `else const if` work as they do after `if`.
- The block that is left out is still checked, so a misspelt name in your
  debug lines is found while `DEBUG` is `false`, not on the day you turn it
  on.

Inside a `const for`, each copy chooses for itself:

```bcon
const int SEGMENTS = 3
int placed = 0

void place() {
    const for (int i = 0; i < SEGMENTS; i += 1) {
        const if (i == SEGMENTS - 1) {
            /setblock ~${i} ~ ~ minecraft:gold_block
        } else {
            /setblock ~${i} ~ ~ minecraft:stone
        }
        placed += 1
    }
}
```

```mcfunction
# src/main.bcon:4  void place()
setblock ~0 ~ ~ minecraft:stone
scoreboard players add #main:placed mypack.vars 1
setblock ~1 ~ ~ minecraft:stone
scoreboard players add #main:placed mypack.vars 1
setblock ~2 ~ ~ minecraft:gold_block
scoreboard players add #main:placed mypack.vars 1
```

**Text** is the third thing a constant can hold. Its type is `string`, and
it is written in double quotes. It is for the words that many commands share:
a tag, a block, a name.

```bcon
const string TAG = "tail"
const string WOOL = "minecraft:lime_wool"
const int SEGMENTS = 3

void attach() {
    const for (int i = 0; i < SEGMENTS; i += 1) {
        const string SEGMENT = "${TAG}_${i}"
        /summon minecraft:block_display ~ ~ ~ {Tags:["${TAG}","${SEGMENT}"],block_state:{Name:"${WOOL}"}}
    }
    /tag @s add ${TAG}_owner
}

void detach() {
    /kill @e[tag=${TAG}]
    /tag @s remove ${TAG}_owner
}
```

```mcfunction
# src/main.bcon:5  void attach()
summon minecraft:block_display ~ ~ ~ {Tags:["tail","tail_0"],block_state:{Name:"minecraft:lime_wool"}}
summon minecraft:block_display ~ ~ ~ {Tags:["tail","tail_1"],block_state:{Name:"minecraft:lime_wool"}}
summon minecraft:block_display ~ ~ ~ {Tags:["tail","tail_2"],block_state:{Name:"minecraft:lime_wool"}}
tag @s add tail_owner
```

```mcfunction
# src/main.bcon:13  void detach()
kill @e[tag=tail]
tag @s remove tail_owner
```

Change `TAG` in one place and every command follows.

- `${...}` in a command writes the text in, without the quotes.
- `${...}` inside the quotes builds one piece of text from others, as
  `SEGMENT` is built here. It takes a number, `true` or `false`, a constant,
  or a sum on those.
- Inside the quotes, write `\"` for a quote and `\\` for a backslash.
- `==` and `!=` compare two pieces of text, which is how text chooses the
  block of a `const if`:

```bcon
const string MODE = "hard"
const string GREETING = "{\"text\":\"Welcome\",\"color\":\"gold\"}"

on load {
    const if (MODE == "hard") {
        /difficulty hard
    } else {
        /difficulty normal
    }
    /tellraw @a ${GREETING}
}
```

```mcfunction
# src/main.bcon:4  on load
difficulty hard
tellraw @a {"text":"Welcome","color":"gold"}
```

Text exists only while the pack is built. Nothing in the game can hold it, so
only a constant can be a `string`, and a value from the game cannot be put
inside the quotes:

```bcon error
string name = "tail"
int steps = 0
const string SHOWN = "steps: ${steps}"
```

```messages
src/main.bcon:1:1: error: a variable cannot be a `string`
    1 | string name = "tail"
      | ^^^^^^
  hint: Text exists only while the pack is built, so only a constant can hold it, as in `const string TAG = "tail"`.

src/main.bcon:3:32: error: `steps` is a variable, so it cannot be used in text in quotes
    3 | const string SHOWN = "steps: ${steps}"
      |                                ^^^^^
  hint: Text is put together while building, so a `${...}` inside the quotes can only hold numbers, constants and calculations on them. To put a value from the game into a command, write the `${...}` in the command itself.
```

To show a value from the game, put it in the command: `/say steps: ${steps}`.

## 17. JSON files

`json` is new in version 0.2.

A datapack is more than functions. Predicates, tags, loot tables and
advancements are JSON files. A small one can stand in the source file, next
to the code that uses it, and take its numbers and names from constants.

```bcon
const int REACH = 6
const string MOB = "minecraft:zombie"

# True for one of the hunted mobs within reach.
json predicate near_target {
  "condition": "minecraft:entity_properties",
  "entity": "this",
  "predicate": {
    "type": "${MOB}",
    "distance": { "absolute": { "max": ${REACH} } }
  }
}

json tags/entity_type hunted { "values": ["${MOB}", "minecraft:husk"] }

void mark() {
    /tag @e[type=#mypack:main/hunted,predicate=mypack:main/near_target] add target
}
```

After `json` come the folder for that kind of file, as a datapack calls it,
and the name of the file. Then the file itself, from `{` to the `}` that
closes it, over as many lines as it needs.

The file goes where a function of the same source file would go. These two
are `mypack:main/near_target` and `#mypack:main/hunted` in the game:

```files
pack.mcmeta
data/mypack/function/main/mark.mcfunction
data/mypack/predicate/main/near_target.json
data/mypack/tags/entity_type/main/hunted.json
```

The predicate is written into the pack as it stands, with the values in
place:

```json
{
  "condition": "minecraft:entity_properties",
  "entity": "this",
  "predicate": {
    "type": "minecraft:zombie",
    "distance": { "absolute": { "max": 6 } }
  }
}
```

- **The folder** is the one Minecraft 1.21 reads: `predicate`, `loot_table`,
  `advancement`, `recipe`, `item_modifier`, `tags/block`, `tags/item`. A name
  from before 1.21, such as `predicates`, gets a warning that says the new
  one. Beacon keeps no list of folders, so a folder that a mod reads works
  the same way: `json powers glide { ... }` for Origins.
- **`${...}`** takes what a constant can hold: a number, `true` or `false`,
  text, or a calculation on them. `true` and `false` are pasted as JSON
  writes them. Text is pasted as it is, so it goes inside JSON's own quotes:
  `"${MOB}"`. A value from the game cannot go in, because the file is written
  when the pack is built.
- **Everything between the braces is JSON.** A `#` does not start a comment
  there, and JSON has no comments, so a comment goes above the `json` line.
  `\${` is a plain `${`.
- **`json` is still a name** anywhere else. It starts a file only as the
  first word of a line with a folder after it.

The build checks that the result is JSON, and points at the place where it
is not:

```bcon error
json predicate raining {
  "condition": "minecraft:weather_check",
  "raining": true,
}
```

```messages
src/main.bcon:4:1: error: expected a name in double quotes here, not `}`
    4 | }
      | ^
  hint: JSON does not allow a comma after the last entry. Remove it.
```

It does not check what the file says. A misspelt condition is passed on as
written, as a command is, and Minecraft reports it when the pack loads.

Two kinds of file still go in the `data/` folder (section 15): one that is a
list at the top, `[ ... ]`, and one that belongs in another namespace, such
as a tag under `minecraft`.

## 18. Values in headers, tests, selectors and moves

`${...}` outside commands is new in version 0.2.

A command is not the only text that goes to Minecraft. The header of a
block, a test, the selector in front of a per-entity value and the move of a
loop go there too, and `${...}` works in all four.

With a constant it costs nothing. The value is written in while building, so
one block can be written once and aimed at each segment of a tail:

```bcon
const string TAG = "tail"
const int SEGMENTS = 3

entity int health

void heal() {
    const for (int i = 0; i < SEGMENTS; i += 1) {
        as @e[tag=${TAG}_${i}] at @s {
            /particle minecraft:heart ~ ~1 ~
            @s.health = 20
        }
    }
    if (entity @e[tag=${TAG}_${SEGMENTS - 1},limit=1]) {
        /say the tail is whole
    }
}
```

```mcfunction
# src/main.bcon:6  void heal()
execute as @e[tag=tail_0] at @s run function mypack:_beacon/main/heal/execute-0
execute as @e[tag=tail_1] at @s run function mypack:_beacon/main/heal/execute-1
execute as @e[tag=tail_2] at @s run function mypack:_beacon/main/heal/execute-2
execute if entity @e[tag=tail_2,limit=1] run say the tail is whole
```

A value from the game works as well. Minecraft only fills a value into a
line of a macro function, so by hand each of these takes a storage, a
function for the one line and a `with`. Beacon writes them, as it does for a
command (section 7).

```bcon
int reach = 5

entity int glow

void pull() {
    as @e[type=item,distance=..${reach}] at @s {
        /particle minecraft:end_rod ~ ~ ~
        /tp @s @p
    }
}

void look() {
    if (entity @e[type=item,distance=..${reach * 2}]) {
        /say an item is close
    }
}

void mark() {
    @e[type=item,distance=..${reach}].glow = 40
}

void ray() {
    for (int n = 0; n < 8; n += 1, positioned ^ ^ ^${reach}) {
        /particle minecraft:flame ~ ~ ~
    }
}
```

The header of `pull` becomes a macro line that runs the block:

```mcfunction
# src/main.bcon:5  void pull()
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:reach mypack.vars
function mypack:_beacon/main/pull/macro-0 with storage mypack:_beacon macro
```

```mcfunction
# src/main.bcon:6  header with inserted values
$execute as @e[type=item,distance=..$(v0)] at @s run function mypack:_beacon/main/pull/execute-0
```

The test of `look` runs on a macro line that keeps its answer in a score, and
the `if` tests that score:

```mcfunction
# src/main.bcon:12  void look()
scoreboard players operation #main:look.tmp-0 mypack.vars = #main:reach mypack.vars
scoreboard players operation #main:look.tmp-0 mypack.vars *= #2 mypack.vars
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:look.tmp-0 mypack.vars
function mypack:_beacon/main/look/macro-0 with storage mypack:_beacon macro
execute if score #main:look.tmp-1 mypack.vars matches 1 run say an item is close
```

```mcfunction
# src/main.bcon:13  test with inserted values
$execute store success score #main:look.tmp-1 mypack.vars if entity @e[type=item,distance=..$(v0)]
```

The assignment in `mark` is one macro line:

```mcfunction
# src/main.bcon:19  selector with inserted values
$scoreboard players set @e[type=item,distance=..$(v0)] mypack.main.glow 40
```

And the loop in `ray` repeats through one, so that each repeat starts where
the move puts it:

```mcfunction
# src/main.bcon:23  for (int n = 0; n < 8; n += 1, positioned ^ ^ ^${reach})
particle minecraft:flame ~ ~ ~
scoreboard players add #main:ray.n mypack.vars 1
execute store result storage mypack:_beacon macro.v0 int 1 run scoreboard players get #main:reach mypack.vars
function mypack:_beacon/main/ray/macro-0 with storage mypack:_beacon macro
```

```mcfunction
# src/main.bcon:23  move with inserted values
$execute positioned ^ ^ ^$(v0) if score #main:ray.n mypack.vars matches ..7 run function mypack:_beacon/main/ray/for-0
```

- What goes inside the `${...}` is what a command takes: a number, a
  constant, text, a variable, a per-entity value, a sum, a call.
- A number, a constant and text are written in while building. Anything from
  the game is filled in when the line runs, and costs a function call each
  time. Where a constant will do, use a constant.
- The value is read just before the line runs. For a header that is before
  the block is entered: in `as @e[tag=team_${@s.team}] {`, the `@s` is
  whoever runs the line, not the entities the header picks.
- `\${` is for the characters `${` themselves, as in a command.
- Reading a per-entity value still needs a selector that matches one entity
  (section 11). `limit=${ONE}` with a constant that is 1 counts. A `limit`
  that comes from the game does not.
- The rest of the text still goes to Minecraft as you wrote it.

In Minecraft, the lines with constants and the macro lines of a test, a
header and a move have been run. A selector with a value from the game has
only been run where no entity had the tag, which does not show that it finds
one. The tests fix its commands, and section 7 of
[what the built datapack looks like](output.md) says what each run showed.

## What is not here

Decimal numbers, text that changes in the game, functions that call
themselves and versions of Minecraft other than 1.21.1 are not in Beacon yet.
[Known limits](limits.md) has the whole list and what to do instead.
