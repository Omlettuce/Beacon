# Beacon language reference (draft)

This is the working definition of the Beacon language as of version 0.3,
which targets Minecraft Java Edition 1.21.1. It records what was agreed in
milestones 1, 5 and 7. A pack can also be built for 1.20.1, which cannot
have everything here; item 221 of the last section says what.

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
`target` are new in version 0.3.0. So are numbers with decimal places, the
type `float`, the maths functions, vectors, the type `vec3`, and where an
entity is, how it is turned and how a display entity is drawn (milestone
7). They are in sections 2.5, 2.7, 4.2, 4.5 to 4.8 and 5. So is a
per-entity value that follows the data of an entity, `tracks data`, in
section 3.1.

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
| Types and values | `int` `float` `bool` `string` `vec3` `void` `true` `false` |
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

`floor`, `round` and `ceil` are functions that are part of Beacon
(section 4.5), and so are the maths functions such as `sin` (section 4.6)
and the vector functions such as `length` (section 4.7). Their names are not
reserved. Neither are `position`, `yaw`, `pitch` and `direction`, which
every entity has after a selector (section 4.8), nor `x`, `y` and `z`, the
parts of a `vec3`.

### 2.5 Numbers, truth values and text

- A number is a run of decimal digits: `0`, `20`, `1024`. A negative number is
  written with a minus sign in front: `-7`.
- An `int` holds a whole number from -2147483648 to 2147483647, the same range
  as a Minecraft score.
- A number with decimal places is digits, one point and digits again: `0.5`,
  `12.25`, `3.0`, `-0.125`. There is a digit on both sides of the point:
  `.5` and `5.` are not numbers.
- A `float` holds a number with three decimal places, from -2147483.648 to
  2147483.647. It is kept in a score as its number of thousandths
  (section 4.2). A number written with more decimal places than three is a
  build error, which gives the nearest number a `float` can hold. Zeros at
  the end do not count: `0.2500` is `0.25`.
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
  pasted in as its digits, a `bool` as `1` or `0`, and text as it is. A
  `float` is pasted in with no more digits than it needs: `0.3`, `1.5`, and
  `2` for 2.0.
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

- The expression is an `int`, a `float`, a `bool`, a `vec3` or a `string`.
  It may be any expression: a name, a per-entity value, a calculation, a
  function call.
- An `int` is inserted as its digits. A `bool` is inserted as `1` or `0`. A
  `string` is inserted as its text, without the quotes around it. A `float`
  is inserted as a decimal number ("Inserting a `float`" below). A `vec3` is
  inserted as its three numbers with a space between them (section 4.7).
- The value is read at the moment the command runs.
- When the expression uses nothing from the game, its value is pasted in
  while building, and no Minecraft macro is used. That is the case for a
  number, `true`, `false`, a constant, and a calculation on those
  (section 3.3): with `const int SEGMENTS = 6`, the line
  `/say ${SEGMENTS - 1} of ${SEGMENTS}` builds as `say 5 of 6`. Text is
  always pasted in while building: with `const string TAG = "tail"`, the
  line `/tag @s add ${TAG}_owner` builds as `tag @s add tail_owner`.
- Minecraft 1.20.1 has no macro functions. For it, a value from the game
  can only stand in the words of the text that `tellraw`, `title` or
  `bossbar` shows, and only an `int` or a `bool`, which the text shows as
  the score that holds it. Anywhere else it is a build error (items 225 to
  229 of section 10).

**Inserting a `float`.** A `float` goes into the command as a real decimal
number, so it can stand where Minecraft takes one: a coordinate, a distance,
a number in NBT.

```
/tp @s ~ ~${height} ~
/data merge entity @s {Motion: [0.0d, ${lift}d, 0.0d]}
```

- A `float` that is known while building is pasted in with no more digits
  than it needs: `0.3`, `-0.25`, `1.5`, and `2` for 2.0. With
  `const float GAP = 0.3`, the line `/tp @s ~ ~${GAP} ~` builds as
  `tp @s ~ ~0.3 ~`.
- A `float` from the game is written into the line by Minecraft when the
  line runs, and Minecraft writes it a little differently:
  - There is no zero before the point: 0.3 is written `.3`, and -0.25 is
    `-.25`.
  - A whole number has no point, as above: `2`.
  - A number above 1 can get a tail of digits: 4.068 is written
    `4.068000000000001`. About one number in seven does.

  Minecraft reads each of these as the same number wherever a command takes
  a decimal number. In text that a player sees, as in `/say ${height}`, the
  number shows as it was written.
- Where Minecraft wants a whole number, round the `float` first, as in
  `${round(height)}` (section 4.5). A number with decimal places is not a
  whole number to Minecraft, which refuses the command. When the value is
  known while building, that is a build error (section 2.9).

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
(section 2.7): any expression that is an `int`, a `float`, a `bool`, a
`vec3` or a `string`. An `int` is inserted as its digits, a `float` as a
decimal number, a `bool` as `1` or `0`, a `vec3` as its three numbers with a
space between them, and a `string` as its text. `\${` is the plain characters `${`. A `${...}` works inside quotes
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
unchecked. The check of section 2.9 reads raw commands, and the path and
the selector after `tracks data`.

**After `tracks data`.** The path and the selector of a per-entity value
that tracks data (section 3.1) take a `${...}` too, but only one that is
known while building. Beacon reads them every tick in a function of its
own, where no variable of the program is at hand, so a variable, a
per-entity value or a function call there is a build error.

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

**What it is read against.** The list of commands of the Minecraft version
the pack is built for, 1.21.1 unless `target` names another, with what each
one takes, word by word. It is the list the game's own data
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
| NBT path | Names joined by `.`, with quotes around a name that needs them; after a list `[0]`, `[-1]`, `[]` or `[{...}]`; `{...}` only first or straight after a name, with NBT inside it as above |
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
  block or an item with its states and components; a particle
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
  mod_commands = ["scale"]
  ```

  Each entry is the first word of a command, without the slash. A raw
  command that starts with one of them goes into the pack as it is written.
  So does the rest of a line from such a word after `run`:
  `/execute as @a run scale set pehkui:base 2 @s` is read up to `run`. A
  command of Minecraft's own can be listed too, when a mod changes what it
  takes.
- A command of a module that the project switches on with `modules`, in
  the same way: `/power`, `/origin` and `/resource` with
  `modules = ["origins"]`.

A command that is not in the list of commands, not in `mod_commands` and not
a command of a module that is switched on is an error. Its hint shows the
line to add to `beacon.toml`: the module's, for a command of Origins.

## 3. Declarations and statements

The grammar is written like this: `[ x ]` means x is optional, `{ x }` means x
repeated zero or more times, `a | b` means a or b, and words in capitals are
tokens described in section 2.

### 3.1 A file

```
file          = { top_item }
top_item      = variable | entity_value | function | entry_block | constant
              | import | json_file | power | origin | layer | resource | toggle

variable      = type NAME [ "=" expression ]
entity_value  = "entity" type NAME [ "tracks" tracked ]
tracked       = CRITERION | "data" DATA_PATH "for" SELECTOR
function      = ( type | "void" ) NAME "(" [ parameters ] ")" block
parameters    = type NAME { "," type NAME }
entry_block   = "on" ( "load" | "tick" ) block
constant      = "const" ( type | "string" ) NAME "=" expression
import        = "import" NAME { "." NAME } [ "as" NAME ]
json_file     = "json" FOLDER FILE_NAME JSON_TEXT
power         = "power" NAME "{" { setting | event | resource | toggle
                                 | "json" NAME JSON_TEXT } "}"
origin        = "origin" NAME "{" { setting | "json" JSON_TEXT } "}"
layer         = "layer" NAME "{" { setting | "json" JSON_TEXT } "}"
setting       = NAME [ "in" ] [ value { "," value } ]
value         = expression | FULL_NAME
event         = "on" EVENT [ "primary" | "secondary" ]
                { ( "every" | "cooldown" ) expression } [ "when" expression ] block
resource      = "resource" NAME expression ".." expression [ "=" expression ] [ "shown" ]
toggle        = "toggle" NAME "key" ( "primary" | "secondary" ) [ "default" expression ]

