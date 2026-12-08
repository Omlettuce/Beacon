# src/main.bcon:52  if (seconds > 3)
execute store result storage countdown:_beacon macro.v0 int 1 run scoreboard players get #main:tick-0.seconds countdown.vars
function countdown:_beacon/main/tick-0/macro-0 with storage countdown:_beacon macro
