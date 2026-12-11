# Beacon language reference (draft)

This is the working definition of the Beacon language as of version 0.2,
which targets Minecraft Java Edition 1.21.1. It records what was agreed in
milestones 1 and 5.

To learn the language, start with [getting started](getting-started.md) and
[the guide](guide.md). This page is the exact definition they are built on.

The compiler builds all of it. Every part of the language has a
small project under `tests/cases/projects/` with the pack it builds, and every
error message has a test under `tests/cases/errors/`. What has and has not
been run in Minecraft itself is listed in section 7 of `docs/output.md`.

Parts marked **(after v0.1)** describe features that are planned but are not
in the first release. Using one is a build error that says so.

Constants, `const for`, `const if`, text (the type `string`), `import`,
JSON files (`json`) and `${...}` outside commands are new in version 0.2.0
(milestone 5). They are in sections 2.5, 2.8, 3.1, 3.3 and 6.

The check of raw commands (section 2.9) and the settings `mod_commands` and
`target` are newer than version 0.2.0.

The last section, "Details this draft filled in", lists the points that follow
from the agreed decisions but were not each confirmed by the owner. Review
those first.

Complete programs are in `examples/`. How a program is turned into a datapack
is in `docs/output.md`.

## 1. A project

```
myproject/
  beacon.toml        namespace, description, output folder, Minecraft
                     version, commands of mods
  src/               Beacon source files (.bcon)
  data/              optional hand-written datapack files, copied as they are
```

- Source files are UTF-8 without a byte-order mark.
- A file's place under `src/` is its path. `src/tail/anim.bcon` is `tail.anim`
  in Beacon code and `<namespace>:tail/anim/...` in the game.
- Every file can use every other file, by its path. Nothing has to be
  imported first. `import` only gives a file a shorter name (section 3.1).
- A JSON file of the pack is either hand-written under `data/` or declared
  in a source file with `json` (section 3.1).

## 2. Lexical rules

### 2.1 Lines

- A statement ends at the end of its line. There are no semicolons, except
  inside the header of a loop or of a `const for`.
- One statement per line.
- `{` is the last thing on its line. `}` is the first thing on its line, and
  may be followed by `else`. An empty block may be written `{ }`.
- Every statement except a command must fit on one line in v0.1.
- A JSON file declared with `json` is the one thing that spans lines by
  itself: it runs from its `{` to the `}` that matches it (section 3.1).
- Blank lines and indentation have no meaning.

### 2.2 Comments

`#` starts a comment that runs to the end of the line.

`#` is **not** a comment in five places. The first four are there so that
Minecraft tags such as `#minecraft:logs` work:

- anywhere on a command line, including the lines it continues onto
- inside parentheses `( ... )`
- inside the brackets of a selector `@e[ ... ]`
- in the header of a context block, before the `{` that opens the block
- inside a JSON file declared with `json`, from its `{` to its `}`. JSON has
  no comments, so a `#` outside text in quotes is a build error there

A comment can follow the `{` of a context block, as it can follow any other
`{`. It cannot go between the header and its `{`, because everything there is
passed to Minecraft. A `#` that stands alone in a header, with a space after
it or with nothing after it, was most likely meant to start a comment and
gets a warning.

```
# a comment on its own line
on tick {                      # a comment after a brace
    if (block ~ ~-1 ~ #minecraft:logs) {
        /say standing on a log #not-a-comment
    }
    as @a at @s if block ~ ~-1 ~ #minecraft:leaves {   # also a comment
        /say standing on leaves
    }
}
```

### 2.3 Names

| Kind of name | Allowed characters |
|---|---|
| File, folder, function | `a-z`, `0-9`, `_`; starts with a letter |
| Variable, parameter, constant, per-entity value | `a-z`, `A-Z`, `0-9`, `_`; starts with a letter |

File, folder and function names become part of a Minecraft function name, and
Minecraft accepts only lowercase there. A capital letter in one of them is a
build error with a hint (`swingLeft` -> `swing_left`).

A hyphen is never allowed in a name. Every name the compiler invents contains
a hyphen, so the two can never clash.

A file and a folder with the same name may not sit in the same folder
(`src/game.bcon` next to `src/game/`).

A file or a folder under `src/` cannot be named with a reserved word
(section 2.4). `src/data.bcon` and `src/items/sword.bcon` are build errors:
other files would reach them as `data` and `items.sword`, and a reserved word
cannot be part of a path. A name that only has a reserved word inside it,
such as `src/database.bcon`, is fine.

### 2.4 Reserved words

These cannot be used as names. That includes the names of files and folders
under `src/`.

| Group | Words |
|---|---|
| Types and values | `int` `bool` `string` `void` `true` `false` |
| Declarations | `const` `entity` `tracks` `import` |
| Control | `if` `else` `while` `for` `break` `continue` `return` |
| Block headers (Minecraft `execute` modifiers) | `as` `at` `positioned` `rotated` `facing` `anchored` `in` `align` `on` |
| Minecraft tests | `entity` `block` `blocks` `predicate` `biome` `data` `dimension` `loaded` `items` |
| Kept for later | `recursive` |

`load` and `tick` are not reserved. They only have a special meaning directly
after `on` at the top level of a file.

`json` is not reserved either. It starts a JSON file when it is the first
word on a line and the folder of the file follows it (section 3.1). Anywhere
else it is a name like any other: `int json = 3` and `json = json + 1` mean
what they always did.

### 2.5 Numbers, truth values and text

- A number is a run of decimal digits: `0`, `20`, `1024`. A negative number is
  written with a minus sign in front: `-7`.
- An `int` holds a whole number from -2147483648 to 2147483647, the same range
  as a Minecraft score.
- `true` and `false` are the two `bool` values.

**Text** is written between double quotes, on one line: `"tail"`. It is the
value of a `string`, which only a constant can hold (section 3.1).

```
const string TAG = "tail"
const string SEGMENT = "${TAG}_${i}"
const string GREETING = "{\"text\":\"Hello\",\"color\":\"gold\"}"
```

- `${expression}` inside the quotes is replaced by the value of the
  expression, which is worked out while building (section 3.3). A number is
  pasted in as its digits, a `bool` as `1` or `0`, and text as it is.
- `\"` is a quote inside the text, `\\` is one backslash, and `\${` is the
  two characters `${`. Any other backslash stays as it is written: `"\n"` is
  a backslash and an `n`, which is what a Minecraft command needs to see.
- Text ends on the line it starts on. Text with no closing quote is a build
  error.
- Nothing inside the quotes is Beacon code. A `#` there does not start a
  comment.
- Single quotes do not make text.

This is about text in Beacon code. Inside a command, quotes are part of the
command and go to Minecraft as they are written (section 2.7).

### 2.6 Selectors

A selector is `@` followed by one of `s`, `p`, `r`, `a`, `e`, `n`, optionally
followed straight away by `[ ... ]`. The brackets must balance. The whole
selector is one token and is passed to Minecraft unchanged, apart from the
`${...}` parts inside its brackets (section 2.8).

```
@s      @a[tag=runner]      @e[type=zombie,distance=..5]      @a[scores={dash=1..}]
```

### 2.7 Command lines

A statement that starts with `/` is a raw Minecraft command. The rest of the
line is written into the datapack without the slash.

```
/effect give @s minecraft:speed 2 3 true
```

The build reads the command against Minecraft's own list of commands and
reports one that the game would refuse (section 2.9).

A command line cannot end with a comment: a `#` is part of the command.

