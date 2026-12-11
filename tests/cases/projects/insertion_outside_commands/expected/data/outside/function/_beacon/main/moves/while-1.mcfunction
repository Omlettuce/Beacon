# src/main.bcon:98  while (@s.lives == steps; positioned ^ ^ ^${steps})
scoreboard players add #main:steps outside.vars 1
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/moves/macro-2 with storage outside:_beacon macro
