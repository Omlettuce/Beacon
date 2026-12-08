# src/main.bcon:12  if (@s.zombie_kills >= 10)
scoreboard players remove @s kills.main.zombie_kills 10
scoreboard players add @s kills.main.rewards 1
give @s minecraft:emerald 1
execute store result storage kills:_beacon macro.v0 int 1 run scoreboard players get @s kills.main.rewards
function kills:_beacon/main/tick-0/macro-0 with storage kills:_beacon macro
