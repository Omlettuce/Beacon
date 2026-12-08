# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add demo.vars dummy
scoreboard objectives add demo.main.cooldown dummy
scoreboard players set #main:count demo.vars 0
