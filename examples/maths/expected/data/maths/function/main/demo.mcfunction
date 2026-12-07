# src/main.bcon:5  void demo()
scoreboard players set #helpers:abs.x maths.vars -7
function maths:helpers/abs
scoreboard players operation #main:demo.a maths.vars = #return maths.vars
execute store result storage maths:_beacon macro.v0 int 1 run scoreboard players get #main:demo.a maths.vars
function maths:_beacon/main/demo/macro-0 with storage maths:_beacon macro
scoreboard players set #helpers:clamp.x maths.vars 15
scoreboard players set #helpers:clamp.low maths.vars 0
scoreboard players set #helpers:clamp.high maths.vars 10
function maths:helpers/clamp
scoreboard players operation #main:demo.b maths.vars = #return maths.vars
execute store result storage maths:_beacon macro.v0 int 1 run scoreboard players get #main:demo.b maths.vars
function maths:_beacon/main/demo/macro-1 with storage maths:_beacon macro
scoreboard players set #helpers:power.base maths.vars 2
scoreboard players set #helpers:power.exponent maths.vars 10
function maths:helpers/power
scoreboard players operation #main:demo.c maths.vars = #return maths.vars
execute store result storage maths:_beacon macro.v0 int 1 run scoreboard players get #main:demo.c maths.vars
function maths:_beacon/main/demo/macro-2 with storage maths:_beacon macro
scoreboard players set #helpers:gcd.a maths.vars 84
scoreboard players set #helpers:gcd.b maths.vars 36
function maths:helpers/gcd
scoreboard players operation #main:demo.d maths.vars = #return maths.vars
execute store result storage maths:_beacon macro.v0 int 1 run scoreboard players get #main:demo.d maths.vars
function maths:_beacon/main/demo/macro-3 with storage maths:_beacon macro
scoreboard players operation #helpers:is_even.x maths.vars = #main:demo.c maths.vars
function maths:helpers/is_even
scoreboard players operation #main:demo.if-0 maths.vars = #return maths.vars
execute if score #main:demo.if-0 maths.vars matches 1 run tellraw @a "is_even(1024) = true (expected true)"
execute if score #main:demo.if-0 maths.vars matches 0 run tellraw @a "is_even(1024) = false (expected true)"
scoreboard players set #main:demo.n maths.vars -7
scoreboard players operation #main:demo.e maths.vars = #main:demo.n maths.vars
scoreboard players operation #main:demo.e maths.vars /= #2 maths.vars
execute store result storage maths:_beacon macro.v0 int 1 run scoreboard players get #main:demo.e maths.vars
function maths:_beacon/main/demo/macro-4 with storage maths:_beacon macro
scoreboard players operation #main:demo.f maths.vars = #main:demo.n maths.vars
scoreboard players operation #main:demo.f maths.vars %= #2 maths.vars
execute store result storage maths:_beacon macro.v0 int 1 run scoreboard players get #main:demo.f maths.vars
function maths:_beacon/main/demo/macro-5 with storage maths:_beacon macro
