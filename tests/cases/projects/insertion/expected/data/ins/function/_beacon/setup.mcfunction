# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add ins.vars dummy
scoreboard objectives add ins.main.rewards dummy
scoreboard players set #2 ins.vars 2
scoreboard players set #main:steps ins.vars 3
scoreboard players set #main:done ins.vars 0
