# src/main.bcon:74  for (int i = 0; i < STEP; i += 1)
execute store result storage consts:_beacon macro.v0 int 1 run scoreboard players get #main:local.i consts.vars
function consts:_beacon/main/local/macro-0 with storage consts:_beacon macro
scoreboard players add #main:local.i consts.vars 1
execute if score #main:local.i consts.vars matches ..3 run function consts:_beacon/main/local/for-0
