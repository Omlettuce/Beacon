# src/main.bcon:47  while (x < ROUND_TICKS / 2)
scoreboard players add #main:in_game.x consts.vars 1
execute if score #main:in_game.x consts.vars matches ..899 run function consts:_beacon/main/in_game/while-0
