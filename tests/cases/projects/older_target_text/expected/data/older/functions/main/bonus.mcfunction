# src/main.bcon:10  int bonus()
scoreboard players add #main:kills older.vars 1
scoreboard players operation #return older.vars = #main:kills older.vars
scoreboard players operation #return older.vars *= #2 older.vars
