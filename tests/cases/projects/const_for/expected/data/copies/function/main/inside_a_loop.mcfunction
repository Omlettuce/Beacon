# src/main.bcon:81  void inside_a_loop()
scoreboard players set #main:inside_a_loop.n copies.vars 0
execute if score #main:inside_a_loop.n copies.vars matches ..9 run function copies:_beacon/main/inside_a_loop/while-0
