# src/game/mobs.bcon:4  for (int i = 0; i < round; i += 1)
execute if score #game.mobs:spawn_wave.i arena.vars matches 10.. run return 0
summon minecraft:zombie ~ ~ ~ {Tags:["arena_mob"]}
scoreboard players add #game.mobs:spawn_wave.i arena.vars 1
execute if score #game.mobs:spawn_wave.i arena.vars < #game.mobs:spawn_wave.round arena.vars run function arena:_beacon/game/mobs/spawn_wave/for-0
