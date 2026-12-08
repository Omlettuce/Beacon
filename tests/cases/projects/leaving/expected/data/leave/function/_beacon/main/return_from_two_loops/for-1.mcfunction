# src/main.bcon:120  for (int j = 0; j < 5; j += 1)
scoreboard players operation #main:return_from_two_loops.tmp-0 leave.vars = #main:return_from_two_loops.i leave.vars
scoreboard players operation #main:return_from_two_loops.tmp-0 leave.vars *= #main:return_from_two_loops.j leave.vars
execute if score #main:return_from_two_loops.tmp-0 leave.vars matches 6 run return run function leave:_beacon/main/return_from_two_loops/if-0
scoreboard players add #main:return_from_two_loops.j leave.vars 1
execute if score #main:return_from_two_loops.j leave.vars matches ..4 run function leave:_beacon/main/return_from_two_loops/for-1
