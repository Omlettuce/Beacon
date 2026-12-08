# src/main.bcon:54  if (seconds > 0)
execute store result storage countdown:_beacon macro.v0 int 1 run scoreboard players get #main:tick-0.seconds countdown.vars
function countdown:_beacon/main/tick-0/macro-1 with storage countdown:_beacon macro
