"""Reading raw commands against Minecraft's list of commands for 1.21.1.

Every message, with its hint, is in `tests/cases/errors/raw_commands.txt`, as
a build prints it. These tests look at what is accepted, at where each
problem is found, and at the cases a whole build does not show.

The last part is what an editor is offered while a command is typed.
"""

import pytest

from beaconmc.analysis import analyse
from beaconmc.commandcheck import (
    COMMAND,
    NAME,
    SELECTOR,
    TEST,
    UNKNOWN,
    VALUE,
    WORD,
    CommandChecker,
    Problem,
    Suggestion,
    shown,
)
from beaconmc.declarations import collect
from beaconmc.diagnostics import render_all
from beaconmc.target import Target, load_target
from harness import parse_sources

CHECKER = CommandChecker(load_target(), ["power", "origin", "give"])


def problem(command: str) -> Problem:
    found = CHECKER.check(command)
    assert found is not None, f"nothing was found wrong with `{command}`"
    return found


def marked(command: str) -> tuple[str, str]:
    """The message for a command, and the part of the command it points at."""
    found = problem(command)
    return found.message, command[found.start : found.end]


# --- commands that are right -------------------------------------------------

VALID = """\
say hello there, it's me
say  two spaces go into the message
tellraw @a {"text":"Score: ","extra":[{"score":{"name":"@s","objective":"kills"}}]}
tellraw @a ["",{"text":"a b"},{"selector":"@e[type=cow, limit=1]"}]
tellraw @s "plain text"
title @a actionbar {"text":"Ready","color":"green"}
title @a times 10 70 20
scoreboard players set @s kills 0
scoreboard players set #fake mypack.vars 5
scoreboard players set $temp mypack.vars -5
scoreboard players add @a[scores={kills=1..}] kills 1
scoreboard players operation @s a += @s b
scoreboard players operation #x v >< #y v
scoreboard players reset * kills
scoreboard players reset @s
scoreboard objectives add kills minecraft.killed:minecraft.zombie
scoreboard objectives add deaths deathCount "Deaths so far"
scoreboard objectives add hp health {"text":"HP"}
scoreboard objectives setdisplay sidebar kills
scoreboard objectives setdisplay sidebar.team.red kills
scoreboard objectives modify kills numberformat styled {"color":"red"}
execute as @a at @s run say hi
execute as @a at @s if block ~ ~-1 ~ #minecraft:logs run setblock ~ ~ ~ minecraft:stone
execute if score @s kills matches 1.. run say hi
execute if score @s a = @s b run say hi
execute unless entity @e[type=minecraft:zombie,distance=..5] run return 1
execute store result score @s x run data get entity @s Pos[0] 100
execute store result storage mypack:data tmp.value int 1 run scoreboard players get @s x
execute store success bossbar mypack:bar value run kill @e[type=cow,limit=1]
execute positioned ^ ^ ^0.1 rotated ~ ~ anchored eyes facing entity @p feet run tp @s ~ ~ ~
execute positioned ~0.5 ~ ~-0.5 align xyz in minecraft:the_nether run summon minecraft:pig
execute on passengers run kill @s
execute summon minecraft:marker run tag @s add fresh
execute if items entity @s weapon.mainhand minecraft:stick run say stick
execute if items entity @s container.* #minecraft:planks[minecraft:custom_data~{a:1}] run say x
execute if predicate mypack:main/is_sneaking run say sneaking
execute if predicate {"condition":"minecraft:random_chance","chance":0.5} run say lucky
execute if data entity @s SelectedItem.components."minecraft:custom_data".tail run say tail
execute if data storage mypack:data list[{id:"a b"}] run say found
execute if loaded ~ ~ ~ run say loaded
execute if dimension minecraft:overworld run say overworld
execute if biome ~ ~ ~ #minecraft:is_forest run say forest
execute if blocks ~ ~ ~ ~1 ~1 ~1 ~ ~5 ~ masked run say same
execute if function mypack:main/check run say yes
execute as @e[type=!player,nbt={Tags:["a b"]},name="Some Name",sort=nearest,limit=3] run say x
execute as @a[advancements={minecraft:story/mine_stone=true},gamemode=!creative,level=5..] run say x
execute as @a[x=1,y=2,z=3,dx=1,dy=1,dz=1,x_rotation=-90..0,y_rotation=0..90,team=,tag=!a] run say x
execute as @e[ type = cow , limit = 1 ] run say spaces inside the brackets
execute as @e[] run say nothing between the brackets
tp @s ~ ~ ~
tp @s @p
tp @s @e[type=cow,limit=1]
tp @s @n
tp @p
tp 0 64 0
tp @s 0.5 64 -0.5 90 0
tp @s .5 64 5.
tp @e[type=cow] ~ ~1 ~ facing entity @p eyes
tp Steve Alex
tp @s 123e4567-e89b-12d3-a456-426614174000
teleport @s ^ ^ ^5
teleport @s ~ ~ ~ ~ ~
kill
kill @e[type=item]
kill "quoted name"
give @a minecraft:stick 64
clear @s #minecraft:planks 0
clear
effect give @s minecraft:speed 10 1 true
effect give @s speed infinite 255
effect clear @s
effect clear
summon minecraft:armor_stand ~ ~ ~ {Invisible:1b,Tags:["tail","seg_0"],Pose:{Head:[0f,90f,0f]}}
summon zombie
data merge entity @s {NoAI:1b, Silent: 1b}
data merge entity @s {}
data merge entity @s {"quoted name":'single quotes',n:-1.5e3}
data modify storage mypack:data path set value [I;1,2,3]
data modify storage mypack:data path set value [B; 1b, 2b]
data modify storage mypack:data path set value []
data modify storage mypack:data path set value "text with spaces"
data modify storage mypack:data path set value 5
data modify entity @s Pos[1] set from entity @p Pos[1]
data get entity @s Inventory[{Slot:0b}].id
data remove storage mypack:data tmp
function mypack:main/start
function #mypack:group
function mypack:macro {amount:5}
function mypack:macro with storage mypack:data args
schedule function mypack:main/later 5s append
schedule function mypack:main/later 1d
schedule function mypack:main/later 0.5s
schedule clear mypack:main/later
setblock ~ ~ ~ minecraft:chest[facing=north]{Items:[]} replace
setblock 0 64 0 stone
setblock ~0.5 ~ ~ stone
fill ~-1 ~ ~-1 ~1 ~ ~1 minecraft:air replace #minecraft:logs
fill 0 0 0 1 1 1 stone hollow
particle minecraft:flame ~ ~1 ~ 0 0 0 0.01 5 force @a
particle dust{color:[1.0,0.0,0.0],scale:1} ~ ~ ~
playsound minecraft:entity.experience_orb.pickup master @a ~ ~ ~ 1 1.5 0
stopsound @a * minecraft:music.game
tag @s add tail_segment
tag @s remove tail.segment-1
tag @s list
team add red "Red Team"
team modify red color red
team join red @a
time set day
time set 6000
time add 1d
time query daytime
weather clear 10s
weather rain
gamemode creative @a
gamemode creative @e[type=player]
gamemode creative @e[type=minecraft:player,limit=1]
gamemode creative @s
gamerule doDaylightCycle false
gamerule randomTickSpeed 3
difficulty peaceful
xp add @s 5 levels
experience set @s 0 points
attribute @s minecraft:generic.max_health base set 40
bossbar add mypack:bar "Boss"
bossbar set mypack:bar players @a
damage @s 5 minecraft:magic by @p
ride @s mount @e[type=pig,limit=1,sort=nearest]
item replace entity @s armor.head with minecraft:carved_pumpkin
item modify entity @s weapon.mainhand mypack:main/damage
loot give @s loot minecraft:chests/simple_dungeon
loot give @s loot {pools:[{rolls:1,entries:[{type:"minecraft:item",name:"minecraft:stick"}]}]}
forceload add ~ ~
forceload add 0 0 16 16
spreadplayers 0 0 10 50 false @a
spreadplayers ~ ~ 1 20 under 100 true @e[type=cow]
worldborder set 100 10
spawnpoint @s ~ ~ ~ 90
setworldspawn 0 64 0 ~
locate structure minecraft:village_plains
locate biome #minecraft:is_ocean
random value 1..6
random value -5..
random roll ..20 mypack:dice
return 5
return fail
return run scoreboard players get @s x
tick rate 20
advancement grant @s only minecraft:story/mine_stone
recipe give @s *
clone 0 0 0 1 1 1 5 5 5 masked move
clone from minecraft:overworld 0 0 0 1 1 1 to minecraft:the_nether 5 5 5
trigger mytrigger add 1
msg @p hello you
me waves
datapack list enabled
reload
seed
""".splitlines()


