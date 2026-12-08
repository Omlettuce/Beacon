# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add vars.vars dummy
scoreboard players set #main:score vars.vars 5
scoreboard players set #main:running vars.vars 1
scoreboard players set #main:lowest vars.vars -3
scoreboard players add #main:total vars.vars 0
scoreboard players add #main:done vars.vars 0
