# src/main.bcon:21  for (int i = 0; i < 3; i += 1)
say again
scoreboard players add #main:for_loop.i loops.vars 1
execute if score #main:for_loop.i loops.vars matches ..2 run function loops:_beacon/main/for_loop/for-0
