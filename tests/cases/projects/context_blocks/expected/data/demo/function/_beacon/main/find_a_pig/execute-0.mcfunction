# src/main.bcon:64  as @e[type=pig]
execute if score #main:find_a_pig.return demo.vars matches 1 run return 0
scoreboard players set #return demo.vars 1
scoreboard players set #main:find_a_pig.return demo.vars 1
