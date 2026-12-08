# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add arena.vars dummy
scoreboard objectives add arena.game.players.lives dummy
scoreboard objectives add arena.game.players.deaths deathCount
scoreboard players set #game.round:number arena.vars 0
scoreboard players set #game.round:ticks_left arena.vars 0
scoreboard players set #game.round:active arena.vars 0
