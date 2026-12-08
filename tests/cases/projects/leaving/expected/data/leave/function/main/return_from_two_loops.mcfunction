# src/main.bcon:118  void return_from_two_loops()
scoreboard players set #main:return_from_two_loops.i leave.vars 0
execute if score #main:return_from_two_loops.i leave.vars matches ..4 run function leave:_beacon/main/return_from_two_loops/for-0
execute if score #main:return_from_two_loops.return leave.vars matches 1 run return run scoreboard players set #main:return_from_two_loops.return leave.vars 0
say not found
