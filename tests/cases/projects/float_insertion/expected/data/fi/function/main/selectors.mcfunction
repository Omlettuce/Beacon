# src/main.bcon:56  void selectors()
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-0 with storage fi:_beacon macro
scoreboard players set #main:selectors.tmp-0 fi.vars 0
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-1 with storage fi:_beacon macro
scoreboard players operation #main:selectors.tmp-1 fi.vars = #main:selectors.tmp-0 fi.vars
scoreboard players operation #main:selectors.tmp-1 fi.vars /= #1000 fi.vars
scoreboard players operation #main:selectors.tmp-0 fi.vars %= #1000 fi.vars
scoreboard players operation #main:selectors.tmp-2 fi.vars = #main:height fi.vars
scoreboard players operation #main:selectors.tmp-2 fi.vars /= #1000 fi.vars
scoreboard players operation #main:selectors.tmp-3 fi.vars = #main:height fi.vars
scoreboard players operation #main:selectors.tmp-3 fi.vars %= #1000 fi.vars
scoreboard players operation #main:selectors.tmp-1 fi.vars *= #main:height fi.vars
scoreboard players operation #main:selectors.tmp-2 fi.vars *= #main:selectors.tmp-0 fi.vars
scoreboard players operation #main:selectors.tmp-0 fi.vars *= #main:selectors.tmp-3 fi.vars
scoreboard players operation #main:selectors.tmp-0 fi.vars /= #1000 fi.vars
scoreboard players operation #main:selectors.tmp-0 fi.vars += #main:selectors.tmp-1 fi.vars
scoreboard players operation #main:selectors.tmp-0 fi.vars += #main:selectors.tmp-2 fi.vars
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-2 with storage fi:_beacon macro
scoreboard players set #main:selectors.tmp-4 fi.vars 0
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-3 with storage fi:_beacon macro
scoreboard players operation #main:selectors.tmp-5 fi.vars = #main:selectors.tmp-4 fi.vars
scoreboard players operation #main:selectors.tmp-5 fi.vars %= #2 fi.vars
scoreboard players operation #main:selectors.tmp-5 fi.vars *= #3 fi.vars
scoreboard players operation #main:selectors.tmp-5 fi.vars /= #2 fi.vars
scoreboard players operation #main:selectors.tmp-4 fi.vars /= #2 fi.vars
scoreboard players operation #main:selectors.tmp-4 fi.vars *= #3 fi.vars
scoreboard players operation #main:selectors.tmp-4 fi.vars += #main:selectors.tmp-5 fi.vars
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-4 with storage fi:_beacon macro
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-5 with storage fi:_beacon macro
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-6 with storage fi:_beacon macro
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-7 with storage fi:_beacon macro
scoreboard players set #main:selectors.tmp-6 fi.vars 0
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/selectors/macro-8 with storage fi:_beacon macro
scoreboard players operation #main:height fi.vars = #main:selectors.tmp-6 fi.vars
