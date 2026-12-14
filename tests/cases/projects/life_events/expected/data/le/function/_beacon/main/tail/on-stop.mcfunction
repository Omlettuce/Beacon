# src/main.bcon:20  the stop for `on start`
execute unless score @s le.main.tail-started matches 1 run return 0
scoreboard players set @s le.main.tail-started 0
