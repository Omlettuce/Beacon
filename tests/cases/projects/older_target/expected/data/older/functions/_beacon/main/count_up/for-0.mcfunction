# src/main.bcon:53  for (int i = 0; i < 10; i += 1)
execute if score #main:count_up.i older.vars >= #main:count older.vars run function older:_beacon/main/count_up/if-0
scoreboard players operation #main:count_up.break-was older.vars = #main:count_up.break older.vars
scoreboard players set #main:count_up.break older.vars 0
execute if score #main:count_up.break-was older.vars matches 1 run return 0
scoreboard players add #main:total older.vars 1
scoreboard players add #main:count_up.i older.vars 1
execute if score #main:count_up.i older.vars matches ..9 run function older:_beacon/main/count_up/for-0
