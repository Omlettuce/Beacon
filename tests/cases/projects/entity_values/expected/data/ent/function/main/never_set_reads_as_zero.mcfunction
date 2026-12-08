# src/main.bcon:66  void never_set_reads_as_zero()
execute if score @s ent.main.cooldown matches 1.. run say above zero
execute if score @s ent.main.cooldown matches 5 run say five
execute unless score @s ent.main.cooldown matches ..-1 unless score @s ent.main.cooldown matches 1.. run say zero
execute unless score @s ent.main.cooldown matches 6.. run say five or less
execute unless score @s ent.main.cooldown matches 3 run say not three
scoreboard players operation #main:never_set_reads_as_zero.tmp-0 ent.vars = @s ent.main.cooldown
execute unless score #main:never_set_reads_as_zero.tmp-0 ent.vars matches 0 run say not zero
execute if score @s ent.main.cooldown matches ..-1 run say below zero
execute unless score @s ent.main.cooldown matches ..-1 run say zero or more
execute unless score @s ent.main.cooldown matches ..-6 run say minus five or more
scoreboard players operation #main:never_set_reads_as_zero.tmp-1 ent.vars = @s ent.main.cooldown
scoreboard players operation #main:never_set_reads_as_zero.tmp-2 ent.vars = @s ent.main.deaths
execute if score #main:never_set_reads_as_zero.tmp-1 ent.vars < #main:never_set_reads_as_zero.tmp-2 ent.vars run say fewer
scoreboard players operation #main:never_set_reads_as_zero.tmp-3 ent.vars = @s ent.main.cooldown
execute if score #main:never_set_reads_as_zero.tmp-3 ent.vars = #main:limit ent.vars run say at the limit
scoreboard players operation #main:never_set_reads_as_zero.tmp-4 ent.vars = @s ent.main.cooldown
execute unless score #main:limit ent.vars = #main:never_set_reads_as_zero.tmp-4 ent.vars run say not at the limit
