# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add countdown.vars dummy
scoreboard players set #20 countdown.vars 20
scoreboard players set #main:ticks_left countdown.vars 0
scoreboard players set #main:running countdown.vars 0
