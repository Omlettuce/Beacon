# src/main.bcon:73  as @a
execute if score #main:break_out_of_the_loop_around.break demo.vars matches 1 run return 0
scoreboard players operation #main:break_out_of_the_loop_around.tmp-0 demo.vars = @s demo.main.cooldown
execute if score #main:break_out_of_the_loop_around.tmp-0 demo.vars > #main:break_out_of_the_loop_around.i demo.vars run return run scoreboard players set #main:break_out_of_the_loop_around.break demo.vars 1
say waiting
