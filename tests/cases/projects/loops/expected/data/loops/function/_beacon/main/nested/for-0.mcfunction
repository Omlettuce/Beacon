# src/main.bcon:68  for (int i = 0; i < 3; i += 1)
scoreboard players set #main:nested.j loops.vars 0
execute if score #main:nested.j loops.vars < #main:nested.i loops.vars run function loops:_beacon/main/nested/for-1
scoreboard players add #main:nested.i loops.vars 1
execute if score #main:nested.i loops.vars matches ..2 run function loops:_beacon/main/nested/for-0
