# Beacon tasks

The task-level checklist for the milestones in `PLAN.md`.

- Tick a box when the task is finished. Task numbers are permanent; do not renumber.
- "needs" lists the tasks that must be finished first. A task only ever needs
  earlier-numbered tasks.
- **(owner)** marks something only the project owner can do, such as a decision,
  an account, or a check inside Minecraft.
- Milestones 1 to 4 lead to v0.1 and are detailed. Milestones 5 to 9 are coarser
  and get refined when they are reached.

## Longest dependency chain to v0.1

This is the chain that sets the earliest possible release; a delay on any of
these tasks delays v0.1. Every other task has some slack.

1.1 -> 1.2 -> 1.3 -> 1.4 -> 1.5 -> 2.5 -> 3.1 -> 3.3 -> 3.4 -> 3.6 -> 3.7 ->
3.10 -> 3.11 -> 3.13 -> 3.14 -> 3.17 -> 3.18 -> 4.2 -> 4.9 -> 4.10

Tasks with no dependencies, which can start at any time: 1.1, 2.1, 6.1.
Tasks 2.1, 2.2, 2.3 and 2.10 do not depend on milestone 1, so project setup can
run alongside the design work.

---

## Milestone 1: Design by example

- [x] **1.1 Confirm the provisional syntax details** (owner) (needs nothing)
  - [x] 1.1.1 Parentheses on `if`, including Minecraft tests
  - [x] 1.1.2 `const for` uses the same header as the in-game `for`
  - [x] 1.1.3 `#` starts a comment
- [x] **1.2 Write the example programs in `examples/`** (needs 1.1)
  - [x] 1.2.1 Hello: `on load` message and an `on tick` counter
  - [x] 1.2.2 Cooldown ability: `entity int`, `if`/`else`, raw commands
  - [x] 1.2.3 Kill counter: a per-entity value fed by a Minecraft statistic
  - [x] 1.2.4 Countdown timer: `while` and `for` loops
  - [x] 1.2.5 Maths helpers: functions with parameters and return values
  - [x] 1.2.6 Raycast: a loop that moves forward each step
  - [x] 1.2.7 Multi-file project: one file calling another by path
  - [x] 1.2.8 Mixed project: Beacon source plus a hand-written `data/` folder
  - [x] 1.2.9 Procedural tail (uses `const`; target for milestone 5, not v0.1)
- [x] **1.3 Hand-write the expected datapack for three examples and try them in Minecraft 1.21.1** (owner for the in-game part) (needs 1.2)
  - [x] 1.3.1 Cooldown ability (1.2.2)
  - [x] 1.3.2 Maths helpers (1.2.5)
  - [x] 1.3.3 Raycast (1.2.6)
- [x] **1.4 Settle the questions the examples raise** (owner) (needs 1.2, 1.3)
  - [x] 1.4.1 Operators and their precedence (arithmetic, comparison, `&&`, `||`, `!`)
  - [x] 1.4.2 Division and remainder rounding (Minecraft rounds down)
  - [x] 1.4.3 Variable scope, and whether top-level variables reset on `/reload`
  - [x] 1.4.4 `break` and `continue`
  - [x] 1.4.5 What `return` means inside a loop and inside an `as` block
  - [x] 1.4.6 Per-entity values backed by a Minecraft statistic instead of a plain score
  - [x] 1.4.7 Reading a per-entity value through a selector that matches several entities
  - [x] 1.4.8 How a loop changes position or context each step (needed by the raycast)
  - [x] 1.4.9 Allowed characters in file and function names (they become resource locations)
  - [x] 1.4.10 How Beacon functions are called from raw commands and from the game
  - [x] 1.4.11 Whether `${...}` accepts expressions on in-game values at v0.1
  - [x] 1.4.12 Long commands: line continuation, and no trailing comments on command lines
  - [x] 1.4.13 Whether a function may assign to its own parameters (`gcd` in the maths example does)
  - [x] 1.4.14 Using a top-level variable or a per-entity value that another file declares
  - [x] 1.4.15 Whether `!`, `&&` and `||` can combine Minecraft tests, or only values
  - [x] 1.4.16 What a per-entity value reads as before anything has been stored in it
  - [x] 1.4.17 Marking a `${` in a command as plain text
  - [x] 1.4.18 Whether `else if` is allowed
  - [x] 1.4.19 What a variable inside a function means when it has no starting value
  - [x] 1.4.20 Whether a variable inside a function may reuse a name already in use
