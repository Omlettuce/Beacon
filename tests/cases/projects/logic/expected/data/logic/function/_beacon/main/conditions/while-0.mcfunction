# src/main.bcon:64  while (p && n < 10)
scoreboard players add #main:n logic.vars 1
execute if score #main:p logic.vars matches 1 if score #main:n logic.vars matches ..9 run function logic:_beacon/main/conditions/while-0
