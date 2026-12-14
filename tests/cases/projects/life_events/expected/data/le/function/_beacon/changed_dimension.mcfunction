# Changed dimension: an advancement runs it as a player who changed dimension. It runs `on stop`, then `on start`, for each of the player's powers that has started.
advancement revoke @s only le:_beacon/changed_dimension
execute if score @s le.main.legs-started matches 1 at @s run function le:_beacon/main/legs/restart
execute if score @s le.main.tail-started matches 1 at @s run function le:_beacon/main/tail/restart
