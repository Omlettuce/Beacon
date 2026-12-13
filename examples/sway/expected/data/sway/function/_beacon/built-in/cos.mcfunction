# Part of Beacon: `float cos(float degrees)`. It reads #built-in:cos.x and leaves its answer in #built-in:cos.out.
scoreboard players operation #built-in:cos.x sway.vars %= #360000 sway.vars
execute store success score #built-in:cos.flip sway.vars if score #built-in:cos.x sway.vars matches 90001..269999
execute if score #built-in:cos.flip sway.vars matches 1 run scoreboard players remove #built-in:cos.x sway.vars 180000
execute if score #built-in:cos.x sway.vars matches 270000.. run scoreboard players remove #built-in:cos.x sway.vars 360000
scoreboard players operation #built-in:cos.x sway.vars /= #2 sway.vars
scoreboard players operation #built-in:cos.x sway.vars *= #built-in:cos.x sway.vars
scoreboard players operation #built-in:cos.x sway.vars /= #-160000 sway.vars
scoreboard players operation #built-in:cos.out sway.vars = #built-in:cos.x sway.vars
scoreboard players add #built-in:cos.out sway.vars 166906
scoreboard players operation #built-in:cos.out sway.vars *= #built-in:cos.x sway.vars
scoreboard players operation #built-in:cos.out sway.vars /= #65536 sway.vars
scoreboard players add #built-in:cos.out sway.vars 157321
scoreboard players operation #built-in:cos.out sway.vars *= #built-in:cos.x sway.vars
scoreboard players add #built-in:cos.out sway.vars 1614979086
scoreboard players operation #built-in:cos.out sway.vars /= #1614172 sway.vars
execute if score #built-in:cos.flip sway.vars matches 1 run scoreboard players operation #built-in:cos.out sway.vars *= #-1 sway.vars
