# src/main.bcon:53  void in_blocks()
execute if score #main:done ins.vars matches 1 run function ins:_beacon/main/in_blocks/if-0
execute as @a run function ins:_beacon/main/in_blocks/execute-0
scoreboard players set #main:in_blocks.i ins.vars 0
execute if score #main:in_blocks.i ins.vars matches ..2 run function ins:_beacon/main/in_blocks/for-0