type          = "int" | "float" | "bool"
```

A `power`, an `origin`, a `layer`, a `resource` and a `toggle` are part
of the Origins module, and are a build error without it. `EVENT` is one of the words under "Power
blocks" below. `FULL_NAME` is a name with a namespace, such as
`minecraft:sweet_berries`: outside commands and JSON, a word, a `:` and a
name that can have `/` and `.` are read as one.

`FOLDER`, `FILE_NAME` and `JSON_TEXT` are described under "JSON files"
below, and `DATA_PATH` under "Per-entity values that track data".

Only declarations may appear at the top level of a file. Statements go inside
functions and entry blocks. All top-level names in one file must be different.

The expression of a `variable` and of a `constant` is worked out while
building, so it cannot use anything from the game (section 3.3).

**Top-level variables**

```
int ticks_left = 0      # set back to 0 every time the pack loads
bool running = false    # set back to false every time the pack loads
float speed = 1.5       # set back to 1.5 every time the pack loads
vec3 home = vec3(0.5, 64.0, -2.25)    # three numbers (section 4.7)
int high_score          # keeps its value across /reload and restarts
```

- A variable with a starting value is set to it every time the pack loads,
  which includes `/reload` and a server restart.
- A variable without a starting value is never reset. It reads as 0 (`false`
  for a `bool`, three zeros for a `vec3`) until something is stored in it.
- The starting value is worked out while building (section 3.3). It can be a
  number, `true`, `false`, a constant or a calculation on those, as in
  `int ticks_left = 90 * TICKS_PER_SECOND`. It cannot use another variable or
  anything else from the game: to start from such a value, set the variable
  in an `on load` block.

**Constants**

```
const int SEGMENTS = 6
const int LAST = SEGMENTS - 1
const float GAP = 0.3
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
- A constant is an `int`, a `float`, a `bool`, a `vec3` or a `string`. A
  `string` holds text (section 2.5). Only a constant can be a `string`: a variable, a per-entity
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
entity float hp tracks data Health for @a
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
- `tracks data` reads the value from the data of the entity instead,
  every tick. It is described below.
- A `float` cannot track a criterion. Minecraft counts a criterion in
  whole numbers, and a `float` is kept as its number of thousandths.
  Track an `int`, and write `float(@s.hits)` where a `float` is needed. A
  `float` can track data.
- A per-entity value can be a `vec3`, as in `entity vec3 push`
  (section 4.7). It cannot track a criterion either, and it can track
  data.
- `position`, `yaw`, `pitch` and `direction` need no declaration: every
  entity has them (section 4.8).

**Per-entity values that track data**

```
entity float hp tracks data Health for @a
entity int stacks tracks data Inventory for @a
entity bool ground tracks data OnGround for @e[type=pig]
entity vec3 speed tracks data Motion for @e[type=arrow]
entity int first_count tracks data Inventory[{Slot: 0b}].count for @a
```

- After `tracks data` comes `DATA_PATH`, a place in the data of an entity
  written as `/data get entity` takes it, then `for` and a selector. The
  path ends at the first space or `#` that is not inside brackets,
  braces or quotes, so `Inventory[{Slot: 0b}].count` is one path.
- Every tick, Beacon reads the path for each entity the selector finds,
  as `/execute as @a store result score @s ... run data get entity @s
  Health 1000` would for `hp`. This runs before anything else in the
  tick, so an `on tick` block sees the values of this tick
  (`docs/output.md`, section 5).
- An `int` or a `bool` is read as `data get` reads it without a scale: a
  number is rounded down, a list or a compound gives how many entries it
  has, and text gives how many characters. A `bool` is meant for a tag
  that is `0b` or `1b`, such as `OnGround`.
- A `float` is read with the scale 1000, so it keeps three decimal
  places. Its path has to lead to a number.
- A `vec3` reads a list of three numbers: `speed` above reads
  `Motion[0]`, `Motion[1]` and `Motion[2]`, each as a `float`.
- An entity whose data has nothing at the path reads 0. An entity that
  the selector does not find is not read, and keeps the value it had.
- The value is read as any per-entity value is (section 4.4), through a
  selector that can match one entity.
- Nothing can be stored in it. Storing into it, or into one part of a
  `vec3` that tracks data, is a build error through any selector. To
  change the entity, use a command such as
  `/data modify entity @s Health set value 10.0f`. Minecraft does not let
  a command change the data of a player.
- The path and the selector are read the way a command is (section 2.9),
  and a mistake in either is a build error. Each can hold a `${...}`
  that is known while building (section 2.8).

**Functions**

```
void dash() { ... }
int clamp(int x, int low, int high) { ... }
float area(float width, float height) { ... }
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
  know, such as `powers` for the Origins mod, is used as it is written. With
  the Origins module switched on, a file in `powers`, `origins` or
  `origin_layers` is also read the way Origins reads it, and a mistake that
  would stop the game from loading it is an error (see `docs/origins.md`).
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
  (section 3.3). An `int` is pasted as its digits, a `float` as a decimal
  number, a `bool` as `true` or `false`, a `vec3` as a list of its three
  numbers, `[0, 1.5, -0.4]`, and a `string` as its text with nothing added.
  Nothing from the game can be used.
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

**Power blocks** (Origins module)

```
power smoke {
    name "Smoke"
    on tick every 20 {
        /particle minecraft:campfire_cosy_smoke ~ ~1 ~ 0.2 0.2 0.2 0 3
    }
    json eyes { "type": "origins:night_vision", "strength": 0.6 }
}
```

- `power` starts a power block as the first word of a line at the top level
  of a file. Everywhere else it is an ordinary name. The name follows the
  rule for the name of a function, and has a table of its own: a power and
  a function of one file can share a name.
- Inside the block, each line is a setting, an `on` block or a sub-power
  written as `json`, a name and its JSON. Commands and statements go inside
  the `on` blocks, which are checked as the body of a `void` function with
  no parameters.
- The settings are `name` and `description`, which take text, `hidden`,
  which stands alone, and `loading_priority`, which takes a whole number.
  Their values are worked out while building (section 3.3). Each can be
  given once.
- The events are `tick`, `gained`, `lost`, `added`, `removed`,
  `respawned`, `chosen`, `key`, `hurt`, `kill`, `hit`, `land`, `wake`,
  `death`, `start` and `stop`. `key` is followed by `primary` or
  `secondary`. `every` goes with `tick`, and `cooldown` with `key`, `hurt`,
  `kill` and `hit`; each takes a whole number of ticks that is worked out
  while building.
- `on start` runs once whenever the power starts to apply to an entity in a
  loaded world, and `on stop` once whenever it stops; neither runs twice in
  a row. A power has one of each at most, and they take no `when` and no
  `origins` line. Beacon runs `on stop` then `on start` after `/reload` and
  when a player changes dimension. They take the sub-powers `start`, `stop`
  and `stop_death`.
- At the top level of an `on` block, a line can be an action of Origins:
  `origins`, the name of the action, and its fields as JSON, which start on
  the same line: `origins add_velocity { "y": 1.2 }`. Anywhere else it is
  an error, and so is `return` in a block that has one.
- `when` after an event takes a condition, which a `bool` expression gives,
  with or without parentheses. A word in it that is no name of the file is
  a condition of Origins, and so is a comparison of one, or of a resource of
  `@s`, with a number worked out while building. `docs/origins.md` says
  what each part becomes.
- What the block becomes, and what each event means, is in
  `docs/origins.md`. Where its files go is in `docs/output.md`.

**Origin and layer blocks** (Origins module)

```
origin fox {
    name "Fox"
    icon minecraft:sweet_berries
    impact low
    powers smoke, smoke.eyes, origins:no_shield
    choosable in origins:origin
}

layer second {
    name "Second origin"
    origins fox
}
```

- `origin` and `layer` start a block as the first word of a line at the
  top level of a file, as `power` does, and each kind has a table of names
  of its own.
- An origin has the lines `name`, `description`, `icon`, `impact`, `order`,
  `powers` and `choosable in`. A layer has `name`, `order`, `origins` and
  `hidden`. Each can be given once, but `choosable in`, which is not a
  field of the file.
- `json { ... }` in the block holds more entries of its file. A field that a
  line sets cannot be one of them.
- A power, origin or layer in a line is a Beacon name, resolved as the name
  of a function is (section 6), or a full name. A Beacon name with one
  dot more names a sub-power: `smoke.eyes`.

**Resources and toggles** (Origins module)

```
resource mana 0..100 = 100 shown
toggle flying key primary default true

power smoke {
    resource heat 0..20
    toggle lit key secondary
}

void cast() {
    if (@s.mana >= 10 && !@s.flying) {
        @s.mana -= 10
    }
}
```

- `resource` and `toggle` start a line as the first word, followed by a
  name, at the top level of a file or in a `power` block. Elsewhere they
  are ordinary names.
- Each declares a per-entity value of the file, read and stored as
  `@s.mana` (section 4.4): a resource is an `int` and a toggle a `bool`.
  Its name is one of the file's names, so no variable, function or other
  per-entity value of the file can have it.
- At the top level of a file, each is a power of its own too, which an
  origin lists by its name. In a `power` block, each is a sub-power of it,
  named `smoke.heat`, and part of that power.
- A resource has a lowest and a highest value, then `=` and the value it
  starts at, which is the lowest when it is left out, then `shown` for a
  bar on the screen. The values are whole numbers worked out while
  building. The Origins mod keeps the value, and brings a value stored
  outside them to the nearer of the two.
- A toggle has the key that flips it, `primary` or `secondary`, then
  `default` and the value it starts at, which is `false` when it is left
  out. It starts at that value each time its power is gained. It is a
  score of Beacon's, and not a `toggle` power of Apoli.

### 3.2 Statements

```
block         = "{" { statement } "}"
statement     = local | assignment | call | if | while | for
              | "break" | "continue" | return
              | context_block | command
              | constant | const_for | const_if
              | action_line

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
action_line   = "origins" ( NAME | FULL_NAME ) JSON_TEXT   (Origins module)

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
  (section 4.2). For a `float` that is down to the third decimal place:
  `1.0 / 3` is `0.333`.
