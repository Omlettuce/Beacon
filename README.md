# Beacon

Beacon is a small programming language for Minecraft Java Edition datapacks.
You write variables, `if` and `else`, loops and functions, and `beaconmc`, its
compiler, turns them into the `.mcfunction` files and tags you would
otherwise write by hand. A line that starts with `/` is still a plain
Minecraft command.

<!-- namespace: hello -->

```bcon
entity int cooldown

on load {
    /tellraw @a {"text":"Hello from Beacon","color":"gold"}
}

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
```

That is a whole program. Built with the namespace `hello`, it is a datapack
in which `/function hello:main/dash` gives a player a burst of speed, and
then says how long they have to wait for the next one. The scoreboard
objective, the function tags, the function for each branch and the macro
that puts the number into the message are written for you. This is the
function `dash`:

```mcfunction
# src/main.bcon:15  void dash()
execute store success score #main:dash.if-0 hello.vars if score @s hello.main.cooldown matches 1..
execute if score #main:dash.if-0 hello.vars matches 1 run function hello:_beacon/main/dash/if-0
execute if score #main:dash.if-0 hello.vars matches 0 run function hello:_beacon/main/dash/else-0
```

**Status.** Version 0.3 is the current release. It builds packs for Minecraft
Java Edition 1.21.1. The next version also builds packs for 1.20.1, with less
of the language.

## What is in the language

- `int` and `bool` variables, kept in scores, with ordinary sums and
  comparisons
- `if`, `else if` and `else`, where a Minecraft test such as
  `if (entity @e[type=zombie,distance=..5])` is a condition like any other
- `while` and `for` loops that run in the game, with `break` and `continue`
- functions with parameters and results, in as many files as you like
- blocks that run as and at entities: `as @a at @s { ... }`
- a value for each entity: `entity int cooldown`, used as `@s.cooldown`
- `${...}` to put a value into any command
- a normal `data/` folder next to the source for everything written by hand
- a built pack you can read: your function names are kept, and every
  generated function says which source line it came from
- error messages that name the file, line and column, and say what to do

## Worked out while the pack is built

These are new in version 0.2.

- constants: `const int SEGMENTS = 6`, and text such as
  `const string TAG = "tail"`
- `const for`, which writes its block into the pack once for each step, and
  `const if`, which keeps a block or leaves it out
- `${...}` in the header of a block, in a test, in a selector and in the
  move of a loop, as well as in a command
- `import game.players`, for shorter names in a project with folders
- JSON files such as predicates and tags, declared with `json` next to the
  code that uses them

What a constant decides costs nothing in the game. This loop is gone from
the pack, and its two copies are left:

```bcon
const int SEGMENTS = 3
const string TAG = "tail"

void follow() {
    const for (int i = 1; i < SEGMENTS; i += 1) {
        as @e[tag=${TAG}_${i},limit=1] at @s facing entity @e[tag=${TAG}_${i - 1},limit=1] feet {
            /tp @s ^ ^ ^0.1 ~ ~
        }
    }
}
```

```mcfunction
# src/main.bcon:4  void follow()
execute as @e[tag=tail_1,limit=1] at @s facing entity @e[tag=tail_0,limit=1] feet run tp @s ^ ^ ^0.1 ~ ~
execute as @e[tag=tail_2,limit=1] at @s facing entity @e[tag=tail_1,limit=1] feet run tp @s ^ ^ ^0.1 ~ ~
```

## Maths for animation

These are new in version 0.3.

- numbers with decimal places: `float speed = 0.25`, with three places
- `abs`, `min`, `max`, `clamp`, `lerp`, `sqrt`, `sin`, `cos` and `atan2`,
  with angles in degrees, as Minecraft's own
- vectors: `vec3 v = vec3(0.0, 1.5, -0.4)`, with `+`, `-`, `*`, `/`, `dot`,
  `cross`, `length` and `normalize`
- where an entity is and how it is turned, read and set like a value of
  your own: `@s.position += velocity`, `@s.yaw += 5`,
  `@s.direction = target - @s.position`
- the size and the offset of a display entity: `@s.scale` and
  `@s.translation`

This moves a block display a little way towards the nearest player every
tick, and turns it to face them:

