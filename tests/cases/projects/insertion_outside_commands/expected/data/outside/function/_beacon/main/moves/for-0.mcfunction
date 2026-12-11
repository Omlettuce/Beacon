# src/main.bcon:91  for (int i = 0; i < 3; i += 1, positioned ^ ^ ^${i})
say move
scoreboard players add #main:moves.i outside.vars 1
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:moves.i outside.vars
function outside:_beacon/main/moves/macro-0 with storage outside:_beacon macro
