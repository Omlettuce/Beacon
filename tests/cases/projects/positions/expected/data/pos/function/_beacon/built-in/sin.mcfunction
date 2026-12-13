# Part of Beacon: `float sin(float degrees)`. It reads #built-in:sin.x and leaves its answer in #built-in:sin.out.
scoreboard players operation #built-in:sin.x pos.vars %= #360000 pos.vars
execute store success score #built-in:sin.flip pos.vars if score #built-in:sin.x pos.vars matches 180000..
execute if score #built-in:sin.flip pos.vars matches 1 run scoreboard players remove #built-in:sin.x pos.vars 180000
scoreboard players remove #built-in:sin.x pos.vars 90000
scoreboard players operation #built-in:sin.x pos.vars /= #2 pos.vars
scoreboard players operation #built-in:sin.x pos.vars *= #built-in:sin.x pos.vars
scoreboard players operation #built-in:sin.x pos.vars /= #-160000 pos.vars
scoreboard players operation #built-in:sin.out pos.vars = #built-in:sin.x pos.vars
scoreboard players add #built-in:sin.out pos.vars 166906
scoreboard players operation #built-in:sin.out pos.vars *= #built-in:sin.x pos.vars
scoreboard players operation #built-in:sin.out pos.vars /= #65536 pos.vars
scoreboard players add #built-in:sin.out pos.vars 157321
scoreboard players operation #built-in:sin.out pos.vars *= #built-in:sin.x pos.vars
scoreboard players add #built-in:sin.out pos.vars 1614979086
scoreboard players operation #built-in:sin.out pos.vars /= #1614172 pos.vars
execute if score #built-in:sin.flip pos.vars matches 1 run scoreboard players operation #built-in:sin.out pos.vars *= #-1 pos.vars
