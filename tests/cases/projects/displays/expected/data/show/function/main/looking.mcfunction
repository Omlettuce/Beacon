# src/main.bcon:36  void looking()
execute at @s run tp @s ~ ~ ~ facing ~0 ~0 ~1
execute store result score #main:looking.tmp-0 show.vars run data get entity @p Pos[0] 1000
execute store result score #main:looking.tmp-1 show.vars run data get entity @s Pos[0] 1000
scoreboard players operation #main:looking.tmp-0 show.vars -= #main:looking.tmp-1 show.vars
execute store result score #main:looking.tmp-2 show.vars run data get entity @p Pos[1] 1000
execute store result score #main:looking.tmp-3 show.vars run data get entity @s Pos[1] 1000
scoreboard players operation #main:looking.tmp-2 show.vars -= #main:looking.tmp-3 show.vars
execute store result score #main:looking.tmp-4 show.vars run data get entity @p Pos[2] 1000
execute store result score #main:looking.tmp-5 show.vars run data get entity @s Pos[2] 1000
scoreboard players operation #main:looking.tmp-4 show.vars -= #main:looking.tmp-5 show.vars
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:looking.tmp-0 show.vars
execute store result storage show:_beacon macro.v1 double 0.001 run scoreboard players get #main:looking.tmp-2 show.vars
execute store result storage show:_beacon macro.v2 double 0.001 run scoreboard players get #main:looking.tmp-4 show.vars
function show:_beacon/main/looking/macro-0 with storage show:_beacon macro
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:grown.x show.vars
execute store result storage show:_beacon macro.v1 double 0.001 run scoreboard players get #main:grown.y show.vars
execute store result storage show:_beacon macro.v2 double 0.001 run scoreboard players get #main:grown.z show.vars
function show:_beacon/main/looking/macro-1 with storage show:_beacon macro
