# src/main.bcon:119  for (int i = 0; i < 5; i += 1)
scoreboard players set #main:return_from_two_loops.j leave.vars 0
execute if score #main:return_from_two_loops.j leave.vars matches ..4 run function leave:_beacon/main/return_from_two_loops/for-1
execute if score #main:return_from_two_loops.return leave.vars matches 1 run return 0
say next row
scoreboard players add #main:return_from_two_loops.i leave.vars 1
execute if score #main:return_from_two_loops.i leave.vars matches ..4 run function leave:_beacon/main/return_from_two_loops/for-0
