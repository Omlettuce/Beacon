# src/main.bcon:36  for (int i = 0; i < 10; i += 1, positioned ~ ~1 ~)
setblock ~ ~ ~ minecraft:stone
scoreboard players add #main:moving.i loops.vars 1
execute positioned ~ ~1 ~ if score #main:moving.i loops.vars matches ..9 run function loops:_beacon/main/moving/for-0
