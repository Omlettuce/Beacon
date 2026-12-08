# src/main.bcon:76  the right-hand side of `&&`
scoreboard players operation #main:check.x logic.vars = #main:n logic.vars
function logic:main/check
scoreboard players operation #main:with_calls.tmp-0 logic.vars = #return logic.vars
