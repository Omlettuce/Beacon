# Part of Beacon: `float sqrt(float x)`. It reads #built-in:sqrt.x and leaves its answer in #built-in:sqrt.out.
execute if score #built-in:sqrt.x mf.vars matches ..0 run return run scoreboard players set #built-in:sqrt.out mf.vars 0
scoreboard players operation #built-in:sqrt.scaled mf.vars = #built-in:sqrt.x mf.vars
scoreboard players set #built-in:sqrt.divisor mf.vars 1000
execute if score #built-in:sqrt.scaled mf.vars matches ..32767 run scoreboard players operation #built-in:sqrt.divisor mf.vars *= #256 mf.vars
execute if score #built-in:sqrt.scaled mf.vars matches ..32767 run scoreboard players operation #built-in:sqrt.scaled mf.vars *= #65536 mf.vars
execute if score #built-in:sqrt.scaled mf.vars matches ..8388607 run scoreboard players operation #built-in:sqrt.divisor mf.vars *= #16 mf.vars
execute if score #built-in:sqrt.scaled mf.vars matches ..8388607 run scoreboard players operation #built-in:sqrt.scaled mf.vars *= #256 mf.vars
execute if score #built-in:sqrt.scaled mf.vars matches ..134217727 run scoreboard players operation #built-in:sqrt.divisor mf.vars *= #4 mf.vars
execute if score #built-in:sqrt.scaled mf.vars matches ..134217727 run scoreboard players operation #built-in:sqrt.scaled mf.vars *= #16 mf.vars
execute if score #built-in:sqrt.scaled mf.vars matches ..536870911 run scoreboard players operation #built-in:sqrt.divisor mf.vars *= #2 mf.vars
execute if score #built-in:sqrt.scaled mf.vars matches ..536870911 run scoreboard players operation #built-in:sqrt.scaled mf.vars *= #4 mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars = #built-in:sqrt.scaled mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars /= #69505 mf.vars
scoreboard players add #built-in:sqrt.out mf.vars 16411
scoreboard players operation #built-in:sqrt.scaled mf.vars /= #built-in:sqrt.out mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars += #built-in:sqrt.scaled mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars /= #2 mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars *= #31623 mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars /= #built-in:sqrt.divisor mf.vars
scoreboard players operation #built-in:sqrt.high mf.vars = #built-in:sqrt.x mf.vars
scoreboard players operation #built-in:sqrt.high mf.vars /= #built-in:sqrt.out mf.vars
scoreboard players operation #built-in:sqrt.high mf.vars *= #1000 mf.vars
scoreboard players operation #built-in:sqrt.scaled mf.vars = #built-in:sqrt.x mf.vars
scoreboard players operation #built-in:sqrt.scaled mf.vars %= #built-in:sqrt.out mf.vars
scoreboard players operation #built-in:sqrt.scaled mf.vars *= #1000 mf.vars
scoreboard players operation #built-in:sqrt.scaled mf.vars /= #built-in:sqrt.out mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars += #built-in:sqrt.high mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars += #built-in:sqrt.scaled mf.vars
scoreboard players operation #built-in:sqrt.out mf.vars /= #2 mf.vars
