# src/main.bcon:91  int return_from_deep(int x)
execute if score #main:return_from_deep.x leave.vars matches 1.. run function leave:_beacon/main/return_from_deep/if-0
execute if score #main:return_from_deep.return leave.vars matches 1 run return run scoreboard players set #main:return_from_deep.return leave.vars 0
scoreboard players set #return leave.vars 0
