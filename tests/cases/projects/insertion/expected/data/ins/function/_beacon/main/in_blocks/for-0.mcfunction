# src/main.bcon:60  for (int i = 0; i < 3; i += 1)
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:in_blocks.i ins.vars
function ins:_beacon/main/in_blocks/macro-2 with storage ins:_beacon macro
scoreboard players add #main:in_blocks.i ins.vars 1
execute if score #main:in_blocks.i ins.vars matches ..2 run function ins:_beacon/main/in_blocks/for-0
