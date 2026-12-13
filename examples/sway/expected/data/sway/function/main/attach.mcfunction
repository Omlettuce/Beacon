# src/main.bcon:51  void attach()
kill @e[tag=sway]
tag @a remove sway_owner
tag @s add sway_owner
execute store result score @s sway.main.last.x run data get entity @s Pos[0] 1000
execute store result score @s sway.main.last.y run data get entity @s Pos[1] 1000
execute store result score @s sway.main.last.z run data get entity @s Pos[2] 1000
summon minecraft:block_display ~ ~ ~ {Tags:["sway","sway_0"],teleport_duration:2,block_state:{Name:"minecraft:lime_wool"}}
execute as @e[tag=sway_0,limit=1] run function sway:_beacon/main/attach/execute-0
summon minecraft:block_display ~ ~ ~ {Tags:["sway","sway_1"],teleport_duration:2,block_state:{Name:"minecraft:lime_wool"}}
execute as @e[tag=sway_1,limit=1] run function sway:_beacon/main/attach/execute-1
summon minecraft:block_display ~ ~ ~ {Tags:["sway","sway_2"],teleport_duration:2,block_state:{Name:"minecraft:lime_wool"}}
execute as @e[tag=sway_2,limit=1] run function sway:_beacon/main/attach/execute-2
summon minecraft:block_display ~ ~ ~ {Tags:["sway","sway_3"],teleport_duration:2,block_state:{Name:"minecraft:lime_wool"}}
execute as @e[tag=sway_3,limit=1] run function sway:_beacon/main/attach/execute-3
summon minecraft:block_display ~ ~ ~ {Tags:["sway","sway_4"],teleport_duration:2,block_state:{Name:"minecraft:lime_wool"}}
execute as @e[tag=sway_4,limit=1] run function sway:_beacon/main/attach/execute-4
summon minecraft:block_display ~ ~ ~ {Tags:["sway","sway_5"],teleport_duration:2,block_state:{Name:"minecraft:lime_wool"}}
execute as @e[tag=sway_5,limit=1] run function sway:_beacon/main/attach/execute-5
