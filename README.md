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

**Status.** Version 0.1, the first release, is being prepared. It builds
packs for Minecraft Java Edition 1.21.1. It is not on PyPI yet.

## What is in version 0.1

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

## Install

Python 3.12 or newer is needed.

```
pip install beaconmc
```

> Version 0.1 is not on PyPI yet, so the command above does not find it.
> Until it is published, install it from a copy of the repository:
>
> ```
> git clone https://github.com/WHYBRUHHH/Beacon.git
> pip install ./Beacon
> ```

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

[Getting started](https://github.com/WHYBRUHHH/Beacon/blob/main/docs/getting-started.md)
goes through this step by step, including how to build straight into a
world.

## Documentation

- [Getting started](https://github.com/WHYBRUHHH/Beacon/blob/main/docs/getting-started.md):
  from nothing to a pack running in your world
- [The language guide](https://github.com/WHYBRUHHH/Beacon/blob/main/docs/guide.md):
  the language one part at a time, with the commands each part builds
- [Commands and settings](https://github.com/WHYBRUHHH/Beacon/blob/main/docs/commands.md):
  `beaconmc`, `beacon.toml`, the folders of a project
- [Known limits](https://github.com/WHYBRUHHH/Beacon/blob/main/docs/limits.md):
  what version 0.1 cannot do
- [Language reference](https://github.com/WHYBRUHHH/Beacon/blob/main/docs/language.md)
  and [what the built datapack looks like](https://github.com/WHYBRUHHH/Beacon/blob/main/docs/output.md):
  the exact rules
- [Example projects](https://github.com/WHYBRUHHH/Beacon/blob/main/examples/README.md):
  whole programs to read and build
- [Changelog](https://github.com/WHYBRUHHH/Beacon/blob/main/CHANGELOG.md)

There is an extension for Visual Studio Code that colours `.bcon` files, in
[editors/vscode](https://github.com/WHYBRUHHH/Beacon/blob/main/editors/vscode/README.md).

## Limits, in short

- Minecraft Java Edition 1.21.1 only.
- `int` and `bool` only: no decimal numbers and no text values.
- A function cannot call itself.
- Beacon does not check the Minecraft commands you write. Minecraft reports
  a mistake in one when the pack loads.

## Helping

Bug reports and ideas are welcome as
[issues](https://github.com/WHYBRUHHH/Beacon/issues). Pull requests open
after version 0.1 is published.
[CONTRIBUTING.md](https://github.com/WHYBRUHHH/Beacon/blob/main/CONTRIBUTING.md)
says what helps most, and how to set up the project to work on the compiler
itself. The plan and the task list are in
[PLAN.md](https://github.com/WHYBRUHHH/Beacon/blob/main/PLAN.md) and
[TASKS.md](https://github.com/WHYBRUHHH/Beacon/blob/main/TASKS.md).

## Licence

MIT. See [LICENSE](https://github.com/WHYBRUHHH/Beacon/blob/main/LICENSE).
