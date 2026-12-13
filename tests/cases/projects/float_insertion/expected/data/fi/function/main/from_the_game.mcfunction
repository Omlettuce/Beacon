# src/main.bcon:38  void from_the_game()
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/from_the_game/macro-0 with storage fi:_beacon macro
scoreboard players operation #main:from_the_game.tmp-0 fi.vars = #main:height fi.vars
scoreboard players operation #main:from_the_game.tmp-0 fi.vars *= #2 fi.vars
scoreboard players operation #main:from_the_game.tmp-1 fi.vars = #main:height fi.vars
scoreboard players add #main:from_the_game.tmp-1 fi.vars 300
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:from_the_game.tmp-0 fi.vars
execute store result storage fi:_beacon macro.v1 double 0.001 run scoreboard players get #main:from_the_game.tmp-1 fi.vars
execute store result storage fi:_beacon macro.v2 int 1 run scoreboard players get #main:count fi.vars
function fi:_beacon/main/from_the_game/macro-1 with storage fi:_beacon macro
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/from_the_game/macro-2 with storage fi:_beacon macro
scoreboard players operation #main:from_the_game.tmp-2 fi.vars = #main:count fi.vars
scoreboard players operation #main:from_the_game.tmp-2 fi.vars *= #1000 fi.vars
scoreboard players operation #main:from_the_game.tmp-2 fi.vars /= #4 fi.vars
scoreboard players operation #main:from_the_game.tmp-3 fi.vars = #main:height fi.vars
scoreboard players operation #main:from_the_game.tmp-3 fi.vars /= #1000 fi.vars
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get @s fi.main.reach
execute store result storage fi:_beacon macro.v1 double 0.001 run scoreboard players get #main:from_the_game.tmp-2 fi.vars
execute store result storage fi:_beacon macro.v2 int 1 run scoreboard players get #main:from_the_game.tmp-3 fi.vars
function fi:_beacon/main/from_the_game/macro-3 with storage fi:_beacon macro
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/from_the_game/macro-4 with storage fi:_beacon macro
execute store result storage fi:_beacon macro.v0 double 0.001 run scoreboard players get #main:height fi.vars
function fi:_beacon/main/from_the_game/macro-5 with storage fi:_beacon macro
execute if score #main:from_the_game.tmp-4 fi.vars matches 1 run say test
scoreboard players set #main:from_the_game.i fi.vars 0
execute if score #main:from_the_game.i fi.vars matches ..2 run function fi:_beacon/main/from_the_game/for-0
