# src/main.bcon:118  void order()
function outside:main/next
scoreboard players operation #main:order.tmp-0 outside.vars = #return outside.vars
function outside:main/next
scoreboard players operation #main:order.tmp-1 outside.vars = #return outside.vars
scoreboard players operation #main:order.tmp-1 outside.vars *= #2 outside.vars
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:order.tmp-0 outside.vars
function outside:_beacon/main/order/macro-0 with storage outside:_beacon macro
scoreboard players operation #main:order.tmp-2 outside.vars = #main:steps outside.vars
scoreboard players set #main:order.tmp-3 outside.vars 0
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:order.tmp-2 outside.vars
function outside:_beacon/main/order/macro-1 with storage outside:_beacon macro
function outside:main/next
scoreboard players operation #main:order.tmp-3 outside.vars += #return outside.vars
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:order.tmp-2 outside.vars
function outside:_beacon/main/order/macro-2 with storage outside:_beacon macro
