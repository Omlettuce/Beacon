# src/main.bcon:16  void sizes()
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:grown.x show.vars
execute store result storage show:_beacon macro.v1 double 0.001 run scoreboard players get #main:grown.y show.vars
execute store result storage show:_beacon macro.v2 double 0.001 run scoreboard players get #main:grown.z show.vars
function show:_beacon/main/sizes/macro-0 with storage show:_beacon macro
scoreboard players operation #main:sizes.tmp-0 show.vars = #main:grown.x show.vars
scoreboard players operation #main:sizes.tmp-1 show.vars = #main:sizes.tmp-0 show.vars
scoreboard players operation #main:sizes.tmp-1 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-0 show.vars %= #1000 show.vars
scoreboard players operation #main:sizes.tmp-2 show.vars = #main:wave show.vars
scoreboard players operation #main:sizes.tmp-2 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-3 show.vars = #main:wave show.vars
scoreboard players operation #main:sizes.tmp-3 show.vars %= #1000 show.vars
scoreboard players operation #main:sizes.tmp-1 show.vars *= #main:wave show.vars
scoreboard players operation #main:sizes.tmp-2 show.vars *= #main:sizes.tmp-0 show.vars
scoreboard players operation #main:sizes.tmp-0 show.vars *= #main:sizes.tmp-3 show.vars
scoreboard players operation #main:sizes.tmp-0 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-0 show.vars += #main:sizes.tmp-1 show.vars
scoreboard players operation #main:sizes.tmp-0 show.vars += #main:sizes.tmp-2 show.vars
scoreboard players operation #main:sizes.tmp-4 show.vars = #main:grown.y show.vars
scoreboard players operation #main:sizes.tmp-5 show.vars = #main:sizes.tmp-4 show.vars
scoreboard players operation #main:sizes.tmp-5 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-4 show.vars %= #1000 show.vars
scoreboard players operation #main:sizes.tmp-6 show.vars = #main:wave show.vars
scoreboard players operation #main:sizes.tmp-6 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-7 show.vars = #main:wave show.vars
scoreboard players operation #main:sizes.tmp-7 show.vars %= #1000 show.vars
scoreboard players operation #main:sizes.tmp-5 show.vars *= #main:wave show.vars
scoreboard players operation #main:sizes.tmp-6 show.vars *= #main:sizes.tmp-4 show.vars
scoreboard players operation #main:sizes.tmp-4 show.vars *= #main:sizes.tmp-7 show.vars
scoreboard players operation #main:sizes.tmp-4 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-4 show.vars += #main:sizes.tmp-5 show.vars
scoreboard players operation #main:sizes.tmp-4 show.vars += #main:sizes.tmp-6 show.vars
scoreboard players operation #main:sizes.tmp-8 show.vars = #main:grown.z show.vars
scoreboard players operation #main:sizes.tmp-9 show.vars = #main:sizes.tmp-8 show.vars
scoreboard players operation #main:sizes.tmp-9 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-8 show.vars %= #1000 show.vars
scoreboard players operation #main:sizes.tmp-10 show.vars = #main:wave show.vars
scoreboard players operation #main:sizes.tmp-10 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-11 show.vars = #main:wave show.vars
scoreboard players operation #main:sizes.tmp-11 show.vars %= #1000 show.vars
scoreboard players operation #main:sizes.tmp-9 show.vars *= #main:wave show.vars
scoreboard players operation #main:sizes.tmp-10 show.vars *= #main:sizes.tmp-8 show.vars
scoreboard players operation #main:sizes.tmp-8 show.vars *= #main:sizes.tmp-11 show.vars
scoreboard players operation #main:sizes.tmp-8 show.vars /= #1000 show.vars
scoreboard players operation #main:sizes.tmp-8 show.vars += #main:sizes.tmp-9 show.vars
scoreboard players operation #main:sizes.tmp-8 show.vars += #main:sizes.tmp-10 show.vars
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:sizes.tmp-0 show.vars
execute store result storage show:_beacon macro.v1 double 0.001 run scoreboard players get #main:sizes.tmp-4 show.vars
execute store result storage show:_beacon macro.v2 double 0.001 run scoreboard players get #main:sizes.tmp-8 show.vars
function show:_beacon/main/sizes/macro-1 with storage show:_beacon macro
data modify entity @s transformation.scale[1] set value 2f
data modify entity @s start_interpolation set value 0
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:wave show.vars
function show:_beacon/main/sizes/macro-2 with storage show:_beacon macro
data modify entity @s start_interpolation set value 0
scoreboard players operation #main:sizes.tmp-12 show.vars = #main:number show.vars
execute store result storage show:_beacon macro.v0 int 1 run scoreboard players get #main:sizes.tmp-12 show.vars
function show:_beacon/main/sizes/macro-3 with storage show:_beacon macro
execute store result storage show:_beacon macro.v0 int 1 run scoreboard players get #main:sizes.tmp-12 show.vars
function show:_beacon/main/sizes/macro-4 with storage show:_beacon macro
