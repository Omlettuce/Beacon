# src/main.bcon:52  void count_up()
scoreboard players set #main:count_up.i older.vars 0
execute if score #main:count_up.i older.vars matches ..9 run function older:_beacon/main/count_up/for-0
