# src/main.bcon:44  int sign(int n)
execute if score #main:sign.n older.vars matches ..-1 run scoreboard players set #return older.vars -1
execute if score #main:sign.n older.vars matches ..-1 run return 0
scoreboard players set #return older.vars 1
