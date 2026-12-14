# Commands and settings

This page covers the `beaconmc` command, the `beacon.toml` file, the folders
of a project, and where each thing you write ends up in the datapack.

## The `beaconmc` command

| Command | What it does |
|---|---|
| `beaconmc init [path]` | Starts a project. |
| `beaconmc build [path]` | Builds a project into a datapack. |
| `beaconmc watch [path]` | Builds, then builds again each time a file changes. |
| `beaconmc lsp` | Starts the language server. An editor runs this, not you. |
| `beaconmc --version` | Prints the version. |
| `beaconmc --help` | Lists the commands. `beaconmc build --help` and so on explain one. |

`path` is the folder of the project. Without it, the command works on the
folder you are in.

### `beaconmc init`

```
beaconmc init my_pack
beaconmc init my_pack --namespace arena
beaconmc init my_pack --module origins
```

writes three files into the folder, making the folder if it is not there:

| File | Content |
|---|---|
| `beacon.toml` | The settings, with a comment on each. |
| `src/main.bcon` | A first program: one `on load` block and one function. |
| `.gitignore` | Names `build/`, so the built pack stays out of git. |

- The namespace is made from the name of the folder: `My Pack` gives
  `my_pack`. `--namespace` gives another.
- A file that is already there is never changed. `init` says which files it
  wrote and which it kept.
- A folder that already has `.bcon` files under `src/` gets no
  `src/main.bcon`.
- A folder that already has a `beacon.toml` is a project already, and `init`
  refuses.
- `--module origins` switches on the [Origins module](origins.md). The
  first program is then a power and an origin, and a fourth file,
  `data/origins/origin_layers/origin.json`, puts the origin on the screen
  where a player chooses one.

### `beaconmc build`

```
beaconmc build
beaconmc build my_pack
```

reads `beacon.toml`, every `.bcon` file under `src/` and the `data/` folder,
and writes the datapack into the output folder. On the way it reads every
Minecraft command in the source against the list of commands of the
Minecraft version the pack is built for, and reports one the game would
refuse. It ends with one line:

```
Built `my_pack` into build: 11 files (2 written, 9 unchanged).
```

When the source has a mistake, the build reports it and writes nothing. The
pack from the last good build stays as it was.

