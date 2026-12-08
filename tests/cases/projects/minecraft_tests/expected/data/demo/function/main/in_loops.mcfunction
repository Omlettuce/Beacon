# src/main.bcon:71  void in_loops()
execute if block ~ ~ ~ minecraft:air run function demo:_beacon/main/in_loops/while-0
scoreboard players set #main:in_loops.i demo.vars 0
execute if score #main:in_loops.i demo.vars matches ..19 unless entity @e[type=pig,distance=..1] run function demo:_beacon/main/in_loops/for-0
