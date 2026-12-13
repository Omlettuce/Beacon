# Beacon examples

These programs are the design targets for the Beacon language. They were
written before the compiler. Each one is a whole project: a `beacon.toml` and
a `src/` folder.

The compiler builds every example:

```
beaconmc build examples/hello
```

writes the datapack into `examples/hello/build/hello/`. Each example builds
into a folder named for its namespace, inside its `build/` folder, so the
folder can go into a world as it is. `tail/` and `sway/` need a version
newer than 0.2.0: `tail/` because its distances are `float` constants, and
`sway/` because it uses the maths for animation of milestone 7.

The language they are written in is defined in `docs/language.md`.

| Folder | What it shows | Milestone that compiles it |
|---|---|---|
| `hello/` | `on load`, `on tick`, one function; raw commands only | 2 |
| `mixed/` | Beacon source next to a hand-written `data/` folder; raw commands only | 2 |
| `cooldown/` | `entity int`, `if`/`else`, `as`/`at` blocks, a function call | 3 |
| `kill_counter/` | a per-entity value that `tracks` a statistic; writing through `@a` | 3 |
| `countdown/` | top-level variables, `while`, `for`, `else if`, `${...}` with a calculation, a command split over several lines | 3 |
| `maths/` | parameters, return values, calling into another file, rounding of `/` and `%` | 3 |
| `raycast/` | a loop that moves forward every time it repeats; a tag inside a test | 3 |
| `multifile/` | functions, variables and per-entity values reached by folder path; `break`; `!` and `\|\|` on a Minecraft test | 3 |
| `tail/` | what is worked out while building: constants, `float` constants and text, `const for`, `const if`, `import`, a predicate declared with `json`, `${...}` in the header of a block; a command continued with backslashes | 5 |
| `sway/` | an animation that runs every tick: `vec3` sums, `sin` and `cos`, where a player is and how they are turned, moving and turning display entities, their size and offset, and making up for the ticks a display entity glides | 7 |

## Expected datapacks

Every example the compiler builds has an `expected/` folder with the datapack
it should produce. The tests build each example and compare the result with
that folder byte for byte, so the `expected/` folder is always the same as
what `beaconmc build` writes.

| Example | Where its `expected/` pack came from |
|---|---|
| `cooldown/`, `maths/`, `raycast/` | Written by hand in milestone 1, before the compiler could build them. The compiler now builds the same commands; the one line that differs is the comment at the top of `_beacon/setup`, which was changed to the compiler's wording. |
| `hello/`, `mixed/`, `countdown/`, `kill_counter/`, `multifile/`, `tail/`, `sway/` | Written by the compiler, then read through by hand against the source. |

What has been run in Minecraft:

- The three hand-written packs were run in Minecraft 1.21.1 on 2026-12-07 and
  behaved as expected. After that, two lines were added to the end of the
  maths demo to show how `/` and `%` round.
- The packs the compiler builds from the first eight examples were loaded in
  Minecraft 1.21.1 by the owner and checked against the table below. That is
  task 3.18.2 in `TASKS.md`, ticked on 2026-12-08. The table includes the two
  lines added to the maths demo.
- The owner ran the `tail` pack on 2026-12-11, and it behaved as the three
  rows for it in the table below say. Its three distances were text then
  and are `float` constants since 2026-12-12. The pack they build is the
  same, file for file.

The naming rules the packs follow are in `docs/output.md`.

### Trying the packs in Minecraft 1.21.1

1. Build the examples: `beaconmc build examples/hello`, and the same for the
   others.
2. Open a creative world in Java Edition 1.21.1 with cheats on.
3. Copy the folder inside each `build` folder into the world's `datapacks`
   folder. It is named for the example's namespace, such as `hello`, `kills`
   or `arena`, so no two have the same name. (An `expected` folder holds the
   same pack, but each copy of one needs a name of its own.)
4. Run `/reload`, then `/datapack list` to see that they are enabled.

Each pack has its own namespace, so they can all be loaded at once.

| Pack | Do this | You should see |
|---|---|---|
| hello | `/reload` | Gold text: "Hello from Beacon" |
| hello | `/function hello:main/report` | "Ticks since load: N" |
| hello | The same command a few seconds later | N has grown by about 20 for each second |
| hello | `/reload`, then the command again | N has started again from 0 |
| mixed | `/reload` | Aqua text: "Mixed project loaded" |
| mixed | Sneak | Green sparkles around you while you sneak |
| mixed | `/tag @s add mixed_glow` | Glow particles around you until the tag is removed |
| cooldown | `/trigger dash` | Speed for two seconds and a wing-flap sound |
| cooldown | `/trigger dash` again straight away | Red text: "Dash is not ready" |
| cooldown | Wait five seconds, then `/trigger dash` | The dash works again |
| maths | `/function maths:main/demo` | Seven lines of text; every result equals its expected value. The last two are `-7 / 2 = -4` and `-7 % 2 = 1`. |
| raycast | Look at a block less than ten blocks away, then `/function raycast:main/look` | "Hit a block after N steps", with N about ten times the distance, and flames on the face of the block |
| raycast | Look at the sky, then the same command | "Nothing within ten blocks" |
| countdown | `/function countdown:main/start` | The title "Get ready". Once a second, "N seconds left" above the hotbar, from 9 down to 4, then a red bold 3, 2, 1. A column of particles above you that gets one shorter each second. |
| countdown | Wait for the ten seconds to pass | The title "Go!" and five fireworks where you stand, one block above the other |
| countdown | `/reload` while it is counting | The countdown stops, because both variables go back to their starting values |
| kill_counter | Kill ten zombies (`/summon minecraft:zombie` makes one) | An emerald, and green text: "Ten zombies down. Rewards earned: 1" |
| kill_counter | Kill three more, then `/function kills:main/report` | "Zombies since your last reward: 3" and "Rewards earned: 1" |
| kill_counter | `/function kills:main/reset_all`, then the report again | Both numbers are 0 |
| multifile | `/function arena:main/status` | "No round is running" |
| multifile | `/function arena:main/begin` | The title "Round 1" and one zombie where you stand |
| multifile | `/function arena:main/status` during the round | "Round 1 is running" and "You have 3 lives left" |
| multifile | Kill the zombie, or wait thirty seconds (in daylight it may burn first) | The title "Round 1 over"; any zombie left is removed |
| multifile | `/function arena:main/begin` again | "Round 2" and two zombies. Round 12 would still have ten. |
| multifile | `/kill @s` during a round | "Lives left: 2". The third time in the same round you become a spectator. |
| tail | `/function tail:main/attach`, then walk and turn | Six small blocks in a chain behind your back: five lime, and a white one at the tip. The chain follows you and bends as you turn. |
| tail | Sneak | The chain starts lower on your back while you sneak |
| tail | `/function tail:main/detach` | The blocks are gone |
| sway | `/function sway:main/attach`, then stand still | Six lime blocks in a line behind your back, each a little smaller than the one before it, swinging from side to side in a wave that runs down the line |
| sway | Walk, run and turn | The line stays on your back and turns with you. It does not drag behind or run ahead; if it does, `AHEAD` in `src/main.bcon` is the number to change |
| sway | `/function sway:main/detach` | The blocks are gone |

If a command does nothing or shows red text, the game log (`logs/latest.log`)
names the function and the line that failed to load.
