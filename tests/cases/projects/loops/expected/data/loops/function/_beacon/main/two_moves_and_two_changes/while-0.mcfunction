# src/main.bcon:43  while (n > 0; n -= 1, positioned ^ ^ ^1, turns += 1, rotated ~10 ~)
particle minecraft:flame ~ ~ ~
scoreboard players remove #main:n loops.vars 1
scoreboard players add #main:two_moves_and_two_changes.turns loops.vars 1
execute positioned ^ ^ ^1 rotated ~10 ~ if score #main:n loops.vars matches 1.. run function loops:_beacon/main/two_moves_and_two_changes/while-0
