# Part of Beacon: `float cos(float degrees)`. It reads #built-in:cos.x and leaves its answer in #built-in:cos.out.
scoreboard players operation #built-in:cos.x mf.vars %= #360000 mf.vars
execute store success score #built-in:cos.flip mf.vars if score #built-in:cos.x mf.vars matches 90001..269999
execute if score #built-in:cos.flip mf.vars matches 1 run scoreboard players remove #built-in:cos.x mf.vars 180000
execute if score #built-in:cos.x mf.vars matches 270000.. run scoreboard players remove #built-in:cos.x mf.vars 360000
scoreboard players operation #built-in:cos.x mf.vars /= #2 mf.vars
scoreboard players operation #built-in:cos.x mf.vars *= #built-in:cos.x mf.vars
scoreboard players operation #built-in:cos.x mf.vars /= #-160000 mf.vars
scoreboard players operation #built-in:cos.out mf.vars = #built-in:cos.x mf.vars
scoreboard players add #built-in:cos.out mf.vars 166906
scoreboard players operation #built-in:cos.out mf.vars *= #built-in:cos.x mf.vars
scoreboard players operation #built-in:cos.out mf.vars /= #65536 mf.vars
scoreboard players add #built-in:cos.out mf.vars 157321
scoreboard players operation #built-in:cos.out mf.vars *= #built-in:cos.x mf.vars
scoreboard players add #built-in:cos.out mf.vars 1614979086
scoreboard players operation #built-in:cos.out mf.vars /= #1614172 mf.vars
execute if score #built-in:cos.flip mf.vars matches 1 run scoreboard players operation #built-in:cos.out mf.vars *= #-1 mf.vars
