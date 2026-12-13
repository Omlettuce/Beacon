# Part of Beacon: `float sin(float degrees)`. It reads #built-in:sin.x and leaves its answer in #built-in:sin.out.
scoreboard players operation #built-in:sin.x mf.vars %= #360000 mf.vars
execute store success score #built-in:sin.flip mf.vars if score #built-in:sin.x mf.vars matches 180000..
execute if score #built-in:sin.flip mf.vars matches 1 run scoreboard players remove #built-in:sin.x mf.vars 180000
scoreboard players remove #built-in:sin.x mf.vars 90000
scoreboard players operation #built-in:sin.x mf.vars /= #2 mf.vars
scoreboard players operation #built-in:sin.x mf.vars *= #built-in:sin.x mf.vars
scoreboard players operation #built-in:sin.x mf.vars /= #-160000 mf.vars
scoreboard players operation #built-in:sin.out mf.vars = #built-in:sin.x mf.vars
scoreboard players add #built-in:sin.out mf.vars 166906
scoreboard players operation #built-in:sin.out mf.vars *= #built-in:sin.x mf.vars
scoreboard players operation #built-in:sin.out mf.vars /= #65536 mf.vars
scoreboard players add #built-in:sin.out mf.vars 157321
scoreboard players operation #built-in:sin.out mf.vars *= #built-in:sin.x mf.vars
scoreboard players add #built-in:sin.out mf.vars 1614979086
scoreboard players operation #built-in:sin.out mf.vars /= #1614172 mf.vars
execute if score #built-in:sin.flip mf.vars matches 1 run scoreboard players operation #built-in:sin.out mf.vars *= #-1 mf.vars