- [x] **1.5 Write the language reference draft in `docs/language.md`** (needs 1.4)
  - [x] 1.5.1 Lexical rules: tokens, comments, command lines, `${...}`
  - [x] 1.5.2 Grammar for declarations and statements
  - [x] 1.5.3 Grammar for expressions, with precedence table
  - [x] 1.5.4 Type rules for `int` and `bool`
  - [x] 1.5.5 Name lookup: scopes, folder paths, per-entity values
- [x] **1.6 Write the output conventions in `docs/output.md`** (needs 1.3, 1.4)
  - [x] 1.6.1 Function names for user functions and for generated helper functions
  - [x] 1.6.2 Scoreboard objective names and score-holder names for variables
  - [x] 1.6.3 Storage names used for arguments and insertion
  - [x] 1.6.4 What the generated setup function does and when it runs
- [x] **1.7 Update `PLAN.md` with everything decided in this milestone** (needs 1.4, 1.5, 1.6)

## Milestone 2: Walking skeleton

Goal: functions that contain only raw commands compile to a working 1.21.1
datapack through `beaconmc build`.

- [x] **2.1 Set up the Python project** (needs nothing)
  - [x] 2.1.1 `pyproject.toml` with package name `beaconmc` and command `beaconmc`
  - [x] 2.1.2 Choose the import name (`beaconmc`: the owner chose one name for the package, the command and the import)
  - [x] 2.1.3 Package layout, `.gitignore`, virtual environment instructions
  - [x] 2.1.4 Ruff, Pyright strict and `pytest` configured and passing on an empty package
  - [x] 2.1.5 GitHub Actions: lint, type check and tests on Windows and Linux (written; first runs when the repo is pushed)
  - [x] 2.1.6 `.gitattributes` that keeps LF line endings, so expected datapack files compare equal on Windows
- [x] **2.2 Source positions and error reporting** (needs 2.1)
  - [x] 2.2.1 Source file and span types (file, line, column)
  - [x] 2.2.2 Diagnostic type (error or warning, message, span, optional hint)
  - [x] 2.2.3 Terminal output showing the source line with a marker under the problem
- [x] **2.3 Test harness** (needs 2.1, 2.2)
  - [x] 2.3.1 Snapshot tests: compile a project folder and compare with an expected output folder
  - [x] 2.3.2 Error tests: compile a bad file and compare the reported messages
- [x] **2.4 Project loading** (needs 2.2, 1.6)
  - [x] 2.4.1 Read and validate `beacon.toml` (namespace, description, output folder)
  - [x] 2.4.2 Find every `.bcon` file under `src/`
  - [x] 2.4.3 Turn folder and file names into function paths, enforcing the naming rules from 1.4.9
- [x] **2.5 Lexer for the skeleton subset** (needs 2.2, 1.5)
  - [x] 2.5.1 Names, keywords, braces, parentheses, line ends
  - [x] 2.5.2 Comments
  - [x] 2.5.3 Command lines: `/` at the start of a statement runs to the end of the line
  - [x] 2.5.4 Reject files that start with a byte-order mark, with a clear message
  - [x] 2.5.5 Commands that continue on the next line after a backslash at the end of the line
  - [x] 2.5.6 The error for a backslash that ends the last line of a file
- [x] **2.6 Syntax tree for the skeleton subset** (needs 2.2, 1.5)
  - [x] 2.6.1 File, `void` function without parameters, `on load` / `on tick` block, command statement
- [x] **2.7 Parser for the skeleton subset** (needs 2.5, 2.6)
  - [x] 2.7.1 Declarations at the top of a file
  - [x] 2.7.2 Blocks containing command statements
  - [x] 2.7.3 Recovery: after an error, skip to the next statement or closing brace and keep going
- [x] **2.8 Collect declarations and names** (needs 2.4, 2.7)
  - [x] 2.8.1 Table of every function with its full path
  - [x] 2.8.2 Error on two functions with the same path
- [x] **2.9 Intermediate representation for the skeleton** (needs 2.2, 1.6)
  - [x] 2.9.1 Program, function, raw-command instruction, function-tag entries
  - [x] 2.9.2 Text dump of the representation for use in tests
- [x] **2.10 Target description for 1.21.1** (needs 2.1)
  - [x] 2.10.1 Data file holding pack format 48 and the folder names (`function`, `tags/function`)
  - [x] 2.10.2 Loader shaped so more versions can be added later without code changes
