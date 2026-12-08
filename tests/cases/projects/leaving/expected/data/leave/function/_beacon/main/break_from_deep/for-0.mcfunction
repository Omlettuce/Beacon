# src/main.bcon:28  for (int i = 0; i < 10; i += 1)
execute if score #main:break_from_deep.i leave.vars matches 3.. run function leave:_beacon/main/break_from_deep/if-0
execute if score #main:break_from_deep.break leave.vars matches 1 run return run scoreboard players set #main:break_from_deep.break leave.vars 0
say counting
scoreboard players add #main:break_from_deep.i leave.vars 1
execute if score #main:break_from_deep.i leave.vars matches ..9 run function leave:_beacon/main/break_from_deep/for-0
