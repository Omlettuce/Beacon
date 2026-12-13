# Part of Beacon: `float cos(float degrees)`. It reads #built-in:cos.x and leaves its answer in #built-in:cos.out.
scoreboard players operation #built-in:cos.x pos.vars %= #360000 pos.vars
execute store success score #built-in:cos.flip pos.vars if score #built-in:cos.x pos.vars matches 90001..269999
execute if score #built-in:cos.flip pos.vars matches 1 run scoreboard players remove #built-in:cos.x pos.vars 180000
execute if score #built-in:cos.x pos.vars matches 270000.. run scoreboard players remove #built-in:cos.x pos.vars 360000
scoreboard players operation #built-in:cos.x pos.vars /= #2 pos.vars
scoreboard players operation #built-in:cos.x pos.vars *= #built-in:cos.x pos.vars
scoreboard players operation #built-in:cos.x pos.vars /= #-160000 pos.vars
scoreboard players operation #built-in:cos.out pos.vars = #built-in:cos.x pos.vars
scoreboard players add #built-in:cos.out pos.vars 166906
scoreboard players operation #built-in:cos.out pos.vars *= #built-in:cos.x pos.vars
scoreboard players operation #built-in:cos.out pos.vars /= #65536 pos.vars
scoreboard players add #built-in:cos.out pos.vars 157321
scoreboard players operation #built-in:cos.out pos.vars *= #built-in:cos.x pos.vars
scoreboard players add #built-in:cos.out pos.vars 1614979086
scoreboard players operation #built-in:cos.out pos.vars /= #1614172 pos.vars
execute if score #built-in:cos.flip pos.vars matches 1 run scoreboard players operation #built-in:cos.out pos.vars *= #-1 pos.vars
