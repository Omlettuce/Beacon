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
such as `/scale` of the Pehkui mod, is named in `beacon.toml` so the build
lets it through: [Commands and settings](commands.md#beacontoml) shows the
line. The commands of the Origins mod are let through by
[its module](origins.md).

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

An `int` is a whole number, with the same range as a Minecraft score. A
`bool` is `true` or `false`. The third type, `float`, is a number with
decimal places and has a section of its own (section 19).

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

A `float` takes the same operators (section 19).

**Numbers and yes-or-no do not mix.** A number is never used as a yes or no,
and the other way round:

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
  in as `1` or `0`. A `float` goes in as a decimal number (section 19).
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

**`tracks data`** reads the value from the data of an entity instead, as
`/execute store` with `/data get` does. It is new in version 0.3. After
`data` comes the path, as `/data get entity` takes it, then `for` and the
entities to read:

```bcon
entity float hp tracks data Health for @a

on tick {
    as @a {
        if (@s.hp < 6.0) {
            /effect give @s minecraft:regeneration 1 1 true
        }
    }
}
```

Beacon reads it for every player at the start of each tick, before your
`on tick` blocks, in a function of its own:

```mcfunction
# Tracking: runs first every tick. It reads the per-entity values that track data.
execute as @a store result score @s mypack.main.hp run data get entity @s Health 1000
```

A `float` keeps three decimal places of the number. An `int` rounds it
down, and counts the entries of a list:
`entity int stacks tracks data Inventory for @a` is how many stacks a
player carries. A `vec3` reads a list of three numbers, such as `Motion`.
Nothing can be stored in such a value, because Beacon reads it again every
tick. Change the entity with `/data modify` instead, which Minecraft does
not allow on a player.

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
  the same way: `json powers glide { ... }` for Origins. With the
  [Origins module](origins.md) switched on, such a file is checked the way
  Origins reads it.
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

## 19. Numbers with decimal places

Numbers with decimal places, and sections 20 to 22, are new in version 0.3.

A `float` is a number with three decimal places. It is for what a whole
number is too coarse for: a speed in blocks, a height, a part of a turn.

```bcon
const float GRAVITY = 0.08
float height = 3.0
float speed = 0.0
int bounces = 0

void fall() {
    speed -= GRAVITY
    height += speed
    if (height < 0.0) {
        height = 0.0
        speed = speed * -0.5
        bounces += 1
    }
    /tp @e[tag=ball,limit=1] ~ ~${height} ~
}
```

- A number with a point in it is a `float`: `0.08`, `3.0`, `-0.5`. There is
  a digit on both sides of the point, and at most three after it.
- A `float` goes from -2147483.648 to 2147483.647.
- A variable, a constant, a parameter, the value a function gives back and
  a value for each entity can all be a `float`.

**A `float` is a score.** The score is the number times 1000, so a `height`
of 3.0 is the score 3000. This is what you would do by hand, and it makes
adding, subtracting and comparing the same commands as for an `int`:

```mcfunction
scoreboard players remove #main:speed mypack.vars 80
scoreboard players operation #main:height mypack.vars += #main:speed mypack.vars
execute if score #main:height mypack.vars matches ..-1 run function mypack:_beacon/main/fall/if-0
```

**Multiplying and dividing** are where the hand-written version goes wrong:
two scores of thousandths multiplied give millionths, and a big number
overflows on the way. Beacon writes the commands that give the right answer
to three decimal places, rounded down, whenever that answer fits. What it
costs depends on the other number:

| The other number | Commands |
|---|---|
| A whole number or an `int`: `x * 2`, `x / 4`, `x * count` | 1 |
| A number such as `0.5`, `0.25` or `0.001`, which is one division or one multiplication | 1 |
| Another fixed number: `x * 1.5`, `x / 0.3` | 7 |
| A `float` from the game: `x * y` | 13 |
| A `float` from the game: `x / y` | 19 |

Here `speed * -0.5` is one command, a division by -2:

```mcfunction
scoreboard players set #main:height mypack.vars 0
scoreboard players operation #main:speed mypack.vars /= #-2 mypack.vars
scoreboard players add #main:bounces mypack.vars 1
```

So where it matters, multiply by a fixed number, and keep what does not
change in a constant: a calculation on constants is done while building and
costs nothing.

**In a command**, `${height}` puts the number in as a decimal number, so it
can be a coordinate, a distance or a number in NBT. The score is stored
times 0.001:

```mcfunction
execute store result storage mypack:_beacon macro.v0 double 0.001 run scoreboard players get #main:height mypack.vars
function mypack:_beacon/main/fall/macro-0 with storage mypack:_beacon macro
```

- A `float` that is known while building is written straight into the
  command: with the constant above, `~${GRAVITY}` is `~0.08`.
- A `float` from the game is written by Minecraft, which leaves out a zero
  before the point (`.3` for 0.3) and gives some numbers a tail of digits
  (`4.068000000000001` for 4.068). In a command that makes no difference.
  In text that a player reads it shows, so round what you show:
  `${round(height)}`.

**Whole numbers and numbers with decimal places.** An `int` can be used
wherever a `float` is wanted. The other way round you say how to round:
`floor(x)` rounds down, `round(x)` goes to the nearest whole number and
`ceil(x)` rounds up.

```bcon
int done = 3
int total = 8

void show() {
    float progress = float(done) / total
    int percent = round(progress * 100)
    /say ${percent} percent
}
```

`float(done)` makes a `float` of an `int`. It is needed here because
dividing one `int` by another gives an `int`, rounded down: `3 / 8` is 0.
The build warns when such a division is used as a `float`, and it refuses a
`float` where an `int` is wanted:

```bcon error
int done = 3
int total = 8

void show() {
    float progress = done / total
    int percent = progress * 100
    /say ${percent} percent
}
```

```messages
src/main.bcon:5:22: warning: this division is done on whole numbers, so it rounds down before it becomes a `float`
    5 |     float progress = done / total
      |                      ^^^^^^^^^^^^
  hint: Dividing one `int` by another gives an `int`, rounded down. To keep the decimal places, make one side a `float` first, as in `float(a) / b`. If rounding down is what you want, write `float(a / b)` and this warning goes away.

src/main.bcon:6:19: error: `percent` is an `int`, but this value is a `float`
    6 |     int percent = progress * 100
      |                   ^^^^^^^^^^^^^^
  hint: To make an `int` of a `float`, say how to round it: `floor(x)` rounds down, `round(x)` goes to the nearest whole number and `ceil(x)` rounds up.
```

Nothing of a `float` has been run in Minecraft yet. The tests run the built
commands in a stand-in for the scoreboard and compare the answers, and
section 7 of [what the built datapack looks like](output.md) says what that
does and does not show. The exact rules are in sections 4.2 and 4.5 of the
[language reference](language.md).

## 20. Maths functions

Nine functions for sums on numbers are part of Beacon. You call them by
name and declare nothing.

| Call | Gives |
|---|---|
| `abs(x)` | `x` without its sign: `abs(-2.5)` is 2.5 |
| `min(a, b)`, `max(a, b)` | the smaller and the larger of two numbers |
| `clamp(x, low, high)` | `x`, but not below `low` and not above `high` |
| `lerp(a, b, t)` | the number that is the share `t` of the way from `a` to `b`: `lerp(10.0, 20.0, 0.25)` is 12.5 |
| `sqrt(x)` | the square root: `sqrt(6.25)` is 2.5 |
| `sin(angle)`, `cos(angle)` | the sine and the cosine of an angle in degrees: `sin(30.0)` is 0.5 |
| `atan2(y, x)` | the angle, in degrees, of the direction that goes `x` along and `y` up: `atan2(1.0, 1.0)` is 45.0 |

This moves an entity round a player in a circle, and lets it rise slowly to
head height:

```bcon
const float RADIUS = 2.0
float angle = 0.0
float height = 0.0

on tick {
    angle = (angle + 6) % 360
    float x = cos(angle) * RADIUS
    float z = sin(angle) * RADIUS
    height = lerp(height, 1.5, 0.1)
    as @e[tag=orb] at @p {
        /tp @s ~${x} ~${height} ~${z}
    }
}
```

- An angle is in degrees, as in `/tp` and in an entity's `Rotation`. `sin`
  and `cos` take any angle, also one below zero or beyond a full turn.
- `lerp(height, 1.5, 0.1)` goes a tenth of the way to 1.5 each tick, so the
  entity rises fast at first and then eases in.
- `abs`, `min`, `max` and `clamp` give an `int` when every argument is an
  `int`: `clamp(@s.hits, 0, 20)` is still a whole number. The others always
  give a `float`.

**What it becomes.** `min` and `max` are one scoreboard command each,
`clamp` is two, and `lerp` is a subtraction, a multiplication and an
addition. `sqrt`, `sin`, `cos` and `atan2` are longer, so a pack that uses
one gets it as a function of its own, once, and each use calls it:

```mcfunction
scoreboard players operation #built-in:cos.x mypack.vars = #main:angle mypack.vars
function mypack:_beacon/built-in/cos
scoreboard players operation #main:tick-0.x mypack.vars = #built-in:cos.out mypack.vars
scoreboard players operation #main:tick-0.x mypack.vars *= #2 mypack.vars
```

These functions do sums on scores and nothing else. They need no entity, no
storage and no loaded chunk, and they work in any dimension.

| Function | Commands for each use | How close its answer is |
|---|---|---|
| `abs`, `min`, `max` | 1 | exact |
| `clamp` | 2 | exact |
| `lerp` | 4 with a share such as `0.1` or `0.5`, up to 16 with a share from the game | as close as `*` |
| `sqrt` | 32 | within 0.001 |
| `sin`, `cos` | 19 | within 0.0006 |
| `atan2` | 40 | within 0.005 of a degree |

Round values come out exact: `sqrt(6.25)` is 2.5, `sin(90)` is 1.0 and
`atan2(1.0, 1.0)` is 45.0.

**While building.** A maths function whose arguments are all known while
building costs nothing in the game: the build works it out and writes the
number. This puts eight armour stands in a ring, three blocks out:

```bcon
void ring() {
    const for (int i = 0; i < 8; i += 1) {
        /summon minecraft:armor_stand ~${cos(i * 45.0) * 3} ~ ~${sin(i * 45.0) * 3}
    }
}
```

```mcfunction
summon minecraft:armor_stand ~3 ~ ~0
summon minecraft:armor_stand ~2.121 ~ ~2.121
summon minecraft:armor_stand ~0 ~ ~3
summon minecraft:armor_stand ~-2.121 ~ ~2.121
```

**A function of your own with one of these names** comes first in its file.
A file that declares `int abs(int x)` calls that one when it says `abs(n)`,
so a pack that was written before these functions existed builds as it did.

**Random numbers.** `random(low, high)` is a number from `low` to `high`,
both included, which the game draws each time the line runs. It is
Minecraft's `random value`, one command:

```bcon
entity int next_noise

on tick {
    as @a at @s {
        @s.next_noise -= 1
        if (@s.next_noise <= 0) {
            @s.next_noise = random(200, 600)
            int pick = random(1, 3)
            if (pick == 1) {
                /playsound minecraft:entity.warden.heartbeat player @s
            }
        }
    }
}
```

```mcfunction
execute store result score @s mypack.main.next_noise run random value 200..600
execute store result score #main:tick-0.pick mypack.vars run random value 1..3
```

- `low` and `high` must be known while building: numbers, constants and
  sums of them. The range is part of the command's text.
- With a decimal among them, the answer is a `float` in steps of 0.001:
  `random(0.85, 1.1)` gives numbers such as 0.912. For steps of 0.01, draw a
  whole number and multiply it: `random(85, 110) * 0.01`.
- `random(3, 3)` is 3, and draws nothing.

None of the maths functions, and not `random`, has been run in Minecraft
yet. The tests run their commands in a stand-in for the scoreboard and
compare each answer with the true one. Section 4.6 of the
[language reference](language.md) has the exact rules, and section 6 of
[what the built datapack looks like](output.md) shows the commands.

## 21. Vectors, and moving an entity

A `vec3` is three decimal numbers kept together: a place in the world, a
direction, or a speed. Its parts are `x`, `y` and `z`.

```
vec3 home = vec3(0.5, 64.0, -2.25)
home.y += 1.5                # one part is a float
vec3 step = home * 0.5       # each part times 0.5
```

| Sum | Gives |
|---|---|
| `a + b`, `a - b`, `-a` | a `vec3`, part by part |
| `a * n`, `n * a`, `a / n` | a `vec3`: each part times a number, or divided by it |
| `a += b`, `a -= b`, `a *= n`, `a /= n` | change `a` |
| `dot(a, b)` | a `float`: the dot product |
| `cross(a, b)` | a `vec3` at right angles to both |
| `length(v)` | a `float`: how long the vector is. `length(vec3(3.0, 4.0, 0.0))` is 5.0 |
| `normalize(v)` | a `vec3` of length 1 that points the same way |
| `lerp(a, b, t)` | a `vec3`: the share `t` of the way from `a` to `b` |

A variable, a constant, a parameter, the value a function gives back and a
per-entity value can each be a `vec3`. Two vectors cannot be compared:
compare a part, as in `a.y < b.y`, or a length, as in
`length(a - b) < 0.5`.

**Where an entity is.** Every entity has four values that you do not
declare:

| Name | Type | What it is |
|---|---|---|
| `@s.position` | `vec3` | where the entity is. Storing into it moves the entity |
| `@s.yaw` | `float` | the angle it is turned to the side, in degrees, as `/tp` counts it: 0 is south and 90 is west. Storing into it turns the entity |
| `@s.pitch` | `float` | the angle it looks up or down: -90 is straight up and 90 straight down |
| `@s.direction` | `vec3` | the vector of length 1 along which it looks. It can only be read |

This puts whoever runs it at a fixed place, facing north:

```bcon
void home() {
    @s.position = vec3(0.5, 64.0, 0.5)
    @s.yaw = 180
    @s.pitch = 0
}
```

```mcfunction
execute at @s positioned 0.0 0.0 0.0 run tp @s ~0.5 ~64 ~0.5
execute at @s run tp @s ~ ~ ~ 180 ~
execute at @s run tp @s ~ ~ ~ ~ 0
```

Beacon writes the `tp`. Moving an entity keeps the way it is turned, and
turning it keeps where it is.

**An orb that follows a player.** Each tick, every entity with the tag `orb`
looks where the nearest player's chest is. When that is more than two blocks
away, it moves a fifth of a block towards it:

```bcon
const float SPEED = 0.2
entity vec3 velocity

on tick {
    as @e[tag=orb] at @s {
        vec3 to_player = @p.position + vec3(0.0, 1.5, 0.0) - @s.position
        if (length(to_player) > 2.0) {
            @s.velocity = normalize(to_player) * SPEED
        } else {
            @s.velocity = vec3(0.0, 0.0, 0.0)
        }
        @s.position += @s.velocity
    }
}
```

- `@p.position - @s.position` is the vector from the orb to the player.
- `normalize(...) * SPEED` is a vector of length 0.2 that points that way.
- `@s.position += @s.velocity` moves the orb by it. With `+=` an entity
  moves from where it is, so `@e[tag=orb].position += step` moves every orb.
- Reading needs one entity: `@p`, `@s`, or a selector with `limit=1`.

**What it becomes.** A `vec3` is three scores. Reading where an entity is
takes one `data get` command for each part, and a sum is done on each part.
The last line stores three numbers for a `tp` line that is called with them:

```mcfunction
execute store result storage mypack:_beacon macro.v0 double 0.001 run scoreboard players get @s mypack.main.velocity.x
execute store result storage mypack:_beacon macro.v1 double 0.001 run scoreboard players get @s mypack.main.velocity.y
execute store result storage mypack:_beacon macro.v2 double 0.001 run scoreboard players get @s mypack.main.velocity.z
function mypack:_beacon/main/tick-0/macro-0 with storage mypack:_beacon macro
```

```mcfunction
$execute at @s run tp @s ~$(v0) ~$(v1) ~$(v2)
```

**A vector in a command.** `${...}` writes the three numbers of a `vec3`
with a space between them, which is how a command takes a place. This shows
a particle three blocks in front of whoever runs it, at head height:

```bcon
void mark() {
    vec3 ahead = @s.position + vec3(0.0, 1.6, 0.0) + @s.direction * 3
    /particle minecraft:end_rod ${ahead} 0 0 0 0 1
}
```

Minecraft reads a whole `x` or `z` of a place as the middle of that block:
`tp @s 8 64 -3` goes to 8.5 64 -2.5. A vector from the game seldom has a
whole `x`, but when it does, `/tp @s ${here}` lands half a block off. To put
an entity at a vector, write `@s.position = here`, which is always exact.

**While building.** A vector whose numbers are known while building costs
nothing in the game, and neither does a sum on such vectors. A constant can
be a `vec3`:

```bcon
const vec3 UP = vec3(0.0, 1.0, 0.0)
const vec3 FORWARD = vec3(0.0, 0.0, 1.0)
const vec3 SIDE = cross(UP, FORWARD)

void corners() {
    const for (int i = 0; i < 4; i += 1) {
        const vec3 corner = (FORWARD * cos(i * 90.0) + SIDE * sin(i * 90.0)) * 2.5
        /summon minecraft:marker ~${corner.x} ~ ~${corner.z}
    }
    /say ${SIDE} is at right angles to ${UP} and ${FORWARD}
}
```

```mcfunction
summon minecraft:marker ~0 ~ ~2.5
summon minecraft:marker ~2.5 ~ ~0
summon minecraft:marker ~0 ~ ~-2.5
summon minecraft:marker ~-2.5 ~ ~0
say 1 0 0 is at right angles to 0 1 0 and 0 0 1
```

**What it costs.** A vector takes three times the commands of a `float`,
and the longer functions are functions of their own in the pack, as `sqrt`
is.

| Line | Commands | How close its answer is |
|---|---|---|
| `a += b` | 3 | exact |
| `a *= 2`, `a *= 0.5` | 3 | as close as `*` on a `float` |
| `a *= speed`, with a `float` from the game | 39 | as close as `*` |
| `dot(a, b)` | 44 | as close as `*` |
| `cross(a, b)` | 87 | as close as `*` |
| `length(v)` | 58 | within 0.001, for a vector with no part beyond 2000.0 |
| `normalize(v)` | 57 | within 0.0006 in each part |
| Reading `@s.position` | 3 | rounded down to three decimal places |
| Reading `@s.yaw` or `@s.pitch` | 1 | rounded down to three decimal places |
| Reading `@s.direction` | 88 | within 0.002 in each part |
| Storing `@s.position` | 5, or 1 when the numbers are known while building | exact |
| Storing `@s.yaw` or `@s.pitch` | 3, or 1 when the number is known while building | exact |

**A value of your own with one of these names** comes first in its file. A
file that declares `entity int yaw` means that value when it says `@s.yaw`,
and a file that declares `float length(float a)` calls that one.

None of this has been run in Minecraft yet. The tests run the sums in a
stand-in for the scoreboard and compare each answer with the true one, and
check the text of each `tp` line. Sections 4.7 and 4.8 of the
[language reference](language.md) have the exact rules, and section 6 of
[what the built datapack looks like](output.md) shows the commands.

## 22. Display entities

A block display, an item display and a text display are drawn with a
`transformation`: a size, an offset and two turns. Two of those can be read
and stored after a selector, as `position` is: `@s.scale` and
`@s.translation`, both `vec3`s. This makes a gold block half the normal
size, drawn around the place where it stands:

```bcon
void place() {
    /summon minecraft:block_display ~ ~ ~ {Tags:["cube"],interpolation_duration:10,block_state:{Name:"minecraft:gold_block"}}
    as @e[tag=cube,limit=1] {
        @s.scale = vec3(0.5, 0.5, 0.5)
        @s.translation = vec3(-0.25, -0.25, -0.25)
    }
}
```

```mcfunction
data merge entity @s {transformation:{scale:[0.5f,0.5f,0.5f]},start_interpolation:0}
data merge entity @s {transformation:{translation:[-0.25f,-0.25f,-0.25f]},start_interpolation:0}
```

A block display is drawn from the corner of the block, so moving the drawing
back by half its size puts the block around its place, and it turns about
its middle. `translation` is along the entity's own axes, so it turns with
the entity.

Every store starts a glide: the entity takes the ticks of its
`interpolation_duration` to grow, shrink or shift to the new value. That
number is set where the entity is summoned, as above. Without it, a change
shows at once.

`+=`, `*=` and the others read the old value first, so `@s.scale *= 1.1`
needs a selector that finds one entity, as it does inside `as`. Minecraft
keeps these numbers less exactly than a `float`, and a size of 0.35 reads
back as 0.349. A size that changes every tick is best kept in a variable of
your own and stored from there.

**Turning to look at something.** Storing into `@s.direction` turns an
entity to look along a vector, however long it is. This turns every cube to
face the nearest player:

```bcon
void face() {
    as @e[tag=cube] at @s {
        @s.direction = @p.position - @s.position
    }
}
```

```mcfunction
$execute at @s run tp @s ~ ~ ~ facing ~$(v0) ~$(v1) ~$(v2)
```

**Gliding from place to place.** A display entity also glides when it is
moved, over the ticks of its `teleport_duration`, which is set in `/summon`
too. A display entity that is sent somewhere every tick then always arrives
a little late. When it should stay on a player who walks, send it ahead by
as far as the player goes in those ticks, and one tick more, since the game
learns where a player is a tick after the player's own screen shows it.
The example `examples/sway` does that for a tail of six block displays:

```
entity vec3 last

on tick {
    as @a[tag=sway_owner,limit=1] {
        vec3 here = @s.position
        vec3 lead = (here - @s.last) * 3.0
        @s.last = here
        ...
    }
}
```

`examples/sway` swings its tail from side to side with `sin`, turns each
segment to look at the one in front of it, and makes each one a little
smaller than the last. One tick of it runs 570 commands for one player.
None of this has been run in Minecraft yet. Section 4.8 of the
[language reference](language.md) has the rules.

## What is not here

Text that changes in the game, functions that call themselves and versions
of Minecraft other than 1.21.1 and 1.20.1 are not in Beacon yet.
[Known limits](limits.md) has the whole list and what to do instead.
