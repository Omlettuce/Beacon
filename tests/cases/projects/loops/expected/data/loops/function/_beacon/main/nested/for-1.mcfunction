# src/main.bcon:69  for (int j = 0; j < i; j += 1)
say pair
scoreboard players add #main:nested.j loops.vars 1
execute if score #main:nested.j loops.vars < #main:nested.i loops.vars run function loops:_beacon/main/nested/for-1
