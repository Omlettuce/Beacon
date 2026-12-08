# Beacon language reference (draft)

This is the working definition of the Beacon language for v0.1, which targets
Minecraft Java Edition 1.21.1. It records what was agreed in milestone 1.

To learn the language, start with [getting started](getting-started.md) and
[the guide](guide.md). This page is the exact definition they are built on.

The compiler builds all of it (milestone 3). Every part of the language has a
small project under `tests/cases/projects/` with the pack it builds, and every
error message has a test under `tests/cases/errors/`. What has and has not
been run in Minecraft itself is listed in section 7 of `docs/output.md`.

Parts marked **(after v0.1)** describe features that are planned but are not
in the first release. Using one is a build error that says so.

The last section, "Details this draft filled in", lists the points that follow
from the agreed decisions but were not each confirmed by the owner. Review
those first.

Complete programs are in `examples/`. How a program is turned into a datapack
is in `docs/output.md`.

## 1. A project

```
myproject/
  beacon.toml        namespace, description, output folder
  src/               Beacon source files (.bcon)
  data/              optional hand-written datapack files, copied as they are
```

- Source files are UTF-8 without a byte-order mark.
- A file's place under `src/` is its path. `src/tail/anim.bcon` is `tail.anim`
  in Beacon code and `<namespace>:tail/anim/...` in the game.
- Every file can use every other file. There is no `import`.

## 2. Lexical rules

### 2.1 Lines

- A statement ends at the end of its line. There are no semicolons, except
  inside a loop header.
- One statement per line.
- `{` is the last thing on its line. `}` is the first thing on its line, and
  may be followed by `else`. An empty block may be written `{ }`.
- Every statement except a command must fit on one line in v0.1.
- Blank lines and indentation have no meaning.

### 2.2 Comments

`#` starts a comment that runs to the end of the line.

`#` is **not** a comment in four places, so that Minecraft tags such as
`#minecraft:logs` work:

- anywhere on a command line, including the lines it continues onto
- inside parentheses `( ... )`
- inside the brackets of a selector `@e[ ... ]`
- in the header of a context block, before the `{` that opens the block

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
| Types and values | `int` `bool` `void` `true` `false` |
| Declarations | `const` `entity` `tracks` |
| Control | `if` `else` `while` `for` `break` `continue` `return` |
| Block headers (Minecraft `execute` modifiers) | `as` `at` `positioned` `rotated` `facing` `anchored` `in` `align` `on` |
| Minecraft tests | `entity` `block` `blocks` `predicate` `biome` `data` `dimension` `loaded` `items` |
| Kept for later | `recursive` `import` |

`load` and `tick` are not reserved. They only have a special meaning directly
after `on` at the top level of a file.

### 2.5 Numbers and truth values

- A number is a run of decimal digits: `0`, `20`, `1024`. A negative number is
  written with a minus sign in front: `-7`.
- An `int` holds a whole number from -2147483648 to 2147483647, the same range
  as a Minecraft score.
- `true` and `false` are the two `bool` values.

### 2.6 Selectors

A selector is `@` followed by one of `s`, `p`, `r`, `a`, `e`, `n`, optionally
followed straight away by `[ ... ]`. The brackets must balance. The whole
selector is one token and is passed to Minecraft unchanged.

```
@s      @a[tag=runner]      @e[type=zombie,distance=..5]      @a[scores={dash=1..}]
```

### 2.7 Command lines

A statement that starts with `/` is a raw Minecraft command. The rest of the
line is written into the datapack without the slash.

```
/effect give @s minecraft:speed 2 3 true
```

Beacon does not check the command in v0.1. A mistake in it shows up when
Minecraft loads the pack.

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

- The expression is an `int` or a `bool`. It may be any expression: a name, a
  per-entity value, a calculation, a function call.
- An `int` is inserted as its digits. A `bool` is inserted as `1` or `0`.
- The value is read at the moment the command runs.
- When the expression is just a number, `true` or `false`, the text is pasted
  in while building, and no Minecraft macro is used: `/say ${5}` builds as
  `say 5`. **(after v0.1)** The same will go for any constant.

Minecraft's own macro form `$(name)` is not part of Beacon. The compiler warns
when it sees one in a command, and passes the command on as written. In a
command that also has a `${...}` it is a build error: that command is built as
a macro line, and Minecraft would try to fill in the `$(name)` as well.

## 3. Declarations and statements

The grammar is written like this: `[ x ]` means x is optional, `{ x }` means x
repeated zero or more times, `a | b` means a or b, and words in capitals are
tokens described in section 2.

### 3.1 A file

```
file          = { top_item }
top_item      = variable | entity_value | function | entry_block | constant

variable      = type NAME [ "=" literal ]
entity_value  = "entity" type NAME [ "tracks" CRITERION ]
function      = ( type | "void" ) NAME "(" [ parameters ] ")" block
parameters    = type NAME { "," type NAME }
entry_block   = "on" ( "load" | "tick" ) block
constant      = "const" type NAME "=" expression          (after v0.1)

type          = "int" | "bool"
literal       = [ "-" ] NUMBER | "true" | "false"
```

Only declarations may appear at the top level of a file. Statements go inside
functions and entry blocks. All top-level names in one file must be different.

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
- In v0.1 the starting value is a plain number, `true` or `false`.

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

### 3.2 Statements