- [x] **2.11 Lowering for the skeleton** (needs 2.8, 2.9)
  - [x] 2.11.1 Each function becomes one generated function
  - [x] 2.11.2 `on load` and `on tick` blocks become functions joined to the tags in the agreed order
- [x] **2.12 Emitter** (needs 2.4, 2.10, 2.11)
  - [x] 2.12.1 Build the pack in memory: `pack.mcmeta`, function files, tag files
  - [x] 2.12.2 Copy the project's hand-written `data/` folder into the pack
  - [x] 2.12.3 Merge tag files that exist on both sides; report any other collision as an error
  - [x] 2.12.4 Write to the output folder as UTF-8 without a byte-order mark
  - [x] 2.12.5 Remove stale files from earlier builds without touching files Beacon did not write
- [x] **2.13 `beaconmc build` command** (needs 2.12)
  - [x] 2.13.1 Build the project in the current folder or a given path
  - [x] 2.13.2 Print diagnostics and set the exit code
  - [x] 2.13.3 `beaconmc --version`
- [x] **2.14 End-to-end snapshot tests** (needs 2.3, 2.13, 1.2)
  - [x] 2.14.1 Hello example (1.2.1)
  - [x] 2.14.2 Mixed project example (1.2.8)
- [ ] **2.15 Load the built Hello pack in Minecraft 1.21.1** (owner) (needs 2.13)

## Milestone 3: Core language

Goal: every v0.1 example from 1.2 compiles and behaves correctly in game.

- [x] **3.1 Lexer: the full token set** (needs 2.5, 1.5)
  - [x] 3.1.1 Numbers, `true`, `false`, all keywords
  - [x] 3.1.2 Operators, including `+=` style assignments and `;` inside `for` headers
  - [x] 3.1.3 Selectors such as `@a[tag=x]` as one token, with balanced brackets
  - [x] 3.1.4 Command lines split into text parts and `${...}` parts, with `\${` as plain text
  - [x] 3.1.5 Warning when a command contains Minecraft's own `$(name)` form
  - [x] 3.1.6 The criterion word after `tracks`; the raw text of block headers, moves and Minecraft tests
- [x] **3.2 Syntax tree: the full language** (needs 2.6, 1.5)
  - [x] 3.2.1 Expressions: literals, names, paths, operators, calls, `selector.name`
  - [x] 3.2.2 Statements: declaration, assignment, `if`/`else`, `while`, `for`, `return`, call
  - [x] 3.2.3 Declarations: functions with parameters and return type, top-level variables, `entity` values
  - [x] 3.2.4 Context blocks and Minecraft-test conditions
  - [x] 3.2.5 `else if`, `break`, `continue`, the change part of a loop header (assignments and moves), `tracks`
- [x] **3.3 Parser: expressions** (needs 3.1, 3.2)
  - [x] 3.3.1 Operator precedence from 1.5.3
  - [x] 3.3.2 Calls, paths and per-entity access
- [x] **3.4 Parser: statements and declarations** (needs 3.3, 2.7)
  - [x] 3.4.1 Tell a variable declaration from a function declaration from an expression
  - [x] 3.4.2 `if`/`else`, `while`, `for`, `return`
  - [x] 3.4.3 Error recovery for each form
  - [x] 3.4.4 `else if`, `break`, `continue`, and the change part of `while` and `for` headers
  - [x] 3.4.5 `entity` declarations with `tracks`
- [x] **3.5 Parser: context blocks and Minecraft tests** (needs 3.4)
  - [x] 3.5.1 Chains of modifiers (`as`, `at`, `positioned`, `rotated`, `facing`, `anchored`, `in`, `align`, `on`)
  - [x] 3.5.2 Tests inside `if (...)` (`entity`, `block`, `blocks`, `predicate`, `biome`, `data`, `dimension`, `loaded`, `items`)
  - [x] 3.5.3 Tests as `bool` values: combined with `!`, `&&`, `||` and with ordinary values
- [x] **3.6 Scopes and name lookup** (needs 3.4, 2.8)
  - [x] 3.6.1 Project-wide table of functions, top-level variables and per-entity values
  - [x] 3.6.2 Block scopes for local variables
  - [x] 3.6.3 Paths into other files (`tail.anim.swing`)
  - [x] 3.6.4 Errors for unknown and duplicate names
  - [x] 3.6.5 Name rules: reserved words, lowercase function names, reusing a name inside a function
  - [x] 3.6.6 Per-entity values in other files (`@s.game.players.lives`)
