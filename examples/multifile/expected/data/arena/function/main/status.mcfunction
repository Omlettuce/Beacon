# src/main.bcon:23  void status()
scoreboard players operation #main:status.if-0 arena.vars = #game.round:active arena.vars
execute if score #main:status.if-0 arena.vars matches 1 run function arena:_beacon/main/status/if-0
execute if score #main:status.if-0 arena.vars matches 0 run tellraw @s "No round is running"
