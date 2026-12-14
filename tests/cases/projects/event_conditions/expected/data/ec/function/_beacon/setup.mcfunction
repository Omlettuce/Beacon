# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add ec.vars dummy
scoreboard objectives add ec.main.glow dummy
scoreboard objectives add ec.main.cooldown dummy
scoreboard players set #main:count ec.vars 0
scoreboard players set #shadow:sneaking ec.vars 0
