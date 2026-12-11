# Beacon for Visual Studio Code

Syntax highlighting for [Beacon](https://github.com/Omlettuce/Beacon), a small
language that builds Minecraft Java Edition datapacks. It applies to files
that end in `.bcon`.

## What it does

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
- Knows where a `#` starts a comment and where it does not. In
  `if (block ~ ~-1 ~ #minecraft:logs)` it is part of the test.
- Keeps a command that ends with a backslash going on the next line.
- `Ctrl+/` adds or removes a `#` comment. Brackets and quotes close
  themselves, and a line after `{` is indented.

## What it does not do

- It only colours. It does not find mistakes, complete names or jump to a
  function. `beaconmc build` reports mistakes.
- It does not know Minecraft's commands. A misspelt command or a wrong
  argument is coloured like a correct one.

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
code --install-extension beacon-language-0.1.0.vsix
```

The last step can also be done inside Visual Studio Code: open the Extensions
view, choose "Install from VSIX..." from its `...` menu, and pick the file.

## Working on it

| File | What it is |
| --- | --- |
| `package.json` | Tells Visual Studio Code about the language and its grammar. |
| `language-configuration.json` | Comments, brackets and indenting. |
| `syntaxes/beacon.tmLanguage.json` | The grammar: the rules that give each piece of text its colour. |
| `tests/*.bcon` | Beacon source with the colour each piece must get written under it. |

`npm test` runs the tests. In a test file, a line that starts with `#` and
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
Tokens and Scopes" in that window shows the scope under the cursor.