@pytest.mark.parametrize("command", VALID)
def test_a_command_minecraft_accepts(command: str) -> None:
    found = CHECKER.check(command)
    assert found is None, f"{found.message} at {command[found.start : found.end]!r}"


@pytest.mark.parametrize("value", ["{a:1,}", "[1,2,]", "{a:[1,],}"])
def test_a_comma_before_the_end_of_nbt_is_left_to_minecraft(value: str) -> None:
    """Whether the game takes it was not checked, so the build does not refuse it."""
    assert CHECKER.check(f"data modify storage a:b list append value {value}") is None


@pytest.mark.parametrize("command", ["", "   "])
def test_an_empty_command_is_left_to_the_lexer(command: str) -> None:
    assert CHECKER.check(command) is None


def test_a_macro_line_is_not_read() -> None:
    assert CHECKER.check("$say $(text) and anything else $(here)") is None
    assert CHECKER.check("$frobnicate $(x)") is None


# --- commands a mod adds -----------------------------------------------------


@pytest.mark.parametrize(
    "command",
    [
        "power grant @s mypack:tail",
        "origin set @s origins:origin mypack:fox",
        "execute as @a run power grant @s mypack:tail",
        "return run power has @s mypack:tail",
        "give @s mypack:charm with words only a mod understands",
    ],
)
def test_a_command_named_in_mod_commands_is_not_read(command: str) -> None:
    assert CHECKER.check(command) is None


def test_without_mod_commands_the_same_commands_are_unknown() -> None:
    plain = CommandChecker(load_target())
    found = plain.check("scale set pehkui:base 2 @s")
    assert found is not None
    assert found.message == "Minecraft 1.21.1 has no command `scale`"
    assert found.hint == (
        'If a mod adds this command, name it in beacon.toml: `mod_commands = ["scale"]`.'
    )
    assert plain.check("give @s mypack:charm with words") is not None


