# src/main.bcon:55  void commands()
execute store result score #main:commands.here.x pos.vars run data get entity @s Pos[0] 1000
execute store result score #main:commands.here.y pos.vars run data get entity @s Pos[1] 1000
execute store result score #main:commands.here.z pos.vars run data get entity @s Pos[2] 1000
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:commands.here.x pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:commands.here.y pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:commands.here.z pos.vars
function pos:_beacon/main/commands/macro-0 with storage pos:_beacon macro
execute store result score #main:commands.tmp-0 pos.vars run data get entity @s Rotation[0] 1000
execute store result score #main:commands.tmp-1 pos.vars run data get entity @s Rotation[1] 1000
scoreboard players operation #built-in:cos.x pos.vars = #main:commands.tmp-1 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:commands.tmp-2 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:commands.tmp-0 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:commands.tmp-3 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:commands.tmp-3 pos.vars *= #main:commands.tmp-2 pos.vars
scoreboard players remove #main:commands.tmp-3 pos.vars 500
scoreboard players operation #main:commands.tmp-3 pos.vars /= #-1000 pos.vars
scoreboard players operation #built-in:cos.x pos.vars = #main:commands.tmp-0 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:commands.tmp-4 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #main:commands.tmp-4 pos.vars *= #main:commands.tmp-2 pos.vars
scoreboard players add #main:commands.tmp-4 pos.vars 500
scoreboard players operation #main:commands.tmp-4 pos.vars /= #1000 pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:commands.tmp-1 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:commands.tmp-5 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:commands.tmp-5 pos.vars *= #-1 pos.vars
execute store result score #main:commands.tmp-6 pos.vars run data get entity @s Pos[0] 1000
scoreboard players operation #main:commands.tmp-6 pos.vars += #main:commands.tmp-3 pos.vars
execute store result score #main:commands.tmp-7 pos.vars run data get entity @s Pos[1] 1000
scoreboard players operation #main:commands.tmp-7 pos.vars += #main:commands.tmp-5 pos.vars
execute store result score #main:commands.tmp-8 pos.vars run data get entity @s Pos[2] 1000
scoreboard players operation #main:commands.tmp-8 pos.vars += #main:commands.tmp-4 pos.vars
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:commands.tmp-6 pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:commands.tmp-7 pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:commands.tmp-8 pos.vars
function pos:_beacon/main/commands/macro-1 with storage pos:_beacon macro
execute store result score #main:commands.tmp-9 pos.vars run data get entity @s Rotation[0] 1000
execute store result score #main:commands.tmp-11 pos.vars run data get entity @s Rotation[1] 1000
scoreboard players operation #built-in:sin.x pos.vars = #main:commands.tmp-11 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:commands.tmp-12 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:commands.tmp-12 pos.vars *= #-1 pos.vars
scoreboard players operation #main:commands.tmp-10 pos.vars = #main:commands.tmp-12 pos.vars
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:commands.tmp-9 pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:commands.tmp-10 pos.vars
function pos:_beacon/main/commands/macro-2 with storage pos:_beacon macro
