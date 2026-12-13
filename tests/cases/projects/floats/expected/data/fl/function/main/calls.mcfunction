# src/main.bcon:140  void calls()
scoreboard players operation #main:area.width fl.vars = #main:speed fl.vars
scoreboard players set #main:area.height fl.vars 2000
function fl:main/area
scoreboard players operation #main:calls.a fl.vars = #return fl.vars
scoreboard players operation #main:area.width fl.vars = #main:count fl.vars
scoreboard players operation #main:area.width fl.vars *= #1000 fl.vars
scoreboard players set #main:area.height fl.vars 500
function fl:main/area
scoreboard players operation #main:calls.a fl.vars = #return fl.vars
scoreboard players operation #main:half_of.n fl.vars = #main:count fl.vars
function fl:main/half_of
scoreboard players operation #main:calls.tmp-0 fl.vars = #return fl.vars
scoreboard players operation #main:area.width fl.vars = #main:calls.a fl.vars
scoreboard players operation #main:area.height fl.vars = #main:calls.a fl.vars
function fl:main/area
scoreboard players operation #main:calls.tmp-0 fl.vars += #return fl.vars
scoreboard players operation #main:calls.a fl.vars = #main:calls.tmp-0 fl.vars
