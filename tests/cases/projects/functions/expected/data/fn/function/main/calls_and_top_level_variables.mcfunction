# src/main.bcon:50  void calls_and_top_level_variables()
scoreboard players operation #main:add.a fn.vars = #main:total fn.vars
scoreboard players set #main:add.b fn.vars 1
function fn:main/add
scoreboard players operation #main:total fn.vars = #return fn.vars
scoreboard players operation #main:calls_and_top_level_variables.tmp-0 fn.vars = #main:total fn.vars
scoreboard players operation #main:double.x fn.vars = #main:total fn.vars
function fn:main/double
scoreboard players operation #main:calls_and_top_level_variables.tmp-0 fn.vars += #return fn.vars
scoreboard players operation #main:total fn.vars = #main:calls_and_top_level_variables.tmp-0 fn.vars
scoreboard players set #main:calls_and_top_level_variables.tmp-1 fn.vars 1
scoreboard players operation #main:double.x fn.vars = #main:total fn.vars
function fn:main/double
scoreboard players operation #main:calls_and_top_level_variables.tmp-1 fn.vars += #return fn.vars
scoreboard players operation #main:total fn.vars = #main:calls_and_top_level_variables.tmp-1 fn.vars
scoreboard players operation #main:calls_and_top_level_variables.tmp-2 fn.vars = #main:total fn.vars
scoreboard players operation #main:double.x fn.vars = #main:total fn.vars
function fn:main/double
scoreboard players operation #main:calls_and_top_level_variables.tmp-2 fn.vars += #return fn.vars
scoreboard players operation #main:total fn.vars = #main:calls_and_top_level_variables.tmp-2 fn.vars
scoreboard players operation #main:double.x fn.vars = #main:total fn.vars
function fn:main/double
scoreboard players operation #main:total fn.vars = #return fn.vars