@pytest.mark.parametrize("word", ["power", "origin", "resource"])
def test_a_command_of_origins_points_to_the_module(word: str) -> None:
    found = CommandChecker(load_target()).check(f"{word} list @s")
    assert found is not None
    assert found.message == f"Minecraft 1.21.1 has no command `{word}`"
    assert found.hint == (
        f"`{word}` is a command of the Origins mod. Switch on Beacon's module for it "
        'in beacon.toml: `modules = ["origins"]`.'
    )


def test_the_commands_of_a_module_are_let_through() -> None:
    checker = CommandChecker(load_target(), (), {"power": "Origins", "resource": "Origins"})
    assert checker.check("power grant @s mypack:tail") is None
    assert checker.check("execute as @a run resource set @s mypack:bar 3") is None
    assert checker.mod_of("power") == "Origins"
    assert checker.mod_of("say") is None
    found = {item.text: item for item in checker.suggest("pow")}
    assert found["power"].detail == "a command of the Origins mod"


def test_what_comes_before_a_mod_command_is_still_read() -> None:
    assert marked("execute ass @a run power grant @s x") == ("`ass` cannot follow `execute`", "ass")


def test_a_mod_command_is_offered_for_a_name_that_is_close() -> None:
    assert problem("orgin set @s x").hint == "Did you mean `origin`?"


# --- where a problem is found ------------------------------------------------


@pytest.mark.parametrize(
    ("command", "message", "at"),
    [
        (
            "scorebord players set @s k 0",
            "Minecraft 1.21.1 has no command `scorebord`",
            "scorebord",
        ),
        ("execute as @a run sey hi", "Minecraft 1.21.1 has no command `sey`", "sey"),
        ("/say hi", "a command is written without a slash here", "/"),
        ("execute as @a run /say hi", "a command is written without a slash here", "/"),
        ("scoreboard players sett @s k 0", "`sett` cannot follow `scoreboard players`", "sett"),
        ("execute as @a run say", "this command is not finished", ""),
        ("seed 5", "`5` is more than this command takes", "5"),
        ("kill @e extra words", "`extra words` is more than this command takes", "extra words"),
        ("scoreboard  players list", "there are two spaces in a row here", "  "),
        ("kill @e[type=cow", "this `[` is never closed", "["),
        ("summon pig ~ ~ ~ {NoAI:1b", "this `{` is never closed", "{"),
        ('tellraw @a {"text":"a}', "this quote is never closed", '"'),
        ("kill @e[nbt={a:[1}]", "this `[` is never closed", "["),
    ],
)
def test_the_shape_of_a_command(command: str, message: str, at: str) -> None:
    assert marked(command) == (message, at)


def test_a_command_that_stops_early_points_just_past_its_end() -> None:
    found = problem("scoreboard players set @s kills")
    assert (found.start, found.end) == (31, 31)
    assert found.hint == (
        "After `scoreboard players set @s kills` comes a whole number (`<score>`)."
    )


def test_what_can_come_next_names_words_and_values() -> None:
    assert problem("time set").hint == (
        "After `time set` comes `day`, `midnight`, `night` or `noon` or a time (`<time>`)."
    )
    assert problem("gamemode creative @a @p").hint == (
        "`gamemode creative @a` is a whole command already."
    )
    assert problem("xp add").hint == "After `xp add` comes a player (`<targets>`)."


def test_after_run_the_hint_names_the_command_that_was_started() -> None:
    found = problem("execute as @a run scoreboard players set @s kills")
    assert found.hint == (
        "After `scoreboard players set @s kills` comes a whole number (`<score>`)."
    )


@pytest.mark.parametrize(
    ("command", "at"),
    [
        ("scoreboard players set @s kills ten", "ten"),
        ("scoreboard players set @s kills 1.5", "1.5"),
        ("scoreboard players set @s kills --1", "--1"),
        ("scoreboard players set @s kills 2147483648", "2147483648"),
        ("scoreboard players set @s kills -2147483649", "-2147483649"),
        ("effect give @s speed 10 256", "256"),
        ("effect give @s speed 0", "0"),
        ("effect give @s speed 10 1 True", "True"),
        ("playsound minecraft:a master @s ~ ~ ~ 1e5", "1e5"),
        ("playsound minecraft:a master @s ~ ~ ~ 1 2.5", "2.5"),
        ("weather clear 0", "0"),
        ("time add 5h", "5h"),
        ("time add -1", "-1"),
        ("random value 1...6", "1...6"),
        ("random value 1.5..2", "1.5..2"),
        ("tag @s add a#b", "a#b"),
        ("scoreboard players set @s my:objective 0", "my:objective"),
        ("team join red:team", "red:team"),
        ("gamemode Creative", "Creative"),
        ("execute anchored head run say x", "head"),
        ("execute align xx run say x", "xx"),
        ("scoreboard players operation @s a == @s b", "=="),
        ("team modify red color pink", "pink"),
        ("function MyPack:start", "MyPack:start"),
        ("function mypack:a:b", "mypack:a:b"),
        ("execute in the nether run say x", "nether"),
        ("execute if dimension Overworld run say x", "Overworld"),
    ],
)
def test_a_value_that_does_not_fit(command: str, at: str) -> None:
    assert marked(command)[1] == at


