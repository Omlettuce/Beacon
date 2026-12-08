# src/main.bcon:63  int find_a_pig()
execute as @e[type=pig] run function demo:_beacon/main/find_a_pig/execute-0
execute if score #main:find_a_pig.return demo.vars matches 1 run return run scoreboard players set #main:find_a_pig.return demo.vars 0
scoreboard players set #return demo.vars 0
