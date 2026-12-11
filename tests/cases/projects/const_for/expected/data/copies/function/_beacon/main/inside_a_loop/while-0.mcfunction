# src/main.bcon:83  while (n < 10)
scoreboard players add #main:inside_a_loop.n copies.vars 1
execute if score #main:inside_a_loop.n copies.vars matches 4 run return 0
execute if score #main:inside_a_loop.n copies.vars matches 8 run return 0
execute store result storage copies:_beacon macro.v0 int 1 run scoreboard players get #main:inside_a_loop.n copies.vars
function copies:_beacon/main/inside_a_loop/macro-0 with storage copies:_beacon macro
execute if score #main:inside_a_loop.n copies.vars matches ..9 run function copies:_beacon/main/inside_a_loop/while-0
