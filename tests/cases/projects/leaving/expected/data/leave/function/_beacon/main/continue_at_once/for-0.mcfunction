# src/main.bcon:41  for (int i = 0; i < 10; i += 1)
function leave:_beacon/main/continue_at_once/body-0
scoreboard players add #main:continue_at_once.i leave.vars 1
execute if score #main:continue_at_once.i leave.vars matches ..9 run function leave:_beacon/main/continue_at_once/for-0
