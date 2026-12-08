# src/main.bcon:101  void return_in_one_block()
execute store success score #main:return_in_one_block.if-0 leave.vars if score #main:found leave.vars matches 1..
execute if score #main:return_in_one_block.if-0 leave.vars matches 1 run return 0
execute if score #main:return_in_one_block.if-0 leave.vars matches 0 run say nothing yet
say searching
