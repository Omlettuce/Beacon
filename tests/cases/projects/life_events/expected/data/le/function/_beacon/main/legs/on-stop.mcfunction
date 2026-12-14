# src/main.bcon:9  on stop
execute unless score @s le.main.legs-started matches 1 run return 0
scoreboard players set @s le.main.legs-started 0
kill @e[type=minecraft:block_display,tag=legs]
