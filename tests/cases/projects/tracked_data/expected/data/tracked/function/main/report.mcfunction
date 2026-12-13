# src/main.bcon:23  void report()
execute store result storage tracked:_beacon macro.v0 double 0.001 run scoreboard players get @s tracked.main.hp
execute store result storage tracked:_beacon macro.v1 int 1 run scoreboard players get @s tracked.main.stacks
execute store result storage tracked:_beacon macro.v2 int 1 run scoreboard players get @s tracked.main.first_count
function tracked:_beacon/main/report/macro-0 with storage tracked:_beacon macro
scoreboard players operation #main:report.v.x tracked.vars = @e[type=arrow,limit=1] tracked.main.speed.x
scoreboard players operation #main:report.v.y tracked.vars = @e[type=arrow,limit=1] tracked.main.speed.y
scoreboard players operation #main:report.v.z tracked.vars = @e[type=arrow,limit=1] tracked.main.speed.z
execute store result storage tracked:_beacon macro.v0 double 0.001 run scoreboard players get #main:report.v.x tracked.vars
execute store result storage tracked:_beacon macro.v1 double 0.001 run scoreboard players get #main:report.v.y tracked.vars
execute store result storage tracked:_beacon macro.v2 double 0.001 run scoreboard players get #main:report.v.z tracked.vars
execute store result storage tracked:_beacon macro.v3 int 1 run scoreboard players get @s tracked.mobs.zombie.fire
function tracked:_beacon/main/report/macro-1 with storage tracked:_beacon macro
