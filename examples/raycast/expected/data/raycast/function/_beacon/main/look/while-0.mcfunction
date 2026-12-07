# src/main.bcon:11  while (steps < 100 && !hit; positioned ^ ^ ^0.1)
execute store success score #main:look.if-0 raycast.vars if block ~ ~ ~ #minecraft:air
execute if score #main:look.if-0 raycast.vars matches 1 run scoreboard players add #main:look.steps raycast.vars 1
execute if score #main:look.if-0 raycast.vars matches 0 run function raycast:_beacon/main/look/else-0
execute positioned ^ ^ ^0.1 if score #main:look.steps raycast.vars matches ..99 if score #main:look.hit raycast.vars matches 0 run function raycast:_beacon/main/look/while-0
