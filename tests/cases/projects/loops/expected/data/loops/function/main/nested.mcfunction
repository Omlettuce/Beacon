# src/main.bcon:67  void nested()
scoreboard players set #main:nested.i loops.vars 0
execute if score #main:nested.i loops.vars matches ..2 run function loops:_beacon/main/nested/for-0
