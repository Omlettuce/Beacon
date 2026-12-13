# src/main.bcon:32  for (int i = 0; i < 3; i += 1, positioned ^ ^ ^${GAP})
say move
scoreboard players add #main:constants.i fi.vars 1
execute positioned ^ ^ ^0.3 if score #main:constants.i fi.vars matches ..2 run function fi:_beacon/main/constants/for-0
