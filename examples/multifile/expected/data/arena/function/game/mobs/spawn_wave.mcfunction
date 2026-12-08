# src/game/mobs.bcon:3  void spawn_wave(int round)
scoreboard players set #game.mobs:spawn_wave.i arena.vars 0
execute if score #game.mobs:spawn_wave.i arena.vars < #game.mobs:spawn_wave.round arena.vars run function arena:_beacon/game/mobs/spawn_wave/for-0
