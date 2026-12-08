# src/main.bcon:84  the body of for (int i = 0; i < 5; i += 1)
execute as @a run function demo:_beacon/main/continue_the_loop_around/execute-0
execute if score #main:continue_the_loop_around.continue demo.vars matches 1 run return run scoreboard players set #main:continue_the_loop_around.continue demo.vars 0
say nobody is waiting
