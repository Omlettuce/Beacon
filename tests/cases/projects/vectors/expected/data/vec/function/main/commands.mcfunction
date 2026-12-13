# src/main.bcon:85  void commands()
execute store result storage vec:_beacon macro.v0 double 0.001 run scoreboard players get #main:home.x vec.vars
execute store result storage vec:_beacon macro.v1 double 0.001 run scoreboard players get #main:home.y vec.vars
execute store result storage vec:_beacon macro.v2 double 0.001 run scoreboard players get #main:home.z vec.vars
function vec:_beacon/main/commands/macro-0 with storage vec:_beacon macro
scoreboard players operation #main:commands.tmp-0 vec.vars = #main:velocity.x vec.vars
scoreboard players operation #main:commands.tmp-0 vec.vars *= #2 vec.vars
scoreboard players operation #main:commands.tmp-1 vec.vars = #main:velocity.y vec.vars
scoreboard players operation #main:commands.tmp-1 vec.vars *= #2 vec.vars
scoreboard players operation #main:commands.tmp-2 vec.vars = #main:velocity.z vec.vars
scoreboard players operation #main:commands.tmp-2 vec.vars *= #2 vec.vars
scoreboard players operation #main:commands.tmp-3 vec.vars = #main:count vec.vars
scoreboard players operation #main:commands.tmp-3 vec.vars *= #1000 vec.vars
execute store result storage vec:_beacon macro.v0 double 0.001 run scoreboard players get #main:commands.tmp-0 vec.vars
execute store result storage vec:_beacon macro.v1 double 0.001 run scoreboard players get #main:commands.tmp-1 vec.vars
execute store result storage vec:_beacon macro.v2 double 0.001 run scoreboard players get #main:commands.tmp-2 vec.vars
execute store result storage vec:_beacon macro.v3 double 0.001 run scoreboard players get #main:speed vec.vars
execute store result storage vec:_beacon macro.v4 double 0.001 run scoreboard players get #main:commands.tmp-3 vec.vars
function vec:_beacon/main/commands/macro-1 with storage vec:_beacon macro
execute store result storage vec:_beacon macro.v0 double 0.001 run scoreboard players get #main:home.x vec.vars
execute store result storage vec:_beacon macro.v1 double 0.001 run scoreboard players get #main:home.y vec.vars
execute store result storage vec:_beacon macro.v2 double 0.001 run scoreboard players get #main:home.z vec.vars
function vec:_beacon/main/commands/macro-2 with storage vec:_beacon macro
execute if score #main:commands.tmp-4 vec.vars matches 1 run say somebody is home
