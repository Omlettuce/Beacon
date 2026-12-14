# src/main.bcon:15  the test in a `when`: @s.cooldown > 0 && block ~ ~-1 ~ minecraft:water
execute if score @s ec.main.cooldown matches 1.. if block ~ ~-1 ~ minecraft:water run return 1
return 0
