# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add older.vars dummy
scoreboard objectives add older.main.lives dummy
scoreboard players set #2 older.vars 2
scoreboard players set #main:kills older.vars 0
scoreboard players set #main:ready older.vars 1
