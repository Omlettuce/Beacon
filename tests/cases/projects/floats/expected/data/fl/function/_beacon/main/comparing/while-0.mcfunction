# src/main.bcon:65  while (rest < 1.0)
scoreboard players add #main:rest fl.vars 125
execute if score #main:rest fl.vars matches ..999 run function fl:_beacon/main/comparing/while-0
