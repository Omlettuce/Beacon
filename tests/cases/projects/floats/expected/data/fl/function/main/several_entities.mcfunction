# src/main.bcon:165  void several_entities()
scoreboard players operation @a fl.main.reach = #main:speed fl.vars
scoreboard players add @a fl.main.reach 500
scoreboard players operation @a fl.main.reach *= #2 fl.vars
scoreboard players operation @a fl.main.reach /= #4 fl.vars
scoreboard players operation @a fl.main.reach /= #2 fl.vars
scoreboard players operation @a fl.main.reach *= #main:count fl.vars
execute as @a run function fl:_beacon/main/several_entities/execute-0
