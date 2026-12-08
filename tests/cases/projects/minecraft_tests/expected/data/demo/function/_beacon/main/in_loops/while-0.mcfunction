# src/main.bcon:72  while (block ~ ~ ~ minecraft:air; positioned ~ ~-1 ~)
particle minecraft:flame ~ ~ ~
execute positioned ~ ~-1 ~ if block ~ ~ ~ minecraft:air run function demo:_beacon/main/in_loops/while-0
