# src/main.bcon:11  void dash()
execute store success score #main:dash.if-0 cooldown.vars if score @s cooldown.main.cooldown matches 1..
execute if score #main:dash.if-0 cooldown.vars matches 1 run tellraw @s {"text":"Dash is not ready","color":"red"}
execute if score #main:dash.if-0 cooldown.vars matches 0 run function cooldown:_beacon/main/dash/else-0
