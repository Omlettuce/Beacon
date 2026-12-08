# src/main.bcon:20  void several_in_one_command()
scoreboard players operation #main:several_in_one_command.tmp-0 ins.vars = #main:steps ins.vars
scoreboard players add #main:several_in_one_command.tmp-0 ins.vars 1
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:steps ins.vars
execute store result storage ins:_beacon macro.v1 int 1 run scoreboard players get #main:several_in_one_command.tmp-0 ins.vars
execute store result storage ins:_beacon macro.v2 int 1 run scoreboard players get @s ins.main.rewards
function ins:_beacon/main/several_in_one_command/macro-0 with storage ins:_beacon macro
execute store result storage ins:_beacon macro.v0 int 1 run scoreboard players get #main:steps ins.vars
execute store result storage ins:_beacon macro.v1 int 1 run scoreboard players get #main:steps ins.vars
function ins:_beacon/main/several_in_one_command/macro-1 with storage ins:_beacon macro
