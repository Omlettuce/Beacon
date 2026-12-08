# src/main.bcon:131  int return_from_a_loop_with_continue(int limit)
scoreboard players set #main:return_from_a_loop_with_continue.i leave.vars 0
execute if score #main:return_from_a_loop_with_continue.i leave.vars < #main:return_from_a_loop_with_continue.limit leave.vars run function leave:_beacon/main/return_from_a_loop_with_continue/for-0
execute if score #main:return_from_a_loop_with_continue.return leave.vars matches 1 run return run scoreboard players set #main:return_from_a_loop_with_continue.return leave.vars 0
scoreboard players set #return leave.vars 0
