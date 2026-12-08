# src/main.bcon:132  the body of for (int i = 0; i < limit; i += 1)
scoreboard players operation #main:return_from_a_loop_with_continue.tmp-0 leave.vars = #main:return_from_a_loop_with_continue.i leave.vars
scoreboard players operation #main:return_from_a_loop_with_continue.tmp-0 leave.vars %= #2 leave.vars
execute if score #main:return_from_a_loop_with_continue.tmp-0 leave.vars matches 0 run return 0
execute if score #main:return_from_a_loop_with_continue.i leave.vars matches 7.. run return run function leave:_beacon/main/return_from_a_loop_with_continue/if-1
