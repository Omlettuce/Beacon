# src/main.bcon:29  void with_a_condition()
execute as @a if score @s demo.main.cooldown matches 1.. run scoreboard players remove @s demo.main.cooldown 1
