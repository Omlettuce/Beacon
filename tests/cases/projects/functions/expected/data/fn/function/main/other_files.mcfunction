# src/main.bcon:58  void other_files()
scoreboard players set #lib.shapes:draw.size fn.vars 3
function fn:lib/shapes/draw
scoreboard players set #lib.shapes:area.width fn.vars 4
scoreboard players set #lib.shapes:area.height fn.vars 5
function fn:lib/shapes/area
scoreboard players operation #main:other_files.area fn.vars = #return fn.vars
scoreboard players add #lib.shapes:drawn fn.vars 1
scoreboard players operation #main:other_files.tmp-0 fn.vars = #lib.shapes:drawn fn.vars
scoreboard players operation #lib.shapes:area.width fn.vars = #main:total fn.vars
scoreboard players set #lib.shapes:area.height fn.vars 2
function fn:lib/shapes/area
scoreboard players operation #main:other_files.tmp-0 fn.vars += #return fn.vars
scoreboard players operation #main:total fn.vars = #main:other_files.tmp-0 fn.vars
