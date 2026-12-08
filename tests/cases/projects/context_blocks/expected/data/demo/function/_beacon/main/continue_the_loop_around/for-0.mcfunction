# src/main.bcon:84  for (int i = 0; i < 5; i += 1)
function demo:_beacon/main/continue_the_loop_around/body-0
scoreboard players add #main:continue_the_loop_around.i demo.vars 1
execute if score #main:continue_the_loop_around.i demo.vars matches ..4 run function demo:_beacon/main/continue_the_loop_around/for-0
