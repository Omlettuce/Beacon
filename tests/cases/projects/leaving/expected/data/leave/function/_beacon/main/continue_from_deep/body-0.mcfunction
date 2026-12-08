# src/main.bcon:50  the body of for (int i = 0; i < 10; i += 1)
execute if score #main:continue_from_deep.i leave.vars matches 1.. run function leave:_beacon/main/continue_from_deep/if-0
execute if score #main:continue_from_deep.continue leave.vars matches 1 run return run scoreboard players set #main:continue_from_deep.continue leave.vars 0
say counting
