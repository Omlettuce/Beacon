# src/main.bcon:18  on tick
execute as @a run function mt:_beacon/main/tick-0/execute-0
execute store result score #main:tick-0.tmp-6 mt.vars run power has @a mt:main/smoke
execute store success score #main:tick-0.any mt.vars if score #main:tick-0.tmp-6 mt.vars matches 1..
execute store result storage mt:_beacon macro.v0 int 1 run scoreboard players get #main:marked mt.vars
function mt:_beacon/main/tick-0/macro-0 with storage mt:_beacon macro
execute if score #main:tick-0.tmp-7 mt.vars matches 1.. run say marked
