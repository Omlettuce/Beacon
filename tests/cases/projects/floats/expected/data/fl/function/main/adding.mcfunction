# src/main.bcon:40  void adding()
scoreboard players operation #main:adding.x fl.vars = #main:speed fl.vars
scoreboard players add #main:adding.x fl.vars 250
scoreboard players operation #main:adding.x fl.vars = #main:speed fl.vars
scoreboard players remove #main:adding.x fl.vars 1000
scoreboard players set #main:adding.x fl.vars 1000
scoreboard players operation #main:adding.x fl.vars -= #main:speed fl.vars
scoreboard players operation #main:adding.x fl.vars = #main:speed fl.vars
scoreboard players operation #main:adding.tmp-0 fl.vars = #main:count fl.vars
scoreboard players operation #main:adding.tmp-0 fl.vars *= #1000 fl.vars
scoreboard players operation #main:adding.x fl.vars += #main:adding.tmp-0 fl.vars
scoreboard players operation #main:adding.x fl.vars = #main:count fl.vars
scoreboard players operation #main:adding.x fl.vars *= #1000 fl.vars
scoreboard players operation #main:adding.x fl.vars += #main:speed fl.vars
scoreboard players add #main:adding.x fl.vars 500
scoreboard players remove #main:adding.x fl.vars 2000
scoreboard players operation #main:adding.tmp-1 fl.vars = #main:count fl.vars
scoreboard players operation #main:adding.tmp-1 fl.vars *= #1000 fl.vars
scoreboard players operation #main:adding.x fl.vars += #main:adding.tmp-1 fl.vars
scoreboard players operation #main:adding.x fl.vars -= #main:speed fl.vars
scoreboard players operation #main:adding.x fl.vars %= #500 fl.vars
scoreboard players operation #main:adding.x fl.vars %= #1000 fl.vars
