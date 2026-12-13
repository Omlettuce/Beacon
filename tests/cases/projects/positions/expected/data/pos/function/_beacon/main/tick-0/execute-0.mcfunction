# src/main.bcon:63  as @a at @s
execute store result score #main:tick-0.tmp-0 pos.vars run data get entity @s Rotation[0] 1000
execute store result score #main:tick-0.tmp-1 pos.vars run data get entity @s Rotation[1] 1000
scoreboard players operation #built-in:cos.x pos.vars = #main:tick-0.tmp-1 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:tick-0.tmp-2 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:tick-0.tmp-0 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:tick-0.tmp-3 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:tick-0.tmp-3 pos.vars *= #main:tick-0.tmp-2 pos.vars
scoreboard players remove #main:tick-0.tmp-3 pos.vars 500
scoreboard players operation #main:tick-0.tmp-3 pos.vars /= #-1000 pos.vars
scoreboard players operation #built-in:cos.x pos.vars = #main:tick-0.tmp-0 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:tick-0.tmp-4 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #main:tick-0.tmp-4 pos.vars *= #main:tick-0.tmp-2 pos.vars
scoreboard players add #main:tick-0.tmp-4 pos.vars 500
scoreboard players operation #main:tick-0.tmp-4 pos.vars /= #1000 pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:tick-0.tmp-1 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:tick-0.tmp-5 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:tick-0.tmp-5 pos.vars *= #-1 pos.vars
scoreboard players operation #main:tick-0.tmp-6 pos.vars = @s pos.main.push.x
scoreboard players operation #main:tick-0.tmp-7 pos.vars = #main:tick-0.tmp-3 pos.vars
scoreboard players operation #main:tick-0.tmp-7 pos.vars -= #main:tick-0.tmp-6 pos.vars
scoreboard players operation #main:tick-0.tmp-7 pos.vars /= #4 pos.vars
scoreboard players operation @s pos.main.push.x += #main:tick-0.tmp-7 pos.vars
scoreboard players operation #main:tick-0.tmp-8 pos.vars = @s pos.main.push.y
scoreboard players operation #main:tick-0.tmp-9 pos.vars = #main:tick-0.tmp-5 pos.vars
scoreboard players operation #main:tick-0.tmp-9 pos.vars -= #main:tick-0.tmp-8 pos.vars
scoreboard players operation #main:tick-0.tmp-9 pos.vars /= #4 pos.vars
scoreboard players operation @s pos.main.push.y += #main:tick-0.tmp-9 pos.vars
scoreboard players operation #main:tick-0.tmp-10 pos.vars = @s pos.main.push.z
scoreboard players operation #main:tick-0.tmp-11 pos.vars = #main:tick-0.tmp-4 pos.vars
scoreboard players operation #main:tick-0.tmp-11 pos.vars -= #main:tick-0.tmp-10 pos.vars
scoreboard players operation #main:tick-0.tmp-11 pos.vars /= #4 pos.vars
scoreboard players operation @s pos.main.push.z += #main:tick-0.tmp-11 pos.vars
scoreboard players operation #main:tick-0.tmp-12 pos.vars = @s pos.main.push.x
scoreboard players operation #main:tick-0.tmp-12 pos.vars /= #10 pos.vars
scoreboard players operation #main:tick-0.tmp-13 pos.vars = @s pos.main.push.y
scoreboard players operation #main:tick-0.tmp-13 pos.vars /= #10 pos.vars
scoreboard players operation #main:tick-0.tmp-14 pos.vars = @s pos.main.push.z
scoreboard players operation #main:tick-0.tmp-14 pos.vars /= #10 pos.vars
execute store result storage pos:_beacon macro.v0 double 0.001 run scoreboard players get #main:tick-0.tmp-12 pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:tick-0.tmp-13 pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:tick-0.tmp-14 pos.vars
function pos:_beacon/main/tick-0/macro-0 with storage pos:_beacon macro
