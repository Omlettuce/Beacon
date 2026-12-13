# src/main.bcon:78  on tick
scoreboard players add #main:wave sway.vars 12
scoreboard players operation #main:wave sway.vars %= #360 sway.vars
execute as @a[tag=sway_owner,limit=1] run function sway:_beacon/main/tick-0/execute-0
