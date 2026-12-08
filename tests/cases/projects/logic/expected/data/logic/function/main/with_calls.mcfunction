# src/main.bcon:70  void with_calls()
scoreboard players operation #main:with_calls.r logic.vars = #main:p logic.vars
execute if score #main:with_calls.r logic.vars matches 1 run function logic:_beacon/main/with_calls/and-0
scoreboard players operation #main:with_calls.r logic.vars = #main:p logic.vars
execute if score #main:with_calls.r logic.vars matches 0 run function logic:_beacon/main/with_calls/or-0
scoreboard players operation #main:check.x logic.vars = #main:n logic.vars
function logic:main/check
scoreboard players set #main:with_calls.r logic.vars 0
execute if score #return logic.vars matches 1 if score #main:p logic.vars matches 1 run scoreboard players set #main:with_calls.r logic.vars 1
scoreboard players set #main:check.x logic.vars 1
function logic:main/check
scoreboard players operation #main:with_calls.r logic.vars = #return logic.vars
execute if score #main:with_calls.r logic.vars matches 1 run function logic:_beacon/main/with_calls/and-1
scoreboard players set #main:check.x logic.vars 1
function logic:main/check
scoreboard players operation #main:with_calls.r logic.vars = #return logic.vars
execute if score #main:with_calls.r logic.vars matches 0 run function logic:_beacon/main/with_calls/or-1
scoreboard players operation #main:with_calls.tmp-0 logic.vars = #main:p logic.vars
execute if score #main:with_calls.tmp-0 logic.vars matches 1 run function logic:_beacon/main/with_calls/and-2
execute if score #main:with_calls.tmp-0 logic.vars matches 1 run say both
scoreboard players operation #main:check.x logic.vars = #main:n logic.vars
function logic:main/check
scoreboard players operation #main:with_calls.tmp-1 logic.vars = #return logic.vars
execute if score #main:q logic.vars matches 1 run scoreboard players set #main:with_calls.tmp-1 logic.vars 1
execute if score #main:with_calls.tmp-1 logic.vars matches 1 run say either
scoreboard players operation #main:with_calls.tmp-2 logic.vars = #main:q logic.vars
execute if score #main:with_calls.tmp-2 logic.vars matches 0 run function logic:_beacon/main/with_calls/or-2
scoreboard players operation #main:p logic.vars = #main:with_calls.tmp-2 logic.vars
