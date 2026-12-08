# src/main.bcon:47  void read()
scoreboard players operation #main:read.c ent.vars = @s ent.main.cooldown
scoreboard players operation #main:read.sum ent.vars = @p ent.main.deaths
scoreboard players operation #main:read.sum ent.vars += @s ent.main.health
scoreboard players operation #main:read.r ent.vars = @s ent.main.ready
scoreboard players operation #main:limit ent.vars = @s ent.main.jumps
execute if score @s ent.main.ready matches 1 run say ready
execute unless score @s ent.main.ready matches 1 run say not ready
scoreboard players operation #main:read.if-2 ent.vars = @s ent.main.ready
execute if score #main:read.if-2 ent.vars matches 1 run say ready
execute if score #main:read.if-2 ent.vars matches 0 run say not ready
