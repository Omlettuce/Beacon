# src/main.bcon:6  on start
execute if score @s le.main.legs-started matches 1 run return 0
scoreboard players set @s le.main.legs-started 1
summon minecraft:block_display ~ ~ ~ {Tags:["legs"]}
