# src/main.bcon:6  for (int i = 0; i < 10; i += 1)
execute if score #main:break_at_once.i leave.vars matches 3 run return 0
say counting
scoreboard players add #main:break_at_once.i leave.vars 1
execute if score #main:break_at_once.i leave.vars matches ..9 run function leave:_beacon/main/break_at_once/for-0
