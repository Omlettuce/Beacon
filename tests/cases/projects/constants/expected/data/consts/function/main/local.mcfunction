# src/main.bcon:65  void local()
scoreboard players set #main:local.x consts.vars 8
say 4 and 8
execute if score #main:local.x consts.vars matches 1.. run say 16
scoreboard players set #main:local.i consts.vars 0
execute if score #main:local.i consts.vars matches ..3 run function consts:_beacon/main/local/for-0
