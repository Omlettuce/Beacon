# src/main.bcon:6  void as_conditions()
execute if entity @e[type=zombie,distance=..5] run say a zombie is near
execute unless block ~ ~-1 ~ #minecraft:air run say on the ground
execute store success score #main:as_conditions.if-2 demo.vars if predicate demo:is_sneaking
execute if score #main:as_conditions.if-2 demo.vars matches 1 run say sneaking
execute if score #main:as_conditions.if-2 demo.vars matches 0 run say standing
execute if data entity @s {OnGround:1b} run say on the ground
