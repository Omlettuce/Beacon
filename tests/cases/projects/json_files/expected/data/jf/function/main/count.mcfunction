# src/main.bcon:63  void count()
scoreboard players set #main:count.json jf.vars 6
scoreboard players add #main:count.json jf.vars 1
scoreboard players operation #main:count.json jf.vars *= #2 jf.vars
execute store result storage jf:_beacon macro.v0 int 1 run scoreboard players get #main:count.json jf.vars
function jf:_beacon/main/count/macro-0 with storage jf:_beacon macro