```bcon
on tick {
    as @e[type=minecraft:block_display,tag=follower] at @s {
        vec3 way = @p.position + vec3(0.0, 1.5, 0.0) - @s.position
        if (length(way) > 1.0) {
            @s.position += normalize(way) * 0.2
        }
        @s.direction = way
    }
}
```

Also new in version 0.3:

- a value for each entity that follows a piece of the entity's data, read
  again every tick: `entity float hp tracks data Health for @a`
- every Minecraft command you write is checked against the commands of
  Minecraft 1.21.1 while the pack is built
- `target` in `beacon.toml` names the Minecraft version
- `beaconmc lsp` is a language server for editors

## Install

Python 3.12 or newer is needed.

```
pip install beaconmc
```

## A first project

```
beaconmc init my_pack
beaconmc build my_pack
```

The first command makes a folder `my_pack` with a `beacon.toml`, which holds
the settings, and a first program in `src/main.bcon`. The second builds it
into `my_pack/build`, which is a datapack: copy it into the `datapacks`
folder of a world, run `/reload`, and then `/function my_pack:main/hello`.

| Command | What it does |
|---|---|
| `beaconmc init` | starts a project: a `beacon.toml`, a first source file and a `.gitignore` |
| `beaconmc build` | builds the project into a datapack |
| `beaconmc watch` | builds, then builds again each time a file of the project changes |

[Getting started](https://github.com/Omlettuce/Beacon/blob/main/docs/getting-started.md)
goes through this step by step, including how to build straight into a
world.

## Documentation

- [Getting started](https://github.com/Omlettuce/Beacon/blob/main/docs/getting-started.md):
  from nothing to a pack running in your world
- [The language guide](https://github.com/Omlettuce/Beacon/blob/main/docs/guide.md):
  the language one part at a time, with the commands each part builds
- [Commands and settings](https://github.com/Omlettuce/Beacon/blob/main/docs/commands.md):
  `beaconmc`, `beacon.toml`, the folders of a project
- [The Origins module](https://github.com/Omlettuce/Beacon/blob/main/docs/origins.md):
  powers, origins and layers checked the way the Origins mod reads them
- [Known limits](https://github.com/Omlettuce/Beacon/blob/main/docs/limits.md):
  what Beacon cannot do yet
- [Language reference](https://github.com/Omlettuce/Beacon/blob/main/docs/language.md)
  and [what the built datapack looks like](https://github.com/Omlettuce/Beacon/blob/main/docs/output.md):
  the exact rules
- [Example projects](https://github.com/Omlettuce/Beacon/blob/main/examples/README.md):
  whole programs to read and build
- [Changelog](https://github.com/Omlettuce/Beacon/blob/main/CHANGELOG.md)

There is an extension for Visual Studio Code, in
[editors/vscode](https://github.com/Omlettuce/Beacon/blob/main/editors/vscode/README.md).
It colours `.bcon` files, shows mistakes while you type, jumps to where a
name is declared and completes names and Minecraft commands.

## Limits, in short

- Minecraft Java Edition 1.21.1 only. The next version adds 1.20.1, which
  can insert a value from the game with `${...}` only into the text of
  `tellraw`, `title` and `bossbar`.
- Values in the game are `int`, `float`, `bool` and `vec3` only. A `float`
  has three decimal places, a `vec3` is three of them, and text is fixed
  when the pack is built.
- A function cannot call itself.
- Beacon checks the Minecraft commands you write against the list of
  commands of the version it builds for, but not every part of them: JSON text and the names of
  items, blocks and functions are left to Minecraft, which reports a mistake
  in one when the pack loads.

## Helping

Bug reports and ideas are welcome as
[issues](https://github.com/Omlettuce/Beacon/issues), and so are pull
requests. For a change to the language itself, open an issue first.
[CONTRIBUTING.md](https://github.com/Omlettuce/Beacon/blob/main/CONTRIBUTING.md)
says what helps most, and how to set up the project to work on the compiler
itself. The plan and the task list are in
[PLAN.md](https://github.com/Omlettuce/Beacon/blob/main/PLAN.md) and
[TASKS.md](https://github.com/Omlettuce/Beacon/blob/main/TASKS.md).

## Licence

MIT. See [LICENSE](https://github.com/Omlettuce/Beacon/blob/main/LICENSE).
