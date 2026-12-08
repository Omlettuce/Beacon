# src/main.bcon:41  void two_moves_and_two_changes()
scoreboard players set #main:two_moves_and_two_changes.turns loops.vars 0
execute if score #main:n loops.vars matches 1.. run function loops:_beacon/main/two_moves_and_two_changes/while-0
