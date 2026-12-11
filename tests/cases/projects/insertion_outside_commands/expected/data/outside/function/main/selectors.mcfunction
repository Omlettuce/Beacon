# src/main.bcon:103  void selectors()
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-0 with storage outside:_beacon macro
scoreboard players operation #main:selectors.tmp-0 outside.vars = #main:steps outside.vars
scoreboard players operation #main:selectors.tmp-0 outside.vars *= #2 outside.vars
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-1 with storage outside:_beacon macro
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-2 with storage outside:_beacon macro
scoreboard players operation #main:selectors.tmp-1 outside.vars = @s outside.main.lives
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-3 with storage outside:_beacon macro
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-4 with storage outside:_beacon macro
scoreboard players set #main:selectors.tmp-2 outside.vars 0
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-5 with storage outside:_beacon macro
scoreboard players operation #main:steps outside.vars = #main:selectors.tmp-2 outside.vars
scoreboard players set #main:selectors.tmp-4 outside.vars 0
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-6 with storage outside:_beacon macro
scoreboard players operation #main:selectors.tmp-3 outside.vars = #main:selectors.tmp-4 outside.vars
scoreboard players operation #main:selectors.tmp-3 outside.vars *= #2 outside.vars
scoreboard players operation #main:steps outside.vars += #main:selectors.tmp-3 outside.vars
scoreboard players set #main:selectors.tmp-5 outside.vars 0
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-7 with storage outside:_beacon macro
execute if score #main:selectors.tmp-5 outside.vars matches 4.. run say read
scoreboard players set #main:selectors.tmp-6 outside.vars 0
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/selectors/macro-8 with storage outside:_beacon macro
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:selectors.tmp-6 outside.vars
function outside:_beacon/main/selectors/macro-9 with storage outside:_beacon macro
