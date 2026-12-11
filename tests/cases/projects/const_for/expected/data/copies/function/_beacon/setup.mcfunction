# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add copies.vars dummy
scoreboard objectives add copies.main.cooldown dummy
scoreboard players set #2 copies.vars 2
scoreboard players set #main:total copies.vars 0