def test_the_limits_of_a_whole_number_are_the_ones_the_tree_gives() -> None:
    assert CHECKER.check("effect give @s speed 10 255") is None
    assert CHECKER.check("effect give @s speed 1000000") is None
    assert problem("effect give @s speed 1000001").message == (
        "`1000001` is too large for `<seconds>`: the most is `1000000`"
    )
    assert CHECKER.check("scoreboard players set @s kills 2147483647") is None
    assert CHECKER.check("scoreboard players set @s kills -2147483648") is None


def test_a_time_is_counted_in_ticks() -> None:
    assert CHECKER.check("weather clear 1") is None
    assert CHECKER.check("weather clear 0.05s") is None
    assert problem("weather clear 0.01s").message == (
        "`0.01s` is too short for `<duration>`: the least is `1`"
    )


@pytest.mark.parametrize(
    ("command", "message", "at"),
    [
        ("tp @s ~ ~", "a position needs three coordinates, and this has only two", "~ ~"),
        (
            "setblock ~ stone",
            "a block position needs three coordinates, and this has only two",
            "~ stone",
        ),
        ("tp @s ~ ~ x", "`x` is not a coordinate", "x"),
        ("tp @s ~ ~~ ~", "`~~` is not a coordinate", "~~"),
        ("tp @s ^ ~ ~", "`^` cannot be mixed with `~` or plain numbers in one position", "~"),
        ("tp @s 1 ^ ^", "`^` cannot be mixed with `~` or plain numbers in one position", "^"),
        ("setblock 0.5 0 0 stone", "`0.5` must be a whole number here", "0.5"),
        ("forceload add 1.5 0", "`1.5` must be a whole number here", "1.5"),
        ("tp @s ~ ~ ~ ~", "a rotation needs two angles, and this has only one", "~"),
        ("tp @s ~ ~ ~ ~ north", "`north` is not an angle", "north"),
        ("setworldspawn 0 64 0 north", "`north` is not an angle", "north"),
        ("tp @s ~  ~ ~", "there are two spaces in a row here", "  "),
    ],
)
def test_a_position(command: str, message: str, at: str) -> None:
    assert marked(command) == (message, at)


def test_a_command_is_read_every_way_it_can_be() -> None:
    """After `tp @s` comes an entity or a position. The reading that got furthest is reported."""
    assert CHECKER.check("tp @s @p") is None
    assert CHECKER.check("tp @s ~ ~ ~") is None
    assert marked("tp @s @e") == (
        "`@e` can match several entities, and only one is allowed for `<destination>`",
        "@e",
    )
    assert marked("tp @s 1 2 three")[1] == "three"


@pytest.mark.parametrize(
    ("command", "message", "at"),
    [
        ("kill @x", "`@x` is not a selector", "@x"),
        ("kill @", "`@` is not a selector", "@"),
        ("kill @everyone", "`@everyone` is not a selector", "@everyone"),
        ("scoreboard players reset @q[tag=a]", "`@q` is not a selector", "@q"),
        ("kill @e[type=cow]x", "a selector ends at its `]`, but `x` follows it", "x"),
        ("kill @e[type]", "`type` has no `=`", "type"),
        ("kill @e[tag=a, type]", "`type` has no `=`", "type"),
        (
            "kill @e[tag=a,typ=cow]",
            "a selector has no test called `typ` in Minecraft 1.21.1",
            "typ",
        ),
        (
            "scoreboard players reset @a[r=5]",
            "a selector has no test called `r` in Minecraft 1.21.1",
            "r",
        ),
        (
            "tp @s @a",
            "`@a` can match several entities, and only one is allowed for `<destination>`",
            "@a",
        ),
        (
            "tp @s @p[limit=2]",
            "`@p[limit=2]` can match several entities, and only one is allowed for `<destination>`",
            "@p[limit=2]",
        ),
        (
            "xp add @e 5",
            "`@e` can match entities that are not players, and only players are allowed "
            "for `<targets>`",
            "@e",
        ),
        (
            "xp add @n[type=!player] 5",
            "`@n[type=!player]` can match entities that are not players, and only players "
            "are allowed for `<targets>`",
            "@n[type=!player]",
        ),
        ("kill my#name", "`my#name` is not a selector or a player name", "my#name"),
    ],
)
def test_a_selector(command: str, message: str, at: str) -> None:
    assert marked(command) == (message, at)


def test_a_name_for_a_score_can_be_anything() -> None:
    """Only an entity has to be a selector or a player name. A score can be held by any name."""
    for name in ("#fake", "$temp", "my#name", "*", "a[b"):
        assert CHECKER.check(f"scoreboard players set {name} kills 0") is None


