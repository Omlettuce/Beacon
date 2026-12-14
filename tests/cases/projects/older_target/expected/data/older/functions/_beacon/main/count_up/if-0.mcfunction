# src/main.bcon:54  if (i >= count)
execute if score #main:total older.vars matches 21.. run scoreboard players set #main:count_up.break older.vars 1
execute if score #main:total older.vars matches 21.. run return 0
scoreboard players operation #main:total older.vars += #main:count_up.i older.vars
