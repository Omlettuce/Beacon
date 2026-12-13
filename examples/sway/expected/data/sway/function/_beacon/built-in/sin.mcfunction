# Part of Beacon: `float sin(float degrees)`. It reads #built-in:sin.x and leaves its answer in #built-in:sin.out.
scoreboard players operation #built-in:sin.x sway.vars %= #360000 sway.vars
execute store success score #built-in:sin.flip sway.vars if score #built-in:sin.x sway.vars matches 180000..
execute if score #built-in:sin.flip sway.vars matches 1 run scoreboard players remove #built-in:sin.x sway.vars 180000
scoreboard players remove #built-in:sin.x sway.vars 90000
scoreboard players operation #built-in:sin.x sway.vars /= #2 sway.vars
scoreboard players operation #built-in:sin.x sway.vars *= #built-in:sin.x sway.vars
scoreboard players operation #built-in:sin.x sway.vars /= #-160000 sway.vars
scoreboard players operation #built-in:sin.out sway.vars = #built-in:sin.x sway.vars
scoreboard players add #built-in:sin.out sway.vars 166906
scoreboard players operation #built-in:sin.out sway.vars *= #built-in:sin.x sway.vars
scoreboard players operation #built-in:sin.out sway.vars /= #65536 sway.vars
scoreboard players add #built-in:sin.out sway.vars 157321
scoreboard players operation #built-in:sin.out sway.vars *= #built-in:sin.x sway.vars
scoreboard players add #built-in:sin.out sway.vars 1614979086
scoreboard players operation #built-in:sin.out sway.vars /= #1614172 sway.vars
execute if score #built-in:sin.flip sway.vars matches 1 run scoreboard players operation #built-in:sin.out sway.vars *= #-1 sway.vars
