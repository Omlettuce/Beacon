# src/main.bcon:8  void summoned()
summon minecraft:block_display ~ ~ ~ {Tags:["part"],interpolation_duration:3}
execute as @e[tag=part,limit=1] run function show:_beacon/main/summoned/execute-0
