# src/main.bcon:17  as @a at @s
scoreboard players set #main:draw_bar.drawn countdown.vars 0
execute if score #main:draw_bar.drawn countdown.vars < #main:draw_bar.seconds countdown.vars run function countdown:_beacon/main/draw_bar/while-0
