# src/main.bcon:37  void calls_inside_calls()
scoreboard players set #main:calls_inside_calls.a fn.vars 1
scoreboard players set #main:calls_inside_calls.b fn.vars 2
scoreboard players operation #main:double.x fn.vars = #main:calls_inside_calls.a fn.vars
function fn:main/double
scoreboard players operation #main:calls_inside_calls.tmp-0 fn.vars = #return fn.vars
scoreboard players operation #main:double.x fn.vars = #main:calls_inside_calls.b fn.vars
function fn:main/double
scoreboard players operation #main:add.a fn.vars = #main:calls_inside_calls.tmp-0 fn.vars
scoreboard players operation #main:add.b fn.vars = #return fn.vars
function fn:main/add
scoreboard players operation #main:calls_inside_calls.c fn.vars = #return fn.vars
scoreboard players operation #main:double.x fn.vars = #main:calls_inside_calls.b fn.vars
function fn:main/double
scoreboard players operation #main:add.a fn.vars = #main:calls_inside_calls.a fn.vars
scoreboard players operation #main:add.b fn.vars = #return fn.vars
function fn:main/add
scoreboard players operation #main:calls_inside_calls.d fn.vars = #return fn.vars
scoreboard players operation #main:double.x fn.vars = #main:calls_inside_calls.a fn.vars
function fn:main/double
scoreboard players operation #main:add.a fn.vars = #return fn.vars
scoreboard players operation #main:add.b fn.vars = #main:calls_inside_calls.b fn.vars
function fn:main/add
scoreboard players operation #main:calls_inside_calls.e fn.vars = #return fn.vars
scoreboard players operation #main:double.x fn.vars = #main:calls_inside_calls.a fn.vars
function fn:main/double
scoreboard players operation #main:calls_inside_calls.f fn.vars = #return fn.vars
scoreboard players operation #main:double.x fn.vars = #main:calls_inside_calls.b fn.vars
function fn:main/double
scoreboard players operation #main:calls_inside_calls.f fn.vars += #return fn.vars
scoreboard players set #main:add.a fn.vars 1
scoreboard players set #main:add.b fn.vars 2
function fn:main/add
scoreboard players operation #main:calls_inside_calls.g fn.vars = #return fn.vars
scoreboard players set #main:add.a fn.vars 3
scoreboard players set #main:add.b fn.vars 4
function fn:main/add
scoreboard players operation #main:calls_inside_calls.g fn.vars *= #return fn.vars
scoreboard players operation #main:double.x fn.vars = #main:calls_inside_calls.a fn.vars
function fn:main/double
scoreboard players operation #main:double.x fn.vars = #return fn.vars
function fn:main/double
scoreboard players operation #main:double.x fn.vars = #return fn.vars
function fn:main/double
scoreboard players operation #main:calls_inside_calls.h fn.vars = #return fn.vars
scoreboard players operation #main:calls_inside_calls.tmp-1 fn.vars = #main:total fn.vars
scoreboard players operation #main:double.x fn.vars = #main:total fn.vars
function fn:main/double
scoreboard players operation #main:add.a fn.vars = #main:calls_inside_calls.tmp-1 fn.vars
scoreboard players operation #main:add.b fn.vars = #return fn.vars
function fn:main/add
scoreboard players operation #main:calls_inside_calls.i fn.vars = #return fn.vars
