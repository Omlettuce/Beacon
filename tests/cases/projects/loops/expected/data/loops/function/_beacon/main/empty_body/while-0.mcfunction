# src/main.bcon:76  while (n < 3; n += 1)
scoreboard players add #main:n loops.vars 1
execute if score #main:n loops.vars matches ..2 run function loops:_beacon/main/empty_body/while-0