- `floor`, `round`, `ceil` and `float` are worked out while building too
  when their value is (section 4.5): `const int STEPS = round(2.5 * 4)`.
  So are the maths functions (section 4.6): `const float HALF = sin(30.0)`.
- A calculation that is worked out while building has to have an answer.
  Dividing by zero is a build error, and so is a result that does not fit in
  an `int`, or in a `float` for a `float`. In the game neither stops
  anything (section 4.2).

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
- The constant that counts the steps of a `const for` is an `int`, a
  `float` or a `bool`, not a `string` and not a `vec3`.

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
  It is an `int`, a `float` or a `bool`, and its starting value is worked
  out while building. With a `float` the steps can be parts of a whole:
  `const for (float t = 0.0; t <= 1.0; t += 0.25)` makes five copies.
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
  by zero and a result that does not fit in its type. This lets a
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
           | call | "float" "(" expression ")" | "(" expression ")" | test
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

**A `float`** is a number with three decimal places. It is kept in a score as
its number of thousandths: 1.5 is the score 1500, and -0.25 is the score
-250.

- `+`, `-`, `%`, a minus sign in front and the comparisons work on those
  scores as they stand. They cost what they cost for an `int`.
- `*` and `/` give the answer to three decimal places, rounded down:
  `1.5 * 1.5` is `2.25`, `1.0 / 3` is `0.333` and `-1.0 / 3` is `-0.334`.
- The answer of `*` is right whenever it fits in a `float`, however big the
  two numbers are. Nothing overflows on the way to it.
- The answer of `/` is right whenever it fits and the number divided by is
  from -214748.364 to 214748.364. A `float` from the game beyond that gives
  a wrong answer, and the compiler cannot check for it there. A fixed number
  beyond that is a build error, unless it is a whole number: dividing by a
  whole number has no such limit.
- `%` is the remainder, with the sign rule of an `int`: `7.5 % 2` is `1.5`.
- Dividing by zero and a result that does not fit are as for an `int`: build
  errors while building, and in the game nothing stops.
- What `*` and `/` cost depends on the other number:

  | The other number | Commands |
  |---|---|
  | A whole number or an `int`: `x * 2`, `x / 4`, `x * count` | 1 |
  | A fixed number that comes to one multiplication or one division: `x * 0.5`, `x * 0.001`, `x / 0.25` | 1 |
  | Another fixed number: `x * 1.5`, `x / 0.3` | 7 |
  | A fixed number with many digits: `x * 99999.999`, `x / 5000.001` | 11 to multiply, 19 to divide |
  | A `float` from the game: `x * y`, `x / y` | 13 to multiply, 19 to divide |

  A fixed number is one that is known while building: a number, a constant,
  or a calculation on those.
- `*=` and `/=` on a per-entity value work through a selector that can match
  several entities when they come to one command, the first two rows of the
  table: `@a.reach *= 2`. With any other number it is a build error, because
  the sum takes several commands for each entity. Do it inside an `as`
  block, as in `as @a { @s.reach *= 1.5 }`.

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

With the Origins module, two more tests ask about a power and an origin:

```
if (power @s smoke) { ... }
if (!power @s smoke.eyes && origin @s fox) { ... }
if (origin @s fox in extra || power @a origins:no_shield) { ... }
```

- `power`, a selector, and a power: true when an entity the selector finds
  has the power.
- `origin`, a selector, and an origin, then `in` and a layer, which can be
  left out: true when a player the selector finds has that origin in that
  layer. Without `in`, the layer is the one Origins shows, `origins:origin`.
- The power, origin and layer are named as in the lines of a block
  (section 3.1): a Beacon name, `smoke.eyes` for a sub-power, or a full
  name.
- `power` and `origin` start a test only when a selector follows them.
  Otherwise they are ordinary names. The selector can hold `${...}`.
- Unlike the tests above, they do not need parentheses of their own, but
  they go inside the parentheses of a condition or of a value like any
  other.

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

A value that tracks data (section 3.1) is read the same way. Nothing can
be stored in it.

Where an entity is and how it is turned are read and stored the same way,
with names that need no declaration: `@s.position`, `@s.yaw`, `@s.pitch`
and `@s.direction` (section 4.8).

### 4.5 Whole numbers and numbers with decimal places

**An `int` is used where a `float` is wanted.** Nothing has to be written
for it.

```
float speed = 2          # 2.0
speed = speed + count    # `count` is an `int`
if (speed < 3) { ... }
float half = area(count, 0.5)
```

- That holds for the value stored in a `float`, for an argument, for the
  value a function gives back, and for the other side of `+`, `-`, `*`, `/`,
  `%` and a comparison when one side is a `float`.
- In the game it is one command, which multiplies the score by 1000. A
  number that is known while building costs nothing.
- An `int` above 2147483 or below -2147483 does not fit in a `float`. While
  building that is a build error. In the game the score wraps round.
- `float(n)` says the same thing in words: it makes a `float` of an `int`.
  It is there for a sum of two `int`s that should keep its decimal places,
  as the next point shows. `float(x)` of a `float` is `x`.

**Dividing two `int`s** gives an `int`, rounded down, also where a `float`
is wanted: `float half = 7 / 2` is 3.0, not 3.5. The build warns about a
division like that.

```
float half = count / 2           # warning: rounds down first
float half = float(count) / 2    # keeps the decimal places
float half = float(count / 2)    # rounds down, and says so: no warning
```

**A `float` is never used as an `int` without saying how to round it.**

| Call | Gives | `2.5` | `-2.5` | `2.1` | `-2.7` |
|---|---|---|---|---|---|
| `floor(x)` | the whole number below, or `x` itself | 2 | -3 | 2 | -3 |
| `round(x)` | the nearest whole number; a half goes up | 3 | -2 | 2 | -3 |
| `ceil(x)` | the whole number above, or `x` itself | 3 | -2 | 3 | -2 |

- Each takes one `float` and gives an `int`. An `int` in their place is a
  build error: it is whole already.
- In the game `floor` is one command, and `round` and `ceil` are four.
- `floor`, `round` and `ceil` are functions that are part of Beacon. Their
  names are not reserved: a variable can be called `round`. A function that
  a file declares under one of these names is the one a call in that file
  means. `float` is a reserved word.
- They give a value, so a call on a line of its own is a build error.
- There is no `int(x)` and no `bool(x)`. To make a `bool` of a number,
  compare it: `x != 0`.

### 4.6 Maths functions

Nine more functions are part of Beacon. Like `floor`, they are called by
name.

| Call | Gives | Example |
|---|---|---|
| `abs(x)` | `x` without its sign | `abs(-2.5)` is 2.5 |
| `min(a, b)` | the smaller of the two | `min(3, 7)` is 3 |
| `max(a, b)` | the larger of the two | `max(3, 7.5)` is 7.5 |
| `clamp(x, low, high)` | `x`, but not below `low` and not above `high` | `clamp(15, 0, 10)` is 10 |
| `lerp(a, b, t)` | the number that is the share `t` of the way from `a` to `b` | `lerp(10.0, 20.0, 0.25)` is 12.5 |
| `sqrt(x)` | the square root of `x` | `sqrt(6.25)` is 2.5 |
| `sin(angle)` | the sine of an angle in degrees | `sin(30.0)` is 0.5 |
| `cos(angle)` | the cosine of an angle in degrees | `cos(60.0)` is 0.5 |
| `atan2(y, x)` | the angle, in degrees, of the direction that goes `x` along and `y` up | `atan2(1.0, 1.0)` is 45.0 |

Types:

- `abs`, `min`, `max` and `clamp` give an `int` when every argument is an
  `int`. With a `float` among the arguments, the others are used as
  `float`s and the result is a `float`.
- `lerp`, `sqrt`, `sin`, `cos` and `atan2` work on `float`s and give a
  `float`. An `int` argument is used as a `float`.
- An argument that is not a number is a build error, and so is the wrong
  number of arguments.

What each one means:

- `clamp(x, low, high)` is `min(max(x, low), high)`, so `high` wins when
  `low` is the larger one. When both are known while building, that is a
  build error.
- `lerp(a, b, t)` is `a + (b - a) * t`. The share is not kept between 0 and
  1: `lerp(10, 20, 2)` is 30. The product rounds down as `*` does
  (section 4.2).
- An angle is in degrees, as Minecraft's own rotations are. `sin` and `cos`
  take any angle, also one below zero or beyond a full turn.
- `atan2` gives an angle from -180 to 180: 0 along `x`, 90 along `y`.
  `atan2(0, 0)` is 0.
- `sqrt` of a number below zero is a build error when the number is known
  while building. In the game it gives 0.

How exact the answer is:

| Function | Its answer |
|---|---|
| `abs`, `min`, `max`, `clamp` | exact |
| `lerp` | exact when the true answer has no more than three decimal places, and otherwise rounded down in the product |
| `sqrt` | within 0.001 of the true root, and exact when the true root has no more than three decimal places. About 99 answers in 100 are the true root rounded down, as `sqrt(2)` is 1.414, and the rest are 0.001 above that |
| `sin`, `cos` | within 0.0006. About 97 answers in 100 are the nearest number with three decimal places. The round ones are exact: `sin(0)` is 0.0, `sin(30)` is 0.5, `sin(90)` is 1.0 |
| `atan2` | within 0.005 of a degree. The eight directions along the axes and the diagonals are exact |

