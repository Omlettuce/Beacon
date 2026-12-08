# src/main.bcon:75  for (int i = 0; i < 20 && !entity @e[type=pig,distance=..1]; i += 1, positioned ^ ^ ^1)
particle minecraft:end_rod ~ ~ ~
scoreboard players add #main:in_loops.i demo.vars 1
execute positioned ^ ^ ^1 if score #main:in_loops.i demo.vars matches ..19 unless entity @e[type=pig,distance=..1] run function demo:_beacon/main/in_loops/for-0
