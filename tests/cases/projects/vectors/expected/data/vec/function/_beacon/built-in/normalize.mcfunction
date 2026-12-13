# Part of Beacon: `vec3 normalize(vec3 v)`. It reads #built-in:normalize.x, #built-in:normalize.y and #built-in:normalize.z and leaves its answer in the same three scores.
scoreboard players operation #built-in:normalize.largest vec.vars = #built-in:normalize.x vec.vars
scoreboard players operation #built-in:normalize.largest vec.vars > #built-in:normalize.y vec.vars
scoreboard players operation #built-in:normalize.largest vec.vars > #built-in:normalize.z vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars = #built-in:normalize.x vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars < #built-in:normalize.y vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars < #built-in:normalize.z vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars *= #-1 vec.vars
scoreboard players operation #built-in:normalize.largest vec.vars > #built-in:normalize.spare vec.vars
execute if score #built-in:normalize.largest vec.vars matches 0 run return 0
scoreboard players operation #built-in:normalize.divisor vec.vars = #built-in:normalize.largest vec.vars
scoreboard players operation #built-in:normalize.divisor vec.vars /= #26752 vec.vars
scoreboard players add #built-in:normalize.divisor vec.vars 1
scoreboard players operation #built-in:normalize.x vec.vars /= #built-in:normalize.divisor vec.vars
scoreboard players operation #built-in:normalize.y vec.vars /= #built-in:normalize.divisor vec.vars
scoreboard players operation #built-in:normalize.z vec.vars /= #built-in:normalize.divisor vec.vars
scoreboard players operation #built-in:normalize.largest vec.vars /= #built-in:normalize.divisor vec.vars
scoreboard players set #built-in:normalize.factor vec.vars 26751
scoreboard players operation #built-in:normalize.factor vec.vars /= #built-in:normalize.largest vec.vars
scoreboard players operation #built-in:normalize.x vec.vars *= #built-in:normalize.factor vec.vars
scoreboard players operation #built-in:normalize.y vec.vars *= #built-in:normalize.factor vec.vars
scoreboard players operation #built-in:normalize.z vec.vars *= #built-in:normalize.factor vec.vars
scoreboard players operation #built-in:normalize.square vec.vars = #built-in:normalize.x vec.vars
scoreboard players operation #built-in:normalize.square vec.vars *= #built-in:normalize.x vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars = #built-in:normalize.y vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars *= #built-in:normalize.y vec.vars
scoreboard players operation #built-in:normalize.square vec.vars += #built-in:normalize.spare vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars = #built-in:normalize.z vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars *= #built-in:normalize.z vec.vars
scoreboard players operation #built-in:normalize.square vec.vars += #built-in:normalize.spare vec.vars
scoreboard players operation #built-in:normalize.root vec.vars = #built-in:normalize.square vec.vars
scoreboard players operation #built-in:normalize.root vec.vars /= #54750 vec.vars
scoreboard players add #built-in:normalize.root vec.vars 11320
scoreboard players operation #built-in:normalize.spare vec.vars = #built-in:normalize.square vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars /= #built-in:normalize.root vec.vars
scoreboard players operation #built-in:normalize.root vec.vars += #built-in:normalize.spare vec.vars
scoreboard players operation #built-in:normalize.root vec.vars /= #2 vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars = #built-in:normalize.square vec.vars
scoreboard players operation #built-in:normalize.spare vec.vars /= #built-in:normalize.root vec.vars
scoreboard players operation #built-in:normalize.root vec.vars += #built-in:normalize.spare vec.vars
scoreboard players operation #built-in:normalize.root vec.vars /= #2 vec.vars
scoreboard players operation #built-in:normalize.x vec.vars *= #2000 vec.vars
scoreboard players operation #built-in:normalize.x vec.vars += #built-in:normalize.root vec.vars
scoreboard players operation #built-in:normalize.y vec.vars *= #2000 vec.vars
scoreboard players operation #built-in:normalize.y vec.vars += #built-in:normalize.root vec.vars
scoreboard players operation #built-in:normalize.z vec.vars *= #2000 vec.vars
scoreboard players operation #built-in:normalize.z vec.vars += #built-in:normalize.root vec.vars
scoreboard players operation #built-in:normalize.root vec.vars *= #2 vec.vars
scoreboard players operation #built-in:normalize.x vec.vars /= #built-in:normalize.root vec.vars
scoreboard players operation #built-in:normalize.y vec.vars /= #built-in:normalize.root vec.vars
scoreboard players operation #built-in:normalize.z vec.vars /= #built-in:normalize.root vec.vars