All nine are worked out while building when their arguments are known, so a
constant can use them: `const float HALF = sin(30.0)`. The value is the one
the game would give for the same arguments, to the last digit.

What they cost in the game:

| Function | Commands |
|---|---|
| `abs`, `min`, `max` | 1 |
| `clamp` | 2 |
| `lerp` | 3 and the multiplication (section 4.2): 4 with a share such as `0.5` or `0.1`, 10 with another fixed share and 16 with a share from the game |
| `sqrt` | 32 |
| `sin`, `cos` | 19 each |
| `atan2` | 40 |

- The counts for `abs`, `min`, `max` and `clamp` are for a value that is
  already where the answer goes, as in `x = clamp(x, 0, 10)`. Copying it
  there first is one more.
- `sqrt`, `sin`, `cos` and `atan2` are functions of their own in the built
  pack, and a pack only gets the ones it uses. The counts include putting
  the arguments in, the call and taking the answer out.
- None of them needs anything but scores: no entity, no storage and no
  loaded chunk.

Like `floor`, these names are not reserved, a function that a file declares
under one of them is the one a call in that file means, and a call on a line
of its own is a build error.

**Random numbers.** `random(low, high)` is a number from `low` to `high`,
both included, that the game draws each time the call runs. It is Minecraft's
`random value` command, and works the same way as the functions above: it is
called by name, the name is not reserved, and a function of the same file
with that name comes first.

```bcon
const int SIDES = 6

void roll() {
    int die = random(1, SIDES)
    float pitch = random(0.85, 1.1)
    if (random(0, 9) == 0) {
        /say one time in ten
    }
}
```

```mcfunction
execute store result score #main:roll.die mypack.vars run random value 1..6
execute store result score #main:roll.pitch mypack.vars run random value 850..1100
```

- `low` and `high` are worked out while building, because the command takes
  its range as it is written. A variable, a per-entity value or another
  `random` in them is a build error.
- The answer is an `int` when both numbers are `int`s. With a `float` among
  them it is a `float`, drawn in steps of 0.001: `random(0.85, 1.1)` is any
  of 0.850, 0.851 and so on up to 1.100. For steps of 0.01, as in
  `random(85, 110) * 0.01`, draw a whole number and multiply it.
- A range of one number, such as `random(3, 3)`, is that number, and nothing
  is drawn. A lowest number above the highest is a build error, and so is a
  range of more than 2147483646 numbers, which Minecraft refuses. For a
  `float` each step of 0.001 counts as one number.
- Each call is a draw of its own: `random(1, 6) + random(1, 6)` is two dice.
  `@a.roll = random(1, 6)` draws once and gives every player that number,
  because the right-hand side is worked out once (section 4.4). Inside
  `as @a`, each player gets a number of their own.
- It costs one command, and needs Minecraft 1.20.2 or newer.
- It can only be used where code runs in the game, so not in a constant, a
  `const if` or anything else that is worked out while building.

### 4.7 Vectors

A `vec3` is three `float`s kept together: a place, a direction or a speed in
the world. Its parts are called `x`, `y` and `z`.

```
vec3 home = vec3(0.5, 64.0, -2.25)     # a top-level variable
vec3 velocity                          # all three parts are 0 until something is stored
const vec3 UP = vec3(0.0, 1.0, 0.0)    # a constant
entity vec3 push                       # a value of its own for each entity

vec3 between(vec3 a, vec3 b) {         # a parameter, and what a function gives back
    return (a + b) / 2
}
```

- `vec3(x, y, z)` makes a vector of three numbers. An `int` among them is
  used as a `float`.
- `home.y` is one part, a `float` in every way: it can be read, stored into
  and changed, as in `home.y += 1.5`.
- A `vec3` is a value in the game, like a `float`. In the built pack it is
  three scores (see [what the built datapack looks like](output.md)).
- A `vec3` variable without a starting value keeps its three numbers across
  `/reload`, as any variable does.
- A per-entity `vec3` cannot track a criterion: Minecraft counts one as
  one whole number. It can track data, a list of three numbers such as
  `Motion` (section 3.1).

**The operators.** In the table `a` and `b` are `vec3`s and `n` is a number.

| Expression | Gives |
|---|---|
| `a + b`, `a - b` | a `vec3`: the parts added or subtracted one by one |
| `-a` | a `vec3`: each part with its sign turned |
| `a * n`, `n * a` | a `vec3`: each part times `n` |
| `a / n` | a `vec3`: each part divided by `n` |
| `a += b`, `a -= b` | changes `a` by a `vec3` |
| `a *= n`, `a /= n` | changes `a` by a number |

- Each part is worked out as the same sum on `float`s would be
  (section 4.2): `*` and `/` round down to three decimal places.
- Anything else is a build error that says what to write instead: `a * b`
  (there are `dot` and `cross`), `n / a`, `a + n`, `%`, and every comparison.
  Compare the parts, as in `a.y < b.y`, or the lengths, as in
  `length(a - b) < 0.5`.
- A `vec3` is not a `bool`: `if (velocity)` is a build error.

**The functions.** Four functions for vectors are part of Beacon, and `lerp`
takes vectors too.

| Call | Gives | Example |
|---|---|---|
| `dot(a, b)` | a `float`: the dot product, `a.x * b.x + a.y * b.y + a.z * b.z` | `dot(vec3(1.0, 2.0, 3.0), vec3(4.0, 5.0, 6.0))` is 32.0 |
| `cross(a, b)` | a `vec3` at right angles to both: `(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x)` | `cross(vec3(1.0, 0.0, 0.0), vec3(0.0, 1.0, 0.0))` is `vec3(0.0, 0.0, 1.0)` |
| `length(v)` | a `float`: how long the vector is | `length(vec3(3.0, 4.0, 0.0))` is 5.0 |
| `normalize(v)` | a `vec3` of length 1 that points the same way | `normalize(vec3(3.0, 4.0, 0.0))` is `vec3(0.6, 0.8, 0.0)` |
| `lerp(a, b, t)` | a `vec3`: the share `t` of the way from `a` to `b`, part by part | `lerp(vec3(0.0, 0.0, 0.0), vec3(2.0, 4.0, 8.0), 0.25)` is `vec3(0.5, 1.0, 2.0)` |

- `normalize` of the vector whose parts are all 0 is that same vector: it
  points nowhere.
- `lerp` on vectors needs a `vec3` for both `a` and `b`, and a number for
  `t`.
- An argument of the wrong type is a build error, and so is the wrong number
  of arguments.
- `dot`, `cross`, `length` and `normalize` are not reserved words. As with
  the maths functions, a function that a file declares under one of these
  names is the one a call in that file means, and a call on a line of its
  own is a build error. `vec3` is a reserved word.

How exact the answer is:

| Sum | Its answer |
|---|---|
| `+`, `-`, a minus sign in front | exact |
| `*`, `/`, `dot`, `cross`, `lerp` | each product and each division rounds down, as for a `float` |
| `length` of a vector with no part beyond 2000.0 either way | the true length rounded down, or 0.001 above that. Exact when the true length has no more than three decimal places: `length(vec3(3.0, 4.0, 0.0))` is 5.0 |
| `length` of a longer vector | within 8 parts in 100000 of the true length: a length of 10000 is within 0.8 |
| `normalize` | each part within 0.0006 of the true one, for a vector of any size. About 99 parts in 100 are the nearest number with three decimal places |

A length beyond 2147483.647 does not fit in a `float`. While building that
is a build error. In the game the number that comes out has no meaning.

What they cost in the game:

| Sum | Commands |
|---|---|
| `a += b`, `a -= b` | 3 |
| `a *= n`, `a /= n` | three times what `*` or `/` costs for a `float` (section 4.2): 3 with a whole number or a number such as `0.5`, 21 with another fixed number, and with a `float` from the game 39 to multiply and 57 to divide |
| `a + b`, `a - b`, `a * n`, `a / n` stored somewhere else | 3 more, which copy the parts |
| `dot(a, b)` | 44: three multiplications and two additions |
| `cross(a, b)` | 87: six multiplications and three subtractions |
| `lerp(a, b, t)` | three times what it costs for a `float` (section 4.6): 12 with a share such as `0.5` or `0.1`, 48 with a share from the game |
| `length(v)` | 58 |
| `normalize(v)` | 57 |

- `length` and `normalize` are functions of their own in the built pack, as
  `sqrt` is, and a pack only gets the ones it uses. The counts include
  putting the three numbers in, the call and taking the answer out.
- The counts for `dot` and `cross` are for two vectors from the game. A
  fixed vector costs less, part by part.
- None of them needs anything but scores.

**Every part is worked out before the first is stored.** A value can read
the vector it is stored into:

```
a = vec3(a.y, a.x, 0.0)     # swaps x and y
a = cross(a, b)
a *= a.y
```

