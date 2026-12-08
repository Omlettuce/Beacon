# src/main.bcon:75  the right-hand side of `||`
scoreboard players set #main:check.x logic.vars 2
function logic:main/check
scoreboard players operation #main:with_calls.r logic.vars = #return logic.vars
