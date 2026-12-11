# src/main.bcon:71  the body of for (int n = 0; n < 3; n += 1)
execute if score #main:around_other_blocks.n copies.vars matches 1 run return 0
execute store result storage copies:_beacon macro.v0 int 1 run scoreboard players get #main:around_other_blocks.n copies.vars
function copies:_beacon/main/around_other_blocks/macro-1 with storage copies:_beacon macro