- [x] **3.7 Type checking** (needs 3.6)
  - [x] 3.7.1 Types of expressions and operators
  - [x] 3.7.2 Assignments, call arguments and return values
  - [x] 3.7.3 Every path through a non-`void` function returns a value
  - [x] 3.7.4 Conditions are `bool` or a Minecraft test
  - [x] 3.7.5 Local variables need a starting value; `break` and `continue` only inside a loop
  - [x] 3.7.6 Reading a per-entity value needs a one-entity selector; no writing to a read-only tracked value
- [x] **3.8 Call graph and recursion check** (needs 3.6)
  - [x] 3.8.1 Build the graph of which function calls which
  - [x] 3.8.2 Report any cycle as an error that names the functions involved
- [x] **3.9 Intermediate representation: in-game logic** (needs 2.9, 1.6)
  - [x] 3.9.1 Storage locations: fixed score slots, per-entity scores, constants
  - [x] 3.9.2 Instructions: set, copy, arithmetic, compare, conditional call, call, return, context call
  - [x] 3.9.3 Checker that rejects malformed programs, used in tests
- [x] **3.10 Lowering: variables and expressions** (needs 3.7, 3.9)
  - [x] 3.10.1 Assign a fixed slot to every variable, parameter and temporary value
  - [x] 3.10.2 Setup function that creates objectives and constants and runs before `on load` blocks
  - [x] 3.10.3 Assignment and arithmetic as scoreboard commands
  - [x] 3.10.4 Comparisons and `bool` values stored as 0 or 1
  - [x] 3.10.5 `&&`, `||` and `!`, skipping the right-hand side when it cannot matter
  - [x] 3.10.6 `/` and `%` as Minecraft's own operations, which round down (nothing added)
  - [x] 3.10.7 Setup sets top-level variables that have a starting value and leaves the others alone
- [x] **3.11 Lowering: `if`/`else` and conditions** (needs 3.5, 3.10)
  - [x] 3.11.1 Condition evaluated once, so the `else` branch cannot run by mistake
  - [x] 3.11.2 Minecraft tests as conditions
  - [x] 3.11.3 Blocks become generated functions; a single-command block stays inline
- [x] **3.12 Lowering: `while` and `for`** (needs 3.11)
  - [x] 3.12.1 Loop as a generated function that calls itself
  - [x] 3.12.2 `break` and `continue`, if agreed in 1.4.4
  - [x] 3.12.3 Document Minecraft's command limit per tick for long loops
  - [x] 3.12.4 The change part: assignments, and moves that add up from one repeat to the next
- [x] **3.13 Lowering: function calls** (needs 3.8, 3.10, 3.11)
  - [x] 3.13.1 Arguments copied into the callee's parameter slots
  - [x] 3.13.2 Return value slot, and using a call inside an expression
  - [x] 3.13.3 Early `return` from inside nested blocks and loops
  - [x] 3.13.4 Calls into other files
- [x] **3.14 Lowering: context blocks** (needs 3.5, 3.11, 3.13)
  - [x] 3.14.1 `execute <modifiers> run function <generated>`
  - [x] 3.14.2 `return` inside a context block, as agreed in 1.4.5
- [x] **3.15 Lowering: per-entity values** (needs 3.10)
  - [x] 3.15.1 `entity int name` creates an objective
  - [x] 3.15.2 Reading and writing `@s.name`
  - [x] 3.15.3 Writing through a selector that matches several entities
  - [x] 3.15.4 Reading through a multi-entity selector, as agreed in 1.4.7
  - [x] 3.15.5 A value that was never set reads as 0
  - [x] 3.15.6 `tracks`: the objective is created with the given criterion
- [x] **3.16 Value insertion with `${...}`** (needs 3.1, 3.10)
  - [x] 3.16.1 Copy the values into storage and call a generated macro function
  - [x] 3.16.2 Several insertions in one command
  - [x] 3.16.3 Writing a literal `${` in a command
- [x] **3.17 Snapshot tests for every feature** (needs 2.14, 3.10, 3.11, 3.12, 3.13, 3.14, 3.15, 3.16)
  - [x] 3.17.1 One small project per language feature
  - [x] 3.17.2 One error test per diagnostic
- [x] **3.18 Build every v0.1 example and check it in Minecraft 1.21.1** (owner for the in-game part) (needs 3.17, 1.2)
  - [x] 3.18.1 Every v0.1 example builds, and the pack it builds is kept as a snapshot
  - [x] 3.18.2 Load each built pack in Minecraft 1.21.1 and check it against the table in `examples/README.md` (owner)
