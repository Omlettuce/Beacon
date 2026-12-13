# src/main.bcon:106  as @e[tag=${TAG}_${i},limit=1]
execute store result storage sway:_beacon macro.v0 double 0.001 run scoreboard players get #main:tick-0.place.x sway.vars
execute store result storage sway:_beacon macro.v1 double 0.001 run scoreboard players get #main:tick-0.place.y sway.vars
execute store result storage sway:_beacon macro.v2 double 0.001 run scoreboard players get #main:tick-0.place.z sway.vars
function sway:_beacon/main/tick-0/macro-6 with storage sway:_beacon macro
scoreboard players operation #main:tick-0.tmp-51 sway.vars = #main:tick-0.ahead.x sway.vars
scoreboard players operation #main:tick-0.tmp-51 sway.vars -= #main:tick-0.place.x sway.vars
scoreboard players operation #main:tick-0.tmp-52 sway.vars = #main:tick-0.ahead.y sway.vars
scoreboard players operation #main:tick-0.tmp-52 sway.vars -= #main:tick-0.place.y sway.vars
scoreboard players operation #main:tick-0.tmp-53 sway.vars = #main:tick-0.ahead.z sway.vars
scoreboard players operation #main:tick-0.tmp-53 sway.vars -= #main:tick-0.place.z sway.vars
execute store result storage sway:_beacon macro.v0 double 0.001 run scoreboard players get #main:tick-0.tmp-51 sway.vars
execute store result storage sway:_beacon macro.v1 double 0.001 run scoreboard players get #main:tick-0.tmp-52 sway.vars
execute store result storage sway:_beacon macro.v2 double 0.001 run scoreboard players get #main:tick-0.tmp-53 sway.vars
function sway:_beacon/main/tick-0/macro-7 with storage sway:_beacon macro
