# src/main.bcon:7  while (i < 5)
say again
scoreboard players add #main:count.i loops.vars 1
execute if score #main:count.i loops.vars matches ..4 run function loops:_beacon/main/count/while-0
