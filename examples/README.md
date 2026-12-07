# Beacon examples

These programs are the design targets for the Beacon language. They were
written before the compiler. Each one is a whole project: a `beacon.toml` and
a `src/` folder.

The compiler can build `hello/` and `mixed/` so far:

```
beaconmc build examples/hello
```

writes the datapack into `examples/hello/build/`. The other examples stop with
build errors, most of them "not supported yet", until the milestone in the
table below.

The language they are written in is defined in `docs/language.md`.

| Folder | What it shows | First milestone that should compile it |
|---|---|---|
| `hello/` | `on load`, `on tick`, one function; raw commands only | 2 |
| `mixed/` | Beacon source next to a hand-written `data/` folder; raw commands only | 2 |
| `cooldown/` | `entity int`, `if`/`else`, `as`/`at` blocks, a function call | 3 |
| `kill_counter/` | a per-entity value that `tracks` a statistic; writing through `@a` | 3 |
| `countdown/` | top-level variables, `while`, `for`, `else if`, `${...}` with a calculation, a command split over several lines | 3 |
| `maths/` | parameters, return values, calling into another file, rounding of `/` and `%` | 3 |
| `raycast/` | a loop that moves forward every time it repeats; a tag inside a test | 3 |
| `multifile/` | functions, variables and per-entity values reached by folder path; `break`; `!` and `\|\|` on a Minecraft test | 3 |
| `tail/` | `const` and `const for` (build-time features); a command continued with backslashes | 5 |

## Expected datapacks

An `expected/` folder holds the datapack the compiler should produce for that
example.

`hello/` and `mixed/` have one that the compiler wrote and that was then read
through by hand. The tests build both examples and compare the result with
these folders byte for byte. Neither pack has been loaded in Minecraft yet.

### Trying the Hello pack in Minecraft 1.21.1

1. Run `beaconmc build examples/hello`.
2. Copy `examples/hello/build` into a world's `datapacks` folder, as
   `beacon_hello`. Use a creative world in Java Edition 1.21.1 with cheats on.
3. Run `/reload`.

| Do this | You should see |
|---|---|
| `/reload` | Gold text: "Hello from Beacon" |
| `/function hello:main/report` | "Ticks since load: N" |
| The same command a few seconds later | N has grown by about 20 for each second |
| `/reload`, then the command again | N has started again from 0 |

## Hand-written expected datapacks

`cooldown/`, `maths/` and `raycast/` each have an `expected/` folder written
by hand. They prove in the real game that the planned output works before the
compiler can produce it. The naming rules they follow are in `docs/output.md`.

All three were run in Minecraft 1.21.1 on 2026-12-07 and behaved as expected.
After that, two lines were added to the end of the maths demo to show how `/`
and `%` round. Those two lines have not been run in the game.

### Trying them in Minecraft 1.21.1

1. Open a creative world in Java Edition 1.21.1 with cheats on.
2. Copy each `expected` folder into the world's `datapacks` folder, giving each
   copy its own name, for example `beacon_cooldown`, `beacon_maths` and
   `beacon_raycast`.
3. Run `/reload`, then `/datapack list` to see that all three are enabled.

| Pack | Do this | You should see |
|---|---|---|
| cooldown | `/trigger dash` | Speed for two seconds and a wing-flap sound |
| cooldown | `/trigger dash` again straight away | Red text: "Dash is not ready" |
| cooldown | Wait five seconds, then `/trigger dash` | The dash works again |
| maths | `/function maths:main/demo` | Seven lines of text; every result equals its expected value. The last two are `-7 / 2 = -4` and `-7 % 2 = 1`. |
| raycast | Look at a block less than ten blocks away, then `/function raycast:main/look` | "Hit a block after N steps", with N about ten times the distance, and flames on the face of the block |
| raycast | Look at the sky, then the same command | "Nothing within ten blocks" |

If a command does nothing or shows red text, the game log (`logs/latest.log`)
names the function and the line that failed to load.
