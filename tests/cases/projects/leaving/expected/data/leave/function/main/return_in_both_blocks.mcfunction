# src/main.bcon:110  int return_in_both_blocks(int x)
execute store success score #main:return_in_both_blocks.if-0 leave.vars if score #main:return_in_both_blocks.x leave.vars matches 1..
execute if score #main:return_in_both_blocks.if-0 leave.vars matches 1 run return run scoreboard players set #return leave.vars 1
execute if score #main:return_in_both_blocks.if-0 leave.vars matches 0 run return run scoreboard players set #return leave.vars -1
