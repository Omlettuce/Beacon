# src/main.bcon:28  void contexts()
execute as @a at @s if block ~ ~-1 ~ #minecraft:logs run setblock ~ ~ ~ minecraft:stone
execute if score @s rawcmd.vars matches 1.. run say hi
execute unless entity @e[type=minecraft:zombie,distance=..5] run return 1
execute store result score @s rawcmd.vars run data get entity @s Pos[0] 100
execute store result storage rawcmd:data tmp.value int 1 run scoreboard players get @s rawcmd.vars
execute positioned ^ ^ ^0.1 rotated ~ ~ anchored eyes facing entity @p feet run tp @s ~ ~ ~
execute positioned ~0.5 ~ ~-0.5 align xyz in minecraft:the_nether run summon minecraft:pig
execute if items entity @s weapon.mainhand minecraft:stick run say stick
execute if predicate {"condition":"minecraft:random_chance","chance":0.5} run say lucky
execute if data entity @s SelectedItem.components."minecraft:custom_data".tail run say tail
execute if blocks ~ ~ ~ ~1 ~1 ~1 ~ ~5 ~ masked run say same
execute as @e[type=!player,nbt={Tags:["a b"]},name="Some Name",sort=nearest,limit=3] run say x
execute as @a[x=1,y=2,z=3,dx=1,dy=1,dz=1,x_rotation=-90..0,team=,tag=!a] run say x
return run scoreboard players get @s rawcmd.vars
