# src/main.bcon:20  on start
execute if score @s le.main.tail-started matches 1 run return 0
scoreboard players set @s le.main.tail-started 1
say tail
