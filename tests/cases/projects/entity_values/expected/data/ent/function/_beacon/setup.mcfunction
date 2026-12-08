# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add ent.vars dummy
scoreboard objectives add ent.game.players.lives dummy
scoreboard objectives add ent.main.cooldown dummy
scoreboard objectives add ent.main.ready dummy
scoreboard objectives add ent.main.deaths deathCount
scoreboard objectives add ent.main.health health
scoreboard objectives add ent.main.jumps minecraft.custom:minecraft.jump
scoreboard players set #2 ent.vars 2
scoreboard players set #main:limit ent.vars 5
