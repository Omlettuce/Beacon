# src/main.bcon:72  void entities()
scoreboard players operation @s vec.main.push.x = #main:velocity.x vec.vars
scoreboard players operation @s vec.main.push.y = #main:velocity.y vec.vars
scoreboard players operation @s vec.main.push.z = #main:velocity.z vec.vars
scoreboard players add @s vec.main.push.y 1000
scoreboard players operation @s vec.main.push.x /= #2 vec.vars
scoreboard players operation @s vec.main.push.y /= #2 vec.vars
scoreboard players operation @s vec.main.push.z /= #2 vec.vars
scoreboard players set @s vec.main.push.y 0
scoreboard players operation #main:velocity.x vec.vars = @s vec.main.push.x
scoreboard players operation #main:velocity.x vec.vars -= #main:home.x vec.vars
scoreboard players operation #main:velocity.y vec.vars = @s vec.main.push.y
scoreboard players operation #main:velocity.y vec.vars -= #main:home.y vec.vars
scoreboard players operation #main:velocity.z vec.vars = @s vec.main.push.z
scoreboard players operation #main:velocity.z vec.vars -= #main:home.z vec.vars
scoreboard players operation #built-in:length.x vec.vars = @s vec.main.push.x
scoreboard players operation #built-in:length.y vec.vars = @s vec.main.push.y
scoreboard players operation #built-in:length.z vec.vars = @s vec.main.push.z
function vec:_beacon/built-in/length
scoreboard players operation #main:speed vec.vars = #built-in:length.out vec.vars
scoreboard players set @e[tag=part] vec.main.push.x 0
scoreboard players operation @e[tag=part] vec.main.push.y = #main:speed vec.vars
scoreboard players set @e[tag=part] vec.main.push.z 0
execute as @e[tag=part] run function vec:_beacon/main/entities/execute-0
