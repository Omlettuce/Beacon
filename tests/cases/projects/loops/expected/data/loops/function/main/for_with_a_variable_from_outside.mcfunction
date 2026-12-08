# src/main.bcon:26  void for_with_a_variable_from_outside()
scoreboard players set #main:for_with_a_variable_from_outside.i loops.vars 9
scoreboard players set #main:for_with_a_variable_from_outside.i loops.vars 3
execute if score #main:for_with_a_variable_from_outside.i loops.vars matches 1.. run function loops:_beacon/main/for_with_a_variable_from_outside/for-0
scoreboard players operation #main:n loops.vars = #main:for_with_a_variable_from_outside.i loops.vars
