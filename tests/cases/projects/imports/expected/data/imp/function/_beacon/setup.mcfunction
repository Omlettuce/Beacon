# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add imp.vars dummy
scoreboard objectives add imp.game.players.lives dummy
scoreboard players set #game.players:count imp.vars 0
scoreboard players set #game.rounds:number imp.vars 0
scoreboard players set #main:total imp.vars 0
