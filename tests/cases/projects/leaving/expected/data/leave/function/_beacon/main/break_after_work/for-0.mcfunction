# src/main.bcon:16  for (int i = 0; i < 10; i += 1)
execute if score #main:break_after_work.i leave.vars matches 3 run return run function leave:_beacon/main/break_after_work/if-0
say counting
scoreboard players add #main:break_after_work.i leave.vars 1
execute if score #main:break_after_work.i leave.vars matches ..9 run function leave:_beacon/main/break_after_work/for-0
