# src/main.bcon:50  while (n * 2 < 10; n += 1, positioned ^ ^ ^1)
particle minecraft:flame ~ ~ ~
scoreboard players add #main:n loops.vars 1
execute positioned ^ ^ ^1 run function loops:_beacon/main/move_then_work/repeat-0
