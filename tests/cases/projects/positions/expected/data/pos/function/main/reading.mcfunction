# src/main.bcon:8  void reading()
execute store result score #main:reading.here.x pos.vars run data get entity @s Pos[0] 1000
execute store result score #main:reading.here.y pos.vars run data get entity @s Pos[1] 1000
execute store result score #main:reading.here.z pos.vars run data get entity @s Pos[2] 1000
execute store result score #main:reading.height pos.vars run data get entity @s Pos[1] 1000
execute store result score #main:turn pos.vars run data get entity @s Rotation[0] 1000
execute store result score #main:reading.tilt pos.vars run data get entity @s Rotation[1] 1000
execute store result score #main:reading.tmp-0 pos.vars run data get entity @s Rotation[0] 1000
execute store result score #main:reading.tmp-1 pos.vars run data get entity @s Rotation[1] 1000
scoreboard players operation #built-in:cos.x pos.vars = #main:reading.tmp-1 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:reading.tmp-2 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:reading.tmp-0 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:reading.tmp-3 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:reading.tmp-3 pos.vars *= #main:reading.tmp-2 pos.vars
scoreboard players remove #main:reading.tmp-3 pos.vars 500
scoreboard players operation #main:reading.tmp-3 pos.vars /= #-1000 pos.vars
scoreboard players operation #built-in:cos.x pos.vars = #main:reading.tmp-0 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:reading.tmp-4 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #main:reading.tmp-4 pos.vars *= #main:reading.tmp-2 pos.vars
scoreboard players add #main:reading.tmp-4 pos.vars 500
scoreboard players operation #main:reading.tmp-4 pos.vars /= #1000 pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:reading.tmp-1 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:reading.tmp-5 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:reading.tmp-5 pos.vars *= #-1 pos.vars
scoreboard players operation #main:reading.look.x pos.vars = #main:reading.tmp-3 pos.vars
scoreboard players operation #main:reading.look.y pos.vars = #main:reading.tmp-5 pos.vars
scoreboard players operation #main:reading.look.z pos.vars = #main:reading.tmp-4 pos.vars
execute store result score #main:reading.tmp-6 pos.vars run data get entity @s Rotation[1] 1000
scoreboard players operation #built-in:sin.x pos.vars = #main:reading.tmp-6 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:reading.tmp-7 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:reading.tmp-7 pos.vars *= #-1 pos.vars
scoreboard players operation #main:reading.up pos.vars = #main:reading.tmp-7 pos.vars
scoreboard players operation #main:velocity.x pos.vars = #main:reading.here.x pos.vars
scoreboard players operation #main:reading.tmp-8 pos.vars = #main:reading.look.x pos.vars
scoreboard players operation #main:reading.tmp-9 pos.vars = #main:reading.tmp-8 pos.vars
scoreboard players operation #main:reading.tmp-9 pos.vars %= #2 pos.vars
scoreboard players operation #main:reading.tmp-9 pos.vars *= #5 pos.vars
scoreboard players operation #main:reading.tmp-9 pos.vars /= #2 pos.vars
scoreboard players operation #main:reading.tmp-8 pos.vars /= #2 pos.vars
scoreboard players operation #main:reading.tmp-8 pos.vars *= #5 pos.vars
scoreboard players operation #main:reading.tmp-8 pos.vars += #main:reading.tmp-9 pos.vars
scoreboard players operation #main:velocity.x pos.vars += #main:reading.tmp-8 pos.vars
scoreboard players operation #main:velocity.y pos.vars = #main:reading.here.y pos.vars
scoreboard players operation #main:reading.tmp-10 pos.vars = #main:reading.look.y pos.vars
scoreboard players operation #main:reading.tmp-11 pos.vars = #main:reading.tmp-10 pos.vars
scoreboard players operation #main:reading.tmp-11 pos.vars %= #2 pos.vars
scoreboard players operation #main:reading.tmp-11 pos.vars *= #5 pos.vars
scoreboard players operation #main:reading.tmp-11 pos.vars /= #2 pos.vars
scoreboard players operation #main:reading.tmp-10 pos.vars /= #2 pos.vars
scoreboard players operation #main:reading.tmp-10 pos.vars *= #5 pos.vars
scoreboard players operation #main:reading.tmp-10 pos.vars += #main:reading.tmp-11 pos.vars
scoreboard players operation #main:velocity.y pos.vars += #main:reading.tmp-10 pos.vars
scoreboard players operation #main:velocity.z pos.vars = #main:reading.here.z pos.vars
scoreboard players operation #main:reading.tmp-12 pos.vars = #main:reading.look.z pos.vars
scoreboard players operation #main:reading.tmp-13 pos.vars = #main:reading.tmp-12 pos.vars
scoreboard players operation #main:reading.tmp-13 pos.vars %= #2 pos.vars
scoreboard players operation #main:reading.tmp-13 pos.vars *= #5 pos.vars
scoreboard players operation #main:reading.tmp-13 pos.vars /= #2 pos.vars
scoreboard players operation #main:reading.tmp-12 pos.vars /= #2 pos.vars
scoreboard players operation #main:reading.tmp-12 pos.vars *= #5 pos.vars
scoreboard players operation #main:reading.tmp-12 pos.vars += #main:reading.tmp-13 pos.vars
scoreboard players operation #main:velocity.z pos.vars += #main:reading.tmp-12 pos.vars
execute store result score @s pos.main.push.x run data get entity @e[tag=goal,limit=1] Pos[0] 1000
execute store result score #main:reading.tmp-14 pos.vars run data get entity @s Pos[0] 1000
scoreboard players operation @s pos.main.push.x -= #main:reading.tmp-14 pos.vars
execute store result score @s pos.main.push.y run data get entity @e[tag=goal,limit=1] Pos[1] 1000
execute store result score #main:reading.tmp-15 pos.vars run data get entity @s Pos[1] 1000
scoreboard players operation @s pos.main.push.y -= #main:reading.tmp-15 pos.vars
execute store result score @s pos.main.push.z run data get entity @e[tag=goal,limit=1] Pos[2] 1000
execute store result score #main:reading.tmp-16 pos.vars run data get entity @s Pos[2] 1000
scoreboard players operation @s pos.main.push.z -= #main:reading.tmp-16 pos.vars
execute store result score #main:reading.tmp-17 pos.vars run data get entity @p Pos[0] 1000
scoreboard players operation #main:reading.tmp-17 pos.vars -= #main:home.x pos.vars
execute store result score #main:reading.tmp-18 pos.vars run data get entity @p Pos[1] 1000
scoreboard players operation #main:reading.tmp-18 pos.vars -= #main:home.y pos.vars
execute store result score #main:reading.tmp-19 pos.vars run data get entity @p Pos[2] 1000
scoreboard players operation #main:reading.tmp-19 pos.vars -= #main:home.z pos.vars
scoreboard players operation #built-in:length.x pos.vars = #main:reading.tmp-17 pos.vars
scoreboard players operation #built-in:length.y pos.vars = #main:reading.tmp-18 pos.vars
scoreboard players operation #built-in:length.z pos.vars = #main:reading.tmp-19 pos.vars
function pos:_beacon/built-in/length
scoreboard players operation #main:turn pos.vars = #built-in:length.out pos.vars
scoreboard players operation #main:turn pos.vars += #main:reading.height pos.vars
scoreboard players operation #main:turn pos.vars += #main:reading.tilt pos.vars
scoreboard players operation #main:turn pos.vars += #main:reading.up pos.vars
