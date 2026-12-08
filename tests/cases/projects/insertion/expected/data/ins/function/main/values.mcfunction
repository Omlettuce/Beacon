# src/main.bcon:11  void values()
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:steps ins.vars
function ins:_beacon/main/values/macro-0 with storage ins:_beacon macro
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:done ins.vars
function ins:_beacon/main/values/macro-1 with storage ins:_beacon macro
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get @s ins.main.rewards
function ins:_beacon/main/values/macro-2 with storage ins:_beacon macro
scoreboard players operation #main:values.tmp-0 ins.vars = #main:steps ins.vars
scoreboard players add #main:values.tmp-0 ins.vars 1
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:values.tmp-0 ins.vars
function ins:_beacon/main/values/macro-3 with storage ins:_beacon macro
scoreboard players set #main:values.tmp-1 ins.vars 0
execute if score #main:steps ins.vars matches 3.. if score #main:done ins.vars matches 0 run scoreboard players set #main:values.tmp-1 ins.vars 1
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:values.tmp-1 ins.vars
function ins:_beacon/main/values/macro-4 with storage ins:_beacon macro
scoreboard players operation #main:double.x ins.vars = #main:steps ins.vars
function ins:main/double
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #return ins.vars
function ins:_beacon/main/values/macro-5 with storage ins:_beacon macro
