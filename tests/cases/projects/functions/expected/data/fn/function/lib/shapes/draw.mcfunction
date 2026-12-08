# src/lib/shapes.bcon:9  void draw(int size)
scoreboard players add #lib.shapes:drawn fn.vars 1
scoreboard players operation #lib.shapes:area.width fn.vars = #lib.shapes:draw.size fn.vars
scoreboard players operation #lib.shapes:area.height fn.vars = #lib.shapes:draw.size fn.vars
function fn:lib/shapes/area
scoreboard players operation #lib.shapes:draw.cells fn.vars = #return fn.vars
function fn:main/nothing
