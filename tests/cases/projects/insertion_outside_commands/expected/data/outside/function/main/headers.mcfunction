# src/main.bcon:52  void headers()
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/headers/macro-0 with storage outside:_beacon macro
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/headers/macro-1 with storage outside:_beacon macro
scoreboard players operation #main:headers.tmp-0 outside.vars = #main:steps outside.vars
scoreboard players add #main:headers.tmp-0 outside.vars 1
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
execute store result storage outside:_beacon macro.v1 int 1 run scoreboard players get #main:headers.tmp-0 outside.vars
function outside:_beacon/main/headers/macro-2 with storage outside:_beacon macro
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get @s outside.main.lives
function outside:_beacon/main/headers/macro-3 with storage outside:_beacon macro
function outside:main/next
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #return outside.vars
execute store result storage outside:_beacon macro.v1 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/headers/macro-4 with storage outside:_beacon macro
