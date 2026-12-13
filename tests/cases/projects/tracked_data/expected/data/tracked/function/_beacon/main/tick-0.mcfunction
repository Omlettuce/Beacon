# src/main.bcon:10  on tick
execute as @a unless score @s tracked.main.hp matches 6000.. run effect give @s minecraft:regeneration 1 1 true
execute as @e[type=pig] unless score @s tracked.main.ground matches 1 run say I am flying
