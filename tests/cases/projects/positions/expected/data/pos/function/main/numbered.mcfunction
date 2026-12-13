# src/main.bcon:45  void numbered()
scoreboard players operation #main:numbered.tmp-0 pos.vars = #main:id pos.vars
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-0 pos.vars
function pos:_beacon/main/numbered/macro-0 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-0 pos.vars
function pos:_beacon/main/numbered/macro-1 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-0 pos.vars
function pos:_beacon/main/numbered/macro-2 with storage pos:_beacon macro
scoreboard players operation #main:numbered.tmp-1 pos.vars = #main:id pos.vars
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-1 pos.vars
function pos:_beacon/main/numbered/macro-3 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-1 pos.vars
function pos:_beacon/main/numbered/macro-4 with storage pos:_beacon macro
scoreboard players operation #built-in:cos.x pos.vars = #main:numbered.tmp-3 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:numbered.tmp-4 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:numbered.tmp-2 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:numbered.tmp-5 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:numbered.tmp-5 pos.vars *= #main:numbered.tmp-4 pos.vars
scoreboard players remove #main:numbered.tmp-5 pos.vars 500
scoreboard players operation #main:numbered.tmp-5 pos.vars /= #-1000 pos.vars
scoreboard players operation #built-in:cos.x pos.vars = #main:numbered.tmp-2 pos.vars
function pos:_beacon/built-in/cos
scoreboard players operation #main:numbered.tmp-6 pos.vars = #built-in:cos.out pos.vars
scoreboard players operation #main:numbered.tmp-6 pos.vars *= #main:numbered.tmp-4 pos.vars
scoreboard players add #main:numbered.tmp-6 pos.vars 500
scoreboard players operation #main:numbered.tmp-6 pos.vars /= #1000 pos.vars
scoreboard players operation #built-in:sin.x pos.vars = #main:numbered.tmp-3 pos.vars
function pos:_beacon/built-in/sin
scoreboard players operation #main:numbered.tmp-7 pos.vars = #built-in:sin.out pos.vars
scoreboard players operation #main:numbered.tmp-7 pos.vars *= #-1 pos.vars
scoreboard players operation #main:velocity.x pos.vars = #main:numbered.tmp-5 pos.vars
scoreboard players operation #main:velocity.y pos.vars = #main:numbered.tmp-7 pos.vars
scoreboard players operation #main:velocity.z pos.vars = #main:numbered.tmp-6 pos.vars
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:id pos.vars
function pos:_beacon/main/numbered/macro-5 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:id pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:numbered.there.x pos.vars
execute store result storage pos:_beacon macro.v2 double 0.001 run scoreboard players get #main:numbered.there.y pos.vars
execute store result storage pos:_beacon macro.v3 double 0.001 run scoreboard players get #main:numbered.there.z pos.vars
function pos:_beacon/main/numbered/macro-6 with storage pos:_beacon macro
scoreboard players operation #main:numbered.tmp-8 pos.vars = #main:id pos.vars
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-8 pos.vars
function pos:_beacon/main/numbered/macro-7 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-8 pos.vars
function pos:_beacon/main/numbered/macro-8 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:numbered.tmp-8 pos.vars
function pos:_beacon/main/numbered/macro-9 with storage pos:_beacon macro
execute store result storage pos:_beacon macro.v0 int 1 run scoreboard players get #main:id pos.vars
execute store result storage pos:_beacon macro.v1 double 0.001 run scoreboard players get #main:turn pos.vars
function pos:_beacon/main/numbered/macro-10 with storage pos:_beacon macro
