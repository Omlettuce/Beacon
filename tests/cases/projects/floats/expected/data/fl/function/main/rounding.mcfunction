# src/main.bcon:126  void rounding()
scoreboard players operation #main:rounding.n fl.vars = #main:speed fl.vars
scoreboard players operation #main:rounding.n fl.vars /= #1000 fl.vars
scoreboard players operation #main:rounding.n fl.vars = #main:speed fl.vars
scoreboard players operation #main:rounding.tmp-0 fl.vars = #main:rounding.n fl.vars
scoreboard players operation #main:rounding.tmp-0 fl.vars %= #1000 fl.vars
scoreboard players operation #main:rounding.n fl.vars /= #1000 fl.vars
execute if score #main:rounding.tmp-0 fl.vars matches 500.. run scoreboard players add #main:rounding.n fl.vars 1
scoreboard players operation #main:rounding.n fl.vars = #main:speed fl.vars
scoreboard players operation #main:rounding.tmp-1 fl.vars = #main:rounding.n fl.vars
scoreboard players operation #main:rounding.tmp-1 fl.vars %= #1000 fl.vars
scoreboard players operation #main:rounding.n fl.vars /= #1000 fl.vars
execute if score #main:rounding.tmp-1 fl.vars matches 1.. run scoreboard players add #main:rounding.n fl.vars 1
scoreboard players operation #main:rounding.n fl.vars = #main:speed fl.vars
scoreboard players operation #main:rounding.n fl.vars *= #20 fl.vars
scoreboard players operation #main:rounding.n fl.vars /= #1000 fl.vars
scoreboard players operation #main:rounding.n fl.vars = #main:speed fl.vars
scoreboard players operation #main:rounding.tmp-2 fl.vars = #main:rounding.n fl.vars
scoreboard players operation #main:rounding.tmp-2 fl.vars %= #1000 fl.vars
scoreboard players operation #main:rounding.n fl.vars /= #1000 fl.vars
execute if score #main:rounding.tmp-2 fl.vars matches 500.. run scoreboard players add #main:rounding.n fl.vars 1
scoreboard players operation #main:rounding.tmp-3 fl.vars = #main:start fl.vars
scoreboard players operation #main:rounding.tmp-4 fl.vars = #main:rounding.tmp-3 fl.vars
scoreboard players operation #main:rounding.tmp-4 fl.vars %= #1000 fl.vars
scoreboard players operation #main:rounding.tmp-3 fl.vars /= #1000 fl.vars
execute if score #main:rounding.tmp-4 fl.vars matches 1.. run scoreboard players add #main:rounding.tmp-3 fl.vars 1
scoreboard players operation #main:rounding.n fl.vars += #main:rounding.tmp-3 fl.vars
scoreboard players set #main:rounding.n fl.vars 8
scoreboard players set #main:rounding.n fl.vars -2
scoreboard players operation #main:area.width fl.vars = #main:speed fl.vars
scoreboard players operation #main:area.height fl.vars = #main:start fl.vars
function fl:main/area
scoreboard players operation #main:count fl.vars = #return fl.vars
scoreboard players operation #main:count fl.vars /= #1000 fl.vars
scoreboard players operation #main:rounding.back fl.vars = #main:speed fl.vars
scoreboard players operation #main:rounding.tmp-5 fl.vars = #main:rounding.back fl.vars
scoreboard players operation #main:rounding.tmp-5 fl.vars %= #1000 fl.vars
scoreboard players operation #main:rounding.back fl.vars /= #1000 fl.vars
execute if score #main:rounding.tmp-5 fl.vars matches 500.. run scoreboard players add #main:rounding.back fl.vars 1
scoreboard players operation #main:rounding.back fl.vars *= #1000 fl.vars
scoreboard players operation #main:rounding.tmp-6 fl.vars = #main:speed fl.vars
scoreboard players operation #main:rounding.tmp-7 fl.vars = #main:rounding.tmp-6 fl.vars
scoreboard players operation #main:rounding.tmp-7 fl.vars %= #1000 fl.vars
scoreboard players operation #main:rounding.tmp-6 fl.vars /= #1000 fl.vars
execute if score #main:rounding.tmp-7 fl.vars matches 500.. run scoreboard players add #main:rounding.tmp-6 fl.vars 1
scoreboard players operation @s fl.main.hits = #main:rounding.tmp-6 fl.vars
scoreboard players operation @s fl.main.hits = @s fl.main.reach
scoreboard players operation @s fl.main.hits /= #1000 fl.vars