**While building.** A `vec3` whose three numbers are known is worked out
while building, and so is every sum and function above on such vectors. A
constant can be a `vec3`:

```
const vec3 UP = vec3(0.0, 1.0, 0.0)
const vec3 FORWARD = vec3(0.0, 0.0, 1.0)
const vec3 SIDE = cross(UP, FORWARD)                     # vec3(1.0, 0.0, 0.0)
const float REACH = length(vec3(3.0, 4.0, 0.0))          # 5.0
```

- `UP.y` is a `float` constant.
- `length` and `normalize` give the value the game would give for the same
  numbers, to the last digit.
- The starting value of a top-level `vec3` variable is worked out the same
  way, so it cannot use anything from the game.
- The constant that counts the steps of a `const for` cannot be a `vec3`.
  Count with a number and make the vector from it in the body.

**In a command.** `${...}` takes a `vec3` and writes its three numbers with
a space between them, which is how Minecraft writes a place:

```
/particle minecraft:flame ${home} 0 0 0 0 1
/summon minecraft:marker ${@s.position + UP * 2}
```

- Each number is written as a `float` is (section 2.7). With `home` as
  above, the first line runs `particle minecraft:flame .5 64 -2.25 0 0 0 0 1`.
- A whole number is written without a point, and Minecraft reads a whole
  `x` or `z` of a place as the middle of that block: `tp @s 8 64 -3` goes to
  8.5 64 -2.5. A vector from the game seldom has a whole `x`, but when it
  does, the entity lands half a block off. To put an entity at a vector,
  store it in `position` (section 4.8), which has no such surprise. After a
  `~` or a `^` a whole number is exact.
- The same goes for a header, a test, a selector and a move (section 2.8),
  as in `positioned ${home} { ... }`.
- Where Minecraft wants the place of a block, it wants whole numbers. Write
  the parts rounded: `${floor(home.x)} ${floor(home.y)} ${floor(home.z)}`.
- In a JSON file a `vec3` is written as a list: `[0, 1, 0]`.

### 4.8 Where an entity is, how it is turned and how it is drawn

Every entity has six values that Beacon knows without a declaration. The
last two are for display entities.

| Name | Type | Reading it gives | Storing into it |
|---|---|---|---|
| `@s.position` | `vec3` | where the entity is: the middle of its feet | moves the entity there |
| `@s.yaw` | `float` | the angle it is turned to the side, in degrees: 0 is south, 90 west, 180 or -180 north and -90 east | turns it |
| `@s.pitch` | `float` | the angle it looks up or down, in degrees: -90 is straight up, 0 level and 90 straight down | tilts it |
| `@s.direction` | `vec3` | the vector of length 1 along which it looks | turns it to look along the vector, which can have any length |
| `@s.scale` | `vec3` | the size a display entity is drawn at, along each of its axes: 1.0 is its normal size | makes it that size |
| `@s.translation` | `vec3` | how far from its place a display entity is drawn, in blocks, along its own axes | moves the drawing |

```
vec3 here = @s.position
float height = @s.position.y
@s.position = home                     # go there
@s.position += velocity                # move by a vector
@s.position.y = 70.5                   # change one part and keep the others
@s.yaw += 5                            # turn 5 degrees
@e[tag=part].position += velocity      # move every one of them
vec3 ahead = @s.position + @s.direction * 2.5
@s.direction = home - @s.position      # look at a place
@s.scale = vec3(0.3, 0.3, 0.3)         # a display entity a third of its size
@s.translation = vec3(-0.15, -0.15, -0.15)
@s.scale *= 1.1                        # a tenth larger
```

- These are the numbers Minecraft keeps for the entity: its `Pos` and its
  `Rotation`, the same angles as in `/tp` and `/execute rotated`.
- `@s.position.y` and `@s.direction.x` are the parts, as for any `vec3`.
- **Reading** needs a selector that can match only one entity, as a
  per-entity value does (section 4.4).
- A number that is read is rounded down to three decimal places, as a
  `float` is. A place beyond 2147483.647 blocks from the middle of the world
  does not fit.
- `yaw` is the number as Minecraft holds it. Beacon does not bring it into
  a range, and `sin`, `cos` and `direction` take any angle.
- `direction` is worked out from the two angles:
  `(-sin(yaw) * cos(pitch), -sin(pitch), cos(yaw) * cos(pitch))`. Each part
  is within 0.002 of the true one. `@s.direction.y` on its own only works
  out what that part needs.
- **Storing** may go through any selector. `=`, `+=` and `-=` on
  `position`, `yaw` and `pitch` then move or turn every entity the selector
  finds: with `+=` each one from where it is. `*=`, `/=` and `%=` read the
  old number first, so they need a selector that can match only one entity.
  So do all of them but `=` on `scale` and `translation`, which Minecraft
  can only set.
- Moving an entity keeps the way it is turned, and turning it keeps where it
  is. An entity stays in its own dimension.
- **A direction** is stored whole and with `=` only. The entity turns to
  look along the vector, however long it is. `@s.direction += turn` would
  read the direction first: write that out, as
  `@s.direction = @s.direction + turn`. How a vector of length 0 turns an
  entity has not been tried.
- **`scale` and `translation`** are the `transformation` of a block, item
  or text display. On another entity reading them gives 0 and storing
  them does nothing. A display entity glides to a new size or offset over
  the ticks of its `interpolation_duration`, which is set where it is
  summoned, as in
  `/summon minecraft:block_display ~ ~ ~ {interpolation_duration:3}`.
  Without one, the change shows at once. `translation` is along the
  entity's own axes, so it turns with the entity, and a block display is
  drawn from its corner: half its size back puts it around its place, as
  in the example above.
- Minecraft keeps `yaw`, `pitch`, `scale` and `translation` less exactly
  than a `float`, so one of them can read back one thousandth lower than
  the number that was stored: a scale of 0.35 reads as 0.349. A size that
  changes every tick is best kept in a variable or a per-entity value and
  stored from there.
- A per-entity value that a file declares as `position`, `yaw`, `pitch`,
  `direction`, `scale` or `translation` is the one the name means in that
  file, so a pack written before these names existed builds as it did.

What it costs in the game:

| Line | Commands |
|---|---|
| Reading `position` | 3, one for each part |
| Reading one part of `position`, `yaw` or `pitch` | 1 |
| Reading `direction` | 88: two angles, two sines and two cosines |
| Reading `direction.y` | 22 |
| Reading `direction.x` or `direction.z` | 44 |
| Reading `scale` or `translation` | 3 |
| Storing `position`, `direction`, `scale` or `translation` from the game | 5: three numbers are stored for a line that is called with them |
| Storing one part of `position`, `yaw` or `pitch` from the game | 3 |
| Storing one part of `scale` or `translation` from the game | 4: the part, and a second line that starts the glide |
| Storing numbers that are known while building, as in `@s.yaw += 5` | 1, or 2 for one part of `scale` or `translation` |

Reading takes Minecraft's `data get` command. Storing takes `tp` for the
first four names and `data` for the last two, on a macro line when a number
comes from the game. [What the built datapack looks like](output.md) shows
them.

The example `examples/sway` is a tail of six block displays that swings
behind a player. One tick of it runs 570 commands for one player.

## 5. Types

There are five types: `int`, `float`, `bool`, `vec3` and `string`. An `int`
is used where a `float` is wanted (section 4.5). Nothing else is converted
automatically: a `float` is never used as an `int`, a number is never used
as a `bool` or the other way round, a `vec3` is never used as a number, and
text is never used as any of them. An `int`, a `float`, a `bool` and a
`vec3` are values in the game. A `string` is text that exists only while
the pack is built, so only a constant can have that type (section 3.1).

In the table a number is an `int` or a `float`. When one side is a `float`,
the other is used as a `float` too.

| Expression | Operands | Result |
|---|---|---|
| `-x` | a number | the type of `x` |
| `x * y`, `x / y`, `x % y`, `x + y`, `x - y` | two numbers | `int` for two `int`s, otherwise `float` |
| `x < y`, `x <= y`, `x > y`, `x >= y` | two numbers | `bool` |
| `x == y`, `x != y` | two numbers, both `bool`, or both `string` | `bool` |
| `floor(x)`, `round(x)`, `ceil(x)` | `float` | `int` |
| `float(x)` | a number | `float` |
| `abs(x)`, `min(a, b)`, `max(a, b)`, `clamp(x, low, high)` | numbers | `int` when every one is an `int`, otherwise `float` |
| `lerp(a, b, t)`, `sqrt(x)`, `sin(x)`, `cos(x)`, `atan2(y, x)` | numbers | `float` |
| `vec3(x, y, z)` | three numbers | `vec3` |
| `v.x`, `v.y`, `v.z` | `vec3` | `float` |
| `-v` | `vec3` | `vec3` |
| `v + w`, `v - w` | two `vec3`s | `vec3` |
| `v * n`, `n * v`, `v / n` | a `vec3` and a number | `vec3` |
| `dot(v, w)` | two `vec3`s | `float` |
| `cross(v, w)` | two `vec3`s | `vec3` |
| `length(v)` | `vec3` | `float` |
| `normalize(v)` | `vec3` | `vec3` |
| `lerp(v, w, t)` | two `vec3`s and a number | `vec3` |
| `!x` | `bool` | `bool` |
| `x && y`, `x \|\| y` | `bool`, `bool` | `bool` |
| a Minecraft test | | `bool` |
| a call | | the function's return type |

