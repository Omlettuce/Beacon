# src/main.bcon:50  if (ticks_left % 20 == 0)
scoreboard players operation #main:tick-0.seconds countdown.vars = #main:ticks_left countdown.vars
scoreboard players operation #main:tick-0.seconds countdown.vars /= #20 countdown.vars
execute store success score #main:tick-0.if-2 countdown.vars if score #main:tick-0.seconds countdown.vars matches 4..
execute if score #main:tick-0.if-2 countdown.vars matches 1 run function countdown:_beacon/main/tick-0/if-2
execute if score #main:tick-0.if-2 countdown.vars matches 0 if score #main:tick-0.seconds countdown.vars matches 1.. run function countdown:_beacon/main/tick-0/if-3
scoreboard players operation #main:draw_bar.seconds countdown.vars = #main:tick-0.seconds countdown.vars
function countdown:main/draw_bar
