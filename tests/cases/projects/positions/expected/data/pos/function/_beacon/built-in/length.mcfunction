# Part of Beacon: `float length(vec3 v)`. It reads #built-in:length.x, #built-in:length.y and #built-in:length.z and leaves its answer in #built-in:length.out.
scoreboard players operation #built-in:length.a pos.vars = #built-in:length.x pos.vars
execute if score #built-in:length.a pos.vars matches ..-1 run scoreboard players operation #built-in:length.a pos.vars *= #-1 pos.vars
scoreboard players operation #built-in:length.b pos.vars = #built-in:length.y pos.vars
execute if score #built-in:length.b pos.vars matches ..-1 run scoreboard players operation #built-in:length.b pos.vars *= #-1 pos.vars
scoreboard players operation #built-in:length.c pos.vars = #built-in:length.z pos.vars
execute if score #built-in:length.c pos.vars matches ..-1 run scoreboard players operation #built-in:length.c pos.vars *= #-1 pos.vars
scoreboard players operation #built-in:length.largest pos.vars = #built-in:length.a pos.vars
scoreboard players operation #built-in:length.largest pos.vars > #built-in:length.b pos.vars
scoreboard players operation #built-in:length.largest pos.vars > #built-in:length.c pos.vars
execute if score #built-in:length.largest pos.vars matches 0 run return run scoreboard players set #built-in:length.out pos.vars 0
scoreboard players operation #built-in:length.size pos.vars = #built-in:length.largest pos.vars
scoreboard players operation #built-in:length.divisor pos.vars = #built-in:length.largest pos.vars
scoreboard players operation #built-in:length.divisor pos.vars /= #26752 pos.vars
scoreboard players add #built-in:length.divisor pos.vars 1
scoreboard players operation #built-in:length.a pos.vars /= #built-in:length.divisor pos.vars
scoreboard players operation #built-in:length.b pos.vars /= #built-in:length.divisor pos.vars
scoreboard players operation #built-in:length.c pos.vars /= #built-in:length.divisor pos.vars
scoreboard players operation #built-in:length.largest pos.vars /= #built-in:length.divisor pos.vars
scoreboard players set #built-in:length.factor pos.vars 26751
scoreboard players operation #built-in:length.factor pos.vars /= #built-in:length.largest pos.vars
scoreboard players operation #built-in:length.a pos.vars *= #built-in:length.factor pos.vars
scoreboard players operation #built-in:length.b pos.vars *= #built-in:length.factor pos.vars
scoreboard players operation #built-in:length.c pos.vars *= #built-in:length.factor pos.vars
scoreboard players operation #built-in:length.a pos.vars *= #built-in:length.a pos.vars
scoreboard players operation #built-in:length.b pos.vars *= #built-in:length.b pos.vars
scoreboard players operation #built-in:length.c pos.vars *= #built-in:length.c pos.vars
scoreboard players operation #built-in:length.a pos.vars += #built-in:length.b pos.vars
scoreboard players operation #built-in:length.a pos.vars += #built-in:length.c pos.vars
scoreboard players operation #built-in:length.out pos.vars = #built-in:length.a pos.vars
scoreboard players operation #built-in:length.out pos.vars /= #54750 pos.vars
scoreboard players add #built-in:length.out pos.vars 11320
scoreboard players operation #built-in:length.b pos.vars = #built-in:length.a pos.vars
scoreboard players operation #built-in:length.b pos.vars /= #built-in:length.out pos.vars
scoreboard players operation #built-in:length.out pos.vars += #built-in:length.b pos.vars
scoreboard players operation #built-in:length.out pos.vars /= #2 pos.vars
scoreboard players operation #built-in:length.b pos.vars = #built-in:length.a pos.vars
scoreboard players operation #built-in:length.b pos.vars /= #built-in:length.out pos.vars
scoreboard players operation #built-in:length.out pos.vars += #built-in:length.b pos.vars
scoreboard players operation #built-in:length.out pos.vars /= #2 pos.vars
scoreboard players operation #built-in:length.out pos.vars *= #built-in:length.divisor pos.vars
scoreboard players operation #built-in:length.out pos.vars /= #built-in:length.factor pos.vars
execute if score #built-in:length.size pos.vars matches 2000001.. run return 0
scoreboard players operation #built-in:length.x pos.vars *= #built-in:length.x pos.vars
scoreboard players operation #built-in:length.y pos.vars *= #built-in:length.y pos.vars
scoreboard players operation #built-in:length.z pos.vars *= #built-in:length.z pos.vars
scoreboard players operation #built-in:length.x pos.vars += #built-in:length.y pos.vars
scoreboard players operation #built-in:length.x pos.vars += #built-in:length.z pos.vars
scoreboard players operation #built-in:length.a pos.vars = #built-in:length.out pos.vars
scoreboard players operation #built-in:length.a pos.vars *= #built-in:length.out pos.vars
scoreboard players operation #built-in:length.x pos.vars -= #built-in:length.a pos.vars
scoreboard players operation #built-in:length.x pos.vars /= #built-in:length.out pos.vars
scoreboard players operation #built-in:length.x pos.vars /= #2 pos.vars
scoreboard players operation #built-in:length.out pos.vars += #built-in:length.x pos.vars
