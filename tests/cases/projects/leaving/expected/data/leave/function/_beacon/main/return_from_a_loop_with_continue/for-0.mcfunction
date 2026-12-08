# src/main.bcon:132  for (int i = 0; i < limit; i += 1)
function leave:_beacon/main/return_from_a_loop_with_continue/body-0
execute if score #main:return_from_a_loop_with_continue.return leave.vars matches 1 run return 0
scoreboard players add #main:return_from_a_loop_with_continue.i leave.vars 1
execute if score #main:return_from_a_loop_with_continue.i leave.vars < #main:return_from_a_loop_with_continue.limit leave.vars run function leave:_beacon/main/return_from_a_loop_with_continue/for-0