@pytest.mark.parametrize(
    ("command", "message", "at"),
    [
        (
            "data merge entity @s NoAI:1b",
            "expected NBT in braces for `<nbt>`, but found `NoAI:1b`",
            "NoAI:1b",
        ),
        ("data merge entity @s {NoAI 1b}", "expected `:` after the name `NoAI`", "1"),
        ('data merge entity @s {"a b" 1}', 'expected `:` after the name `"a b"`', "1"),
        ("data merge entity @s {NoAI:}", "a value is missing here", "}"),
        ("data merge entity @s {:1b}", "a name is missing here", ":"),
        ("data merge entity @s {a:[1,,2]}", "a value is missing here", ","),
        (
            "data merge entity @s {id:minecraft:stone}",
            "`minecraft:stone` needs quotes",
            "minecraft:stone",
        ),
        ("data merge entity @s {a:b c}", "expected `,` or `}` here", "c"),
        ("data merge entity @s {a:hello!}", "`hello!` needs quotes", "hello!"),
        ("data merge entity @s {my name:1}", "expected `:` after the name `my`", "n"),
        ("data merge entity @s {a:1 b:2}", "expected `,` or `}` here", "b"),
        ("data merge entity @s {a:1}}", "this NBT is complete before `}`", "}"),
        ("data modify storage a:b x set value [1 2]", "expected `,` or `]` here", "2"),
        ("data modify storage a:b x set value [I;1 2]", "expected `,` or `]` here", "2"),
    ],
)
def test_nbt(command: str, message: str, at: str) -> None:
    assert marked(command) == (message, at)


# --- values that are only known in the game ----------------------------------


@pytest.mark.parametrize(
    "command",
    [
        f"scoreboard players set @s kills {UNKNOWN}",
        f"effect give @s speed {UNKNOWN} {UNKNOWN}",
        f"tp @s ~{UNKNOWN} ~ ~-{UNKNOWN}",
        f"tag @s add tail_{UNKNOWN}",
        f"execute as @e[tag=tail_{UNKNOWN},limit={UNKNOWN}] run say {UNKNOWN}",
        f"tp @s @e[tag=tail_{UNKNOWN},limit={UNKNOWN}]",
        f"summon minecraft:marker ~ ~ ~ {{data:{{n:{UNKNOWN}}}}}",
        f"time set {UNKNOWN}",
        f"function mypack:step_{UNKNOWN}",
    ],
)
def test_a_piece_with_a_value_from_the_game_is_not_checked(command: str) -> None:
    assert CHECKER.check(command) is None


def test_the_pieces_around_a_value_from_the_game_are_checked() -> None:
    assert marked(f"effect give @s speed {UNKNOWN} 300")[1] == "300"
    assert marked(f"scoreboard players sett @s kills {UNKNOWN}")[1] == "sett"
    found = problem(f"scoreboard players set @s kills {UNKNOWN} more")
    assert found.message == "`more` is more than this command takes"


def test_a_value_from_the_game_is_never_a_fixed_word() -> None:
    found = problem(f"scoreboard players {UNKNOWN} @s kills 0")
    assert shown(found.message) == "`${...}` cannot follow `scoreboard players`"
    assert shown(problem(f"{UNKNOWN} hello").message) == (
        "Minecraft 1.21.1 has no command `${...}`"
    )


# --- the values of a command ------------------------------------------------------


def taken(command: str) -> list[tuple[str, str | None, str]]:
    """Each value of a command as the reading that fits takes it: its text, how
    the list of commands names it, and the command it is part of."""
    found = CHECKER.arguments(command)
    assert found is not None
    return [(command[item.start : item.end], item.node.parser, item.command) for item in found]


def test_the_values_of_a_command_are_found_in_order() -> None:
    assert taken('tellraw @a {"text":"a b"}') == [
        ("@a", "minecraft:entity", "tellraw"),
        ('{"text":"a b"}', "minecraft:component", "tellraw"),
    ]
    # After `run`, a value is part of the command that follows.
    assert taken(f'execute as @e[tag=t_{UNKNOWN}] run title @s actionbar "hi"') == [
        (f"@e[tag=t_{UNKNOWN}]", "minecraft:entity", "execute"),
        ("@s", "minecraft:entity", "title"),
        ('"hi"', "minecraft:component", "title"),
    ]
    assert taken("say hi") == [("hi", "minecraft:message", "say")]
    assert taken("reload") == []


def test_no_values_are_found_in_a_command_that_does_not_fit() -> None:
    assert CHECKER.arguments("tellraw @a") is None
    assert CHECKER.arguments("") is None
    # The command of a mod is not read.
    assert CHECKER.arguments("give @s stone") is None
    assert CHECKER.arguments("execute as @a run give @s stone") is None


# --- Minecraft 1.20.1 -----------------------------------------------------------

OLDER = CommandChecker(load_target("1.20.1"))


def older_problem(command: str) -> tuple[str, str, str | None]:
    """What is wrong with a command in 1.20.1: the message, the part it points at, the hint."""
    found = OLDER.check(command)
    assert found is not None, f"nothing was found wrong with `{command}`"
    return found.message, command[found.start : found.end], found.hint


@pytest.mark.parametrize(
    "command",
    [
        "particle dust 1 0 0 1 ~ ~ ~",
        "particle minecraft:dust 1.0 0.5 .25 2 ~ ~1 ~ 0 0 0 0 10 force @a",
        "particle dust_color_transition 1 0 0 1.5 0 0 1 ~ ~ ~",
        "particle block stone[facing=north] ~ ~ ~",
        "particle falling_dust minecraft:sand ~ ~ ~ 0.5 0 0.5 0 20",
        """particle item diamond_sword{display:{Name:'"a b"'}} ~ ~ ~ 0 0 0 0.1 5""",
        "particle vibration 1.5 64 -3 20 ~ ~ ~",
        "particle sculk_charge 0.5 ~ ~ ~",
        "particle shriek 10 ~ ~ ~",
        "particle flame ~ ~1 ~ 0 0 0 0.01 5",
        "return 1",
        "execute if score @s a matches 1 run return 0",
        "kill @e[type=zombie,sort=nearest,limit=1]",
    ],
)
def test_a_command_minecraft_1_20_1_accepts(command: str) -> None:
    assert OLDER.check(command) is None


