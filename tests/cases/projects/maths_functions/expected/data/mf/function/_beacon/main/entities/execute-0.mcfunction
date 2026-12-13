# src/main.bcon:47  as @a
scoreboard players operation #main:entities.tmp-0 mf.vars = @s mf.main.reach
execute if score #main:entities.tmp-0 mf.vars matches ..-1 run scoreboard players operation #main:entities.tmp-0 mf.vars *= #-1 mf.vars
scoreboard players operation @s mf.main.reach = #main:entities.tmp-0 mf.vars
scoreboard players operation @s mf.main.reach > #0 mf.vars
scoreboard players operation @s mf.main.reach < #10000 mf.vars
scoreboard players operation #main:entities.tmp-1 mf.vars = @s mf.main.reach
scoreboard players operation #main:entities.tmp-2 mf.vars = #main:target mf.vars
scoreboard players operation #main:entities.tmp-2 mf.vars -= #main:entities.tmp-1 mf.vars
scoreboard players operation #main:entities.tmp-2 mf.vars /= #4 mf.vars
scoreboard players operation @s mf.main.reach += #main:entities.tmp-2 mf.vars
scoreboard players operation #built-in:sqrt.x mf.vars = @s mf.main.reach
function mf:_beacon/built-in/sqrt
scoreboard players operation @s mf.main.reach = #built-in:sqrt.out mf.vars
scoreboard players operation @s mf.main.hits > #main:count mf.vars
scoreboard players operation #built-in:atan2.y mf.vars = @s mf.main.reach
scoreboard players operation #built-in:atan2.x mf.vars = #main:speed mf.vars
function mf:_beacon/built-in/atan2
scoreboard players operation #main:entities.tmp-3 mf.vars = #built-in:atan2.out mf.vars
execute store result storage mf:_beacon macro.v0 double 0.001 run scoreboard players get #main:entities.tmp-3 mf.vars
function mf:_beacon/main/entities/macro-0 with storage mf:_beacon macro