- [x] **3.19 Two syntax decisions made after the milestone, 2026-12-08** (needs 3.17)
  - [x] 3.19.1 A file or folder named with a reserved word is a build error
  - [x] 3.19.2 In a context block header, `#` is part of the header up to its `{`

## Milestone 4: Release readiness (v0.1)

- [x] **4.1 Error message pass** (needs 2.2, 3.7, 3.8)
  - [x] 4.1.1 Every error has a position, a plain-language message and, where possible, a hint
  - [x] 4.1.2 One build reports several errors instead of stopping at the first
- [x] **4.2 Readable output** (needs 3.18)
  - [x] 4.2.1 Comment at the top of each generated function naming the source file and line
  - [x] 4.2.2 Generated names are stable between builds
- [x] **4.3 `beaconmc init`** (needs 2.4, 2.13)
  - [x] 4.3.1 Creates `beacon.toml`, `src/main.bcon` and a `.gitignore`
- [x] **4.4 Watch mode** (needs 2.13)
  - [x] 4.4.1 `beaconmc watch` rebuilds when a source file changes
  - [x] 4.4.2 Keeps running after a failed build
  - [x] 4.4.3 Output folder can point into a world's `datapacks` folder
- [x] **4.5 VS Code syntax highlighting** (needs 3.1, 1.5)
  - [x] 4.5.1 Extension scaffold in `editors/vscode/`
  - [x] 4.5.2 Brackets, comment toggling and auto-closing pairs
  - [x] 4.5.3 Grammar for keywords, types, selectors, command lines and `${...}`
  - [x] 4.5.4 Package and test the extension locally
  - [x] 4.5.5 Create a Marketplace publisher account and publish (owner)
- [x] **4.6 Documentation** (needs 3.18, 4.3, 4.4)
  - [x] 4.6.1 README: what Beacon is, install, a first project
  - [x] 4.6.2 `docs/`: getting started
  - [x] 4.6.3 `docs/`: language guide, built from 1.5
  - [x] 4.6.4 `docs/`: commands, `beacon.toml`, and how output maps to the datapack (from 1.6)
  - [x] 4.6.5 `docs/`: known limits (no recursion, `int` and `bool` only, 1.21.1 only)
- [x] **4.7 Repository housekeeping** (needs 2.1)
  - [x] 4.7.1 `CHANGELOG.md`
  - [x] 4.7.2 `CONTRIBUTING.md` saying issues and discussion only before v0.1
  - [x] 4.7.3 Issue templates
- [x] **4.8 Packaging** (needs 2.1, 2.13)
  - [x] 4.8.1 Package metadata: description, licence, links, supported Python versions
  - [x] 4.8.2 Build the package and install it into a clean environment on Windows
  - [x] 4.8.3 Trial upload to TestPyPI (owner account)
- [x] **4.9 Release check** (needs 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8)
  - [x] 4.9.1 From a clean install, build every example
  - [x] 4.9.2 Load them in Minecraft 1.21.1 (owner)
  - [x] 4.9.3 Fix anything blocking
- [x] **4.10 Publish v0.1** (owner) (needs 4.9)
  - [x] 4.10.1 Publish `beaconmc` to PyPI
  - [x] 4.10.2 Tag the release on GitHub with the changelog entry

---

## Milestone 5: Build-time features

Started on 2026-12-11 on the branch `milestone-5`, before the release (4.10):
the owner chose to start, and `main` stays at the commit the release files
were built from. What was decided in 5.1 is under "Settled for milestone 5"
in `PLAN.md`.

- [x] **5.1 Design round for build-time features** (owner) (needs 4.10)
  - [x] 5.1.1 `const if`, and what a constant expression may contain
  - [x] 5.1.2 Build-time text values, for names such as `tail_${i}`
  - [x] 5.1.3 Syntax for inline JSON resources
  - [x] 5.1.4 Whether to add `import` for shorter names
  - [x] 5.1.5 Whether `${...}` works inside a selector in a block header, such as `as @e[tag=tail_${i}] { ... }`
- [x] **5.2 `const` declarations and constant expressions** (needs 5.1, 3.7)
  - [x] 5.2.1 Evaluate constants at build time
  - [x] 5.2.2 Paste constants into commands through `${...}` without a macro
