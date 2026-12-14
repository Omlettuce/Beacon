# src/main.bcon:44  void marked(int n)
execute store result storage rt:_beacon macro.v0 int 1 run scoreboard players get #main:marked.n rt.vars
function rt:_beacon/main/marked/macro-0 with storage rt:_beacon macro
scoreboard players operation #main:marked.tmp-0 rt.vars = #main:marked.read rt.vars
scoreboard players operation #main:marked.tmp-0 rt.vars *= #2 rt.vars
execute store result storage rt:_beacon macro.v0 int 1 run scoreboard players get #main:marked.n rt.vars
function rt:_beacon/main/marked/macro-1 with storage rt:_beacon macro
execute store result storage rt:_beacon macro.v0 int 1 run scoreboard players get #main:marked.n rt.vars
function rt:_beacon/main/marked/macro-2 with storage rt:_beacon macro
execute store result score #main:marked.tmp-1 rt.vars run power has @s rt:main/smoke_lit
execute if score #main:marked.tmp-1 rt.vars matches 1.. run execute store success score @s rt.main.lit unless score @s rt.main.lit matches 1
