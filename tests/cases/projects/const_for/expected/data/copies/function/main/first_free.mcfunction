# src/main.bcon:95  int first_free()
execute if score #main:total copies.vars matches 0 run return run scoreboard players set #return copies.vars 0
execute if score #main:total copies.vars matches 1 run return run scoreboard players set #return copies.vars 1
execute if score #main:total copies.vars matches 2 run return run scoreboard players set #return copies.vars 2
scoreboard players set #return copies.vars -1