- [x] **5.3 `const for`** (needs 5.2)
  - [x] 5.3.1 Copy the body once per step, with the loop variable as a constant
  - [x] 5.3.2 Stop with an error after a set number of steps, so a build can never hang
- [x] **5.4 `const if`** (needs 5.2)
- [x] **5.5 Build-time text values** (needs 5.2)
  - [x] 5.5.1 The type `string`, text in quotes, and `${...}` inside the quotes
  - [x] 5.5.2 Paste text constants into commands
- [x] **5.6 `import` for shorter names, as agreed in 5.1.4** (needs 5.1, 3.6)
  - [x] 5.6.1 `import game.players`
  - [x] 5.6.2 `import game.players as p`
- [x] **5.7 Inline JSON resources** (needs 5.2, 2.10, 2.12)
  - [x] 5.7.1 Declare a JSON file of any resource type inside a `.bcon` file
  - [x] 5.7.2 Insert constants into the JSON
  - [x] 5.7.3 Write each file to the right folder for the target version
- [x] **5.8 Procedural tail example (1.2.9), tests and documentation** (needs 5.3, 5.4, 5.5, 5.6, 5.7)
- [x] **5.9 `${...}` in block headers, tests, selectors and loop moves, as agreed in 5.1.5** (needs 5.2, 3.16)
  - [x] 5.9.1 Paste constants in while building
  - [x] 5.9.2 Build the `execute` line as a macro for an in-game value
- [x] **5.10 Release of milestone 5** (owner for the upload) (needs 5.8, 5.9)

## Milestone 6: Origins module

Started on 2026-12-14 on the branch `milestone-6`. What was decided in 6.1
and 6.2 is under "Settled for milestone 6" in `PLAN.md`, with the owner's
list of what the module is to add. Tasks 6.7 to 6.18 were added then for
the parts of that list after the checked JSON files. Task 6.6 releases the
checked JSON files first. Tasks 6.3 to 6.5 were built the same day,
and the choices made then are under "Chosen for tasks 6.3 to
6.5" in `PLAN.md`. The owner took the recommendation of every round of 6.7
the same day; they are under "Settled for the Origins syntax" in `PLAN.md`.
Task 6.19, the port of the owner's pack Formless, was added the same day
with the plan in `FORMLESS.md`, which is beside the port in the owner's
test world; the owner's choices for it are under
"Settled for the Formless port" in `PLAN.md`.

- [x] **6.1 Confirm which Origins builds to support and their file layout on 1.21.1** (owner) (needs nothing)
- [x] **6.2 Design how add-on modules plug into the compiler** (owner) (needs 5.7, 6.1)
  - [x] 6.2.1 How a module is switched on in `beacon.toml`
  - [x] 6.2.2 What a module may add: resource types, checks, new `on` events
  - [x] 6.2.3 Confirm the way in which the beacon pack folder is set up, regarding `beacon init` or another setup method 
- [x] **6.3 Module loading in the compiler** (needs 6.2)
  - [x] 6.3.1 `modules` and the table `[origins]` in `beacon.toml`, and the Origins build that goes with `target`
  - [x] 6.3.2 `/power`, `/origin` and `/resource` let through while the module is on
  - [x] 6.3.3 `beaconmc init --module origins`
- [x] **6.4 Origins resource types: powers, origins, layers** (needs 6.1, 6.3)
- [x] **6.5 Typed powers** (needs 6.4)
  - [x] 6.5.1 Find a source for the list of power types and their fields, and check its licence
  - [x] 6.5.2 Check field names and types at build time
  - [x] 6.5.3 Let a power refer to a Beacon function by name, checked by the compiler
