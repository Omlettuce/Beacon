# Part of Beacon: `float length(vec3 v)`. It reads #built-in:length.x, #built-in:length.y and #built-in:length.z and leaves its answer in #built-in:length.out.
scoreboard players operation #built-in:length.a vec.vars = #built-in:length.x vec.vars
execute if score #built-in:length.a vec.vars matches ..-1 run scoreboard players operation #built-in:length.a vec.vars *= #-1 vec.vars
scoreboard players operation #built-in:length.b vec.vars = #built-in:length.y vec.vars
execute if score #built-in:length.b vec.vars matches ..-1 run scoreboard players operation #built-in:length.b vec.vars *= #-1 vec.vars
scoreboard players operation #built-in:length.c vec.vars = #built-in:length.z vec.vars
execute if score #built-in:length.c vec.vars matches ..-1 run scoreboard players operation #built-in:length.c vec.vars *= #-1 vec.vars
scoreboard players operation #built-in:length.largest vec.vars = #built-in:length.a vec.vars
scoreboard players operation #built-in:length.largest vec.vars > #built-in:length.b vec.vars
scoreboard players operation #built-in:length.largest vec.vars > #built-in:length.c vec.vars
execute if score #built-in:length.largest vec.vars matches 0 run return run scoreboard players set #built-in:length.out vec.vars 0
scoreboard players operation #built-in:length.size vec.vars = #built-in:length.largest vec.vars
scoreboard players operation #built-in:length.divisor vec.vars = #built-in:length.largest vec.vars
scoreboard players operation #built-in:length.divisor vec.vars /= #26752 vec.vars
scoreboard players add #built-in:length.divisor vec.vars 1
scoreboard players operation #built-in:length.a vec.vars /= #built-in:length.divisor vec.vars
scoreboard players operation #built-in:length.b vec.vars /= #built-in:length.divisor vec.vars
scoreboard players operation #built-in:length.c vec.vars /= #built-in:length.divisor vec.vars
scoreboard players operation #built-in:length.largest vec.vars /= #built-in:length.divisor vec.vars
scoreboard players set #built-in:length.factor vec.vars 26751
scoreboard players operation #built-in:length.factor vec.vars /= #built-in:length.largest vec.vars
scoreboard players operation #built-in:length.a vec.vars *= #built-in:length.factor vec.vars
scoreboard players operation #built-in:length.b vec.vars *= #built-in:length.factor vec.vars
scoreboard players operation #built-in:length.c vec.vars *= #built-in:length.factor vec.vars
scoreboard players operation #built-in:length.a vec.vars *= #built-in:length.a vec.vars
scoreboard players operation #built-in:length.b vec.vars *= #built-in:length.b vec.vars
scoreboard players operation #built-in:length.c vec.vars *= #built-in:length.c vec.vars
scoreboard players operation #built-in:length.a vec.vars += #built-in:length.b vec.vars
scoreboard players operation #built-in:length.a vec.vars += #built-in:length.c vec.vars
scoreboard players operation #built-in:length.out vec.vars = #built-in:length.a vec.vars
scoreboard players operation #built-in:length.out vec.vars /= #54750 vec.vars
scoreboard players add #built-in:length.out vec.vars 11320
scoreboard players operation #built-in:length.b vec.vars = #built-in:length.a vec.vars
scoreboard players operation #built-in:length.b vec.vars /= #built-in:length.out vec.vars
scoreboard players operation #built-in:length.out vec.vars += #built-in:length.b vec.vars
scoreboard players operation #built-in:length.out vec.vars /= #2 vec.vars
scoreboard players operation #built-in:length.b vec.vars = #built-in:length.a vec.vars
scoreboard players operation #built-in:length.b vec.vars /= #built-in:length.out vec.vars
scoreboard players operation #built-in:length.out vec.vars += #built-in:length.b vec.vars
scoreboard players operation #built-in:length.out vec.vars /= #2 vec.vars
scoreboard players operation #built-in:length.out vec.vars *= #built-in:length.divisor vec.vars
scoreboard players operation #built-in:length.out vec.vars /= #built-in:length.factor vec.vars
execute if score #built-in:length.size vec.vars matches 2000001.. run return 0
scoreboard players operation #built-in:length.x vec.vars *= #built-in:length.x vec.vars
scoreboard players operation #built-in:length.y vec.vars *= #built-in:length.y vec.vars
scoreboard players operation #built-in:length.z vec.vars *= #built-in:length.z vec.vars
scoreboard players operation #built-in:length.x vec.vars += #built-in:length.y vec.vars
scoreboard players operation #built-in:length.x vec.vars += #built-in:length.z vec.vars
scoreboard players operation #built-in:length.a vec.vars = #built-in:length.out vec.vars
scoreboard players operation #built-in:length.a vec.vars *= #built-in:length.out vec.vars
scoreboard players operation #built-in:length.x vec.vars -= #built-in:length.a vec.vars
scoreboard players operation #built-in:length.x vec.vars /= #built-in:length.out vec.vars
scoreboard players operation #built-in:length.x vec.vars /= #2 vec.vars
scoreboard players operation #built-in:length.out vec.vars += #built-in:length.x vec.vars
