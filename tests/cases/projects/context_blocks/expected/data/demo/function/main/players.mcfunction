# src/main.bcon:44  int players()
scoreboard players set #main:count demo.vars 0
execute as @a run scoreboard players add #main:count demo.vars 1
scoreboard players operation #return demo.vars = #main:count demo.vars