Rules:

- The condition of `if`, `while`, `for`, `const for` and `const if` is a
  `bool`.
- A constant has the type it is declared with, and its value is of that type.
  The same goes for the starting value of a top-level variable.
- Both sides of `=` have the same type, or the left side is a `float` and
  the right side an `int`. `+=`, `-=`, `*=`, `/=` and `%=` need a number on
  both sides, and a `float` on the right needs a `float` on the left.
- With a `vec3` on the left, `+=` and `-=` need a `vec3` on the right, and
  `*=` and `/=` need a number. `%=` cannot be used on a `vec3`.
- A `vec3` cannot be compared, with `==` or with `<`.
- Each argument of a call has the type of its parameter, and the number of
  arguments matches.
- `return` gives a value of the function's return type.
- A `void` function has no value and cannot be used in an expression.
- `${...}` takes an `int`, a `float`, a `bool`, a `vec3` or a `string`, in a
  command and everywhere else it works.

## 6. Names and where they are looked up

**A single name** such as `steps` is looked up in this order:

1. variables and constants of the enclosing blocks, innermost first. The
   constant in the header of a `const for` belongs to its body.
2. the function's parameters
3. the top-level names of the same file

A function call by single name, `dash()`, means a function in the same file.
When the file has none of that name, `floor`, `round`, `ceil` and the names
of the maths functions and the vector functions mean the functions that are
part of Beacon (sections 4.5 to 4.7).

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

**A part of a `vec3`** is written like a path: `home.x`, or
`game.round.home.x`. When the names before the last dot are a variable or a
constant that is a `vec3`, and the last name is `x`, `y` or `z`, it is that
part. Any other path is read by the rules above.

**A per-entity value** follows the same two rules after the selector's dot:
`@s.lives` is declared in the same file, `@s.game.players.lives` is declared
in `src/game/players.bcon`. When no per-entity value has that name,
`position`, `yaw`, `pitch`, `direction`, `scale` and `translation` mean what
every entity has (section 4.8). A part goes after either: `@s.push.x`, `@s.position.y`.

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
0.2.0. The maths for animation of milestone 7 is in sections 4.5 to 4.8
and in version 0.3.0. What is still planned:

| Feature | Agreed form |
|---|---|
| `recursive` functions | milestone 9 |

## 9. Limits of v0.1

- Values in the game are an `int`, a `float`, a `bool` or a `vec3`, nothing
  else. Text exists only while the pack is built (section 3.3).
- A `vec3` cannot be compared, and has no remainder. `length` is exact to
  0.001 for a vector with no part beyond 2000.0 either way, and within 8
  parts in 100000 beyond that (section 4.7).
- A number that is read from an entity is rounded down to three decimal
  places, and an angle, a size or an offset can read back one thousandth
  lower than the number that was stored (section 4.8). A vector that is
  written into a command as a place lands in the middle of a block when its
  `x` or `z` is a whole number (section 4.7).
- A `float` has three decimal places and reaches 2147483.647 either way.
  Dividing by a `float` from the game is right for a divisor up to
  214748.364 either way (section 4.2).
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
6. `tracks` takes one word (section 3.1). `tracks data` takes a path,
   `for` and a selector: see point 165.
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
    needs it, with the first version that has it. Since 1.20.1 came, a
    pack for it that inserts a value from the game outside text, or uses
    `random`, meets this (item 221). In a command, the `${...}` is reported
    instead (item 229).
99. In the editor, a project is checked and completed for the version its
    `target` names, and a file outside a project for 1.21.1.

Items 100 to 121 are about numbers with decimal places (milestone 7). The
owner decided on 2026-12-12 that the type is called `float`, that it has
three decimal places, that `*` and `/` give the right answer whenever it
fits, that an `int` is used where a `float` is wanted, that going back takes
`floor`, `round` or `ceil`, that `float(n)` converts in words, and that the
build warns about `float half = 7 / 2`. These points fill in the rest:

100. **Breaking.** `float` is a reserved word. A pack that used it as a name
     no longer builds (section 2.4).
101. A number with decimal places has a digit on both sides of the point.
     One with more than three decimal places is a build error and is not
     rounded, though zeros at the end are allowed (section 2.5).
102. `*` and `/` round down to the third decimal place, as `/` does for an
     `int`: `-1.0 / 3` is `-0.334` (section 4.2).
103. `%` works on a `float`: `7.5 % 2` is `1.5` (section 4.2).
104. Dividing by a `float` from the game is right for a divisor up to
     214748.364 either way. A fixed divisor beyond that is a build error
     unless it is a whole number (section 4.2).
105. `round` sends a half up, also below zero: `round(-2.5)` is -2
     (section 4.5).
106. `floor`, `round` and `ceil` are not reserved words. A function of the
     same file with one of those names comes first, and a variable may have
     one (section 4.5).
107. `floor`, `round`, `ceil` and `float` are worked out while building when
     their value is, so a constant can use them (section 3.3).
108. `floor`, `round` and `ceil` of an `int` are build errors, and so is a
     call to one of them that does nothing with its value (section 4.5).
109. `float(x)` of a `float` is allowed and changes nothing (section 4.5).
110. `int(x)` and `bool(x)` are build errors that say what to write instead
     (section 4.5).
111. An `int` is also used as a `float` for the other side of a comparison
     and of `==`: `count < 2.5` (section 4.5).
112. `x += 0.5` on an `int` `x` is a build error, as `x = x + 0.5` is
     (section 5).
113. The warning about dividing two `int`s is given when the result of a `/`
     is used as a `float`, wherever that is: a starting value, an argument,
     the other side of a sum. `float(a / b)` gives none (section 4.5).
114. A whole number that does not fit in a `float` is a build error where a
     `float` is wanted: `float big = 3000000` (section 4.5).
115. A per-entity `float` cannot track a criterion (section 3.1). It can
     track data: see point 166.
116. The counting constant of a `const for` may be a `float` (section 3.3).
117. `*=` and `/=` on a per-entity `float` through a selector that can match
     several entities are build errors unless they come to one command
     (section 4.2).
118. A `float` that is known while building is pasted in with no more digits
     than it needs, and a whole one without a point: `2`, not `2.0`. That
     holds in a command, in text and in a JSON file (section 2.7).
119. A `float` from the game is inserted as Minecraft writes a decimal
     number: `.3` for 0.3, and for about one number in seven above 1 a tail
     of digits, as in `4.068000000000001`. Beacon does not tidy that up,
     because that would take several more commands for each number
     (section 2.7).
120. A `float` is not rounded for a place where Minecraft wants a whole
     number. Write `${round(x)}` (section 2.7).
121. The messages about `+`, `-` and the other arithmetic operators now say
     "a number" where they said "an `int`".

Items 122 to 135 are about the maths functions (task 7.4). The owner decided
on 2026-12-12 that they are called by their bare names, which are not
reserved, that an angle is in degrees, and that `sin` and `cos` are worked
out with sums on scores. The task list names the nine functions. These
points fill in the rest:

122. The order of the arguments: `clamp(x, low, high)`, `lerp(a, b, t)` and
     `atan2(y, x)` (section 4.6).
123. `abs`, `min`, `max` and `clamp` give an `int` when every argument is an
     `int`, and a `float` otherwise. The other five always give a `float`,
     and an `int` argument is used as one.
124. `min` and `max` take two arguments, not more.
125. `clamp` with a fixed `low` above a fixed `high` is a build error. With
     values from the game, `high` wins.
126. `lerp` does not keep its share between 0 and 1.
127. `sqrt` of a number below zero is a build error when the number is known
     while building, and gives 0 in the game.
128. `sqrt` is within 0.001 of the true root. About 1 answer in 100 is 0.001
     above the true root rounded down. A root with three decimal places or
     fewer is exact.
129. `sin` and `cos` are within 0.0006 and take sixteen commands each. About
     3 answers in 100 are not the nearest number with three decimal places.
     One more command would bring that to about 1 in 100.
130. `atan2` gives an angle from -180 to 180, is within 0.005 of a degree,
     and gives 0 for two zeros.
131. A maths function that is worked out while building gives the value the
     game would give, not the nearest one to the true value.
132. A call that does nothing with its value is a build error, as for
     `floor`.
133. `abs` of -2147483648, or of -2147483.648 for a `float`, is a build
     error while building and gives the same number back in the game.
     `atan2` with that number as an argument gives an angle that means
     nothing.
134. `sqrt`, `sin`, `cos` and `atan2` are functions of their own in the
     built pack, under `_beacon/built-in/`, and their scores start with
     `#built-in:` (`docs/output.md`, sections 2, 3.1 and 6).
135. How many commands each one takes (section 4.6).

