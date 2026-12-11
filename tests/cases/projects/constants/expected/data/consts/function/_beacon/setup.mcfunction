# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add consts.vars dummy
scoreboard objectives add consts.main.score dummy
scoreboard players set #2 consts.vars 2
scoreboard players set #main:lives consts.vars 3
scoreboard players set #main:ticks_left consts.vars 1900
scoreboard players set #main:long_round consts.vars 1
