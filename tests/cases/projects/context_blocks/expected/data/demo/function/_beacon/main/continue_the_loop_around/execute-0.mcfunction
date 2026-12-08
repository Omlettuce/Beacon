# src/main.bcon:85  as @a
execute if score #main:continue_the_loop_around.continue demo.vars matches 1 run return 0
scoreboard players operation #main:continue_the_loop_around.tmp-0 demo.vars = @s demo.main.cooldown
execute if score #main:continue_the_loop_around.tmp-0 demo.vars > #main:continue_the_loop_around.i demo.vars run return run scoreboard players set #main:continue_the_loop_around.continue demo.vars 1
