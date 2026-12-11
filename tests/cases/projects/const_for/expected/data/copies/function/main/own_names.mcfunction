# src/main.bcon:47  void own_names()
scoreboard players operation #main:own_names.twice copies.vars = #main:total copies.vars
scoreboard players operation #main:own_names.twice copies.vars *= #2 copies.vars
execute store result storage copies:_beacon macro.v0 int 1 run scoreboard players get #main:own_names.twice copies.vars
function copies:_beacon/main/own_names/macro-0 with storage copies:_beacon macro
scoreboard players operation #main:own_names.twice copies.vars = #main:total copies.vars
scoreboard players operation #main:own_names.twice copies.vars *= #2 copies.vars
execute store result storage copies:_beacon macro.v0 int 1 run scoreboard players get #main:own_names.twice copies.vars
function copies:_beacon/main/own_names/macro-1 with storage copies:_beacon macro
