# src/main.bcon:24  void calls()
function fn:main/nothing
scoreboard players set #main:announce.times fn.vars 3
scoreboard players set #main:announce.loud fn.vars 1
function fn:main/announce
scoreboard players operation #main:announce.times fn.vars = #main:total fn.vars
scoreboard players add #main:announce.times fn.vars 1
execute store success score #main:announce.loud fn.vars if score #main:total fn.vars matches 6..
function fn:main/announce
scoreboard players set #main:double.x fn.vars 4
function fn:main/double
scoreboard players operation #main:calls.a fn.vars = #return fn.vars
scoreboard players operation #main:add.a fn.vars = #main:calls.a fn.vars
scoreboard players set #main:add.b fn.vars 5
function fn:main/add
scoreboard players operation #main:calls.b fn.vars = #return fn.vars
scoreboard players operation #main:is_big.x fn.vars = #main:calls.a fn.vars
function fn:main/is_big
scoreboard players operation #main:calls.big fn.vars = #return fn.vars
scoreboard players operation #main:is_big.x fn.vars = #main:calls.b fn.vars
function fn:main/is_big
execute if score #return fn.vars matches 1 run say big