@pytest.mark.parametrize(
    ("command", "message", "at"),
    [
        (
            "particle dust{color:[1,0,0],scale:1} ~ ~ ~",
            "Minecraft 1.20.1 does not read the options of a particle in braces",
            "{color:[1,0,0],scale:1}",
        ),
        (
            "particle dust ~ ~ ~",
            "expected a number for `dust`, but found `~`",
            "~",
        ),
        ("particle dust 1 0 0", "`dust` needs four numbers after its name", ""),
        (
            "particle vibration 1 2 3 1.5 ~ ~ ~",
            "expected a whole number for `vibration`, but found `1.5`",
            "1.5",
        ),
        ("random value 1..6", "Minecraft 1.20.1 has no command `random`", "random"),
        ("return run say hi", "expected a whole number for `<value>`, but found `run`", "run"),
        ("kill @n", "`@n` is not a selector", "@n"),
        (
            "function demo:f with storage demo:_beacon macro",
            "`with storage demo:_beacon macro` is more than this command takes",
            "with storage demo:_beacon macro",
        ),
    ],
)
def test_a_command_minecraft_1_20_1_refuses(command: str, message: str, at: str) -> None:
    assert older_problem(command)[:2] == (message, at)


def test_the_hint_for_a_particle_shows_how_1_20_1_reads_options() -> None:
    assert older_problem("particle dust 1 0 0")[2] == (
        "In Minecraft 1.20.1 the options of a particle follow its name as separate words: "
        "`particle dust 1.0 0.0 0.0 1.0 ~ ~ ~` for red `dust` of size 1."
    )
    assert older_problem("particle vibration 1 2 3 1.5 ~ ~ ~")[2] == (
        "`vibration` takes three numbers and a whole number after its name."
    )


def test_1_21_1_reads_the_options_of_a_particle_in_braces() -> None:
    assert CHECKER.check("particle dust{color:[1,0,0],scale:1} ~ ~ ~") is None
    assert CHECKER.check("particle dust 1 0 0 1 ~ ~ ~") is not None


def test_after_the_options_of_a_particle_its_position_is_offered() -> None:
    offered = OLDER.suggest("particle dust 1 0 0 1 ")
    assert [suggestion.text for suggestion in offered] == ["~ ~ ~", "^ ^ ^"]
    assert OLDER.suggest("particle dust 1 0 ") == []


def test_the_editor_offers_the_commands_of_the_target() -> None:
    def commands(checker: CommandChecker) -> set[str]:
        return {suggestion.text for suggestion in checker.suggest("")}

    assert "random" in commands(CHECKER)
    assert "random" not in commands(OLDER)


# --- a version without a list of commands ------------------------------------


def test_a_checker_needs_a_tree() -> None:
    bare = Target("1.0", 1, "functions", "tags/functions")
    assert bare.commands is None
    with pytest.raises(AssertionError):
        CommandChecker(bare)


def test_without_a_checker_the_analysis_reads_no_command() -> None:
    files, diagnostics = parse_sources({"main": "void f() {\n    /scorebord players list\n}\n"})
    analyse(files, collect(files, diagnostics), diagnostics)
    assert len(diagnostics) == 0
    analyse(files, collect(files, diagnostics), diagnostics, CHECKER)
    assert render_all(diagnostics.in_order()).startswith(
        "src/main.bcon:2:6: error: Minecraft 1.21.1 has no command `scorebord`\n"
    )


# --- through the analysis: where a message points -----------------------------


def located(body: str, top: str = "") -> list[tuple[str, int, int, int]]:
    """Each message for a function body, with its line, its column and its width."""
    lines = "".join(f"    {line}\n" for line in body.splitlines())
    files, diagnostics = parse_sources({"main": f"{top}void f(int n) {{\n{lines}}}\n"})
    analyse(files, collect(files, diagnostics), diagnostics, CHECKER)
    return [
        (item.message, item.span.line, item.span.column, item.span.end - item.span.start)
        for item in diagnostics.in_order()
    ]


def test_a_message_points_at_the_word_in_the_source() -> None:
    assert located("/effect give @s speed 10 300") == [
        ("`300` is too large for `<amplifier>`: the most is `255`", 2, 30, 3)
    ]


def test_on_a_continued_line_it_points_at_the_line_the_word_is_on() -> None:
    assert located("/effect give @s speed \\\n        10 \\\n      300") == [
        ("`300` is too large for `<amplifier>`: the most is `255`", 4, 11, 3)
    ]


def test_an_escaped_insertion_does_not_shift_the_place() -> None:
    assert located("/tellraw @a \\${x} extra") == [
        ("`extra` is more than this command takes", 2, 23, 5)
    ]


def test_a_pasted_value_is_pointed_at_as_a_whole() -> None:
    found = located("/effect give @s speed 10 ${BIG}", "const int BIG = 300\n")
    assert found == [("`300` is too large for `<amplifier>`: the most is `255`", 3, 30, 6)]


