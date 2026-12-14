# The Origins module

Beacon has a module for packs that run with the
[Origins](https://modrinth.com/mod/origins) mod. It knows Origins
1.13.0-pre.4 for Minecraft 1.21.1, on Fabric, with the Apoli 2.12.0-pre.4
that comes with it. Switched on, it does seven things:

- It adds `power` blocks, which hold a power's settings and the Beacon code
  of its events in one place ([Power blocks](#power-blocks)), with
  conditions on the events ([Conditions on events](#conditions-on-events)),
  actions of Origins between the code ([Actions](#actions)), and
  `on start` and `on stop`, which run once each time the power starts or
  stops applying ([`on start` and `on stop`](#on-start-and-on-stop)).
- It adds `origin` and `layer` blocks, which name powers and origins by
  their Beacon names ([Origins and layers](#origins-and-layers)).
- It adds `resource` and `toggle` lines, numbers and yes-or-no values per
  entity that code reads as `@s.mana`
  ([Resources and toggles](#resources-and-toggles)).
- It adds the tests `power @s smoke` and `origin @s fox`
  ([Tests](#tests)).
- It reads the powers, origins and layers written with `json` the way
  Origins reads them when the pack loads, and stops the build at a file the
  game would not load.
- It lets the commands Origins adds through: `/power`, `/origin` and
  `/resource`.
- It reads the command of an `execute_command` action like any raw command,
  and checks that a function it calls is in the pack.

Any power, origin or layer can also be written as JSON with `json`, as
[section 17 of the guide](guide.md#17-json-files) shows for any JSON file.

## Switching it on

`modules` in `beacon.toml` lists the modules a project uses:

```toml
namespace = "mypack"
modules = ["origins"]
```

A table `[origins]` can name the build of Origins, which is only needed once
Beacon knows more than one:

```toml
[origins]
version = "1.13.0-pre.4"
```

Without it, the build is the one for the Minecraft version in `target`.

`beaconmc init my_pack --module origins` starts a project with the module
switched on. Its `src/main.bcon` has a power and an origin, and
`data/origins/origin_layers/origin.json` puts the origin on the screen where
a player chooses one.

## Powers, origins and layers

The word after `json` is the folder Origins reads: `powers`, `origins` or
`origin_layers`. A file goes where a function declared in the same source
file would go, so `json powers glide` in `src/main.bcon` is the power
`mypack:main/glide`.

<!-- modules: origins -->

```bcon
json powers glide {
  "type": "origins:action_over_time",
  "interval": 20,
  "entity_action": {
    "type": "origins:execute_command",
    "command": "function mypack:main/puff"
  }
}

void puff() {
    /particle minecraft:cloud ~ ~ ~ 0.2 0.2 0.2 0 5
}

json origins cloud {
  "powers": ["mypack:main/glide"],
  "icon": { "id": "minecraft:feather" },
  "impact": "low",
  "name": "Cloud",
  "description": "Leaves a little cloud behind."
}
```

```files
pack.mcmeta
data/mypack/function/main/puff.mcfunction
data/mypack/powers/main/glide.json
data/mypack/origins/main/cloud.json
```

An origin is shown to players through a layer. The layer that Origins
itself shows is `origins:origin`, so adding an origin to it takes a file in
the `origins` namespace, which goes in the project's `data/` folder:

```text
{
  "replace": false,
  "origins": ["mypack:main/cloud"]
}
```

as `data/origins/origin_layers/origin.json`. A layer of the pack's own is
written with `json origin_layers`. An `origin` block does the same with one
line, `choosable in origins:origin`
([Origins and layers](#origins-and-layers)).

## Power blocks

A `power` block is a power of Origins with the Beacon code of its events
inside it. Its lines of settings are the power's name and description, and
each `on` block is code that runs when something happens to an entity that
has the power, as that entity, where it is.

```bcon
const int RATE = 20

power smoke {
    name "Smoke"
    description "Puffs smoke while you sneak."

    on tick every RATE {
        /particle minecraft:campfire_cosy_smoke ~ ~1 ~ 0.2 0.2 0.2 0 3
    }

    on gained {
        /tellraw @s "You smell of smoke."
    }

    json eyes { "type": "origins:night_vision", "strength": 0.6 }
}
```

The block is the power `mypack:main/smoke`: one `multiple` power with a
sub-power for each `on` block, whose action runs a function that holds the
block's code.

```json
{
  "type": "apoli:multiple",
  "name": "Smoke",
  "description": "Puffs smoke while you sneak.",
  "tick": {
    "type": "apoli:action_over_time",
    "interval": 20,
    "entity_action": {
      "type": "apoli:execute_command",
      "command": "function mypack:_beacon/main/smoke/on-tick"
    }
  },
  "gained": {
    "type": "origins:action_on_callback",
    "entity_action_gained": {
      "type": "apoli:execute_command",
      "command": "function mypack:_beacon/main/smoke/on-gained"
    }
  },
  "eyes": { "type": "origins:night_vision", "strength": 0.6 }
}
```

```files
pack.mcmeta
data/mypack/function/_beacon/main/smoke/on-tick.mcfunction
data/mypack/function/_beacon/main/smoke/on-gained.mcfunction
data/mypack/powers/main/smoke.json
```

**Settings.** `name "..."` and `description "..."` take text, which can
paste constants in with `${...}`. `hidden` stands alone, and keeps the power
off the list a player sees. `loading_priority 2` takes a whole number.

**Events.** Each `on` block becomes a sub-power of one type of Apoli:

| Event | What starts it | Type |
|---|---|---|
| `on tick`, `on tick every 20` | every tick, or every 20 ticks | `apoli:action_over_time` |
| `on gained`, `on lost` | the power is granted, or revoked | `origins:action_on_callback` |
| `on added`, `on removed` | as `gained` and `lost`, and also each time the entity is loaded or unloaded (see below) | `origins:action_on_callback` |
| `on respawned` | the player respawns | `origins:action_on_callback` |
| `on chosen` | the player chooses an origin | `origins:action_on_callback` |
| `on key primary`, `on key secondary` | the key of the primary or secondary active power is pressed | `apoli:action_on_key_press` |
| `on hurt` | the entity is hurt | `apoli:action_when_damage_taken` |
| `on kill` | the entity kills another | `apoli:self_action_on_kill` |
| `on hit` | the entity hits another. That one has the tag `<namespace>.target` while the block runs: `@e[tag=mypack.target,limit=1]` | `apoli:action_on_hit` |
| `on land`, `on wake` | the entity lands, or wakes up | `apoli:action_on_land`, `apoli:action_on_wake_up` |
| `on death` | the entity dies | `apoli:action_on_death` |

`cooldown 40` after `on key`, `on hurt`, `on kill` or `on hit` makes the
event wait that many ticks before it can run again. `on tick` without
`every` runs every tick. The numbers can be constants.

**Sub-powers.** Any other power goes in the block as `json`, a name and
its JSON. Apoli names it after the power and that name:
`mypack:main/smoke_eyes`. The sub-power of an `on` block is named after its
event, as `smoke_tick`, `smoke_key_primary`, or `smoke_tick_2` for the
second `on tick`. A sub-power cannot be called `name`, `description`,
`hidden`, `loading_priority`, `type` or `condition`, which Apoli reads as
the power's own.

A `power` block is only built with the module switched on. Elsewhere in a
program, `power` is an ordinary name.

## Origins and layers

An `origin` block is an origin, and a `layer` block is a layer: a screen
where a player chooses an origin. Each line of settings is a field of the
file.

```bcon
power smoke {
    json eyes { "type": "origins:night_vision", "strength": 0.6 }
}

origin fox {
    name "Fox"
    description "Quick and quiet."
    icon minecraft:sweet_berries
    impact low
    powers smoke, smoke.eyes, origins:no_shield
    choosable in origins:origin
}
```

The block is the origin `mypack:main/fox`:

```json
{
  "name": "Fox",
  "description": "Quick and quiet.",
  "icon": {"id": "minecraft:sweet_berries"},
  "impact": 1,
  "powers": ["mypack:main/smoke", "mypack:main/smoke_eyes", "origins:no_shield"]
}
```

`choosable in origins:origin` puts the fox on the screen of the layer that
Origins itself shows. Beacon writes a file for that layer, with every origin
of the pack that is choosable in it, and Origins adds them to the ones it
has:

```json
{
  "replace": false,
  "origins": ["mypack:main/fox"]
}
```

```files
pack.mcmeta
data/mypack/origins/main/fox.json
data/mypack/powers/main/smoke.json
data/origins/origin_layers/origin.json
```

**The lines of an origin.** `name` and `description` take text, which can
paste constants in with `${...}`. `icon` takes the full name of an item,
`impact` is `none`, `low`, `medium` or `high`, and `order` takes a whole
number. `powers` lists the origin's powers. `choosable in` lists the layers
the origin is shown in. It is not a field of the file, and it can be
written more than once.

**The lines of a layer.** `name` takes text, `order` a whole number,
`origins` lists the layer's origins, and `hidden` stands alone. An origin
that is `choosable in` a layer block is added to the end of its `origins`.

```bcon
origin owl {
    name "Owl"
    choosable in second
}

layer second {
    name "Second origin"
    hidden
}
```

```json
{
  "name": "Second origin",
  "hidden": true,
  "origins": ["mypack:main/owl"]
}
```

A layer of this pack that an origin is `choosable in` must be a `layer`
block. A layer written with `json origin_layers` or under `data/` lists its
origins itself.

**Other fields.** A field that has no line of its own goes in a
`json { ... }` line inside the block, as entries of its file:
`json { "unchoosable": true }`. A field that a line sets too is an error.

**Names.** A power, origin or layer in these lines is named the way a
function is:

- `smoke` is a block of the same file, and `more.birds.owl` one of the file
  `src/more/birds.bcon`, or `birds.owl` after `import more.birds as birds`.
- `smoke.eyes` is a sub-power of the power block `smoke`, and `smoke.tick`
  the sub-power of its `on tick` block.
- A full name with a namespace, such as `origins:no_shield`, is written as
  it stands. A power written with `json powers` or under `data/` is named
  this way: `mypack:main/glide`. In the pack's own namespace, it is checked
  to be in the pack, as in a JSON file.

A Beacon name that is not a block of the pack is an error. An `origin` and
a `layer` block are only built with the module switched on, and elsewhere
`origin` and `layer` are ordinary names.

## Resources and toggles

A resource is a number per entity that Origins keeps between a lowest and
a highest value, and can show as a bar. A toggle is a `bool` per entity
that a key flips. Each is declared on a line of its own, and code reads and
stores it as a per-entity value:

```bcon
resource mana 0..100 = 100 shown
toggle flying key primary default true

origin fox {
    powers mana, flying
    choosable in origins:origin
}

entity int cost

void cast() {
    if (@s.mana >= 10 && @s.flying) {
        @s.mana -= 10
        @s.mana -= @s.cost
        @a.mana += 1
    }
}
```

The resource is a power of its own:

```json
{
  "type": "apoli:resource",
  "hidden": true,
  "min": 0,
  "max": 100,
  "start_value": 100,
  "hud_render": {
    "should_render": true
  }
}
```

Code reads it with `/resource get` and changes it with `/resource`.
`/resource` changes one entity, so `@a.mana` runs it as each player:

```mcfunction
execute store result score #main:cast.tmp-0 mypack.vars run resource get @s mypack:main/mana
execute if score #main:cast.tmp-0 mypack.vars matches 10.. if score @s mypack.main.flying matches 1 run function mypack:_beacon/main/cast/if-0
```

```mcfunction
resource change @s mypack:main/mana -10
resource operation @s mypack:main/mana -= @s mypack.main.cost
execute as @a run resource change @s mypack:main/mana 1
```

The toggle is a score, `mypack.main.flying`, and a power with two parts:
one runs when the key is pressed and makes the score the other value, and
one sets the value it starts at when the power is gained:

```json
{
  "type": "apoli:multiple",
  "hidden": true,
  "key": {
    "type": "apoli:action_on_key_press",
    "key": "key.origins.primary_active",
    "entity_action": {
      "type": "apoli:execute_command",
      "command": "execute store success score @s mypack.main.flying unless score @s mypack.main.flying matches 1"
    }
  },
  "gained": {
    "type": "origins:action_on_callback",
    "entity_action_gained": {
      "type": "apoli:execute_command",
      "command": "scoreboard players set @s mypack.main.flying 1"
    }
  }
}
```

- A resource has its lowest and highest values, then `= 100` for the value
  it starts at, the lowest when it is left out, then `shown` for a bar on
  the screen. A value stored outside them is brought to the nearer of the
  two by Origins.
- A toggle has `key primary` or `key secondary`, then `default true` to
  start it on: it starts off when `default` is left out. It starts at that
  value each time its power is gained. It is a score of Beacon's and not
  Apoli's `toggle` power, so another pack's `power_active` condition does
  not see it.
- On a line of their own at the top level of a file, both are hidden on the
  screen where a player chooses an origin, because they have no name to
  show there.
- In a `power` block, they are part of that power: `resource heat 0..20`
  in `power smoke` is the sub-power `smoke.heat`, and code still reads it
  as `@s.heat`.

## Tests

`power` and `origin` followed by a selector are tests, which go in a
condition like `entity` and `block`:

```bcon
power smoke {
    json eyes { "type": "origins:night_vision" }
}

origin fox {
    powers smoke
    choosable in origins:origin
}

on tick {
    as @a {
        if (power @s smoke && !origin @s fox) {
            /particle minecraft:smoke ~ ~1 ~ 0.2 0.2 0.2 0 2
        }
    }
}
```

Each test stores what `/power has` or `/origin has` gives back, which is
how many of the entities pass, and tests that:

```mcfunction
execute store result score #main:tick-0.tmp-0 mypack.vars run power has @s mypack:main/smoke
execute store result score #main:tick-0.tmp-1 mypack.vars run origin has @s origins:origin mypack:main/fox
execute if score #main:tick-0.tmp-0 mypack.vars matches 1.. unless score #main:tick-0.tmp-1 mypack.vars matches 1.. run particle minecraft:smoke ~ ~1 ~ 0.2 0.2 0.2 0 2
```

- `power @s smoke` is true when an entity the selector finds has the power.
  The power is named as in an origin's `powers` line: `smoke.eyes` for a
  sub-power, `origins:no_shield` for one of Origins.
- `origin @s fox` is true when a player the selector finds has the origin
  in the layer Origins shows, and `origin @s fox in extra` in the layer
  `extra`. `/origin has` only takes players.
- Without the module, a test of either kind is an error. Without a selector
  after them, `power` and `origin` are ordinary names.

## Conditions on events

`when` after an event, and a condition, keeps the event from running its
block while the condition does not hold. Origins tests it each time the
event comes: on a tick of `on tick`, or when the key of `on key` is
pressed, which then does not start the cooldown either.

```bcon
resource mana 0..100 = 100 shown
int blinks = 0

power blink {
    on key primary when (sneaking && health > 6 && @s.mana >= 10 && blinks < 50) {
        @s.mana -= 10
        blinks += 1
        /tp @s ^ ^ ^5
    }
}
```

The condition is written into the sub-power, in the words of Apoli where
it has them:

```json
{
  "type": "apoli:multiple",
  "key_primary": {
    "type": "apoli:action_on_key_press",
    "key": "key.origins.primary_active",
    "entity_action": {
      "type": "apoli:execute_command",
      "command": "function mypack:_beacon/main/blink/on-key_primary"
    },
    "condition": {
      "type": "apoli:all_of",
      "conditions": [
        {
          "type": "apoli:sneaking"
        },
        {
          "type": "apoli:health",
          "comparison": ">",
          "compare_to": 6
        },
        {
          "type": "apoli:resource",
          "resource": "mypack:main/mana",
          "comparison": ">=",
          "compare_to": 10
        },
        {
          "type": "apoli:command",
          "command": "function mypack:_beacon/main/blink/when-key_primary",
          "comparison": "==",
          "compare_to": 1
        }
      ]
    }
  }
}
```

`blinks < 50` is not a condition of Apoli, so a function tests it and
gives back 1 when it holds, and 0 when it does not:

```mcfunction
execute if score #main:blinks mypack.vars matches ..49 run return 1
return 0
```

```files
pack.mcmeta
data/minecraft/tags/function/load.json
data/mypack/function/_beacon/main/blink/on-key_primary.mcfunction
data/mypack/function/_beacon/main/blink/when-key_primary.mcfunction
data/mypack/function/_beacon/setup.mcfunction
data/mypack/powers/main/blink.json
data/mypack/powers/main/mana.json
```

What each part of a condition becomes:

- **A word** that is no name of the file is a condition of Apoli that
  has no fields: `climbing`, `collided_horizontally`, `creative_flying`,
  `daytime`, `exists`, `exposed_to_sky`, `exposed_to_sun`, `fall_flying`,
  `glowing`, `in_rain`, `in_snow`, `in_thunderstorm`, `invisible`, `living`,
  `on_fire`, `sneaking`, `sprinting`, `swimming`, `tamed` and
  `using_effective_tool`. A name the file declares comes first: with
  `bool sneaking` in the file, `sneaking` is that variable.
- **A comparison of a word** with a number is a condition of Apoli that
  compares a number of the entity: `air`, `brightness`, `fall_distance`,
  `food_level`, `health`, `relative_health`, `saturation_level`,
  `time_of_day`, `xp_levels` and `xp_points`. The number is worked out
  while building, so it can be a constant or a sum on constants.
  `air`, `food_level`, `time_of_day`, `xp_levels` and `xp_points` are
  whole numbers, and the rest take a `float` too: `health < 6.5`.
- **A resource of `@s` compared with a whole number**, as `@s.mana >= 10`,
  is Apoli's `resource` condition.
- **`&&`, `||` and `!`** become `all_of`, `any_of` and `"inverted": true`.
- **Any other part**, such as `blinks < 50`, `@s.lit` or
  `entity @s[tag=ready]`, becomes a function of its own, which Apoli's
  `command` condition runs as the entity, where it is. It is named after
  the sub-power: `when-key_primary`, then `when-key_primary-2` for a second
  part of the same condition. Parts next to each other that Origins cannot
  test make one function: `sneaking && @s.lit && blinks < 50` has one.

Apoli tests a condition whenever it asks whether the power is active,
which can be more often than the event comes. A function that a condition
calls should only read, and change nothing.

## Actions

Some things only an action of Origins can do, such as `add_velocity`,
which the player's game sees at once. `origins`, the name of an action and
its fields as JSON make a line of an `on` block that runs the action there,
between the code above it and the code below it:

```bcon
resource mana 0..100 = 100 shown

power leap {
    on key primary cooldown 40 when (@s.mana >= 5) {
        /particle minecraft:cloud ~ ~ ~ 0.3 0.1 0.3 0 10
        origins add_velocity { "y": 1.2, "space": "local" }
        @s.mana -= 5
    }
}
```

The code above the action and the code below it become a function each,
and the sub-power runs the two functions with the action between them:

```json
{
  "type": "apoli:multiple",
  "key_primary": {
    "type": "apoli:action_on_key_press",
    "cooldown": 40,
    "key": "key.origins.primary_active",
    "entity_action": {
      "type": "apoli:and",
      "actions": [
        {
          "type": "apoli:execute_command",
          "command": "function mypack:_beacon/main/leap/on-key_primary"
        },
        {
          "type": "apoli:add_velocity",
          "y": 1.2, "space": "local"
        },
        {
          "type": "apoli:execute_command",
          "command": "function mypack:_beacon/main/leap/on-key_primary-2"
        }
      ]
    },
    "condition": {
      "type": "apoli:resource",
      "resource": "mypack:main/mana",
      "comparison": ">=",
      "compare_to": 5
    }
  }
}
```

```files
pack.mcmeta
data/mypack/function/_beacon/main/leap/on-key_primary.mcfunction
data/mypack/function/_beacon/main/leap/on-key_primary-2.mcfunction
data/mypack/powers/main/leap.json
data/mypack/powers/main/mana.json
```

- The name is an entity action of Apoli, `add_velocity`, or a full name
  such as `apoli:add_velocity` or one of another mod. The JSON is the
  action's fields, without `type`, checked as the rest of the power is.
  It can paste constants in with `${...}`, and can go on over lines.
- A line goes at the top level of an `on` block, not inside an `if`, a
  loop or another block, because Origins runs the action outside the
  functions. For the same reason, `return` cannot be used in a block
  with an action line.
- A variable keeps its value across an action, and the code below runs as
  the same entity, where it is then.
- The first function is named after the sub-power, `on-key_primary`, and
  those after it `on-key_primary-2`, `-3` and so on. A block that starts
  with an action has no function before it, and a block that is one
  action is just that action.

## `on start` and `on stop`

A power that makes things in the world, such as display entities, has to
make them when it starts to apply and remove them when it stops. Apoli's
callbacks each cover some of the cases, as
[When Apoli runs a power's callbacks](#when-apoli-runs-a-powers-callbacks)
shows. `on start` and `on stop` cover them all, with a promise: `on start` runs
once whenever the power starts to apply to an entity in a loaded world,
and `on stop` once whenever it stops, and neither runs twice in a row.

```bcon
power legs {
    on start {
        /summon minecraft:block_display ~ ~ ~ {Tags:["legs"]}
    }
    on stop {
        /kill @e[type=minecraft:block_display,tag=legs]
    }
}
```

A score of the power's says whether `on start` ran last, and each of the
two tests it first, so that Apoli running `added` and `gained` for one
grant still runs `on start` once:

```mcfunction
execute if score @s mypack.main.legs-started matches 1 run return 0
scoreboard players set @s mypack.main.legs-started 1
summon minecraft:block_display ~ ~ ~ {Tags:["legs"]}
```

```files
pack.mcmeta
data/minecraft/tags/function/load.json
data/mypack/advancement/_beacon/changed_dimension.json
data/mypack/function/_beacon/changed_dimension.mcfunction
data/mypack/function/_beacon/main/legs/on-start.mcfunction
data/mypack/function/_beacon/main/legs/on-stop.mcfunction
data/mypack/function/_beacon/main/legs/restart.mcfunction
data/mypack/function/_beacon/restart.mcfunction
data/mypack/function/_beacon/setup.mcfunction
data/mypack/powers/main/legs.json
```

What runs them, case by case:

| Case | What runs | How |
|---|---|---|
| Power granted, origin chosen | `on start` | Apoli's `gained` and `added` |
| Power revoked, origin changed | `on stop` | `lost` and `removed` |
| Leaving the world | `on stop` | `removed` |
| Joining again | `on start` | `added` |
| Death | `on stop` | `action_on_death` |
| Respawn | `on start` | `respawned` and `added` |
| Changing dimension | `on stop`, then `on start` in the new dimension | an advancement with the trigger `changed_dimension`, for a player |
| `/reload`, and the world loading | `on stop`, then `on start`, for each entity whose power had started | a function in the load tag, after setup |

- The power gets three sub-powers for them: `start` holds the callbacks
  that start it, `stop` those that stop it, and `stop_death` runs on
  death. A sub-power written as JSON cannot have one of those names.
- With only one of the two written, the other is made with no code of its
  own, so that the score is set back and the first can run again.
- A power has one `on start` and one `on stop` at most. They have no
  `when`, `every` or `cooldown`, and no `origins` line, since Beacon runs
  them itself after `/reload` and on changing dimension, where an action of
  Origins cannot run.
- Beacon cannot tell when a non-player entity changes dimension. Such an
  entity is made anew in the other dimension, and Apoli's `removed` and
  `added` are expected to run `on stop` and `on start`.
- Apoli runs `removed` and `added` on Fabric's events for an entity
  leaving and entering a world. If those also come for a player who
  changes dimension, the pair runs twice for one change, in order: stop,
  start, stop, start.
- None of this has been run in the game yet.

## What is checked

Each object with a `type` is read against the type it names: a power, or
an action or condition inside one, at any depth.

- **The type.** A type of Origins or Apoli is written `origins:...`,
  `apoli:...` or with no namespace, and one that neither has is an error.
  Origins also takes some older names, such as `origins:and` for a list of
  actions, and so does Beacon.
- **The fields.** A field that must be there and is missing is an error, and
  so is a value of the wrong kind, such as text where a number goes. A field
  that the type does not read is a warning, because the game loads the file
  and ignores it, which is what usually happens to a misspelt name.
- **A `multiple` power.** Each of its other entries is a power of its own,
  checked the same way. Its name is the power's name with `_` and the
  entry's key after it: `mypack:main/legs_tick`.
- **Names in the pack's own namespace.** A power in an origin's `powers`,
  in `resource` or `power` of an action or condition, an origin in a layer,
  and a function that a command calls must be one the pack has. A file under
  `data/` counts, and so does any sub-power of a hand-written power.
- **Commands.** The command of an `execute_command` action is checked like
  a raw command, with the same messages, and `mod_commands` applies to it
  too.

<!-- example -->

```bcon error
json powers glide {
  "type": "origins:action_over_time",
  "intervel": 20,
  "entity_action": {
    "type": "origins:execute_command",
    "command": "function mypack:main/puf"
  }
}

void puff() {
    /particle minecraft:cloud ~ ~ ~ 0.2 0.2 0.2 0 5
}
```

```messages
src/main.bcon:3:3: warning: Origins does not read `intervel` in an `origins:action_over_time` power
    3 |   "intervel": 20,
      |   ^^^^^^^^^^
  hint: Did you mean `interval`?

src/main.bcon:6:26: error: the pack has no function called `mypack:main/puf`
    6 |     "command": "function mypack:main/puf"
      |                          ^^^^^^^^^^^^^^^
  hint: Did you mean `mypack:main/puff`?
```

<!-- modules: -->

## What is not checked

- **Other mods.** A type such as `extramod:wings` and a name in another
  namespace, such as `origins:fall_immunity`, are not known to Beacon, and
  are left as they are.
- **What some fields hold.** Items, blocks, attribute modifiers, keys and
  the look of a resource bar are checked by name only: Beacon knows the
  field is there, not what goes in it. A mistake there is reported by the
  game, in `logs/latest.log`, when the pack loads.
- **Files under `data/`.** They are copied into the pack as they are.
- **The item of an `icon` line.** It is checked to be a full name, not to
  be an item of the game.
- **A full name of another namespace** in a line of a block or in a test,
  such as `origins:no_shield`, is left as it is written. One of the pack's
  own namespace is checked to be in the pack.
- **Without the module**, `json powers` is written as it stands, like any
  folder Beacon does not know, and `/power` is an error whose hint is the
  line that switches the module on.

The fields of each type were read from the source code of Origins, Apoli
and Calio, which are under the MIT licence. Their notices are in the
package, in `beaconmc/targets/origins/LICENSES.txt`.

## When Apoli runs a power's callbacks

This is what [`on start` and `on stop`](#on-start-and-on-stop) are built
on. The callbacks of `origins:action_on_callback` do not run only when
their names suggest. This was read from the source of Apoli 2.12.0-pre.4, and has not
been tried in the game:

- A grant runs `added` then `gained`, and a revoke runs `removed` then
  `lost`.
- `added` and `removed` also run whenever the server loads or unloads an
  entity that has the power, through Fabric's `ENTITY_LOAD` and
  `ENTITY_UNLOAD` events.
- `respawned` runs for the new player after a respawn.

| Case | Apoli calls | Display entities a power made |
|---|---|---|
| Power granted, origin chosen | `added`, `gained` (and `chosen` from Origins) | not made yet |
| Power revoked, origin changed | `removed`, `lost` | left behind |
| Leaving the world | `removed` (unload) | left in the world |
| Joining again | `added` (load) | the old ones are still there |
| Death | nothing (`action_on_death` is a power type of its own) | left where the player died |
| Respawn | `removed` for the old body, `added` for the new one, then `respawned`, as the source reads | still where the player died |
| Changing dimension | probably `removed` then `added`, if Fabric reports the move as an unload and a load | left in the old dimension |
| `/reload` | nothing | still there |
