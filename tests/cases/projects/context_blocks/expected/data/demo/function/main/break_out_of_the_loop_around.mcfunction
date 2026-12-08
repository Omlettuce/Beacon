# src/main.bcon:71  void break_out_of_the_loop_around()
scoreboard players set #main:break_out_of_the_loop_around.i demo.vars 0
execute if score #main:break_out_of_the_loop_around.i demo.vars matches ..4 run function demo:_beacon/main/break_out_of_the_loop_around/for-0