def test_a_word_after_a_pasted_value_is_pointed_at_itself() -> None:
    found = located("/effect give @s ${NAME} 10 300", 'const string NAME = "minecraft:speed"\n')
    assert found == [("`300` is too large for `<amplifier>`: the most is `255`", 3, 32, 3)]


def test_a_command_that_stops_early_after_a_pasted_value() -> None:
    found = located("/scoreboard players set @s ${NAME}", 'const string NAME = "kills"\n')
    assert found == [("this command is not finished", 3, 39, 0)]


def test_a_value_from_the_game_is_shown_as_an_insertion() -> None:
    assert located("/scoreboard players ${n} @s kills 0") == [
        ("`${...}` cannot follow `scoreboard players`", 2, 25, 4)
    ]


def test_text_pasted_from_a_constant_is_read_as_part_of_the_command() -> None:
    top = 'const string REST = "@s kills 0 and more"\n'
    assert located("/scoreboard players set ${REST}", top) == [
        ("`and more` is more than this command takes", 3, 29, 7)
    ]


def test_a_block_that_is_left_out_is_still_read() -> None:
    """A plain mistake is reported there. One that depends on a pasted value is not."""
    body = "const if (false) {\n    /scorebord players list\n    /effect give @s speed 10 ${BIG}\n}"
    assert located(body, "const int BIG = 300\n") == [
        ("Minecraft 1.21.1 has no command `scorebord`", 4, 10, 9)
    ]


# --- what can be written next ---------------------------------------------------

FUNCTIONS = {"minecraft:function": [("demo:main/hello", "void hello()"), ("demo:main/go", None)]}


def suggested(typed: str) -> list[str]:
    """What is offered at the end of the start of a command."""
    return [found.text for found in CHECKER.suggest(typed, FUNCTIONS)]


def test_at_the_start_every_command_is_offered() -> None:
    target = load_target()
    assert target.commands is not None
    found = CHECKER.suggest("")
    names = [item.text for item in found]
    assert names[:83] == sorted(target.commands.children)
    # The commands of mods come last. `give` is named as one here, and is Minecraft's too.
    assert names[83:] == ["origin", "power"]
    assert {item.kind for item in found} == {COMMAND}
    assert {item.start for item in found} == {0}
    by_name = {item.text: item for item in found}
    assert by_name["say"].detail is None
    assert by_name["power"].detail == "a command of a mod, from `mod_commands`"


def test_a_command_of_a_mod_that_minecraft_has_too_is_offered_once() -> None:
    assert suggested("giv") == ["give"]


@pytest.mark.parametrize(
    ("typed", "offered"),
    [
        ("sc", ["schedule", "scoreboard"]),
        ("scoreboard", ["scoreboard"]),
        ("pow", ["power"]),
        ("xyz", []),
        ("scoreboard ", ["objectives", "players"]),
        ("scoreboard pl", ["players"]),
        ("scoreboard players s", ["set"]),
        ("scoreboard players set @s demo.vars ", []),  # a number comes next
        ("time set ", ["day", "midnight", "night", "noon"]),
        ("execute if s", ["score"]),
        ("execute as @a at @s r", ["rotated", "run"]),
        ("execute as @a at @s run sched", ["schedule"]),
        ("execute as @a run execute at @s run kil", ["kill"]),
        ("tp @s ~ ~ ~ ", ["facing", "~ ~"]),
        ("say hello ", []),  # the rest of the line is the message
        ("say", ["say"]),
    ],
)
def test_the_words_of_a_command_are_offered(typed: str, offered: list[str]) -> None:
    assert suggested(typed) == offered


def test_a_word_is_offered_in_place_of_what_is_typed_of_it() -> None:
    assert CHECKER.suggest("scoreboard pl") == [Suggestion("players", 11, WORD)]
    assert CHECKER.suggest("execute as @a run sa") == [
        Suggestion("save-all", 18, COMMAND),
        Suggestion("save-off", 18, COMMAND),
        Suggestion("save-on", 18, COMMAND),
        Suggestion("say", 18, COMMAND),
    ]


@pytest.mark.parametrize(
    ("typed", "offered"),
    [
        ("gamemode ", ["adventure", "creative", "spectator", "survival"]),
        ("gamemode c", ["creative"]),
        ("team modify red color dark_g", ["dark_gray", "dark_green"]),
        ("scoreboard players operation @s a ", ["%=", "*=", "+=", "-=", "/=", "<", "=", ">", "><"]),
        ("scoreboard players operation @s a >", [">", "><"]),
        ("execute anchored ", ["eyes", "feet"]),
        ("gamerule doDaylightCycle ", ["false", "true"]),
        ("gamerule doDaylightCycle t", ["true"]),
    ],
)
def test_a_value_from_a_fixed_list_is_offered(typed: str, offered: list[str]) -> None:
    assert suggested(typed) == offered
    assert {found.kind for found in CHECKER.suggest(typed)} == {VALUE}


