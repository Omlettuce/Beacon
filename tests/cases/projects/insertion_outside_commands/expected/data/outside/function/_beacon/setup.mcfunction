# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add outside.vars dummy
scoreboard objectives add outside.main.lives dummy
scoreboard players set #2 outside.vars 2
scoreboard players set #main:steps outside.vars 2
