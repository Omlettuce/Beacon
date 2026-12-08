# src/main.bcon:19  void with_else()
scoreboard players operation #main:with_else.if-0 branch.vars = #main:ready branch.vars
execute if score #main:with_else.if-0 branch.vars matches 1 run say ready
execute if score #main:with_else.if-0 branch.vars matches 0 run function branch:_beacon/main/with_else/else-0
