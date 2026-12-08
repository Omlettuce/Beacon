# src/main.bcon:63  void stored()
execute store success score #main:stored.near demo.vars if entity @e[type=zombie,distance=..5]
execute store success score #main:stored.alone demo.vars unless entity @e[type=zombie,distance=..5]
scoreboard players set #main:stored.safe demo.vars 0
execute unless entity @e[type=zombie,distance=..5] if block ~ ~-1 ~ minecraft:stone run scoreboard players set #main:stored.safe demo.vars 1
execute store success score #main:stored.busy demo.vars if entity @s[tag=busy]
execute if score #main:n demo.vars matches 1.. run scoreboard players set #main:stored.busy demo.vars 1
scoreboard players set @s demo.main.cooldown 100
