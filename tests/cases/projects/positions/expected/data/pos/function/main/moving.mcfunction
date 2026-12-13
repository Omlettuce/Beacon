# src/main.bcon:20  void moving()
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:home.x pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:home.y pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:home.z pos.vars
function pos:_beacon/main/moving/macro-0 with storage pos:_beacon macro
execute at @s positioned 0.0 0.0 0.0 run tp @s ~8 ~64.5 ~-3
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:velocity.x pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:velocity.y pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:velocity.z pos.vars
function pos:_beacon/main/moving/macro-1 with storage pos:_beacon macro
execute at @s run tp @s ~0 ~-0.5 ~0
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get @s pos.main.push.x
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get @s pos.main.push.y
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get @s pos.main.push.z
function pos:_beacon/main/moving/macro-2 with storage pos:_beacon macro
execute store result score #main:moving.tmp-0 pos.vars run data get entity @s Pos[0] 1000
scoreboard players operation #main:moving.tmp-0 pos.vars *= #2 pos.vars
execute store result score #main:moving.tmp-1 pos.vars run data get entity @s Pos[1] 1000
scoreboard players operation #main:moving.tmp-1 pos.vars *= #2 pos.vars
execute store result score #main:moving.tmp-2 pos.vars run data get entity @s Pos[2] 1000
scoreboard players operation #main:moving.tmp-2 pos.vars *= #2 pos.vars
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:moving.tmp-0 pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:moving.tmp-1 pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:moving.tmp-2 pos.vars
function pos:_beacon/main/moving/macro-3 with storage pos:_beacon macro
execute at @s positioned ~ 0.0 ~ run tp @s ~ ~70.5 ~
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:turn pos.vars
function pos:_beacon/main/moving/macro-4 with storage pos:_beacon macro
execute at @s run tp @s ~ ~ ~-1.5
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:home.x pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:home.y pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:home.z pos.vars
function pos:_beacon/main/moving/macro-5 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:velocity.x pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:velocity.y pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:velocity.z pos.vars
function pos:_beacon/main/moving/macro-6 with storage pos:_beacon macro
