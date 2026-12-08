# src/main.bcon:50  for (int i = 0; i < 10; i += 1)
function leave:_beacon/main/continue_from_deep/body-0
scoreboard players add #main:continue_from_deep.i leave.vars 1
execute if score #main:continue_from_deep.i leave.vars matches ..9 run function leave:_beacon/main/continue_from_deep/for-0
