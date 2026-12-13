# src/main.bcon:20  void constants()
tp @s ~ ~0.3 ~
tp @s ~ ~2 ~-0.25
tp @s ~ ~0.3 ~
say gap_0.3_2 1.3 0.6 3 3
data merge entity @s {Motion: [0.0d, 0.3d, 0.0d]}
execute positioned ~ ~0.3 ~ run say header
execute if entity @e[distance=..2] run say test
scoreboard players set #main:constants.i fi.vars 0
execute if score #main:constants.i fi.vars matches ..2 run function fi:_beacon/main/constants/for-0
scoreboard players set @e[distance=..0.3,limit=1] fi.main.reach 1000
