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

Beacon does not check commands. A misspelt one builds, and Minecraft reports
it when the pack loads.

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
- `\${` is for when you want the characters `${` themselves.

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
the code after it runs where the loop began.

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

## 12. More than one file

Every `.bcon` file under `src/` is part of the project, and every file can
use every other file. There is nothing to import. Something in another file
is reached by its folders, its file and its name, with dots.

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
- A path always starts at `src/`.

```mcfunction
# src/main.bcon:2  void begin()
function mypack:game/round/start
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
line above.

## 14. Names

| What | Allowed |
|---|---|
| Files, folders and functions | `a-z`, `0-9` and `_`, starting with a letter |
| Variables, parameters and per-entity values | the same, and capital letters |

Files, folders and functions end up in Minecraft function names, which have
to be lowercase.

A name cannot be one of the words the language uses: `int`, `bool`, `void`,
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
files.

- A hand-written file calls a Beacon function by its name:
  `function mypack:main/dash`.
- Beacon calls a hand-written function with a command:
  `/function mypack:by_hand/setup`.
- A hand-written `load` or `tick` function tag is joined with Beacon's own.

[Commands and settings](commands.md) has the details, and
[what the built datapack looks like](output.md) lists every name Beacon
uses.

## What is not here

Decimal numbers, text values, functions that call themselves and versions of
Minecraft other than 1.21.1 are not in version 0.1.
[Known limits](limits.md) has the whole list and what to do instead.
