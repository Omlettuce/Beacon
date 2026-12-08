# src/main.bcon:32  for (int i = 0; i < 5; i += 1)
execute store result storage countdown:_beacon macro.v0 int 1 run scoreboard players get #main:finish.i countdown.vars
function countdown:_beacon/main/finish/macro-0 with storage countdown:_beacon macro
scoreboard players add #main:finish.i countdown.vars 1
execute if score #main:finish.i countdown.vars matches ..4 run function countdown:_beacon/main/finish/for-0
