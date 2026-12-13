# src/main.bcon:24  void sums()
execute store result score #main:sums.tmp-0 show.vars run data get entity @s transformation.scale[0] 1000
scoreboard players operation #main:sums.tmp-1 show.vars = #main:sums.tmp-0 show.vars
scoreboard players operation #main:sums.tmp-1 show.vars %= #10 show.vars
scoreboard players operation #main:sums.tmp-1 show.vars *= #11 show.vars
scoreboard players operation #main:sums.tmp-1 show.vars /= #10 show.vars
scoreboard players operation #main:sums.tmp-0 show.vars /= #10 show.vars
scoreboard players operation #main:sums.tmp-0 show.vars *= #11 show.vars
scoreboard players operation #main:sums.tmp-0 show.vars += #main:sums.tmp-1 show.vars
execute store result score #main:sums.tmp-2 show.vars run data get entity @s transformation.scale[1] 1000
scoreboard players operation #main:sums.tmp-3 show.vars = #main:sums.tmp-2 show.vars
scoreboard players operation #main:sums.tmp-3 show.vars %= #10 show.vars
scoreboard players operation #main:sums.tmp-3 show.vars *= #11 show.vars
scoreboard players operation #main:sums.tmp-3 show.vars /= #10 show.vars
scoreboard players operation #main:sums.tmp-2 show.vars /= #10 show.vars
scoreboard players operation #main:sums.tmp-2 show.vars *= #11 show.vars
scoreboard players operation #main:sums.tmp-2 show.vars += #main:sums.tmp-3 show.vars
execute store result score #main:sums.tmp-4 show.vars run data get entity @s transformation.scale[2] 1000
scoreboard players operation #main:sums.tmp-5 show.vars = #main:sums.tmp-4 show.vars
scoreboard players operation #main:sums.tmp-5 show.vars %= #10 show.vars
scoreboard players operation #main:sums.tmp-5 show.vars *= #11 show.vars
scoreboard players operation #main:sums.tmp-5 show.vars /= #10 show.vars
scoreboard players operation #main:sums.tmp-4 show.vars /= #10 show.vars
scoreboard players operation #main:sums.tmp-4 show.vars *= #11 show.vars
scoreboard players operation #main:sums.tmp-4 show.vars += #main:sums.tmp-5 show.vars
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:sums.tmp-0 show.vars
execute store result storage show:_beacon macro.v1 double 0.001 run scoreboard players get #main:sums.tmp-2 show.vars
execute store result storage show:_beacon macro.v2 double 0.001 run scoreboard players get #main:sums.tmp-4 show.vars
function show:_beacon/main/sums/macro-0 with storage show:_beacon macro
execute store result score #main:sums.tmp-6 show.vars run data get entity @s transformation.scale[0] 1000
scoreboard players remove #main:sums.tmp-6 show.vars 100
execute store result score #main:sums.tmp-7 show.vars run data get entity @s transformation.scale[1] 1000
scoreboard players remove #main:sums.tmp-7 show.vars 100
execute store result score #main:sums.tmp-8 show.vars run data get entity @s transformation.scale[2] 1000
scoreboard players remove #main:sums.tmp-8 show.vars 100
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:sums.tmp-6 show.vars
execute store result storage show:_beacon macro.v1 double 0.001 run scoreboard players get #main:sums.tmp-7 show.vars
execute store result storage show:_beacon macro.v2 double 0.001 run scoreboard players get #main:sums.tmp-8 show.vars
function show:_beacon/main/sums/macro-1 with storage show:_beacon macro
execute store result score #main:sums.tmp-9 show.vars run data get entity @s transformation.translation[2] 1000
scoreboard players operation #main:sums.tmp-9 show.vars += #main:wave show.vars
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:sums.tmp-9 show.vars
function show:_beacon/main/sums/macro-2 with storage show:_beacon macro
data modify entity @s start_interpolation set value 0