For vectors (task 7.5) the owner decided on 2026-12-13 that the type is
`vec3`, written `vec3(x, y, z)` with the parts `.x`, `.y` and `.z`; that
`+`, `-`, `*` and `/` are signs and `dot`, `cross`, `length` and `normalize`
are plain functions; that where an entity is is read and stored like a
per-entity value, `@s.position`, with Beacon writing the `tp`; that `${v}`
writes the three numbers of a vector; and that an entity has `yaw`, `pitch`
and `direction` as well. These points fill in the rest:

136. `vec3` is a reserved word. `dot`, `cross`, `length`, `normalize`,
     `position`, `yaw`, `pitch`, `direction`, `x`, `y` and `z` are not
     (section 2.4).
137. A number may stand on either side of `*` and only on the right of `/`.
     `a * b`, `n / a`, `a + n` and `%` are build errors (section 4.7).
138. A `vec3` cannot be compared at all: `==` is a build error too, not
     three comparisons.
139. `lerp` takes two `vec3`s and a number as well as three numbers.
140. `normalize` of the vector that is all zeros gives that vector, and is
     not an error.
141. `length` is the true length rounded down, or 0.001 above, for a vector
     with no part beyond 2000.0 either way, and within 8 parts in 100000
     for a longer one. It takes 53 commands. Its last step counts on a sum
     of scores wrapping round, which no other part of Beacon does.
142. `normalize` is within 0.0006 in each part and takes 50 commands.
143. A `length` that is worked out while building and does not fit in a
     `float` is a build error.
144. Every part of a value is worked out before the first part is stored.
145. A `vec3` in `${...}` is its three numbers with one space between them.
     In a JSON file it is a list. A whole number is written without a
     point, as for a `float`, so a place with a whole `x` or `z` means the
     middle of a block to Minecraft.
146. A per-entity `vec3` cannot track a criterion, and the constant that
     counts the steps of a `const for` cannot be a `vec3`. A `vec3` can
     track data: see point 167.
147. A `vec3` is three scores, named after the variable with `.x`, `.y` and
     `.z` added, and a per-entity `vec3` is three objectives. A function
     gives a `vec3` back in `#return.x`, `#return.y` and `#return.z`
     (`docs/output.md`, section 3).
148. A per-entity value that a file declares as `position`, `yaw`, `pitch`
     or `direction` comes before what every entity has (section 4.8).
149. `position` is the entity's `Pos` and `yaw` and `pitch` are its
     `Rotation`, in Minecraft's own degrees and directions. `yaw` is not
     brought into a range.
150. A part can be read and stored: `@s.position.y = 70.5`. `direction` and
     its parts can only be read.
151. What is read is rounded down to three decimal places. An entity that
     is not there reads as 0.
152. `=`, `+=` and `-=` on `position`, `yaw` and `pitch` work through a
     selector that finds several entities. `*=`, `/=` and `%=` need one
     entity, because they read first.
153. Moving an entity keeps how it is turned, turning it keeps where it is,
     and it stays in its own dimension.
154. The `tp` command that moves an entity writes every number after a `~`,
     so that a whole number is not read as the middle of a block
     (`docs/output.md`, section 6).
155. `direction` is worked out from `yaw` and `pitch` with `sin` and `cos`,
     and each part is within 0.002. One part on its own costs less than
     all three.
156. How many commands each of these takes (sections 4.7 and 4.8).

Points 157 to 164 were filled in when the helpers for display entities were
built (task 7.6, 2026-12-13). The owner chose the names `scale` and
`translation`, storing a direction, and leaving the glide to `/summon`.

157. `scale` and `translation` are `vec3`s and come after `direction` in the
     list of what every entity has. A per-entity value with one of those
     names comes first.
158. Storing either is `data merge entity @s
     {transformation:{scale:[...]},start_interpolation:0}`, with `execute as`
     before it for another selector. Every store starts a glide.
159. One part of either is stored with `data modify` and a second line that
     sets `start_interpolation`.
160. `+=`, `-=`, `*=` and `/=` on either read first, so they need one
     entity. `%=` on a whole `vec3` is a build error, as for any `vec3`.
161. Reading either is `data get` on `transformation.scale[0]` and so on.
     It rounds down, and the game keeps these numbers in 32 bits.
162. A direction is stored with `tp @s ~ ~ ~ facing ~X ~Y ~Z`, run at the
     entity. `direction` is stored whole and with `=` only. Anything else
     is a build error that says how to write it.
163. Nothing more is added for display entities: `teleport_duration`,
     `interpolation_duration` and the rest are written in `/summon`.
164. A line that stores `scale` or `translation` with a value from the
     game is a macro function of its own, as a `tp` is
     (`docs/output.md`, section 6).

Points 165 to 175 were filled in when per-entity values that track the
data of an entity were built (2026-12-13). The owner asked for them and
chose the form `tracks data <path> for <selector>`, that the entities the
selector finds are read every tick and no others, and that storing into
such a value is a build error.

165. The path ends at the first space or `#` outside brackets, braces and
     quotes, and `for` follows it. A bracket, brace or quote of the path
     that is not closed on the line is a build error at that character.
166. An `int` and a `bool` are read with no scale, as `data get` reads
     them: a number is rounded down, and a list, a compound or text gives
     how many entries or characters it has. A `float` is read with the
     scale 1000, and its path has to lead to a number.
167. A `vec3` reads `<path>[0]`, `<path>[1]` and `<path>[2]`, so a
     per-entity `vec3` can track data. It still cannot track a criterion.
168. The values are read in a function of their own, `_beacon/track`,
     which is the first entry of the tick tag: before a hand-written
     `tick.json` and before the `on tick` blocks, as setup is first on
     load (`docs/output.md`, section 5). A pack with no such value has no
     such function.
169. Each value is one line of that function, and a `vec3` three. The
     line runs for every entity the selector finds.
170. An entity whose data has nothing at the path reads 0, because a
     `data get` that fails leaves 0 in the score. This has not been tried
     in Minecraft.
171. An entity the selector stops finding keeps the value it had last,
     and an entity it never found reads 0.
172. A `${...}` in the path or the selector has to be known while
     building (section 2.8). The two are checked as the raw command
     `execute as <selector> run data get entity @s <path>` would be.
173. Storing into such a value, or into one part of a `vec3` that tracks
     data, is a build error through any selector, with a hint to use
     `/data modify`.
174. `data` after `tracks` always starts a path. No scoreboard criterion
     is called `data`.
175. An NBT path in a raw command is checked too, by the same rules as
     the path after `tracks data` (section 2.9).
176. A power block builds one `apoli:multiple` power whatever it holds,
     also with a single `on` block. The owner decided this with round 1
     of task 6.7.
177. The sub-power of an `on` block is named after its event: `tick`,
     `key_primary`, and `tick_2`, `tick_3` for the next blocks of the same
     event. A sub-power written as `json` with one of those names is a
     build error, as are the names Apoli reads as the power's own: `name`,
     `description`, `hidden`, `loading_priority`, `type` and `condition`.
178. The function of an `on` block is
     `_beacon/<path>/<power>/on-<sub-power>`, under `_beacon/` because
     nothing calls it but the power. The `on-` keeps the rule that every
     generated name has a hyphen.
179. `on tick` without `every` runs every tick: `"interval": 1`. Apoli's
     own default interval is 20.
180. A built power writes the types of Apoli as `apoli:...` and those of
     Origins as `origins:...`: `origins:action_on_callback`, which has
     the `chosen` callback that Apoli's own does not.
181. `on hit` runs as the entity that hits. The entity it hits has the tag
     `<namespace>.target` while the block runs. `on death` runs as the
     entity that dies.
182. A power block's file is laid out by Beacon, two spaces for each level.
     The lines of a sub-power written as `json` keep their own layout,
     moved left so that its `json` line's indentation is the power's.
183. The lines of an origin are the ones round 2 of task 6.7 listed. A
     layer has `name`, `order`, `origins` and `hidden`, the lines of the
     example of that round and the `order` both kinds have. Every other
     field, `loading_priority` too, goes in `json { ... }`.
184. `choosable in` takes several layers, `choosable in a, b`, and can be
     written more than once.
185. A full name such as `minecraft:sweet_berries` is one word in a line of
     settings of a block, where nothing else has a `:`. Since task 6.12 it
     is one word everywhere outside commands and JSON (point 191).
186. `icon` takes only a full name, and builds `{"id": "..."}`. `impact`
     takes only its four words, and builds 0 to 3.
187. `smoke.eyes` names a sub-power when `smoke` is a power block that has
     a sub-power `eyes`. Only otherwise is it the power `eyes` of a file
     `smoke`.
188. Origins are added to a layer block after the ones its own `origins`
     line lists, in the order of the files and of the origins in them. A
     layer that lists its origins in `json { ... }` cannot have more added.
189. A layer of the pack's own namespace that is not a `layer` block cannot
     be named after `choosable in`: Beacon would write a second file in its
     place. A layer of another namespace gets one file, shared by every
     origin that is choosable in it, with `"replace": false`.
190. A layer whose lines had a mistake is not checked against the types of
     Origins, so that a field the mistake left out is not reported too.
