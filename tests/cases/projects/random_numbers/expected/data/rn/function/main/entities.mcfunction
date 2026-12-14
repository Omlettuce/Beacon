# src/main.bcon:26  void entities()
execute store result score @s rn.main.roll run random value 1..6
execute store result score @s rn.main.tone run random value 500..2000
execute store result score #main:entities.tmp-0 rn.vars run random value 1..6
scoreboard players operation @a rn.main.roll = #main:entities.tmp-0 rn.vars
execute as @a store result score @s rn.main.roll run random value 1..6
