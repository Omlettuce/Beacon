# src/main.bcon:21  on tick
scoreboard players enable @a dash
execute as @a[scores={dash=1..}] at @s run function cooldown:_beacon/main/tick-0/execute-0
execute as @a if score @s cooldown.main.cooldown matches 1.. run scoreboard players remove @s cooldown.main.cooldown 1