- [ ] **6.6 A complete example origin, documentation and release** (needs 6.5)
- [x] **6.7 Design round for Beacon syntax in Origins content** (owner) (needs 6.2)
  - [x] 6.7.1 Power blocks, `on` events, `multiple` powers and their sub-powers, and conditions on events (items 2, 9 and 10 of the owner's list)
  - [x] 6.7.2 `origin` and `layer` declarations (item 3)
  - [x] 6.7.3 Resources and toggles as values (items 4 and 7)
  - [x] 6.7.4 Tests for a power and an origin (item 8)
  - [x] 6.7.5 Origins conditions and actions written with Beacon's syntax (items 6 and 11)
  - [x] 6.7.6 Sections for Beacon code and plain Origins content in one pack (item 5)
  - [x] 6.7.7 What happens on gaining and losing a power, death, respawn, leaving, changing dimension, reloading and changing origin (item 12)
- [x] **6.8 Power blocks with `on` events** (needs 6.5, 6.7)
- [x] **6.9 `multiple` powers and references to sub-powers** (needs 6.8)
- [x] **6.10 `origin` and `layer` declarations** (needs 6.5, 6.7)
- [x] **6.11 Resources and toggles as values** (needs 6.9)
- [x] **6.12 Tests for a power and an origin** (needs 6.10)
- [x] **6.13 Origins conditions in Beacon's syntax, also on events** (needs 6.9)
- [x] **6.14 Origins actions next to Beacon code** (needs 6.13)
- [ ] **6.15 Predictable behaviour across the life of a power** (owner for the in-game check) (needs 6.8, 6.10)
  - [x] 6.15.1 `on start` and `on stop`, run again after `/reload` and on changing dimension
  - [ ] 6.15.2 Check in Minecraft that each runs once in every case of the table in `docs/origins.md` (owner)
- [ ] **6.16 The language server for Origins files: completion and hover for power types and their fields** (needs 6.5). Each of 6.8 to 6.14 brings what the language server needs for its own syntax
- [ ] **6.17 Example, documentation and release of the Beacon syntax for Origins** (needs 6.11, 6.12, 6.14, 6.15, 6.16)
- [ ] **6.18 Importing an Origins datapack that exists** (needs 6.17)
- [ ] **6.19 Port the owner's Formless origin to Beacon, as `FORMLESS.md` plans** (owner for the in-game check) (needs 6.11, 6.13, 6.14 and 6.15.1; 6.19.5 and 6.19.6 also need 7.9). The port and `FORMLESS.md` are outside this repository, in the `datapacks` folder of the owner's test world
  - [x] 6.19.1 The project, as a copy of Formlesser that Beacon builds
  - [x] 6.19.2 The origin, the simple powers, the tags and the predicates
  - [x] 6.19.3 The husk and the golems
  - [x] 6.19.4 Hovering
  - [x] 6.19.5 The sounds
  - [x] 6.19.6 The legs
  - [x] 6.19.7 The debug functions
  - [x] 6.19.8 The two changes to `tools/legs_draw.py`
  - [ ] 6.19.9 The checks of section 5 of `FORMLESS.md`, and the run in Minecraft (owner), which is also 6.15.2
  - [x] 6.19.10 The rest as Beacon source: `tools/legs_draw.py` writes Beacon files, and `debug/legs/block` becomes `debug/material` (added when the owner asked for the port to be finished)

## Milestone 7: Maths for animation

What was decided in 7.1 is under "Settled for milestone 7" in `PLAN.md`. The
type is called `float`. Tasks 7.2 to 7.6 are built and tested, and nothing
of them has been run in Minecraft: the last four "Status" entries of
`PLAN.md` say what was checked instead. The owner's decisions for the maths
functions (7.4), vectors (7.5) and display entities (7.6) are in the same
section of `PLAN.md`. The vector type is called `vec3`, and the example of
7.6 is `examples/sway`. Task 7.8 was added on 2026-12-13 at the owner's
request, and its decisions are under "Settled for `tracks data`" in
`PLAN.md`. It is in version 0.3.0 with the rest. Task 7.9 was added on
2026-12-14 for the Formless port (6.19), which draws a random number in
16 places. Its form is under "Settled for the Formless port" in `PLAN.md`,
and its details, which the owner chose the same day, under "Settled for
`random`". The grammar of the editor extension names no function of
Beacon, so 7.9.2 did not change it.

- [x] **7.1 Design the decimal type** (owner) (needs 4.10)
  - [x] 7.1.1 Scale factor, range and overflow behaviour
  - [x] 7.1.2 Literal syntax and conversion to and from `int`
- [x] **7.2 Decimal type in the checker and lowering** (needs 7.1, 3.7, 3.10)
  - [x] 7.2.1 Addition, subtraction and comparison
  - [x] 7.2.2 Multiplication and division with rescaling
- [x] **7.3 Inserting decimals into commands as real decimal numbers** (needs 7.2, 3.16)
- [x] **7.4 Maths functions** (needs 7.2, 5.3)
  - [x] 7.4.1 `abs`, `min`, `max`, `clamp`, `lerp`
  - [x] 7.4.2 `sqrt`
  - [x] 7.4.3 `sin`, `cos`, `atan2`
- [x] **7.5 Vectors** (needs 7.3, 7.4)
  - [x] 7.5.1 A three-part vector type with add, subtract, scale, dot, cross, length, normalise
  - [x] 7.5.2 Reading an entity's position and rotation into a vector
  - [x] 7.5.3 Applying a vector back to an entity
- [x] **7.6 Display-entity helpers and a procedural animation example** (needs 7.5)
  - [x] 7.6.1 Measure how many commands the example runs per tick
- [ ] **7.7 Tests, documentation and release** (needs 7.6)
- [x] **7.8 Per-entity values that track the data of an entity** (needs 7.5)
  - [x] 7.8.1 Choose the form, when it is read and whether it can be stored into (owner)
  - [x] 7.8.2 Read the path every tick before the `on tick` blocks, and check it as a command
- [x] **7.9 Random numbers: `random(low, high)`** (needs 7.4)
  - [x] 7.9.1 Fill in the details: whether `high` is included, values from the game as arguments, the ranges Minecraft refuses
  - [x] 7.9.2 Build it as `execute store result score ... run random value`, with tests, pages and the grammar of the editor extension

## Milestone 8: More versions

- [x] **8.1 Version data** (needs 2.10)
  - [x] 8.1.1 Choose the data source for pack formats and command trees, and check its licence
  - [x] 8.1.2 Script that refreshes the data files
- [x] **8.2 Capability table** (needs 8.1, 3.18)
  - [x] 8.2.1 List every Minecraft feature the lowering relies on (macros, `return`, folder names, `pack.mcmeta` fields)
  - [x] 8.2.2 Record which versions have each one
- [x] **8.3 Target setting** (needs 8.2)
  - [x] 8.3.1 `target` in `beacon.toml` and on the command line
  - [x] 8.3.2 Error naming the minimum version when a feature is unavailable on the target
- [ ] **8.4 Versions newer than 1.21.1, up to the latest** (needs 8.3)
- [ ] **8.5 Older versions, with alternative lowering where a feature is missing** (needs 8.3)
  - [ ] 8.5.1 1.20.2 to 1.20.6
  - [ ] 8.5.2 1.20 and 1.20.1 (no macros)
    - [x] 8.5.2.1 1.20.1: its data, folders and commands, and leaving a block without `return run` (added when the owner asked for 1.20.1 on 2026-12-15)
    - [ ] 8.5.2.2 Another way to write a value from the game in `${...}` outside text (a `tp`, a header, a selector, a `float` in text), and `random`, for 1.20.1 (needs a design round with the owner)
    - [ ] 8.5.2.3 1.20
    - [ ] 8.5.2.4 Load a pack built for 1.20.1 in Minecraft 1.20.1 (owner)
    - [x] 8.5.2.5 A value from the game in the words of the text of `tellraw`, `title` and `bossbar`, for 1.20.1, shown as a score (the owner chose this on 2026-12-15)
  - [ ] 8.5.3 1.15 to 1.19 (no `return`)
  - [ ] 8.5.4 1.13 and 1.14 (no storage)
- [ ] **8.6 Building for several versions in one run** (needs 8.4, 8.5)
- [ ] **8.7 Snapshot tests per version and an in-game check per version group** (owner for the in-game part) (needs 8.4, 8.5, 8.6)

## Milestone 9: Polish

- [x] **9.1 Language server** (needs 3.7, 4.5)
  - [x] 9.1.1 Server that reports errors as you type
  - [x] 9.1.2 Go to definition and hover
  - [x] 9.1.3 Completion for names and keywords
  - [x] 9.1.4 VS Code extension starts the server
  - [x] 9.1.5 Completion inside raw commands, from the command tree of the target version
- [x] **9.2 Checking raw commands against the target version** (needs 3.1, 8.1)
  - [x] 9.2.1 Command names and structure
  - [x] 9.2.2 Arguments such as selectors, positions and NBT, added gradually
- [ ] **9.3 Optimiser** (needs 3.17)
  - [ ] 9.3.1 Inline generated functions that are used once
  - [ ] 9.3.2 Fold constant arithmetic
  - [ ] 9.3.3 Remove generated functions nothing calls
  - [ ] 9.3.4 Reuse temporary slots
- [ ] **9.4 `recursive` functions using a call stack** (needs 3.13, 3.16)
- [ ] **9.5 Standard library packaging** (needs 5.6, 7.4)
- [ ] **9.6 Standalone program for Windows, macOS and Linux** (needs 4.10)
- [ ] **9.7 Automated in-game tests on a headless server** (needs 2.3, 3.18)
- [ ] **9.8 Documentation website** (needs 4.6)
