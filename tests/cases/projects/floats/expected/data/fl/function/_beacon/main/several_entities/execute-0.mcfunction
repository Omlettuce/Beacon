# src/main.bcon:172  as @a
scoreboard players operation #main:several_entities.tmp-0 fl.vars = @s fl.main.reach
scoreboard players operation #main:several_entities.tmp-1 fl.vars = #main:several_entities.tmp-0 fl.vars
scoreboard players operation #main:several_entities.tmp-1 fl.vars %= #2 fl.vars
scoreboard players operation #main:several_entities.tmp-1 fl.vars *= #3 fl.vars
scoreboard players operation #main:several_entities.tmp-1 fl.vars /= #2 fl.vars
scoreboard players operation #main:several_entities.tmp-0 fl.vars /= #2 fl.vars
scoreboard players operation #main:several_entities.tmp-0 fl.vars *= #3 fl.vars
scoreboard players operation #main:several_entities.tmp-0 fl.vars += #main:several_entities.tmp-1 fl.vars
scoreboard players operation @s fl.main.reach = #main:several_entities.tmp-0 fl.vars