The version the pack is built for is [`target` in `beacon.toml`](#beacontoml).
`--target` builds for another one this once, whatever the file says:

```
beaconmc build my_pack --target 1.20.1
```

Beacon can build for Minecraft 1.21.1 and 1.20.1. A version it has no data
for is refused, with the versions it has.

### `beaconmc watch`

```
beaconmc watch my_pack
```

builds once, then looks at `beacon.toml`, `src/` and `data/` a few times a
second and builds again when a file was changed, added or removed. A build
that fails does not stop it. `Ctrl+C` does. It takes `--target` as `build`
does.

Minecraft does not reload by itself: run `/reload` in the game after a
build.

### `beaconmc lsp`

This is not a command to type. An editor runs it and talks to it, to show
mistakes while a file is typed, to jump to where a name is declared, to say
what a name is, and to complete names and Minecraft commands. It speaks the
Language Server Protocol over standard input and output, and it writes
nothing to disk.

The extension for Visual Studio Code starts it by itself:
[its page](../editors/vscode/README.md) says what it needs. Another editor
that has a Language Server Protocol client can be told to run `beaconmc lsp`
for `.bcon` files. Only Visual Studio Code has been tried.

What it reports is what `beaconmc build` reports, for the text as it is in
the editor, saved or not. A file under `src/` of a folder with a
`beacon.toml` is checked with its whole project. Any other `.bcon` file is
checked on its own: it cannot reach other files, and no command of a mod is
known for it.

It reads `beacon.toml` as the build does, also while that file is open and
not saved. So a project is checked for the Minecraft version its `target`
names, and the commands in `mod_commands` are let through. A file on its own
is checked for Minecraft 1.21.1.

On a line that starts with `/` it completes the command itself, from the
list of commands of that version:

- the commands, with the ones `mod_commands` names among them, and the
  words that can follow, such as `objectives` and `players` after
  `scoreboard`. After `run` it starts again with the commands;
- values that are one word from a fixed list: game modes, colours, `true`
  and `false`, the operations of `scoreboard players operation`;
- the selectors where an entity is named, and between the brackets of one
  its tests, such as `type=`, with the words for `sort=` and `gamemode=`;
- `~ ~ ~` and `^ ^ ^` where a position goes;
- the functions of the project where a function is named, as in
  `/schedule function my_pack:main/hello 5s`.

It does not complete what Beacon has no list of: blocks, items, entities,
objectives, tags and anything else the game looks up by name. Nothing is
offered after the command of a mod, or inside NBT and JSON text. Inside a
`${...}` it completes Beacon's own names.

### Messages

```
src/main.bcon:17:9: error: there is no variable called `second` here
   17 |     if (second < 60) {
      |         ^^^^^^
  hint: Did you mean `seconds`?
```

Every message starts with the file, the line and the column, then shows the
source line with `^` under the part it is about. Most end with a hint that
says what to do. Paths are written from the project folder.

- An **error** stops the build. One build reports every error it can find in
  `beacon.toml` and the source files.
- A **warning** does not stop the build. There are six: a project without
  source files, a line that can never run because it follows a `return`,
  `break` or `continue`, Minecraft's own `$(name)` in a command, a header, a
  test, a selector or a move, a `#` that stands alone in the header of a
  block, an `import` that changes nothing, and a `json` file in a folder
  that Minecraft 1.21 renamed.

### Exit codes

For scripts that run `beaconmc`:

| Code | Meaning |
|---|---|
| 0 | The pack was built, `init` finished, or `watch` was stopped. |
| 1 | The build failed. |
| 2 | The command was used wrongly, the folder has no `beacon.toml`, or `init` refused. |

`beaconmc lsp` ends with 0 when the editor shut it down in order, and with 1
when the editor went away without doing so.

## The folders of a project

```
my_pack/
  beacon.toml     the settings
  src/            Beacon source files (.bcon)
  data/           optional: datapack files written by hand, copied as they are
  build/          the datapack, made by beaconmc build
```

## `beacon.toml`

```toml
namespace = "my_pack"
description = "My first pack"
output = "build"
target = "1.21.1"
```

| Setting | Needed | What it is |
|---|---|---|
| `namespace` | yes | The first part of every function name: `my_pack:main/hello`. It uses `a-z`, `0-9` and `_`, and starts with a letter. `minecraft` is refused. |
| `description` | no | The text Minecraft shows for the pack. Empty when left out. |
| `output` | no | The folder the datapack is written to. `build` when left out. |
| `target` | no | The Minecraft version the pack is built for. `1.21.1` when left out. |
| `mod_commands` | no | The commands that mods add, which the build lets through without reading them. None when left out. |
| `modules` | no | The modules of Beacon the project uses. There is one so far, `origins`. None when left out. |
| `[origins]` | no | A table of settings for the Origins module. Its one setting, `version`, is the build of Origins the pack is for. |

The first four are text in quotes, and `mod_commands` and `modules` are
lists. A setting Beacon does not know is an error, so a misspelt name does
not go unnoticed.

**`output`** is a path from the project folder, or a full path. To build
straight into a world, point it at a folder of its own inside the world's
`datapacks` folder:

```toml
output = "C:/Users/you/AppData/Roaming/.minecraft/saves/My World/datapacks/my_pack"
```

Write the path with forward slashes, also on Windows. The output folder
cannot be the project folder, a folder around it, or a folder inside `src/`
or `data/`.

**`target`** is the Minecraft version the pack is for, written in full and
in quotes: `"1.21.1"`, not `1.21`. It decides the pack format in
`pack.mcmeta`, the names of the folders in the pack, the list of commands
that the build and the editor read a command against, and how some parts of
the language are written as commands. There is no `pack.mcmeta` to write by
hand: the build makes it from this setting and `description`.

Beacon has the data of two versions so far:

| `target` | Pack format | Folders | What it cannot build |
|---|---|---|---|
| `"1.21.1"` | 48 | `function`, `tags/function`, `predicate` and so on | |
| `"1.20.1"` | 15 | `functions`, `tags/functions`, `predicates` and so on | A value from the game in `${...}`, except in the text of `tellraw`, `title` and `bossbar`; and `random(low, high)` |

A project that leaves the line out gets 1.21.1. `beaconmc init` writes the
line, so that a project keeps the version it was written for when Beacon
learns others. Minecraft 1.21 has the same pack format as 1.21.1, which is
48, and 1.20 the same as 1.20.1, which is 15.

For 1.20.1 the source stays the same: a `json` declaration names its folder
as 1.21 does, `json predicate ...`, and the build writes it into the folder
1.20.1 reads, `predicates`. What 1.20.1 lacks is in
[the limits](limits.md#minecraft), and how a pack for it differs in
[what the built datapack looks like](output.md#8-minecraft-1201).

**`mod_commands`** is for packs that run on a modded game. The build knows
the commands of Minecraft 1.21.1 and stops at any other, because Minecraft
would not load the function. A mod's commands are named here by their first
word, without the slash:

```toml
mod_commands = ["scale"]
```

With that line, `/scale set pehkui:base 2 @s` and
`/execute as @a run scale set pehkui:base 2 @s` build. Beacon does not know
what follows the word `scale`, so it writes the rest of such a command into
the pack as it stands. The message for a command the build does not know
shows the line to add.

**`modules`** switches on parts of Beacon for a mod. The commands of
Origins, `/power`, `/origin` and `/resource`, need no line in
`mod_commands`: `modules = ["origins"]` lets them through, and checks the
powers and origins of the pack too. [The Origins module](origins.md) says
what it does, and what goes in `[origins]`.

## `src/`

Every file under `src/` that ends in `.bcon` is built. A file's place is its
name:

| File | In Beacon code | In the game |
|---|---|---|
| `src/main.bcon` | `main` | `my_pack:main/...` |
| `src/game/round.bcon` | `game.round` | `my_pack:game/round/...` |

- File and folder names use `a-z`, `0-9` and `_`, start with a letter, and
  cannot be a word the language uses, such as `data` or `items`.
- A file and a folder with the same name cannot sit side by side
  (`src/game.bcon` next to `src/game/`).
- Source files are UTF-8.

## `data/`

A `data/` folder in the project is an ordinary datapack `data` folder. It is
copied into the pack byte for byte, so advancements, predicates, loot tables,
tags and hand-written functions go there.

```
my_pack/
  data/
    my_pack/function/by_hand/setup.mcfunction
    my_pack/predicate/is_sneaking.json
    minecraft/tags/function/tick.json
```

- A hand-written file that has the same name as a file Beacon builds is an
  error. So is a hand-written function under `function/_beacon/`, which is
  where Beacon keeps the functions it names itself.
- The function tags `load` and `tick` are the exception: yours are joined
  with Beacon's. On load, Beacon's setup function runs first, then your
  entries, then the `on load` blocks. On tick, your entries run first, then
  the `on tick` blocks.
- A JSON file can also be written in a source file, with `json`, where it
  can use constants: `json predicate is_sneaking { ... }` in `src/main.bcon`
  is built as `data/my_pack/predicate/main/is_sneaking.json`.
  [Section 17 of the guide](guide.md#17-json-files) shows how. A file for
  another namespace, such as the tag above, still goes in `data/`.

## The output folder

Beside `pack.mcmeta`, a build writes `.beacon-manifest.json`, the list of the
files it wrote. Minecraft ignores it. With it, Beacon keeps to its own files:

- The next build removes the files on the list that it no longer makes. That
  is how the file of a function you renamed goes away.
- A file that is not on the list is never changed or removed. A pack icon or
  a note can live in the output folder.
- When a file the build needs to write is already there, is not on the list
  and has other content, the build stops and writes nothing. An `output` that
  points at someone else's datapack by mistake does no harm.
- A file whose content is the same as before is not written again.

## Where things end up

<!-- namespace: arena -->

This project has two source files:

```bcon
# src/main.bcon
int round = 0
entity int lives

on load {
    /say Arena loaded
}

void begin() {
    round += 1
    @a.lives = 3
    game.spawn.zombies(round)
    /title @a title "Round ${round}"
}
```

```bcon
# src/game/spawn.bcon
void zombies(int count) {
    for (int i = 0; i < count; i += 1) {
        /summon minecraft:zombie ~ ~ ~
    }
}
```

With the namespace `arena`, the pack it builds has these files:

```files
pack.mcmeta
data/minecraft/tags/function/load.json
data/arena/function/main/begin.mcfunction
data/arena/function/game/spawn/zombies.mcfunction
data/arena/function/_beacon/setup.mcfunction
data/arena/function/_beacon/main/load-0.mcfunction
data/arena/function/_beacon/main/begin/macro-0.mcfunction
data/arena/function/_beacon/game/spawn/zombies/for-0.mcfunction
```

| In the source | In the pack |
|---|---|
| The function `begin` in `src/main.bcon` | The function `arena:main/begin`. The name of a function you wrote never changes between builds. |
| The function `zombies` in `src/game/spawn.bcon` | `arena:game/spawn/zombies` |
| The `on load` block | `arena:_beacon/main/load-0`, listed in the `load` function tag. An `on tick` block is `tick-0`, in the `tick` tag. |
| The `for` loop inside `zombies` | `arena:_beacon/game/spawn/zombies/for-0`. A block inside a function gets a function under `_beacon/`, named after the file, the function and the kind of block. A block that is one command gets none: the command stays on the line that runs it. |
| The command with `${round}` in it | `arena:_beacon/main/begin/macro-0`, a one-line macro function. The value reaches it through the storage `arena:_beacon`. |
| The variable `round` | A score in the objective `arena.vars`, held by `#main:round`. |
| The parameter `count` and the loop variable `i` | Scores in `arena.vars`, held by `#game.spawn:zombies.count` and `#game.spawn:zombies.i`. |
| The per-entity value `lives` | An objective of its own, `arena.main.lives`. The entity holds the score. |
| Starting values and objectives | `arena:_beacon/setup`, which is first in the `load` tag. |

`begin` shows most of it at once:

```mcfunction
# src/main.bcon:9  void begin()
scoreboard players add #main:round arena.vars 1
scoreboard players set @a arena.main.lives 3
scoreboard players operation #game.spawn:zombies.count arena.vars = #main:round arena.vars
function arena:game/spawn/zombies
execute store result storage arena:_beacon macro.v0 int 1 run scoreboard players get #main:round arena.vars
function arena:_beacon/main/begin/macro-0 with storage arena:_beacon macro
```

Each generated function starts with a comment that names the source line it
was made from. Everything Beacon names itself has a hyphen in it or sits
under `_beacon/`, and neither is possible in a name you write, so the two
never clash.

- `pack.mcmeta` holds the pack format of the target, 48 for Minecraft
  1.21.1, and the description from `beacon.toml`.
- Beacon never removes a scoreboard objective. One that is no longer used
  stays in worlds where it was made, until you remove it with
  `/scoreboard objectives remove`.

[What the built datapack looks like](output.md) has every rule: all the kinds
of generated function, all the score holders, and how each part of the
language is written as commands.
