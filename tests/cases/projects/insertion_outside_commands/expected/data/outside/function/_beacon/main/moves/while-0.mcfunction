# src/main.bcon:94  while (entity @s[distance=..5]; positioned ^ ^ ^0.${steps}, rotated ~${steps} 0)
say two moves, one line
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
execute store result storage outside:_beacon macro.v1 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/moves/macro-1 with storage outside:_beacon macro
