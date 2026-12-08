# src/main.bcon:28  for (i = 3; i > 0; i -= 1)
say down
scoreboard players remove #main:for_with_a_variable_from_outside.i loops.vars 1
execute if score #main:for_with_a_variable_from_outside.i loops.vars matches 1.. run function loops:_beacon/main/for_with_a_variable_from_outside/for-0
