# src/main.bcon:26  void calls()
scoreboard players set #main:double.x ins.vars 1
function ins:main/double
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #return ins.vars
execute store result storage ins:_beacon macro.v1 int 1 run scoreboard players get #main:steps ins.vars
function ins:_beacon/main/calls/macro-0 with storage ins:_beacon macro
scoreboard players operation #main:calls.tmp-0 ins.vars = #main:steps ins.vars
scoreboard players set #main:double.x ins.vars 1
function ins:main/double
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:calls.tmp-0 ins.vars
execute store result storage ins:_beacon macro.v1 int 1 run scoreboard players get #return ins.vars
function ins:_beacon/main/calls/macro-1 with storage ins:_beacon macro
scoreboard players set #main:double.x ins.vars 1
function ins:main/double
scoreboard players operation #main:calls.tmp-1 ins.vars = #return ins.vars
scoreboard players set #main:double.x ins.vars 2
function ins:main/double
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:calls.tmp-1 ins.vars
execute store result storage ins:_beacon macro.v1 int 1 run scoreboard players get #return ins.vars
function ins:_beacon/main/calls/macro-2 with storage ins:_beacon macro
