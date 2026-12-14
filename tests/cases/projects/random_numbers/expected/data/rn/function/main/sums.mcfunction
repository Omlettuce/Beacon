# src/main.bcon:39  void sums()
execute store result score #main:sums.two rn.vars run random value 1..6
execute store result score #main:sums.tmp-0 rn.vars run random value 1..6
scoreboard players operation #main:sums.two rn.vars += #main:sums.tmp-0 rn.vars
execute store result score #main:sums.tmp-1 rn.vars run random value 0..9
execute if score #main:sums.tmp-1 rn.vars matches 0 run say one time in ten
