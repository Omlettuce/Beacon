# src/main.bcon:96  for (int i = 0; i < 10; i += 1, positioned ^ ^ ^0.5)
particle minecraft:end_rod ~ ~ ~
scoreboard players add #main:a_loop_inside.i demo.vars 1
execute positioned ^ ^ ^0.5 if score #main:a_loop_inside.i demo.vars matches ..9 run function demo:_beacon/main/a_loop_inside/for-0
