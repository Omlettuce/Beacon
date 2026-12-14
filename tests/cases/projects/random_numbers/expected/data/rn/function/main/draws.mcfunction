# src/main.bcon:9  void draws()
execute store result score #main:draws.pick rn.vars run random value 0..3
execute store result score #main:draws.die rn.vars run random value 1..6
execute store result score #main:draws.below rn.vars run random value -5..-1
execute store result score #main:draws.pitch rn.vars run random value 850..1100
execute store result score #main:draws.mixed rn.vars run random value 0..1500
execute store result score #main:draws.coarse rn.vars run random value 85..110
scoreboard players operation #main:draws.coarse rn.vars *= #1000 rn.vars
scoreboard players operation #main:draws.coarse rn.vars /= #100 rn.vars
scoreboard players set #main:draws.only rn.vars 0
