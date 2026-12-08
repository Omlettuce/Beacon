# src/main.bcon:27  void write_to_many()
scoreboard players set @a ent.main.cooldown 0
scoreboard players operation @a ent.main.cooldown = #main:limit ent.vars
scoreboard players operation #main:write_to_many.tmp-0 ent.vars = @s ent.main.cooldown
scoreboard players add #main:write_to_many.tmp-0 ent.vars 1
scoreboard players operation @a ent.main.cooldown = #main:write_to_many.tmp-0 ent.vars
scoreboard players add @a ent.main.cooldown 5
scoreboard players operation @a ent.main.cooldown -= #main:limit ent.vars
scoreboard players operation @a ent.main.cooldown *= #2 ent.vars
scoreboard players operation #main:write_to_many.tmp-1 ent.vars = @s ent.main.cooldown
scoreboard players operation @a ent.main.cooldown += #main:write_to_many.tmp-1 ent.vars
scoreboard players operation @a ent.main.cooldown += @s ent.main.deaths
scoreboard players operation @a[tag=team] ent.main.ready = @s ent.main.ready
execute store success score #main:write_to_many.tmp-2 ent.vars if score #main:limit ent.vars matches 4..
scoreboard players operation @e[type=pig] ent.main.ready = #main:write_to_many.tmp-2 ent.vars
