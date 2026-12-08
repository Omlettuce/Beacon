# src/main.bcon:83  void continue_the_loop_around()
scoreboard players set #main:continue_the_loop_around.i demo.vars 0
execute if score #main:continue_the_loop_around.i demo.vars matches ..4 run function demo:_beacon/main/continue_the_loop_around/for-0
