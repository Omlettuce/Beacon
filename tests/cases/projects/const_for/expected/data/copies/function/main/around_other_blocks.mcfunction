# src/main.bcon:65  void around_other_blocks()
execute as @a[tag=runner] at @s run function copies:_beacon/main/around_other_blocks/execute-0
scoreboard players set #main:around_other_blocks.n copies.vars 0
execute if score #main:around_other_blocks.n copies.vars matches ..2 run function copies:_beacon/main/around_other_blocks/for-0
execute as @a[tag=runner] at @s run function copies:_beacon/main/around_other_blocks/execute-1
scoreboard players set #main:around_other_blocks.n copies.vars 0
execute if score #main:around_other_blocks.n copies.vars matches ..2 run function copies:_beacon/main/around_other_blocks/for-1
