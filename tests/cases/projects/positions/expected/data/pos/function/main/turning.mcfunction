# src/main.bcon:34  void turning()
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:turn pos.vars
function pos:_beacon/main/turning/macro-0 with storage pos:_beacon macro
execute at @s run tp @s ~ ~ ~ ~5 ~
scoreboard players set #main:turning.tmp-0 pos.vars 0
scoreboard players operation #main:turning.tmp-0 pos.vars -= #main:turn pos.vars
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:turning.tmp-0 pos.vars
function pos:_beacon/main/turning/macro-1 with storage pos:_beacon macro
execute store result score #main:turning.tmp-1 pos.vars run data get entity @s Rotation[0] 1000
scoreboard players operation #main:turning.tmp-1 pos.vars /= #2 pos.vars
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:turning.tmp-1 pos.vars
function pos:_beacon/main/turning/macro-2 with storage pos:_beacon macro
execute at @s run tp @s ~ ~ ~ ~ -45
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:turn pos.vars
function pos:_beacon/main/turning/macro-3 with storage pos:_beacon macro
execute as @e[tag=part] at @s run tp @s ~ ~ ~ 90 ~
execute as @e[tag=part] at @s run tp @s ~ ~ ~ ~ ~1.5
