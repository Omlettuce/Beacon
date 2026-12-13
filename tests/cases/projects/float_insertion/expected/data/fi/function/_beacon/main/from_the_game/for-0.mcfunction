# src/main.bcon:49  for (int i = 0; i < 3; i += 1, positioned ^ ^ ^${height})
say move
scoreboard players add #main:from_the_game.i fi.vars 1
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/from_the_game/macro-6 with storage fi:_beacon macro
