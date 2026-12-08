# src/main.bcon:19  while (drawn < seconds)
scoreboard players operation #main:draw_bar.tmp-0 countdown.vars = #main:draw_bar.drawn countdown.vars
scoreboard players add #main:draw_bar.tmp-0 countdown.vars 3
execute store result storage countdown:_beacon macro.v0 int 1 run scoreboard players get #main:draw_bar.tmp-0 countdown.vars
function countdown:_beacon/main/draw_bar/macro-0 with storage countdown:_beacon macro
scoreboard players add #main:draw_bar.drawn countdown.vars 1
execute if score #main:draw_bar.drawn countdown.vars < #main:draw_bar.seconds countdown.vars run function countdown:_beacon/main/draw_bar/while-0
