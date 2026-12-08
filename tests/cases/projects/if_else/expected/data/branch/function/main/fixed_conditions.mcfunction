# src/main.bcon:73  void fixed_conditions()
say always
scoreboard players set #main:fixed_conditions.if-2 branch.vars 1
execute if score #main:fixed_conditions.if-2 branch.vars matches 1 run say yes
execute if score #main:fixed_conditions.if-2 branch.vars matches 0 run say no
