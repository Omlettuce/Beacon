# src/main.bcon:63  while (i < 10; i += 1)
function leave:_beacon/main/break_and_continue/body-0
execute if score #main:break_and_continue.break leave.vars matches 1 run return run scoreboard players set #main:break_and_continue.break leave.vars 0
scoreboard players add #main:break_and_continue.i leave.vars 1
execute if score #main:break_and_continue.i leave.vars matches ..9 run function leave:_beacon/main/break_and_continue/while-0
