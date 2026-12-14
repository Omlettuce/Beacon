# Beacon for Visual Studio Code

Editor support for [Beacon](https://github.com/Omlettuce/Beacon), a small
language that builds Minecraft Java Edition datapacks. It applies to files
that end in `.bcon`, and to the `beacon.toml` of a project.

## What it does

- Shows mistakes while you type, with the messages `beaconmc build` gives. A
  misspelt name, a wrong type, a command Minecraft would refuse: each is
  underlined where it is, in `.bcon` files and in `beacon.toml`. The file
  does not have to be saved first.
- Jumps to where a name is declared. "Go to Definition", `F12` or
  `Ctrl`+click works on a function, a variable, a constant, a per-entity
  value, and on an `import`, which opens the file it names.
- Says what a name is when the pointer rests on it: its declaration, and
  the file and line that has it. On a function that is part of Beacon, such
  as `sin`, and on what every entity has, such as `@s.position`, it shows
  what the function takes and gives, or the type. With the Origins module
  switched on, which needs a Beacon newer than 0.3.0, it does the same for
  a power, a sub-power, an origin, a layer, a resource and a toggle, also
  where a `powers` line names one.
- Completes names: the variables and parameters that can be used at that
  place, what the file declares, the files of the project, what a file holds
  after `game.round.`, the functions that are part of Beacon, such as
  `floor` and `sin`, and the words of the language. After `@s.` it offers
  the per-entity values and what every entity has: `position`, `yaw`,
  `pitch`, `direction`, `scale` and `translation`. After the name of a
  `vec3` it offers `x`, `y` and `z`.
- Completes Minecraft commands on a line that starts with `/`: the commands
  and the words that can follow, as `players` after `scoreboard`; game
  modes, colours and other values that are one word from a list; selectors,
  and between their brackets tests such as `type=`; `~ ~ ~` where a position
  goes; and the functions of your project where a function is named. The
  list of commands is the one of the Minecraft version your project is
  built for, which is `target` in `beacon.toml`.

Those five need Beacon itself, see "What it needs" below. The rest is
colouring, which works on its own:

- Colours Beacon code: types, names, numbers, `if`/`else`, loops, functions,
  `on load` and `on tick`, per-entity values such as `@s.cooldown`.
- Colours the Minecraft text inside it: commands on lines that start with `/`,
  the headers of blocks such as `as @a at @s {`, and tests such as
  `if (entity @e[type=zombie])`. Selectors, coordinates, quoted text, numbers
  and names like `minecraft:speed` each get their own colour.
- Shows a `${...}` inside a command as code, not as part of the command.
  The same goes for one in the header of a block, in a test or in a
  selector.
- Colours a JSON file written with `json` as JSON, from its `{` to its `}`,
  and shows a `${...}` in it as code.
- Colours the lines of the Origins module: `power`, `origin` and `layer`
  blocks and their settings, such as `impact low` and
  `choosable in origins:origin`; the events of a power, such as
  `on key primary cooldown 40 when (sneaking)`; `resource` and `toggle`
  lines; the tests `power @s smoke` and `origin @s fox`; and the JSON of a
  sub-power or of an `origins add_velocity { ... }` line. None of those
  words is reserved, so they get these colours only where they start such a
  line or test, and are ordinary names everywhere else.
- Knows where a `#` starts a comment and where it does not. In
  `if (block ~ ~-1 ~ #minecraft:logs)` it is part of the test.
- Keeps a command that ends with a backslash going on the next line.
- `Ctrl+/` adds or removes a `#` comment. Brackets and quotes close
  themselves, and a line after `{` is indented.

## What it needs

The colours need nothing. For the rest the extension runs the command
`beaconmc lsp` in the background, so Beacon has to be installed, in
version 0.3.0 or newer:

```
pip install beaconmc
```

The extension looks for `beaconmc` on your `PATH`. When Beacon is installed
somewhere else, such as a virtual environment, put the full path of the
program in the setting `beacon.server.path`. When it is not found, or is too
old, a message says so, with a button that turns the language server off.
The colours work either way.

| Setting | What it does |
| --- | --- |
| `beacon.server.enabled` | Turn this off to keep only the colours. Nothing is run then. |
| `beacon.server.path` | The full path of the `beaconmc` program, such as `C:\Users\you\pack\.venv\Scripts\beaconmc.exe` or `/home/you/pack/.venv/bin/beaconmc`. Empty means the one on your `PATH`. |

After installing or updating Beacon, run "Beacon: Restart Language Server"
from the Command Palette, or reload the window.

A file under `src/` of a folder with a `beacon.toml` is checked with its
whole project, as a build would check it. Any other `.bcon` file is checked
on its own: it cannot reach other files, and no command of a mod is known
for it.

The extension has no settings for Minecraft itself. It reads `beacon.toml`
as the build does, also while that file is open and not saved: `target` is
the Minecraft version whose commands are checked and completed, and a
command named in `mod_commands` is let through and offered. Beacon has the
data of Minecraft 1.21.1 only so far, so that is the one version `target`
takes. A file outside a project is checked for 1.21.1.

In a folder you have not marked as trusted, a `beacon.server.path` in the
folder's own settings does not count. The extension never runs a program
because a folder says so. It also never looks for `beaconmc` in the folder
that is open, only in the folders of your `PATH`.

## What it does not do

- It does not complete what a command names: blocks, items, entities,
  objectives and tags. Beacon has no list of them. Nothing is offered after
  the command of a mod, or inside NBT and JSON text. It does not explain a
  command either. A command is checked as `beaconmc build` checks it, which
  is not everything:
  [the limits page](https://github.com/Omlettuce/Beacon/blob/main/docs/limits.md)
  says what is left out.
- It does not rename a name everywhere, list where a name is used, or
  format a file.
- The colours do not know Minecraft's commands. A misspelt command is
  coloured like a correct one, and underlined as a mistake when Beacon is
  installed.
- It needs Visual Studio Code 1.91 or newer, on a computer. In a browser, as
  on vscode.dev, no program can be run, so at most the colours work there.
  That has not been tried.

## Installing it

In Visual Studio Code, open the Extensions view, search for "Beacon Datapack
Language" and install the one published by Omlettuce. Or from a terminal:

```
code --install-extension Omlettuce.beacon-language
```

To build the package yourself instead, [Node.js](https://nodejs.org/) 20 or
newer is needed:

```
cd editors/vscode
npm install
npm run package
code --install-extension beacon-language-0.4.0.vsix
```

The last step can also be done inside Visual Studio Code: open the Extensions
view, choose "Install from VSIX..." from its `...` menu, and pick the file.

## Working on it

| File | What it is |
| --- | --- |
| `package.json` | Tells Visual Studio Code about the language, its grammar, the settings and the command. |
| `language-configuration.json` | Comments, brackets and indenting. |
| `syntaxes/beacon.tmLanguage.json` | The grammar: the rules that give each piece of text its colour. |
| `extension.js` | What runs when a Beacon file is opened. It starts the language server. |
| `lib/program.js` | Finds the `beaconmc` program and asks it whether it has a language server. |
| `lib/client.js` | Starts and stops the server, and holds the messages for when it cannot. |
| `web.js` | What runs in a browser: nothing. |
| `tests/*.bcon` | Beacon source with the colour each piece must get written under it. |
| `tests/*.test.js` | Tests of `lib/`, with stand-ins for Visual Studio Code. |

The extension is plain JavaScript with no build step. The language server
itself is not here: it is part of Beacon, in `src/beaconmc/lsp.py` and
`src/beaconmc/server.py`, and has its tests there. The extension talks to it
through Microsoft's `vscode-languageclient` library, which is the one thing
`npm install` adds to the package.

`npm test` runs the tests. In a grammar test, a line that starts with `#` and
then has `^` marks or a `<---` arrow says which scope the text above it must
have:

```
    /say hello #not-a-comment
#    ^^^ support.function.command.beacon
#              ^^^^^^^^^^^^^^ meta.command.beacon - comment.line.number-sign.beacon
```

A scope after ` - ` must not be there. The tests are run by
[vscode-tmgrammar-test](https://github.com/PanAeon/vscode-tmgrammar-test).

The grammar reads one line at a time, as Beacon itself does: every statement
fits on one line, apart from a command that ends with a backslash and a JSON
file, which runs to its closing `}`. When a word is added to the language, add
it to the grammar too. `tests/test_vscode.py` in the main project fails if a
reserved word is missing from it.

To try a change, open this folder in Visual Studio Code and press `F5`. A
second window opens with the extension loaded. "Developer: Inspect Editor
Tokens and Scopes" in that window shows the scope under the cursor. What the
language server logs is in the Output panel, under "Beacon".

The tests do not start Visual Studio Code. After a change to `extension.js`
or `lib/`, open a Beacon project in that second window and see that a
mistake is underlined.
