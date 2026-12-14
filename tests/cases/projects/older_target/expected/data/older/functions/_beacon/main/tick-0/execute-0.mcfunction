# src/main.bcon:25  as @a
execute if score #main:tick-0.return older.vars matches 1 run return 0
execute if score @s older.main.stop matches 1.. run scoreboard players set #main:tick-0.return older.vars 1
execute if score @s older.main.stop matches 1.. run return 0
particle dust 1.0 0.0 0.0 1.0 ~ ~1 ~
