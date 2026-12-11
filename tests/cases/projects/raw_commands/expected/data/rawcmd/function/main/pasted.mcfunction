# src/main.bcon:108  void pasted(int amount)
tag @s add tail_0
effect give @s speed 10 0
tag @s add tail_1
effect give @s speed 10 100
tag @s add tail_2
effect give @s speed 10 200
execute store result storage rawcmd:_beacon macro.v0 int 1 run scoreboard players get #main:pasted.amount rawcmd.vars
function rawcmd:_beacon/main/pasted/macro-0 with storage rawcmd:_beacon macro
execute store result storage rawcmd:_beacon macro.v0 int 1 run scoreboard players get #main:pasted.amount rawcmd.vars
function rawcmd:_beacon/main/pasted/macro-1 with storage rawcmd:_beacon macro
execute store result storage rawcmd:_beacon macro.v0 int 1 run scoreboard players get #main:pasted.amount rawcmd.vars
execute store result storage rawcmd:_beacon macro.v1 int 1 run scoreboard players get #main:pasted.amount rawcmd.vars
function rawcmd:_beacon/main/pasted/macro-2 with storage rawcmd:_beacon macro
execute store result storage rawcmd:_beacon macro.v0 int 1 run scoreboard players get #main:pasted.amount rawcmd.vars
function rawcmd:_beacon/main/pasted/macro-3 with storage rawcmd:_beacon macro
execute store result storage rawcmd:_beacon macro.v0 int 1 run scoreboard players get #main:pasted.amount rawcmd.vars
execute store result storage rawcmd:_beacon macro.v1 int 1 run scoreboard players get #main:pasted.amount rawcmd.vars
function rawcmd:_beacon/main/pasted/macro-4 with storage rawcmd:_beacon macro
say ${amount} is written as it stands
