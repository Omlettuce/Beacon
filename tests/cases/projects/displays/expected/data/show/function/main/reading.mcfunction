# src/main.bcon:30  void reading()
execute store result score #main:grown.x show.vars run data get entity @s transformation.scale[0] 1000
execute store result score #main:grown.y show.vars run data get entity @s transformation.scale[1] 1000
execute store result score #main:grown.z show.vars run data get entity @s transformation.scale[2] 1000
execute store result score #main:wave show.vars run data get entity @s transformation.translation[1] 1000
execute store result score #main:reading.tmp-0 show.vars run data get entity @e[tag=part,limit=1] transformation.scale[0] 1000
scoreboard players operation #main:wave show.vars += #main:reading.tmp-0 show.vars
execute store result score #main:reading.tmp-1 show.vars run data get entity @s transformation.scale[0] 1000
execute store result score #main:reading.tmp-2 show.vars run data get entity @s transformation.scale[1] 1000
execute store result score #main:reading.tmp-3 show.vars run data get entity @s transformation.scale[2] 1000
execute store result storage show:_beacon macro.v0 double 0.001 run scoreboard players get #main:reading.tmp-1 show.vars
execute store result storage show:_beacon macro.v1 double 0.001 run scoreboard players get #main:reading.tmp-2 show.vars
execute store result storage show:_beacon macro.v2 double 0.001 run scoreboard players get #main:reading.tmp-3 show.vars
function show:_beacon/main/reading/macro-0 with storage show:_beacon macro
