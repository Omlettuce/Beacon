# Part of Beacon: `float sqrt(float x)`. It reads #built-in:sqrt.x and leaves its answer in #built-in:sqrt.out.
execute if score #built-in:sqrt.x older.vars matches ..0 run scoreboard players set #built-in:sqrt.out older.vars 0
execute if score #built-in:sqrt.x older.vars matches ..0 run return 0
scoreboard players operation #built-in:sqrt.scaled older.vars = #built-in:sqrt.x older.vars
scoreboard players set #built-in:sqrt.divisor older.vars 1000
execute if score #built-in:sqrt.scaled older.vars matches ..32767 run scoreboard players operation #built-in:sqrt.divisor older.vars *= #256 older.vars
execute if score #built-in:sqrt.scaled older.vars matches ..32767 run scoreboard players operation #built-in:sqrt.scaled older.vars *= #65536 older.vars
execute if score #built-in:sqrt.scaled older.vars matches ..8388607 run scoreboard players operation #built-in:sqrt.divisor older.vars *= #16 older.vars
execute if score #built-in:sqrt.scaled older.vars matches ..8388607 run scoreboard players operation #built-in:sqrt.scaled older.vars *= #256 older.vars
execute if score #built-in:sqrt.scaled older.vars matches ..134217727 run scoreboard players operation #built-in:sqrt.divisor older.vars *= #4 older.vars
execute if score #built-in:sqrt.scaled older.vars matches ..134217727 run scoreboard players operation #built-in:sqrt.scaled older.vars *= #16 older.vars
execute if score #built-in:sqrt.scaled older.vars matches ..536870911 run scoreboard players operation #built-in:sqrt.divisor older.vars *= #2 older.vars
execute if score #built-in:sqrt.scaled older.vars matches ..536870911 run scoreboard players operation #built-in:sqrt.scaled older.vars *= #4 older.vars
scoreboard players operation #built-in:sqrt.out older.vars = #built-in:sqrt.scaled older.vars
scoreboard players operation #built-in:sqrt.out older.vars /= #69505 older.vars
scoreboard players add #built-in:sqrt.out older.vars 16411
scoreboard players operation #built-in:sqrt.scaled older.vars /= #built-in:sqrt.out older.vars
scoreboard players operation #built-in:sqrt.out older.vars += #built-in:sqrt.scaled older.vars
scoreboard players operation #built-in:sqrt.out older.vars /= #2 older.vars
scoreboard players operation #built-in:sqrt.out older.vars *= #31623 older.vars
scoreboard players operation #built-in:sqrt.out older.vars /= #built-in:sqrt.divisor older.vars
scoreboard players operation #built-in:sqrt.high older.vars = #built-in:sqrt.x older.vars
scoreboard players operation #built-in:sqrt.high older.vars /= #built-in:sqrt.out older.vars
scoreboard players operation #built-in:sqrt.high older.vars *= #1000 older.vars
scoreboard players operation #built-in:sqrt.scaled older.vars = #built-in:sqrt.x older.vars
scoreboard players operation #built-in:sqrt.scaled older.vars %= #built-in:sqrt.out older.vars
scoreboard players operation #built-in:sqrt.scaled older.vars *= #1000 older.vars
scoreboard players operation #built-in:sqrt.scaled older.vars /= #built-in:sqrt.out older.vars
scoreboard players operation #built-in:sqrt.out older.vars += #built-in:sqrt.high older.vars
scoreboard players operation #built-in:sqrt.out older.vars += #built-in:sqrt.scaled older.vars
scoreboard players operation #built-in:sqrt.out older.vars /= #2 older.vars
