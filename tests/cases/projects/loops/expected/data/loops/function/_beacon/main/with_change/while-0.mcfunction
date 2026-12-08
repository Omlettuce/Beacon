# src/main.bcon:15  while (i < 5; i += 1)
say again
scoreboard players add #main:with_change.i loops.vars 1
execute if score #main:with_change.i loops.vars matches ..4 run function loops:_beacon/main/with_change/while-0
