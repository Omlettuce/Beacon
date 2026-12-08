# src/main.bcon:72  for (int i = 0; i < 5; i += 1)
execute as @a run function demo:_beacon/main/break_out_of_the_loop_around/execute-0
execute if score #main:break_out_of_the_loop_around.break demo.vars matches 1 run return run scoreboard players set #main:break_out_of_the_loop_around.break demo.vars 0
say next round
scoreboard players add #main:break_out_of_the_loop_around.i demo.vars 1
execute if score #main:break_out_of_the_loop_around.i demo.vars matches ..4 run function demo:_beacon/main/break_out_of_the_loop_around/for-0
