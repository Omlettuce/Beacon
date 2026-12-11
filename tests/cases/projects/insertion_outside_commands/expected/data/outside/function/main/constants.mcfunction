# src/main.bcon:16  void constants()
execute as @e[tag=tail_3] at @s run say header
execute if entity @e[tag=tail,distance=..6] run say test
scoreboard players set #main:constants.i outside.vars 0
execute if score #main:constants.i outside.vars matches ..2 run function outside:_beacon/main/constants/for-0
scoreboard players set @e[tag=tail] outside.main.lives 3
scoreboard players operation #main:steps outside.vars = @e[tag=tail,limit=1] outside.main.lives
execute positioned ~ ~1 ~ run say a bool is 1 or 0
