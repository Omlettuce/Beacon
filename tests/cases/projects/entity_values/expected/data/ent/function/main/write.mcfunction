# src/main.bcon:11  void write()
scoreboard players set @s ent.main.cooldown 100
scoreboard players operation @s ent.main.cooldown = #main:limit ent.vars
scoreboard players remove @s ent.main.cooldown 1
scoreboard players operation #main:write.tmp-0 ent.vars = #main:limit ent.vars
scoreboard players operation #main:write.tmp-0 ent.vars -= @s ent.main.cooldown
scoreboard players operation @s ent.main.cooldown = #main:write.tmp-0 ent.vars
scoreboard players remove @s ent.main.cooldown 1
scoreboard players operation @s ent.main.cooldown += #main:limit ent.vars
scoreboard players operation @s ent.main.cooldown *= @s ent.main.cooldown
scoreboard players set @s ent.main.ready 1
scoreboard players set @s ent.main.ready 0
execute unless score @s ent.main.cooldown matches ..-1 unless score @s ent.main.cooldown matches 1.. run scoreboard players set @s ent.main.ready 1
execute store success score @s ent.main.ready unless score @s ent.main.ready matches 1
scoreboard players set #main:write.tmp-1 ent.vars 0
execute if score @s ent.main.ready matches 1 unless score @s ent.main.cooldown matches 5.. if score #main:limit ent.vars matches 1.. run scoreboard players set #main:write.tmp-1 ent.vars 1
scoreboard players operation @s ent.main.ready = #main:write.tmp-1 ent.vars
scoreboard players set @s ent.main.deaths 0