191. A full name, such as `origins:no_shield`, is one word wherever the
     language reads words. Outside commands and JSON a `:` has no other
     use, so this changes no program that built before. After a command
     that is not continued, a line such as `NoAI:1b` is now reported as a
     full name where a statement was expected.
192. `power @s smoke` is true when at least one entity the selector finds
     has the power, which is what `/power has` counts. `origin @s fox` is
     the same for players and `/origin has`.
193. Inside parentheses, a word such as `in` right after a name is a word of
     the language, not the start of a move, so that `origin @s fox in extra`
     reads as one test. A move never starts after a name.
194. A full name of the pack's own namespace in a test is checked to be a
     power, origin or layer of the pack, as one in a JSON file is.
195. Both sides of `&&` and `||` run the command of a power or origin test,
     before the conditions are tested. The commands change nothing.
196. A `resource` or `toggle` line at the top level of a file is a power
     with no name or description of its own, so it is hidden on the screen
     where a player chooses an origin. A bar that `shown` asks for is still
     drawn.
197. `shown` draws the bar Origins draws by default, the first of its
     picture of bars. A bar of another look, and the actions Apoli runs at
     the lowest and highest values, have no syntax yet.
198. Storing a whole number into a resource is `resource set`, and adding or
     taking one away is `resource change`. Anything else is worked out into
     a score and put in with `resource operation`, which divides rounding
     down, as the scoreboard does.
199. `/resource` changes one entity. Storing through a selector that can find
     more runs the command `as` each of them, with the value worked out once
     before.
200. Reading a resource that the entity does not have gives 0, as a command
     that fails does. Storing into one does nothing.
201. A toggle at the top level of a file is a `multiple` power with the
     sub-powers `key` and `gained`. In a `power` block it is two sub-powers,
     named after it: `lit` for the key and `lit_gained`.
202. A toggle's key flips the value with one command: an entity without
     the score reads as `false`, so its first press makes it `true`.
203. In a `when`, a name the file declares, or one an `import` brings in,
     comes before a condition of Origins of the same name: with
     `bool sneaking` in the file, `sneaking` is that variable.
204. Which words are conditions of Origins is read from the build's data:
     the entity conditions of its namespace `apoli` with no fields, and
     those whose only fields are `comparison` and `compare_to`. A word that
     is not one is an error, with the nearest word as the hint.
205. A comparison has the word or the resource on either side:
     `6 < health` is written as `health > 6`. The other side is worked out
     while building. A `float` is written as a decimal number, and is an
     error against a condition that takes whole numbers.
206. Any other part of a `when` is a function under `_beacon/`, named
     after the sub-power: `when-tick`, then `when-tick-2` for a second
     part. Parts next to each other in one `&&` or `||` that Origins cannot
     test make one function. It is checked as the body of a function that
     returns a `bool`, and gives back 1 or 0 with `return`.
207. `&&` and `||` become `all_of` and `any_of`, which Apoli registers;
     `and` and `or` are their other names. `!` before a condition of
     Origins or a group is `"inverted": true`.
208. `origins` is not a reserved word. It starts an action line when it is
     the first word on a line inside a block of code and a name follows
     it; in the block of a layer it is still the line that lists origins.
     Directly in a `power` block, the line is an error that says it goes
     in an `on` block.
209. The name of an action without a namespace is in the build's default
     namespace, `apoli`. A full name is written as it is, and one of
     another mod is not checked.
210. The JSON after the name has the action's fields and no `type`, which
     is an error. Its lines are laid out again inside the power's file, as
     those of a sub-power are.
211. The code of an `on` block with action lines is cut at each of them.
     Each run of code is a function: the first is named after the
     sub-power, `on-tick`, and the next ones `on-tick-2`, `on-tick-3`.
     A run with no code makes no function. The sub-power runs them and the
     actions in order, with Apoli's `and`. A block that is one action, or
     one run of code, has no `and`.
212. A variable declared above an action keeps its value below it, since
     both runs are one block of code and its score is the same. Each run
     starts as the entity of the event, where it is then.
213. `return` in a block with an action line is an error, because the
     action and the code after it would still run. `break` and `continue`
     are only inside loops, which cannot hold an action line.
214. `on start` and `on stop` share a score per power, named
     `<namespace>.<file>.<power>-started`, which is 1 once `on start` has
     run. Each first tests it and leaves when it would run twice in a row,
     then sets it. The score is kept by the world, so it lasts across a
     restart of the server.
215. `on start` runs on Apoli's `gained`, `added` and `respawned`, and
     `on stop` on `lost`, `removed` and the power type `action_on_death`.
     The build's data says which, under `[life]`. Their sub-powers are
     `start`, `stop` and `stop_death`, and are written once, where the
     first of the two blocks is.
216. With only one of the two blocks, the other is made with no code, so
     that the score is set back and the first runs again.
217. A power has one `on start` and one `on stop`. `when` on either is an
     error, and so is an `origins` line in one, since Beacon runs them
     itself after `/reload` and on changing dimension, where an action of
     Origins has no event to run on. `every` and `cooldown` are errors on
     them, as on every event they do not go with.
218. After `/reload`, and when the world loads, a function in the load tag
     runs `on stop` then `on start` as each entity whose score is 1, at
     it. Its powers may have changed on disk.
219. A player who changes dimension runs `on stop` then `on start`, at
     where it arrives, through an advancement with the trigger
     `minecraft:changed_dimension` whose reward is a function. The
     function takes the advancement away again first, so that the next
     change runs it too. This was the owner's choice on 2026-12-14. A
     non-player entity that changes dimension is left to Apoli's `removed`
     and `added`.
220. `random` cannot be used where a value is worked out while building:
     a constant, a `const if`, a `${...}` in text or JSON, or the range of
     another `random`. The message says that it draws its number while the
     game runs. A `const for` copies a `random` like any other line, so each
     copy draws in the game.

Items 221 to 224 are about Minecraft 1.20.1, which was added on 2026-12-15
at the owner's request, "Add 1.20.1 compatibility". The choices were made
while it was built and were not put to the owner one by one.

221. A pack for 1.20.1 cannot have a value from the game in `${...}`, other
     than in text (item 225), nor `random(low, high)`: 1.20.1 has neither
     macro functions nor the `random` command, which both came with 1.20.2.
     Item 98 reports them. A `${...}` that holds a constant or text works,
     since it is written in while building.
222. Everything else builds for 1.20.1 as it does for 1.21.1, apart from
     leaving a block early, which 1.20.1 has to write without `return run`
     (section 8 of `docs/output.md`). The program does the same.
223. A `json` declaration names its folder as 1.21 does for every target,
     and a pack for 1.20.1 puts the file into the folder 1.20.1 reads, such
     as `predicates` for `json predicate`. A folder written with the name
     1.20.1 reads, such as `json predicates`, also works for 1.20.1, but is
     warned about for 1.21.1.
224. Raw commands in a pack for 1.20.1 are read against the commands of
     1.20.1. The options of a particle follow its name as separate words,
     as 1.20.1 reads them, and their number and whether each is a number
     is checked.

Item 225 was the owner's choice on 2026-12-15, over keeping such a value a
build error. Items 226 to 229 are the details, which were chosen while it
was built and were not put to the owner one by one.

225. In a pack for 1.20.1, a value from the game in the words of the text
     that `tellraw`, `title` or `bossbar` shows is written as the score that
     holds it, `{"score":{"name":"#main:kills","objective":"mypack.vars"}}`,
     which the game fills in when the command runs. Other commands that
     take text, such as `team modify` and `scoreboard objectives`, keep
     their text as it is, so a value cannot stand in them.
226. The words of text are a string where text goes, the value of
     `"text"`, and the items of `"extra"` and of `"with"`. A string becomes
     a list of its pieces, or its pieces take its place in the list it is
     in. An object keeps its style, has `""` for its text, and has the
     pieces first in its `"extra"`. Each item of `"with"` stays one piece of
     text, since each is one argument of the `translate`. The JSON of text
     Beacon takes apart is written again without spaces. A value anywhere
     else in text, such as in `"color"`, in a `"hoverEvent"` or in a
     `"selector"`, is a build error, and so is a value in text that Beacon
     cannot read as JSON.
227. Only an `int` or a `bool` can be shown so. A `bool` shows 1 or 0, as
     the macro line of 1.21.1 does. A `float` or a `vec3` is a build error,
     since a score holds the number of thousandths; the hint names
     `round(...)`.
228. A value that is worked out first goes into a temporary score, as for
     a macro line. A per-entity value is copied into one that is set to 0
     first, so that an entity with no score, or none at all, shows 0, as
     1.21.1 does, and not nothing.
229. In a command, a value from the game that 1.20.1 cannot have is
     reported at its `${...}`, with what can be done. In the header of a
     block, a test, a selector or the move of a loop, it is reported as
     item 98 says, at the first function that needs a macro line.

Two points that were open after milestone 3 were decided by the owner on
2026-12-08, and are no longer part of this list:

- A file or a folder cannot be named with a reserved word (section 2.3).
- In the header of a context block, a `#` before the `{` is part of the
  header (section 2.2).
