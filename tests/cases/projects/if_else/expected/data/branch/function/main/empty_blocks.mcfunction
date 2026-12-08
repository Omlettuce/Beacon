# src/main.bcon:55  void empty_blocks()
scoreboard players operation #main:empty_blocks.if-1 branch.vars = #main:ready branch.vars
execute if score #main:empty_blocks.if-1 branch.vars matches 0 run say not ready
