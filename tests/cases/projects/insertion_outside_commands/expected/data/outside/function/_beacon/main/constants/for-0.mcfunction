# src/main.bcon:23  for (int i = 0; i < 3; i += 1, positioned ^ ^ ^${SEGMENTS})
say move
scoreboard players add #main:constants.i outside.vars 1
execute positioned ^ ^ ^3 if score #main:constants.i outside.vars matches ..2 run function outside:_beacon/main/constants/for-0
