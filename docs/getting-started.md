# Getting started

This page goes from nothing to a datapack running in your world, and then
changes it. It takes about ten minutes.

## What you need

- **Minecraft Java Edition 1.21.1**, and a world where you can use commands.
  Beacon can also build for 1.20.1, with less of the language: see `target`
  in [commands and settings](commands.md#beacontoml).
- **Python 3.12 or newer.** `python --version` shows which one you have.
  Beacon is a Python program, but you do not write any Python to use it.

## Install Beacon

```
pip install beaconmc
```

`beaconmc --version` prints the version when the install worked.

## Start a project

```
beaconmc init first_pack
```

makes a folder called `first_pack` and says what it put there:

```
Started the project `first_pack` in first_pack.
  wrote beacon.toml
  wrote src/main.bcon
  wrote .gitignore
Build it with `beaconmc build first_pack`.
```

| File | What it is |
|---|---|
| `beacon.toml` | The settings of the project. `namespace` is the first part of every function name in the pack, and `target` is the Minecraft version it is built for. |
| `src/main.bcon` | Your program. Every `.bcon` file under `src/` is built. |
| `.gitignore` | Keeps the built pack out of git, if you use git. |

<!-- namespace: first_pack -->

`src/main.bcon` starts like this:

```bcon
# The first source file of the project.
# `beaconmc build` turns every .bcon file under src/ into a datapack.

on load {
    /tellraw @a {"text":"first_pack loaded","color":"gold"}
}

# Run this in the game with:  /function first_pack:main/hello
void hello() {
    /say Hello from Beacon
}
```

A line that starts with `/` is a Minecraft command, written as you would type
it in chat. The rest is Beacon: `on load` holds what runs when the pack loads,
and `void hello()` is a function.

## Build it

```
beaconmc build first_pack
```

```
Built `first_pack` into first_pack/build: 4 files (4 written, 0 unchanged).
```

The datapack is now in `first_pack/build`:

```
build/
  pack.mcmeta
  data/
    first_pack/function/main/hello.mcfunction
    first_pack/function/_beacon/main/load-0.mcfunction
    minecraft/tags/function/load.json
```

The function `hello` in `src/main.bcon` became
`data/first_pack/function/main/hello.mcfunction`, which Minecraft knows as
`first_pack:main/hello`:

```mcfunction
# src/main.bcon:9  void hello()
say Hello from Beacon
```

Everything Beacon had to make up a name for is under `_beacon/`. The comment
on the first line of each function says which line of your source it came
from.

## Put it in a world

A world reads its datapacks from the `datapacks` folder inside its save
folder. With the standard launcher the saves are in:

| System | Folder |
|---|---|
| Windows | `%APPDATA%\.minecraft\saves\<world>\datapacks` |
| macOS | `~/Library/Application Support/minecraft/saves/<world>/datapacks` |
| Linux | `~/.minecraft/saves/<world>/datapacks` |

You can copy the `build` folder there by hand after each build. It is easier
to let Beacon write there directly. Open `beacon.toml` and change `output` to
a folder of its own inside `datapacks`:

```toml
output = "C:/Users/you/AppData/Roaming/.minecraft/saves/My World/datapacks/first_pack"
```

Write the path with forward slashes, also on Windows. Then build again.

Beacon is careful with that folder. A build only replaces and removes files
that an earlier build wrote there. If a file it needs to write is already
there and Beacon did not write it, the build stops and changes nothing, so a
path that points at someone else's datapack by mistake does no harm.

In the game:

1. Run `/reload`. Gold text says `first_pack loaded`.
2. Run `/function first_pack:main/hello`. The chat shows
   `Hello from Beacon` with your name in front.

Minecraft does not notice changed files by itself. Run `/reload` after every
build.

## Change the program

Replace the content of `src/main.bcon` with this:

```bcon
# The first source file of the project.
# `beaconmc build` turns every .bcon file under src/ into a datapack.

int ticks = 0

on load {
    /tellraw @a {"text":"first_pack loaded","color":"gold"}
}

on tick {
    ticks += 1
}

# Run this in the game with:  /function first_pack:main/hello
void hello() {
    int seconds = ticks / 20
    if (seconds < 60) {
        /tellraw @s "Loaded ${seconds} seconds ago"
    } else {
        /tellraw @s "Loaded ${seconds / 60} minutes ago"
    }
}
```

What is new:

- `int ticks = 0` is a variable. It is set back to 0 every time the pack
  loads.
- `on tick` runs twenty times a second, so `ticks` counts game ticks.
- `int seconds = ticks / 20` is a variable that only exists inside `hello`.
- `if` and `else` choose between two commands.
- `${seconds}` puts the value of `seconds` into the command. It can hold a
  calculation too, as `${seconds / 60}` does.

Build, run `/reload`, wait a little, and run
`/function first_pack:main/hello` again.

This is what you would otherwise have written by hand. The function `hello`
is now:

```mcfunction
# src/main.bcon:15  void hello()
scoreboard players operation #main:hello.seconds first_pack.vars = #main:ticks first_pack.vars
scoreboard players operation #main:hello.seconds first_pack.vars /= #20 first_pack.vars
execute store success score #main:hello.if-0 first_pack.vars if score #main:hello.seconds first_pack.vars matches ..59
execute if score #main:hello.if-0 first_pack.vars matches 1 run function first_pack:_beacon/main/hello/if-0
execute if score #main:hello.if-0 first_pack.vars matches 0 run function first_pack:_beacon/main/hello/else-0
```

The two branches, the two commands with a value in them, and a setup function
that creates the scoreboard objective are separate files under `_beacon/`.
[What the built datapack looks like](output.md) explains every name in there.

## Build while you work

```
beaconmc watch first_pack
```

builds once and then stays running. Each time you save a file of the project
it builds again. Here the text of one message was changed and saved:

```
Built `first_pack` into first_pack/build: 11 files (0 written, 11 unchanged).
Watching beacon.toml, src/ and data/ for changes. Press Ctrl+C to stop.

Changed: src/main.bcon
Built `first_pack` into first_pack/build: 11 files (1 written, 10 unchanged).
```

You still run `/reload` in the game after each build. `Ctrl+C` stops it.

## When something is wrong

Say the `if` line names a variable that does not exist:

```bcon error
# The first source file of the project.
# `beaconmc build` turns every .bcon file under src/ into a datapack.

int ticks = 0

on load {
    /tellraw @a {"text":"first_pack loaded","color":"gold"}
}

on tick {
    ticks += 1
}

# Run this in the game with:  /function first_pack:main/hello
void hello() {
    int seconds = ticks / 20
    if (second < 60) {
        /tellraw @s "Loaded ${seconds} seconds ago"
    } else {
        /tellraw @s "Loaded ${seconds / 60} minutes ago"
    }
}
```

The build stops and says where and why:

```messages
src/main.bcon:17:9: error: there is no variable called `second` here
   17 |     if (second < 60) {
      |         ^^^^^^
  hint: Did you mean `seconds`?

Build failed: 1 error.
```

- `src/main.bcon:17:9` is the file, the line and the column.
- Under the source line, `^` marks the part the message is about.
- The hint, when there is one, says what to do.

One build reports every mistake it can find, not only the first. When there
is an error nothing is written, so the pack from the last good build stays as
it was. `beaconmc watch` keeps running and builds again when you save.

The Minecraft commands on `/` lines are checked too, against the list of
commands of the Minecraft version the pack is for, 1.21.1 unless `target`
says otherwise. A misspelt command, a word in the wrong place
or a number that is too large stops the build like any other mistake. The
check does not reach everything: whether an item or a function you name
exists, and what is inside JSON text, is still Minecraft's to report when
the pack loads. For those, look in the game's log, `logs/latest.log`, for
the function it could not load.

A command that a mod adds is not on Minecraft's list. Name it in
`beacon.toml`, as in `mod_commands = ["scale"]`, and the build lets it
through. For the Origins mod, Beacon has a module that knows its commands
and checks its powers: see [The Origins module](origins.md).

## In the editor

There is an extension for Visual Studio Code. It colours `.bcon` files, and
with Beacon installed it shows mistakes while you type, jumps to where a
name is declared and completes names and Minecraft commands.
[Its page](../editors/vscode/README.md) says how to install it.

## Where next

- [The language guide](guide.md) goes through the language one part at a
  time.
- [Commands and settings](commands.md) covers `beaconmc`, `beacon.toml` and
  the folders of a project.
- [Known limits](limits.md) lists what Beacon cannot do yet.
- [The example projects](../examples/README.md) are whole programs to read
  and build.