```
block         = "{" { statement } "}"
statement     = local | assignment | call | if | while | for
              | "break" | "continue" | return
              | context_block | command | const_for

local         = type NAME "=" expression
assignment    = place assign_op expression
place         = NAME | path | entity_place
assign_op     = "=" | "+=" | "-=" | "*=" | "/=" | "%="
call          = ( NAME | path ) "(" [ expression { "," expression } ] ")"

if            = "if" "(" expression ")" block [ "else" ( if | block ) ]
while         = "while" "(" expression [ ";" change ] ")" block
for           = "for" "(" ( local | assignment ) ";" expression ";" change ")" block
change        = change_item { "," change_item }
change_item   = assignment | move
move          = MODIFIER_WORD, then text up to the next "," or ")"

return        = "return" [ expression ]
context_block = MODIFIER_WORD, then text up to "{", then block
command       = "/" text                                   (section 2.7)
const_for     = "const" for                                (after v0.1)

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
code after it runs where the loop began.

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
- When the header selects several entities, the body runs once for each, one
  after another.
- Variables are not per entity. A variable changed during one entity's run
  has the new value during the next, so `as @a { count += 1 }` counts players.
- A context block is not a loop. `return` inside it leaves the whole function
  and the remaining entities are skipped. `break` and `continue` inside it act
  on the loop around it.

**Calls.** A call is a statement when the result is not needed. Arguments are
worked out left to right.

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
primary    = NUMBER | "true" | "false" | NAME | path | entity_place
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
- Dividing by zero does not stop anything, and the result has no meaning. v0.1
  does not check for it.
- A result outside the `int` range wraps round, as a Minecraft score does.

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

## 5. Types

There are two types, `int` and `bool`. Nothing is converted automatically:
an `int` is never used as a `bool` or the other way round.

| Expression | Operands | Result |
|---|---|---|
| `-x` | `int` | `int` |
| `x * y`, `x / y`, `x % y`, `x + y`, `x - y` | `int`, `int` | `int` |
| `x < y`, `x <= y`, `x > y`, `x >= y` | `int`, `int` | `bool` |
| `x == y`, `x != y` | both `int`, or both `bool` | `bool` |
| `!x` | `bool` | `bool` |
| `x && y`, `x \|\| y` | `bool`, `bool` | `bool` |
| a Minecraft test | | `bool` |
| a call | | the function's return type |

Rules:

- The condition of `if`, `while` and `for` is a `bool`.
- Both sides of `=` have the same type. `+=`, `-=`, `*=`, `/=` and `%=` need
  `int` on both sides.
- Each argument of a call has the type of its parameter, and the number of
  arguments matches.
- `return` gives a value of the function's return type.
- A `void` function has no value and cannot be used in an expression.
- `${...}` takes an `int` or a `bool`.

## 6. Names and where they are looked up

**A single name** such as `steps` is looked up in this order:

1. variables of the enclosing blocks, innermost first
2. the function's parameters
3. the top-level names of the same file

A function call by single name, `dash()`, means a function in the same file.

**A path** such as `game.round.number` always starts at `src/`. All parts but
the last name folders and then a file; the last part is a top-level name in
that file. `game.round.number` is `number` in `src/game/round.bcon`, and
`game.round.start()` calls `start` in the same file. A file may use a path to
reach its own names.

**A per-entity value** follows the same two rules after the selector's dot:
`@s.lives` is declared in the same file, `@s.game.players.lives` is declared
in `src/game/players.bcon`.

**Reusing names**

- Inside one function, a new variable may not take the name of a parameter or
  of a variable that still exists at that point.
- Two variables may share a name when the first has ended, for example the
  loop variables of two loops that follow each other.
- A parameter or local variable may share a name with a top-level variable.
  Inside that function the name then means the local one, and the top-level
  variable is still reachable by its path.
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

| Feature | Sketch |
|---|---|
| Build-time constants | `const int SEGMENTS = 4` |
| Build-time loops | `const for (int i = 0; i < SEGMENTS; i += 1) { ... }`, with the same header as `for`; the body is copied once per step |
| `const if`, build-time text, inline JSON | designed in milestone 5 |
| Decimal numbers, vectors, maths functions | milestone 7 |
| `recursive` functions | milestone 9 |

## 9. Limits of v0.1

- Types are `int` and `bool` only.
- No recursion.
- Raw commands, context block headers and Minecraft tests are passed to
  Minecraft unchecked.
- `${...}` works in commands only, not in context block headers or tests.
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
   (section 3.1).
8. A per-entity value cannot have a starting value (section 3.1).
9. A `for` header always has all three parts (section 3.2).
10. `break` and `continue` inside a context block act on the loop around it
    (section 3.2).
11. A context block header and a Minecraft test are checked only for their
    first word (sections 3.2 and 4.3).
12. Comparisons do not chain (section 4.1).
13. Dividing by zero gives a meaningless result and is not an error
    (section 4.2).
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
24. Text in quotes is passed on only inside a command. Beacon code has no text
    values, so `${"text"}` is a build error.
25. When functions call each other in a circle, every circle is reported once,
    at the first call that closes it, with the functions on it.

26. A `#` that stands alone in the header of a context block gets a warning,
    because the words after it go to Minecraft with the rest of the header
    (section 2.2).

Two points that were open after milestone 3 were decided by the owner on
2026-12-08, and are no longer part of this list:

- A file or a folder cannot be named with a reserved word (section 2.3).
- In the header of a context block, a `#` before the `{` is part of the
  header (section 2.2).
