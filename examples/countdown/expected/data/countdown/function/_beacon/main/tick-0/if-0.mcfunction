# src/main.bcon:48  if (running)
scoreboard players remove #main:ticks_left countdown.vars 1
scoreboard players operation #main:tick-0.tmp-0 countdown.vars = #main:ticks_left countdown.vars
scoreboard players operation #main:tick-0.tmp-0 countdown.vars %= #20 countdown.vars
execute if score #main:tick-0.tmp-0 countdown.vars matches 0 run function countdown:_beacon/main/tick-0/if-1
execute if score #main:ticks_left countdown.vars matches ..0 run function countdown:_beacon/main/tick-0/if-4