**Long commands.** A command carries on to the next line when the last
character on the line that is not a space is a backslash `\`.

- The backslash is removed. Everything before it is kept, including a space
  if there is one.
- The spaces at the start of the next line are dropped, and the two lines are
  joined with nothing in between.
- The built pack contains one long line.

```
/execute as @e[tag=tail_1,limit=1] at @s \
    facing entity @e[tag=tail_0,limit=1] feet \
    run tp @s ^ ^ ^-0.3 ~ ~

/summon minecraft:firework_rocket ~ ~1 ~ {\
    LifeTime:20,\
    FireworksItem:{id:"minecraft:firework_rocket",count:1}\
}
```

In the first command there is a space before each backslash, so the words
stay apart. In the second there is none, so the pieces join into
`{LifeTime:20,FireworksItem:{id:"minecraft:firework_rocket",count:1}}`.

The backslash is the only way to continue a command. A `{` or `[` that is
still open at the end of a line does not continue it: without a backslash the
command ends there.

A backslash that ends the last line of a file is a build error, because there
is no line to join.

**Plain text.** `\${` means the two characters `${`, not the start of an
insertion. The backslash is removed in the built pack. It is recognised
everywhere in a command, including inside quoted text.

Any other backslash is left exactly as written, except one that ends a line.

**Inserting values.** `${expression}` inside a command is replaced by the value
of the expression. It works anywhere in the command, including inside quoted
text.

```
/tellraw @s "Rewards earned: ${@s.rewards}"
/particle minecraft:end_rod ~ ~${drawn + 3} ~ 0 0 0 0 1
```

- The expression is an `int`, a `bool` or a `string`. It may be any
  expression: a name, a per-entity value, a calculation, a function call.
- An `int` is inserted as its digits. A `bool` is inserted as `1` or `0`. A
  `string` is inserted as its text, without the quotes around it.
- The value is read at the moment the command runs.
- When the expression uses nothing from the game, its value is pasted in
  while building, and no Minecraft macro is used. That is the case for a
  number, `true`, `false`, a constant, and a calculation on those
  (section 3.3): with `const int SEGMENTS = 6`, the line
  `/say ${SEGMENTS - 1} of ${SEGMENTS}` builds as `say 5 of 6`. Text is
  always pasted in while building: with `const string TAG = "tail"`, the
  line `/tag @s add ${TAG}_owner` builds as `tag @s add tail_owner`.

Minecraft's own macro form `$(name)` is not part of Beacon. The compiler warns
when it sees one in a command, and passes the command on as written. In a
command that also has a `${...}` it is a build error: that command is built as
a macro line, and Minecraft would try to fill in the `$(name)` as well. For
the same reason, text that holds `$(` cannot be pasted into a command that
also inserts a value from the game.

### 2.8 Inserting values outside commands

`${expression}` also works in the four other kinds of text that are written
for Minecraft: the header of a context block, a Minecraft test, a move in a
loop header, and a selector in front of a per-entity value.

```
as @e[tag=${TAG}_${i}] at @s { ... }                              # a header
if (entity @e[tag=${TAG},distance=..${reach}]) { ... }            # a test
for (int n = 0; n < 8; n += 1, positioned ^ ^ ^${step}) { ... }   # a move
@e[tag=${TAG}_${i},limit=1].lives = 3                             # a selector
```

What can be inserted, and how it is written, is the same as in a command
(section 2.7): any expression that is an `int`, a `bool` or a `string`. An
`int` is inserted as its digits, a `bool` as `1` or `0`, and a `string` as its
text. `\${` is the plain characters `${`. A `${...}` works inside quotes
there too, as in `@e[name="segment ${i}"]`.

**A value that is known while building is pasted in.** That is a number,
`true`, `false`, a constant, text, a calculation on those, and the constant
that a `const for` counts with (section 3.3). The pack holds the finished
text and nothing else changes. With `const string TAG = "tail"`, the header
`as @e[tag=${TAG}_${i}] at @s` in the third copy of a `const for` builds as
`execute as @e[tag=tail_2] at @s run ...`.

**A value from the game is filled in when the line runs.** That is a
variable, a per-entity value, a function call, or a calculation that uses
one. The line that holds the text is built as a Minecraft macro: it becomes
the one line of a function of its own, which is called with the values.
Section 6 of `docs/output.md` shows the commands.

- The values are read just before that line runs, from left to right. For
  the header of a context block that is before the block is entered, so in
  `as @e[tag=team_${@s.team}] { ... }` the `@s` is still the entity outside
  the block. For a move it is after the assignments of the loop header.
- A test with such a value runs on a line of its own, which keeps the answer
  in a score. The `if` or the loop then tests that score.
- Reading a per-entity value through such a selector copies the value into a
  score first. An entity that has no score, and a selector that finds no
  entity, read as 0.
- Storing through such a selector works out the value first. One line then
  stores it.
- Every one of these is a function call in the game. Where the value is
  known while building, a constant costs nothing.

**One entity or several.** Whether a selector can match only one entity
(section 4.4) is decided after the constants are pasted in. With
`const int ONE = 1`, `@e[tag=boss,limit=${ONE}]` is `@e[tag=boss,limit=1]`
and can be read. A `limit` that is read in the game is not known to be 1, so
`@e[tag=boss,limit=${n}]` cannot be read.

**Minecraft's own `$(name)`.** The rules are those of a command (section
2.7). On its own in one of these four places it gets a warning and is passed
on. Next to a `${...}` in the same header, test, move or selector it is a
build error. Text that holds `$(` cannot be pasted in beside a value from the
game.

Apart from its `${...}` parts, the text is still passed to Minecraft
unchecked. The check of section 2.9 reads raw commands only.

### 2.9 How a command is checked

Minecraft refuses to load a function file that has one command in it that it
cannot read, and then none of the file's commands run. So the build reads
every raw command the way the game does, and a command that does not fit is
a build error.

```
/scorebord players set @s kills 0
```

```
src/main.bcon:2:6: error: Minecraft 1.21.1 has no command `scorebord`
    2 |     /scorebord players set @s kills 0
      |      ^^^^^^^^^
  hint: Did you mean `scoreboard`?
```

**What it is read against.** The list of commands of Minecraft 1.21.1, with
what each one takes, word by word. It is the list the game's own data
generator writes, and it comes with Beacon. Nothing is asked of a running
game.

**What is checked.**

- The first word is a command of that version.
- Each word after it is one the command takes at that place, and the command
  is neither cut short nor longer than the game reads.
- There is exactly one space between two pieces. Minecraft refuses two.
- Every `[`, `{` and quote is closed.
- A value has the form the game asks for, for these kinds of value:

| Kind of value | What is checked |
|---|---|
| Whole number, decimal number | That it is a number, and not below the least or above the most the command gives: the amplifier of `effect give` is 0 to 255 |
| `true` or `false` | That it is one of the two |
| Selector | The letter after `@`; the name of each test between the brackets and that it has an `=`; that nothing follows the `]`. Where a command takes one entity only, or players only, a selector that can match more is reported |
| Position, rotation | Three coordinates, or two; each one a number, or `~` or `^` with a number; `^` not mixed with the others; whole numbers for a block position |
| NBT | Braces and brackets, `name:value` pairs, commas, and quotes around text that needs them |
| A name such as `minecraft:stone`, a function, a dimension | The characters it may have, and at most one `:` |
| Time | A number that is not negative, with `t`, `s` or `d` or nothing after it, and not shorter than the command allows |
| Range | `5`, `1..5`, `1..` or `..5`, where the command takes whole numbers |
| A word from a fixed list | Game modes, colours, `eyes` or `feet`, the operations of `scoreboard players operation`, the axes after `align`, and a few more |
| Objective, team, tag and other single words | The characters the word may have |

**What is not checked.** The build reports only what the game is known to
refuse.

- Whether a thing that is named exists: a function, an objective, a tag, an
  item, a block, an entity type, an effect. `/function mypack:main/dsah`
  builds.
- The inside of these kinds of value, which are only measured from their
  first character to their last: text written as JSON, as in `tellraw`; a
  block or an item with its states and components; an NBT path; a particle
  with its options; an item slot; a scoreboard criterion or display slot.
- The values of the tests in a selector. `@e[distance=near]` builds.
- Whether a function is allowed to run the command. The game's list does not
  say. A command for server operators, such as `/op`, builds.

**Values that are pasted in.** A command is read as it goes into the pack,
after every `${...}` on a constant or on text is filled in. A mistake that
only shows then is reported at the `${...}`, with the finished command in
the hint. Inside a `const for` the message names the step.

**Values from the game.** A `${...}` on a value from the game stands for a
whole number that is not known while building. The piece of the command that
holds it is not looked into: `/effect give @s speed ${seconds}` is not
checked against the least and the most. It is never taken for a fixed word,
so `/scoreboard players ${n} ...` is an error. The pieces around it are
checked as usual.

**Lines that are not read.**

- A command whose first character is `$`, which is a macro line written by
  hand.
- A command that a mod adds. The project names such commands in
  `beacon.toml`:

  ```toml
  mod_commands = ["power", "origin", "resource"]
  ```

  Each entry is the first word of a command, without the slash. A raw
  command that starts with one of them goes into the pack as it is written.
  So does the rest of a line from such a word after `run`:
  `/execute as @a run power grant @s mypack:tail` is read up to `run`. A
  command of Minecraft's own can be listed too, when a mod changes what it
  takes.

A command that is not in the list of commands and not in `mod_commands` is
an error, and its hint shows the line to add to `beacon.toml`.

## 3. Declarations and statements

The grammar is written like this: `[ x ]` means x is optional, `{ x }` means x
repeated zero or more times, `a | b` means a or b, and words in capitals are
tokens described in section 2.

### 3.1 A file

```
file          = { top_item }
top_item      = variable | entity_value | function | entry_block | constant
              | import | json_file

variable      = type NAME [ "=" expression ]
entity_value  = "entity" type NAME [ "tracks" CRITERION ]
function      = ( type | "void" ) NAME "(" [ parameters ] ")" block
parameters    = type NAME { "," type NAME }
entry_block   = "on" ( "load" | "tick" ) block
constant      = "const" ( type | "string" ) NAME "=" expression
import        = "import" NAME { "." NAME } [ "as" NAME ]
json_file     = "json" FOLDER FILE_NAME JSON_TEXT

type          = "int" | "bool"
```

`FOLDER`, `FILE_NAME` and `JSON_TEXT` are described under "JSON files" below.

Only declarations may appear at the top level of a file. Statements go inside
functions and entry blocks. All top-level names in one file must be different.

The expression of a `variable` and of a `constant` is worked out while
building, so it cannot use anything from the game (section 3.3).

**Top-level variables**

```
int ticks_left = 0      # set back to 0 every time the pack loads
bool running = false    # set back to false every time the pack loads
int high_score          # keeps its value across /reload and restarts
```

- A variable with a starting value is set to it every time the pack loads,
  which includes `/reload` and a server restart.
- A variable without a starting value is never reset. It reads as 0 (`false`
  for a `bool`) until something is stored in it.
- The starting value is worked out while building (section 3.3). It can be a
  number, `true`, `false`, a constant or a calculation on those, as in
  `int ticks_left = 90 * TICKS_PER_SECOND`. It cannot use another variable or
  anything else from the game: to start from such a value, set the variable
  in an `on load` block.

**Constants**

```
const int SEGMENTS = 6
const int LAST = SEGMENTS - 1
const bool DEBUG = false
const string TAG = "tail"
```

- A constant is a name for a value that is worked out while building. It does
  not exist in the game: wherever the name is used, the compiler writes the
  value. No score is made for it.
- Its value can use numbers, `true`, `false`, text in quotes, other constants
  and the operators. It cannot use a variable, a per-entity value, a function
  call or a Minecraft test, because those are only known in the game.
- The value has the type the constant is declared with.
- A constant is an `int`, a `bool` or a `string`. A `string` holds text
  (section 2.5). Only a constant can be a `string`: a variable, a per-entity
  value, a parameter and the value a function gives back cannot, because text
  exists only while the pack is built. Declaring one of those as a `string`
  is a build error.
- Nothing can be stored in a constant.
- Constants can be declared in any order, and one file can use another file's
  constant by its path: `sizes.WIDTH` is `WIDTH` in `src/sizes.bcon`.
- A constant that is worked out from itself, directly or through other
  constants, is a build error that names the constants involved.
- A constant can also be declared inside a block (section 3.3).

**Imports**

```
import game.players
import game.rounds as r

void begin() {
    players.reset()          # game.players.reset()
    r.start()                # game.rounds.start()
    @s.players.lives = 3     # @s.game.players.lives
}
```

- `import` gives this file a short name for another file. The path after
  `import` is the file's path from `src/`: `game.players` is
  `src/game/players.bcon`.
- Without `as`, the short name is the last part of the path. With `as`, it is
  the name after `as`, and the last part of the path is not a short name.
- A path that starts with a short name stands for the same path with the
  file's full path in its place. It works wherever a path does: for a
  function, a variable, a constant, and a per-entity value after a selector.
- The full path keeps working.
- Nothing in the pack changes. A function, a score and an objective are named
  after the file they are declared in, however another file writes them.
- An import holds for the whole file it stands in, wherever its line is, and
  for no other file. By habit it is written at the top.
- Only a file can be imported. A folder is a build error, and so is a path
  with no file.
- A short name can be given once in a file. It cannot be the name of a file
  or a folder directly in `src/`, because a path that starts with it would
  mean two things: with `src/players.bcon` in the project,
  `import game.players` is a build error that says to use `as`.
- A short name follows the rules for the name of a variable (section 2.3). It
  may be the same as a variable, a function or another name in the file: a
  short name is always followed by a dot.
- `import settings` for a file directly in `src/` gives the file the name it
  already has. The build warns that the line changes nothing.
  `import settings as cfg` gives it another name.
- An `import` stands at the top level of a file. Inside a block it is a build
  error.

**Per-entity values**

```
entity int cooldown
entity int zombie_kills tracks minecraft.killed:minecraft.zombie
```

- Each entity has its own copy. It is read and written through a selector:
  `@s.cooldown`.
- A value reads as 0 (`false` for a `bool`) for an entity that has never had
  one stored.
- A per-entity value cannot have a starting value.
- `tracks` hands the value to Minecraft, which keeps it up to date from a
  scoreboard criterion. The criterion is the next word on the line, written
  exactly as in `/scoreboard objectives add`.
- A tracked value can be written as well as read, except when Minecraft itself
  forbids it. Writing to a value that tracks `health`, `xp`, `level`, `food`,
  `air` or `armor` is a build error.

**Functions**

```
void dash() { ... }
int clamp(int x, int low, int high) { ... }
```

- A parameter is a variable of the function that starts with the value the
  caller passed. The function may change it; the caller's variable is not
  affected.
- A function runs in the context it was called from: the same executing
  entity, position and rotation.
- A function may not call itself, directly or through other functions. That
  is a build error which names the functions involved.
- Every path through a function with a return type must end in `return` with
  a value.

**Entry blocks**

```
on load { ... }
on tick { ... }
```

- `on load` runs when the pack loads; `on tick` runs every game tick. Both run
  as the server at the world spawn point, as Minecraft's `load` and `tick`
  function tags do.
- A project may have several of each. They run top to bottom within a file,
  then file by file in alphabetical order of path.

**JSON files**

```
const int REACH = 6
const string MOB = "minecraft:zombie"

json predicate near_target {
  "condition": "minecraft:entity_properties",
  "entity": "this",
  "predicate": {
    "type": "${MOB}",
    "distance": { "absolute": { "max": ${REACH} } }
  }
}

json tags/entity_type hunted { "values": ["${MOB}", "minecraft:husk"] }
```

A `json` declaration writes one JSON file into the pack while it is built.
In `src/main.bcon` of a pack whose namespace is `demo`, the two above become
`data/demo/predicate/main/near_target.json` and
`data/demo/tags/entity_type/main/hunted.json`. In the game they are
`demo:main/near_target` and `#demo:main/hunted`.

Where it goes:

- The word after `json` is the folder for that kind of file, written as a
  datapack for Minecraft 1.21 names it: `predicate`, `loot_table`,
  `advancement`, `recipe`, `item_modifier`, `tags/block`. A folder inside a
  folder is written with a slash. It can hold `a-z`, `0-9`, `_`, `-`, `.`
  and `/`.
- The compiler keeps no list of folders. A folder that Minecraft does not
  know, such as `powers` for the Origins mod, is used as it is written.
- The next word is the name of the file. It follows the rule for the name of
  a function: `a-z`, `0-9` and `_`, starting with a letter. A reserved word
  is allowed here, as in `json predicate if { ... }`.
- The file goes where a function declared in the same source file would go:
  `<namespace>:<path of the source file>/<name>`. It is always in the
  project's own namespace.
- A `json` declaration stands at the top level of a file. Inside a block it
  is a build error.

What is in it:

- The file starts with `{` on the `json` line and runs to the `}` that
  matches it, over as many lines as it needs. Braces inside text in quotes
  do not count.
- It is written into the pack as it stands in the source: the spaces, the
  line breaks and the order of the entries are kept. One line end is added
  after the last `}`.
- `${expression}` is replaced by a value that is worked out while building
  (section 3.3). An `int` is pasted as its digits, a `bool` as `true` or
  `false`, and a `string` as its text with nothing added. Nothing from the
  game can be used.
- Text is pasted as it is, so where JSON wants text the quotes are written
  around the `${...}`: `"type": "${MOB}"`. Outside quotes, pasted text can be
  a piece of JSON.
- `\${` is the plain characters `${`. Everything else after a backslash is
  JSON's own and stays as written: `\"`, `\\`, `\n`. Because `\\` is JSON's
  backslash, `"\\${MOB}"` is a backslash followed by the value of `MOB`.
- A `#` does not start a comment inside the file. JSON has no comments, so a
  comment goes above the `json` line.
- Minecraft's own `$(name)` is passed on as written, with no warning.

What is checked:

- After the values are pasted in, the text must be JSON as the standard
  defines it: names and text in double quotes, entries separated by commas
  with none after the last, no comments. A mistake is a build error at the
  place where it is. A mistake inside pasted text is reported at its
  `${...}`.
- The compiler does not check what the file says. A misspelt condition or a
  missing entry is passed on, as a command is.
- A file that is a list at the top, `[ ... ]`, cannot be declared with
  `json`. It goes in the project's `data/` folder.
- Two `json` declarations in one source file cannot have the same folder and
  the same name.
- A `json` declaration and a hand-written file under `data/` that would be
  the same file in the pack are a build error, as for a function. So are two
  declarations in different source files that would be the same file, which
  takes a folder with a slash in one and a source folder of that name in the
  other.
- The folder `function` is a build error: Minecraft reads only `.mcfunction`
  files there.
- A folder name from before Minecraft 1.21, such as `predicates` or
  `tags/items`, is a warning that says the new name. The file is still
  written where the source asks.

### 3.2 Statements

```
block         = "{" { statement } "}"
statement     = local | assignment | call | if | while | for
              | "break" | "continue" | return
              | context_block | command
              | constant | const_for | const_if

local         = type NAME "=" expression
assignment    = place assign_op expression
place         = NAME | path | entity_place
assign_op     = "=" | "+=" | "-=" | "*=" | "/=" | "%="
call          = ( NAME | path ) "(" [ expression { "," expression } ] ")"

if            = "if" "(" expression ")" block [ "else" ( if | const_if | block ) ]
while         = "while" "(" expression [ ";" change ] ")" block
for           = "for" "(" ( local | assignment ) ";" expression ";" change ")" block
change        = change_item { "," change_item }
change_item   = assignment | move
move          = MODIFIER_WORD, then text up to the next "," or ")"

return        = "return" [ expression ]
context_block = MODIFIER_WORD, then text up to "{", then block
command       = "/" text                                   (section 2.7)

const_for     = "const" "for" "(" type NAME "=" expression ";" expression ";"
                assignment { "," assignment } ")" block    (section 3.3)
const_if      = "const" "if" "(" expression ")" block
                [ "else" ( const_if | if | block ) ]       (section 3.3)

path          = NAME "." NAME { "." NAME }
entity_place  = SELECTOR "." ( NAME | path )
```

**Local variables.** A variable declared inside a block exists from its own
line until that block's closing brace. It must be given a starting value. The
variable in a `for` header belongs to the loop.

**Assignment.** `=` stores a value. `x += 1` means `x = x + 1`, and the same
for `-=`, `*=`, `/=` and `%=`. An assignment is a statement, not a value, and
there is no `++` or `--`.

**if.** The condition is always in parentheses. `else` and `else if` are
optional.

```
if (@s.cooldown > 60) {
    /title @s actionbar "Recharging"
} else if (@s.cooldown > 0) {
    /title @s actionbar "Almost ready"
} else {
    /title @s actionbar "Ready"
}
```

The condition is worked out once. Whatever the first block does, the `else`
block cannot run as well.

**while and for.**

```
while (b != 0) { ... }
for (int i = 0; i < 10; i += 1) { ... }
```

A loop runs entirely inside one game tick.

The part after the last semicolon is the *change*. It runs after the body and
before the condition is tested again. It is a list, separated by commas, of
assignments and moves. A `for` loop always has a change; a `while` loop may
have one.

```
while (steps < 100 && !hit; positioned ^ ^ ^0.1) { ... }
for (int i = 0; i < 100; i += 1, positioned ^ ^ ^0.1) { ... }
```

A *move* is written like a context block header (below). It changes where, or
as whom, the next repeat runs. Moves add up: the tenth repeat of the loops
above runs 0.9 blocks further forward than the first. When the loop ends, the
code after it runs where the loop began. A move can hold `${...}`, as in
`positioned ^ ^ ^${step}` (section 2.8).

The assignments of a change run first, in the order they are written. Then the
moves are applied, in the order they are written, and the condition is tested
in the new place. That holds whatever order the list mixes them in.

**break and continue.** `break` leaves the nearest enclosing loop. `continue`
skips the rest of the body; the change still runs, then the condition is
tested.

**return.** `return` leaves the function it is written in, from anywhere:
inside an `if`, a loop, or a context block. In a function with a return type
it must give a value; in a `void` function it must not. In an `on load` or
`on tick` block, `return` on its own leaves the block.

**Lines that can never run.** A line that follows a `return`, `break` or
`continue` in the same block gets a warning and is left out of the pack.

**Context blocks.** A block may be headed by one or more Minecraft `execute`
modifiers. The body runs in the context they produce.

```
as @a at @s {
    /particle minecraft:flame ~ ~1 ~
}

anchored eyes positioned ^ ^ ^ {
    ...
}
```

- The header starts with one of `as`, `at`, `positioned`, `rotated`, `facing`,
  `anchored`, `in`, `align`, `on`. Everything from there to the `{` is written
  exactly as it would be after `/execute`.
- That includes a `#`, so a header can test for a tag:
  `as @a at @s if block ~ ~-1 ~ #minecraft:logs {`. A comment goes after the
  `{` (section 2.2).
- A header can hold `${...}`, as in `as @e[tag=tail_${i}] at @s {`
  (section 2.8).
- When the header selects several entities, the body runs once for each, one
  after another.
- Variables are not per entity. A variable changed during one entity's run
  has the new value during the next, so `as @a { count += 1 }` counts players.
- A context block is not a loop. `return` inside it leaves the whole function
  and the remaining entities are skipped. `break` and `continue` inside it act
  on the loop around it.

**Calls.** A call is a statement when the result is not needed. Arguments are
worked out left to right.

### 3.3 What is worked out while building

Some things are done by the compiler while it builds the pack, and leave only
their result in the game.

**Calculations.** An expression that uses only numbers, `true`, `false`,
text in quotes, constants and operators is worked out while building. Nothing
from the game may be in it: no variable, per-entity value, function call or
Minecraft test.

- Such an expression is required for the value of a constant, for the
  starting value of a top-level variable, in the header of a `const for`, as
  the condition of a `const if` and in a `${...}` of a JSON file.
- Anywhere else it is worked out too. `x = 1 + 2 * 3` builds as one command
  that stores 7.
- Part of a longer expression is worked out when that part uses nothing from
  the game. In `x = y + 2 * 3` the `2 * 3` becomes 6. In `x = y + 2 + 3`
  nothing is worked out, because it reads as `(y + 2) + 3`.
- The results are the ones the game would give: `/` and `%` round down
  (section 4.2).
- A calculation that is worked out while building has to have an answer.
  Dividing by zero is a build error, and so is a result that does not fit in
  an `int`. In the game neither stops anything (section 4.2).

**Text.** A `string` exists only while building. Where one is used in a
command, its text is written into the command, and nothing of the constant is
left in the pack.

```
const string TAG = "tail"
const string OWNER = "${TAG}_owner"

void attach() {
    /tag @s add ${OWNER}
    const for (int i = 0; i < 3; i += 1) {
        const string SEGMENT = "${TAG}_${i}"
        /summon minecraft:marker ~ ~ ~ {Tags:["${TAG}","${SEGMENT}"]}
    }
}
```

The first command builds as `tag @s add tail_owner`, and the three `summon`
commands carry the tags `tail_0`, `tail_1` and `tail_2`.

- A `${...}` inside the quotes holds an expression that is worked out while
  building: a number, `true`, `false`, a constant, other text, or a
  calculation on those. Nothing from the game can be in it. To put a value
  from the game into a command, write the `${...}` in the command itself.
- `==` and `!=` compare two pieces of text. The answer is a `bool` that is
  known while building, so it can choose the block of a `const if`:
  `const if (MODE == "hard")`. Capital and small letters are different.
- No other operator takes text. `+` does not join it: write
  `"${TAG}_owner"`.
- Text can be written where it is used, without a constant: `${"text"}` in a
  command, or `MODE == "hard"`.
- A command that inserts a value from the game is built as a macro line
  (section 2.7). Text that holds `$(` cannot be pasted into such a command.
- The constant that counts the steps of a `const for` is an `int` or a
  `bool`, not a `string`.

**Constants in a block.**

```
void attach() {
    const int HALF = SEGMENTS / 2
    /say the middle segment is ${HALF}
}
```

A constant declared inside a block exists from its own line until that
block's closing brace, like a local variable. It follows the rules for
constants in section 3.1.

**const for.**

```
const for (int i = 0; i < SEGMENTS; i += 1) {
    /summon minecraft:marker ~ ~ ~ {Tags:["tail_${i}"]}
}
```

The body is written into the pack once for each step, with `i` replaced by
its value. With `SEGMENTS` at 3 the pack holds three `summon` commands, for
`tail_0`, `tail_1` and `tail_2`. Nothing loops in the game.

- The first part of the header declares the constant that counts the steps.
  It is an `int` or a `bool`, and its starting value is worked out while
  building.
- The condition is worked out before each copy. Copying stops when it is
  false. When it is false from the start, nothing is written.
- The last part changes the counting constant, and can change nothing else.
  It may be a list separated by commas: `i *= 2, i += 1`. It cannot hold a
  move.
- In the body the counting constant is a constant. It can be used in
  `${...}`, in calculations, in the header of another `const for` and in the
  condition of a `const if`. Nothing can be stored in it.
- Each copy is a block of its own. A variable or constant declared in the
  body belongs to that one copy.
- A `const for` is not a loop in the game. `break` and `continue` inside it
  act on the `while` or `for` loop around it. With no such loop they are a
  build error. `return` leaves the function, so the copies after it do not
  run.
- One function or entry block can hold at most 10,000 copies of one
  `const for`. For a `const for` inside another, that counts the copies made
  over all the steps of the outer one. More is a build error, and so is a
  header that never ends. A loop that long belongs in the game.
- A mistake in the body is reported once, not once for each copy. A mistake
  that only happens for some value says which: "this divides by zero, in the
  copy where `i` is 0".
- A body that is never copied is still checked for mistakes.

**const if.**

```
const if (DEBUG) {
    /say tail attached with ${SEGMENTS} segments
} else {
    /say tail attached
}
```

The condition is worked out while building. The block it chooses is written
into the pack, and the other block is left out. No test runs in the game.

- The condition is a `bool` that uses nothing from the game.
- Both blocks are checked for mistakes, so a wrong name or type in the block
  that is left out is still a build error. Changing the constant later cannot
  bring up a mistake that was there all along.
- Two kinds of mistake are only reported in a block that is built: dividing
  by zero and a result that does not fit in an `int`. This lets a
  `const if (SEGMENTS != 0)` guard a `100 / SEGMENTS`. A `const for` in a
  block that is left out is not copied.
- A function call in a block that is left out still counts for the rule that
  a function may not call itself.
- `else const if` makes the next choice while building. `else if` without
  `const` is an ordinary `if` that is tested in the game, and it may follow a
  `const if`. An `else const if` may follow an ordinary `if` as well.
- The chosen block is a block of its own for the names declared in it.
- For the rule that every path through a function ends in `return`, and for
  the warning about lines that can never run, a `const if` counts as an `if`:
  both blocks are looked at, whichever is chosen.

`const for` and `const if` are statements. They cannot stand at the top level
of a file.

## 4. Expressions

```
expression = or
or         = and { "||" and }
and        = equality { "&&" equality }
equality   = comparison [ ( "==" | "!=" ) comparison ]
comparison = sum [ ( "<" | "<=" | ">" | ">=" ) sum ]
sum        = product { ( "+" | "-" ) product }
product    = unary { ( "*" | "/" | "%" ) unary }
unary      = ( "!" | "-" ) unary | primary
primary    = NUMBER | TEXT | "true" | "false" | NAME | path | entity_place
           | call | "(" expression ")" | test
test       = TEST_WORD, then text up to the next "&&", "||", ";" or ")"
```

### 4.1 Precedence

Operators higher in the table are worked out first.

| Level | Operators | Meaning |
|---|---|---|
| 1 | `!x` `-x` | not, negative |
| 2 | `*` `/` `%` | multiply, divide, remainder |
| 3 | `+` `-` | add, subtract |
| 4 | `<` `<=` `>` `>=` | comparison |
| 5 | `==` `!=` | equal, not equal |
| 6 | `&&` | and |
| 7 | `\|\|` | or |

- Operators on levels 2, 3, 6 and 7 group left to right: `a - b - c` is
  `(a - b) - c`.
- Comparisons do not chain. `a < b < c` is an error; write `a < b && b < c`.
- Parentheses override the table.
- `&&` and `||` stop early. In `a && b`, `b` is not worked out when `a` is
  false. In `a || b`, `b` is not worked out when `a` is true.

`x + 2 * 3 > 10 && !done` is read as `((x + (2 * 3)) > 10) && (!done)`.

### 4.2 Arithmetic

- `/` and `%` round down. They are Minecraft's own `scoreboard players
  operation` `/=` and `%=`, with nothing added. Python's `//` and `%` give the
  same results.

  | Expression | Result |
  |---|---|
  | `7 / 2` | `3` |
  | `-7 / 2` | `-4` |
  | `7 % 2` | `1` |
  | `-7 % 2` | `1` |
  | `7 % -2` | `-1` |

  The result of `%` is zero or has the sign of the right-hand number. C, Java
  and JavaScript round toward zero instead, so `-7 / 2` is `-3` there.
- In the game, dividing by zero does not stop anything, and the result has no
  meaning. The compiler cannot check for it there.
- In the game, a result outside the `int` range wraps round, as a Minecraft
  score does.
- A calculation on numbers and constants alone is worked out while building,
  and there both of these are build errors (section 3.3).

### 4.3 Minecraft tests

A test asks Minecraft a yes-or-no question. It is a `bool`.

```
if (entity @e[type=zombie,distance=..5]) { ... }
if (!block ~ ~ ~ #minecraft:air) { ... }
if (entity @e[type=zombie,distance=..5] && @s.cooldown == 0) { ... }
if (predicate mypack:is_sneaking || @s.cooldown > 0) { ... }
```

- A test starts with one of `entity`, `block`, `blocks`, `predicate`, `biome`,
  `data`, `dimension`, `loaded`, `items`. The rest is written exactly as it
  would be after `/execute if`.
- A test ends at the next `&&`, `||`, `;` or closing parenthesis that is not
  inside brackets or quotes.
- A test must be inside parentheses. A condition always is. Anywhere else,
  give the test its own pair:
  `bool near = (entity @e[type=zombie,distance=..5])`.
- Tests combine with `!`, `&&` and `||` and with ordinary values.
- A test can hold `${...}`, as in `entity @e[distance=..${reach}]`
  (section 2.8). Inside a `${...}`, an `&&`, `||` or `;` does not end the
  test.

### 4.4 Per-entity values

```
@s.cooldown                      # declared in this file
@s.game.players.lives            # declared in src/game/players.bcon
@e[tag=boss,limit=1].health
```

**Reading** needs a selector that can match only one entity:

- `@s`
- `@p`, `@r` or `@n`, unless it has a `limit` other than 1
- `@a` or `@e` with `limit=1`

Reading through any other selector is a build error, with a hint to use an
`as` block.

**Writing** may go through any selector. `@a.rewards = 0` sets the value for
every player, and `@a.rewards += 1` adds one for every player. The right-hand
side is worked out once, before anything is stored.

The selector can hold `${...}`, as in `@e[tag=tail_${i},limit=1].health`
(section 2.8).

## 5. Types

There are three types: `int`, `bool` and `string`. Nothing is converted
automatically: an `int` is never used as a `bool` or the other way round, and
text is never used as either. An `int` and a `bool` are values in the game.
A `string` is text that exists only while the pack is built, so only a
constant can have that type (section 3.1).

| Expression | Operands | Result |
|---|---|---|
| `-x` | `int` | `int` |
| `x * y`, `x / y`, `x % y`, `x + y`, `x - y` | `int`, `int` | `int` |
| `x < y`, `x <= y`, `x > y`, `x >= y` | `int`, `int` | `bool` |
| `x == y`, `x != y` | both `int`, both `bool`, or both `string` | `bool` |
| `!x` | `bool` | `bool` |
| `x && y`, `x \|\| y` | `bool`, `bool` | `bool` |
| a Minecraft test | | `bool` |
| a call | | the function's return type |

Rules:

- The condition of `if`, `while`, `for`, `const for` and `const if` is a
  `bool`.
- A constant has the type it is declared with, and its value is of that type.
  The same goes for the starting value of a top-level variable.
- Both sides of `=` have the same type. `+=`, `-=`, `*=`, `/=` and `%=` need
  `int` on both sides.
- Each argument of a call has the type of its parameter, and the number of
  arguments matches.
- `return` gives a value of the function's return type.
- A `void` function has no value and cannot be used in an expression.
- `${...}` takes an `int`, a `bool` or a `string`, in a command and
  everywhere else it works.

## 6. Names and where they are looked up

**A single name** such as `steps` is looked up in this order:

1. variables and constants of the enclosing blocks, innermost first. The
   constant in the header of a `const for` belongs to its body.
2. the function's parameters
3. the top-level names of the same file

A function call by single name, `dash()`, means a function in the same file.

**A path** such as `game.round.number` starts at `src/`. All parts but the
last name folders and then a file; the last part is a top-level name in that
file. `game.round.number` is `number` in `src/game/round.bcon`, and
`game.round.start()` calls `start` in the same file. A file may use a path to
reach its own names.

When the first part of a path is a short name that the file has given with
`import` (section 3.1), the path starts at the imported file instead: after
`import game.round`, `round.number` is `game.round.number`. A short name is
never the name of a file or folder directly in `src/`, so a path means one
thing.

**A per-entity value** follows the same two rules after the selector's dot:
`@s.lives` is declared in the same file, `@s.game.players.lives` is declared
in `src/game/players.bcon`.

**Reusing names**

- Inside one function, a new variable or constant may not take the name of a
  parameter, or of a variable or constant that still exists at that point.
- Two of them may share a name when the first has ended, for example the
  loop variables of two loops that follow each other.
- A parameter, a local variable or a constant in a block may share a name
  with a top-level variable or constant. Inside that function the name then
  means the local one, and the top-level one is still reachable by its path.
- A parameter or local variable may also share a name with a function or a
  per-entity value. They cannot be mixed up: a function is always followed by
  `(`, and a per-entity value always follows a selector and a dot.

## 7. Calling Beacon functions from commands

A function `name` in `src/<path>.bcon` is the Minecraft function
`<namespace>:<path>/<name>`. That name is stable between builds, so it can be
used from chat, from a command block, from a hand-written `.mcfunction`, and
from raw commands in Beacon source.

```
# src/abilities/dash.bcon defines  void start()

/function mypack:abilities/dash/start
/execute as @a[tag=runner] run function mypack:abilities/dash/start
```

The compiler does not check function names inside raw commands.

Calling this way suits functions without parameters. A function with
parameters reads them from scores that the caller would have to set by hand
(see `docs/output.md`).

## 8. Planned after v0.1

The build-time features were agreed on 2026-12-11 and built in milestone 5.
They are in the sections above (2.5, 2.8, 3.1, 3.3 and 6) and in version
0.2.0. What is still planned:

| Feature | Agreed form |
|---|---|
| Decimal numbers, vectors, maths functions | milestone 7 |
| `recursive` functions | milestone 9 |

## 9. Limits of v0.1

- Values in the game are an `int` or a `bool`, nothing else. Text exists only
  while the pack is built (section 3.3).
- No recursion.
- Context block headers, moves, selectors and Minecraft tests are passed to
  Minecraft unchecked. Raw commands are checked as far as section 2.9 says.
- A value from the game that is inserted into a header, a test, a move or a
  selector costs a function call each time the line runs (section 2.8).
- A JSON file declared with `json` is in the project's own namespace, under
  the path of its source file, and cannot be a list at the top. Any other
  JSON file is hand-written under `data/`.
- A loop runs inside one tick. Minecraft stops a tick's commands after 65,536
  by default (the `maxCommandChainLength` game rule), so a very long loop is
  cut short.

## 10. Details this draft filled in

These follow from the agreed decisions, but the owner has not confirmed each
one. Each can be changed.

1. The `execute` modifier words and the Minecraft test words are reserved, so
   a variable cannot be called `data`, `block`, `items`, `loaded`, `in`, `on`
   or `at`, among others (section 2.4).
2. One statement per line, with `{` ending its line and `}` starting its line
   (section 2.1).
3. Every statement except a command must fit on one line (section 2.1).
4. A file and a folder with the same name may not sit side by side
   (section 2.3).
5. A backslash that ends the last line of a file is a build error
   (section 2.7).
6. `tracks` takes one word (section 3.1).
7. A top-level variable's starting value is a plain number, `true` or `false`
   (section 3.1). Since milestone 5 it can be anything that is worked out
   while building: see point 29.
8. A per-entity value cannot have a starting value (section 3.1).
9. A `for` header always has all three parts (section 3.2).
10. `break` and `continue` inside a context block act on the loop around it
    (section 3.2).
11. A context block header and a Minecraft test are checked only for their
    first word (sections 3.2 and 4.3).
12. Comparisons do not chain (section 4.1).
13. Dividing by zero gives a meaningless result and is not an error
    (section 4.2). Since milestone 5 that holds in the game only: see
    point 28.
14. A Minecraft test must be inside parentheses (section 4.3).
15. In a write through a many-entity selector, the right-hand side is worked
    out once (section 4.4).
16. All top-level names in a file must differ, and a path always starts at
    `src/` (sections 3.1 and 6).

Added while the compiler for the whole language was built (milestone 3):

17. The criterion after `tracks` is passed to Minecraft as written. The only
    ones the compiler knows are the six that cannot be written to
    (section 3.1).
18. `return` on its own is allowed in an `on load` or `on tick` block and
    leaves the block (section 3.2).
19. In the change part of a loop header, all the assignments run before the
    moves are applied, whatever order they are written in (section 3.2).
20. A line that can never run gets a warning and is left out of the pack
    (section 3.2).
21. `$(name)` in a command gives a warning, and is a build error in a command
    that also has `${...}` (section 2.7).
22. `${5}`, `${true}` and `${false}` are pasted in while building
    (section 2.7).
23. A parameter or local variable may share a name with a function or a
    per-entity value (section 6).
24. Text in quotes inside a command is passed on as it is written. Before
    the `string` type, Beacon code had no text values and `${"text"}` was a
    build error. It is now text that is pasted in (sections 2.5 and 3.3).
25. When functions call each other in a circle, every circle is reported once,
    at the first call that closes it, with the functions on it.

26. A `#` that stands alone in the header of a context block gets a warning,
    because the words after it go to Minecraft with the rest of the header
    (section 2.2).

Added while constants, `const for` and `const if` were built (milestone 5).
The owner agreed on 2026-12-11 what a constant is, and that both blocks of a
`const if` are checked. These points fill in the rest:

27. A calculation that uses nothing from the game is worked out while
    building wherever it is written, not only in a constant: `x = 1 + 2 * 3`
    stores 7 (section 3.3).
28. Such a calculation is a build error when it divides by zero or when its
    result does not fit in an `int`. Version 0.1.0 built `x = 10 / 0` and
    left the game to it, so this can stop a pack that built before
    (section 3.3).
29. The starting value of a top-level variable can be any expression that is
    worked out while building (section 3.1).
30. Constants can be declared in any order and inside a block. A constant in
    a block may take the name of a top-level variable or constant, which it
    then hides (sections 3.1, 3.3 and 6).
31. The header of a `const for` declares its own counting constant, an `int`
    or a `bool`. The last part can change only that constant and cannot hold
    a move (section 3.3).
32. Each copy of the body of a `const for` is a block of its own
    (section 3.3).
33. `break` and `continue` do not act on a `const for`. Inside one they act
    on the loop around it, and with no loop around it they are a build error
    (section 3.3).
34. One function or entry block can hold at most 10,000 copies of one
    `const for` (section 3.3).
35. A mistake in the body of a `const for` is reported once, and one that
    depends on the step names the step. Copying stops at the first step that
    brings up a new mistake. A body that is never copied is still checked
    (section 3.3).
36. `else const if`, and an ordinary `else if` after a `const if` or the
    other way round (section 3.3).
37. In a block that a `const if` leaves out, dividing by zero and a result
    that does not fit are not reported, and a `const for` is not copied. A
    function call there still counts for the rule against a function calling
    itself (section 3.3).
38. For "every path ends in `return`" and for "this line can never run", a
    `const if` counts as an `if`, whichever block is chosen (section 3.3).
    So `const if (LEVEL == 2) { return 1 }` at the end of an `int` function
    is a build error even when `LEVEL` is 2: it needs an `else` or a
    `return` after it.
39. `const for` and `const if` cannot stand at the top level of a file
    (section 3.3).
40. The same message at the same place is shown once.

Added while text was built (milestone 5). The owner agreed on 2026-12-11 that
the type is called `string`, that text is written in quotes, that `${...}`
inside the quotes pastes a constant in, and that for now only a constant can
be a `string`. These points fill in the rest:

41. Text is written in double quotes only, and ends on its line
    (section 2.5).
42. Inside the quotes `\"`, `\\` and `\${` stand for a quote, a backslash and
    the plain characters `${`. Any other backslash stays as written, so
    `"\n"` reaches a command as `\n` (section 2.5).
43. A `${...}` inside the quotes takes any expression that is worked out
    while building, not only the name of a constant: a number, a calculation,
    other text. A `bool` is pasted in as `1` or `0`, as in a command
    (sections 2.5 and 3.3).
44. Text can be written where it is used, without a constant: `${"text"}` in
    a command, `MODE == "hard"` in a `const if` (section 3.3).
45. `==` and `!=` compare text while building. No other operator takes text,
    and `+` does not join it (section 3.3).
46. `string` is a reserved word. A pack that used it as a name no longer
    builds (section 2.4).
47. A variable, a per-entity value, a parameter, a function's return type and
    the counting constant of a `const for` cannot be a `string`. Each is a
    build error of its own (sections 3.1 and 3.3).
48. Text that holds `$(` cannot be pasted into a command that also inserts a
    value from the game. Pasted into any other command it is passed on, with
    no warning (sections 2.7 and 3.3).

Added while `import` was built (milestone 5). The owner agreed on 2026-12-11
that `import game.players` gives the short name `players`, that
`import game.players as p` gives the name `p`, and that the full path keeps
working. These points fill in the rest:

49. An import holds for the whole file, wherever its line stands, and may be
    written anywhere at the top level (section 3.1).
50. Only a file can be imported, not a folder (section 3.1).
51. With `as`, the last part of the path is not a short name: after
    `import game.players as p`, `players.reset()` is a build error
    (section 3.1).
52. A short name cannot be the name of a file or folder directly in `src/`,
    and can be given once in a file. Both are build errors (section 3.1).
53. A short name may be the same as a variable, a function or another name
    declared in the file (section 3.1).
54. Importing a file directly in `src/` under its own name is a warning, not
    an error (section 3.1).
55. An import that nothing uses is not reported.
56. A file may import itself, under another name (section 3.1).
57. A short name works after a selector too: `@s.players.lives`
    (section 3.1).

Added while JSON files were built (milestone 5). The owner agreed on
2026-12-11 that a file is written `json <folder> <name> { ... }` at the top
level, that the folder is the datapack folder for that kind of file, that the
file goes where a function would, and that `${...}` pastes constants into it.
These points fill in the rest, and all of them are in section 3.1:

58. `json` is not a reserved word. It starts a JSON file only as the first
    word on a line with a folder after it, so a pack that uses `json` as a
    name still builds (section 2.4).
59. The `{` of the file is on the `json` line, and the file ends at the `}`
    that matches it.
60. The file is written into the pack as it stands in the source. It is not
    laid out again.
61. A `${...}` in a JSON file takes any expression that is worked out while
    building, as text in quotes does. A `bool` is pasted as `true` or
    `false` here, not as `1` or `0` as in a command.
62. A `string` is pasted as its text with nothing added: no quotes are put
    around it and no backslashes are put into it.
63. In a JSON file `\\` is JSON's own backslash, so `"\\${X}"` is a backslash
    and then the value of `X`. In a command `\\${X}` is a backslash and the
    plain characters `${X}`.
64. The text must be JSON as the standard defines it, checked after the
    values are pasted in. A comment and a comma after the last entry are
    build errors, though Minecraft itself reads some files more loosely.
65. The compiler keeps no list of folders and does not check what a file
    says. Any folder name made of `a-z`, `0-9`, `_`, `-`, `.` and `/` is
    taken.
66. A file that is a list at the top cannot be declared with `json`.
67. The name of a JSON file follows the rule for the name of a function, and
    may be a reserved word.
68. The folder `function` is a build error. A folder that Minecraft 1.21
    renamed is a warning, and the file is still written. The thirteen old
    names are `advancements`, `functions`, `item_modifiers`, `loot_tables`,
    `predicates`, `recipes`, `structures`, `tags/blocks`,
    `tags/entity_types`, `tags/fluids`, `tags/functions`, `tags/game_events`
    and `tags/items`.
69. The same folder and name twice in one source file, two declarations that
    would be the same file in the pack, and a declaration that would be a
    file the project's `data/` folder already has are build errors.
70. A `json` declaration inside a block is a build error.
71. A `$(name)` in a JSON file is passed on with no warning.
72. When a JSON file is never closed, the compiler reports it and reads on
    from the next line that starts with a small letter or a `#`, so that the
    rest of the source file is still checked.

Added while `${...}` outside commands was built (milestone 5). The owner
agreed on 2026-12-11 that it works in the header of a block, in a Minecraft
test, in a selector and in the move of a loop, that a constant is pasted in
while building, and that a value from the game makes the `execute` line a
macro. These points fill in the rest, and all of them are in section 2.8:

73. **Breaking.** A `${` in one of these four places now starts an
    insertion. Version 0.1.0 passed it to Minecraft as it was written. For
    the plain characters, write `\${`.
74. What can be inserted is what a command takes: any expression, a function
    call included. A `bool` is pasted as `1` or `0`.
75. The values are read just before the line runs, from left to right. The
    values of a header are read outside the block, and those of a move after
    the assignments of the loop header.
76. A test with a value from the game is not put on the `execute` line of
    the `if` or the loop. It runs on a macro line of its own, which keeps
    its answer in a score, and that score is tested. This is one more
    command, and it lets `return`, `break` and `continue` in the block work
    as they do everywhere else.
77. Reading a per-entity value through a selector with a value from the game
    copies it into a score on a macro line of its own. The score starts at
    0, so a selector that finds no entity reads as 0.
78. Storing through such a selector works the value out first, then stores
    it with one macro line. The selector's values are worked out before the
    value that is stored. With `+=` and a function call on the right, the
    old value is read first, which is a second macro line.
79. When a block has one command, that command stays on the macro line of
    its header, as it stays on the `execute` line of any other header.
    Text on that line that holds `$(` would be filled in by Minecraft, so a
    command, test or selector that holds one gets a function of its own.
80. Whether a selector matches one entity is decided after the constants are
    pasted in. A `limit` that is read in the game does not count as 1.
81. A `$(name)` alone in one of these places is a warning, as in a command.
    Version 0.1.0 gave none there.
82. The comment at the top of a generated function shows the header as it
    was written, with its `${...}`, not as it was built.

Items 83 to 93 are about the check of raw commands (section 2.9). The owner
decided on 2026-12-11 that a command the game would refuse is a build error,
and that a project names the commands of mods in `mod_commands`.

83. One problem is reported for a command: the one that is furthest along
    it. Where the game could read a piece in more than one way, as after
    `tp @s`, every way is tried first.
84. A command whose first character is `$` is not read at all.
85. A `${...}` on a value from the game is never taken for a fixed word of
    a command, although the value could be read as one in the game.
86. The piece of a command that holds a value from the game is not checked,
    its plain text included: `/tp @s ~${n} ~ ~x` is reported for the `~x`,
    and `/tag @s add a#${n}` is not reported.
87. In a block that a `const if` leaves out, a mistake in a command without
    `${...}` is still reported, as every other mistake there is. One in a
    command with a `${...}` is not, because the value that was pasted in may
    be the reason the block is left out.
88. While `beacon.toml` has a mistake, no raw command is read: which
    commands a mod adds is not known then.
89. An entry of `mod_commands` is any text without a space or a slash. It is
    compared with the first word of a command as it is written, capitals
    included.
90. A command of Minecraft's own may be listed in `mod_commands`, and is
    then not read either.
91. Two spaces in a row are an error everywhere but in a message, such as
    the text after `say`, where they are part of the text.
92. A comma before the closing `}` or `]` of NBT, as in `{a:1,}`, is not
    reported. Whether 1.21.1 takes it was not checked.
93. Where a command takes players only, `@e` and `@n` are reported unless
    the selector has `type=player`. Where it takes one entity, `@a` and `@e`
    are reported unless the selector has `limit=1`, and so is any selector
    with a larger `limit`.

Items 94 to 99 are about the Minecraft version a pack is built for. That
`beacon.toml` and the command line name it with `target` is task 8.3.1 of
`TASKS.md`. The rest was chosen while it was built, on 2026-12-12.

94. `target` is the version written in full and in quotes, as in
    `target = "1.21.1"`. A version Beacon has no data for is an error that
    lists the versions it has. Nothing is rounded to the nearest one:
    `"1.21"` is refused.
95. A project that does not set `target` is built for 1.21.1. `beaconmc init`
    writes the line.
96. `--target` on the command line wins over `beacon.toml` for that build.
    A mistake in the file's own `target` is still reported.
97. While `target` in `beacon.toml` is wrong, the source is checked as for
    1.21.1, and no raw command is read (item 88).
98. A pack that needs something the target version does not have is not
    built. Each such thing is reported once, at the first function that
    needs it, with the first version that has it. With the data of 1.21.1
    alone this cannot happen yet.
99. In the editor, a project is checked and completed for the version its
    `target` names, and a file outside a project for 1.21.1.

Two points that were open after milestone 3 were decided by the owner on
2026-12-08, and are no longer part of this list:

- A file or a folder cannot be named with a reserved word (section 2.3).
- In the header of a context block, a `#` before the `{` is part of the
  header (section 2.2).