def test_selectors_are_offered_where_an_entity_is_named() -> None:
    assert CHECKER.suggest("kill ") == [
        Suggestion("@a", 5, SELECTOR, "every player"),
        Suggestion("@e", 5, SELECTOR, "every entity"),
        Suggestion("@n", 5, SELECTOR, "the nearest entity"),
        Suggestion("@p", 5, SELECTOR, "the nearest player"),
        Suggestion("@r", 5, SELECTOR, "a random player"),
        Suggestion("@s", 5, SELECTOR, "the entity that runs the command"),
    ]
    assert suggested("kill @") == ["@a", "@e", "@n", "@p", "@r", "@s"]
    assert suggested("kill @e") == ["@e"]
    assert suggested("kill St") == []  # a player's name
    assert suggested("scoreboard players set ") == ["@a", "@e", "@n", "@p", "@r", "@s"]


TESTS = [f"{option}=" for option in load_target().selector_options]


@pytest.mark.parametrize(
    ("typed", "offered"),
    [
        ("kill @e[", TESTS),
        ("kill @e[type=zombie,", TESTS),
        ("kill @e[type=zombie, ", TESTS),
        ("kill @e[t", ["tag=", "team=", "type="]),
        ("kill @e[type=zombie,so", ["sort="]),
        ("kill @e[nbt={a:1b},scores={b=1..},l", ["level=", "limit="]),
        ("execute as @e[tag=a] at @e[dis", ["distance="]),
        ("kill @e[sort=", ["arbitrary", "furthest", "nearest", "random"]),
        ("kill @e[sort=n", ["nearest"]),
        ("kill @a[gamemode=!", ["adventure", "creative", "spectator", "survival"]),
        ("kill @a[gamemode=!c", ["creative"]),
        ("kill @e[type=", []),  # Beacon has no list of the game's entities
        ("kill @e[tag=a]", []),  # the brackets are closed
        ('kill @e[name="a,', []),  # inside quoted text
        ("kill @e[scores={a=1,", []),  # inside the value of a test
        ("kill @e[nbt={a:", []),
    ],
)
def test_inside_a_selector_its_tests_and_their_values_are_offered(
    typed: str, offered: list[str]
) -> None:
    assert suggested(typed) == offered


def test_a_test_is_offered_with_its_equals_sign_in_place_of_what_is_typed() -> None:
    assert CHECKER.suggest("kill @e[type=zombie, so") == [Suggestion("sort=", 21, TEST)]
    assert CHECKER.suggest("kill @a[gamemode=!c") == [Suggestion("creative", 18, VALUE)]


def test_what_is_left_of_a_position_is_offered() -> None:
    assert CHECKER.suggest("setblock ") == [
        Suggestion("~ ~ ~", 9, VALUE, "the place the command runs at"),
        Suggestion("^ ^ ^", 9, VALUE, "counted from where the command looks: left, up, forwards"),
    ]
    assert suggested("setblock ~ ") == ["~ ~"]
    assert suggested("setblock ~ ~1 ") == ["~"]
    assert suggested("setblock ^ ") == ["^ ^"]
    assert suggested("setblock 1 ") == ["~ ~"]
    assert suggested("setblock ~") == []  # a number may follow
    assert suggested("setblock ~ ~ ~ ") == []  # a block comes next
    assert suggested("forceload add ") == ["~ ~"]  # two coordinates, never `^`
    assert suggested("execute rotated ") == ["as", "~ ~"]


def test_every_way_of_reading_the_command_is_followed() -> None:
    # After `tp @s` comes another entity or a position.
    assert suggested("tp @s ") == ["@a", "@e", "@n", "@p", "@r", "@s", "~ ~ ~", "^ ^ ^"]
    # `@s` is not the start of a position, so nothing is offered for one.
    assert "~ ~" not in suggested("tp @s ")


def test_the_functions_of_the_project_are_offered_where_a_function_is_named() -> None:
    assert CHECKER.suggest("function ", FUNCTIONS) == [
        Suggestion("demo:main/hello", 9, NAME, "void hello()"),
        Suggestion("demo:main/go", 9, NAME),
    ]
    assert suggested("schedule function demo:main/h") == ["demo:main/hello"]
    assert suggested("execute as @a run function demo:") == ["demo:main/hello", "demo:main/go"]
    assert CHECKER.suggest("function ") == []  # without a project there are none


@pytest.mark.parametrize(
    "typed",
    [
        "power ",
        "power grant @s ",
        "execute as @a run origin ",
        "$say $(v0) ",
        "scoreboard  ",
        "scoreboard nothing ",
        "kill @x ",
        "tellraw @a {",
        'tellraw @a "hi',
        "data merge entity @s {a:",
        "give @s stone ",
    ],
)
def test_where_nothing_can_be_said_nothing_is_offered(typed: str) -> None:
    assert suggested(typed) == []


def test_a_wrong_value_ends_that_way_of_reading_the_command() -> None:
    assert suggested("scoreboard players set @s demo.vars 1 ") == []
    assert suggested("execute if score @s a matches 1.. ru") == ["run"]
    assert suggested("execute if score @s a matches one ru") == []


def test_a_value_from_the_game_is_read_as_a_value() -> None:
    assert suggested(f"execute if score @s a matches {UNKNOWN} ru") == ["run"]
    assert suggested(f"scoreboard players set @e[tag=t_{UNKNOWN}] demo.vars 1") == []
    assert suggested(f"kill @e[tag=t_{UNKNOWN},so") == ["sort="]
