# src/main.bcon:71  void tests()
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/tests/macro-0 with storage outside:_beacon macro
execute if score #main:tests.tmp-0 outside.vars matches 1 run say test
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/tests/macro-1 with storage outside:_beacon macro
execute if score #main:tests.tmp-1 outside.vars matches 0 run say not
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/tests/macro-2 with storage outside:_beacon macro
scoreboard players set #main:tests.if-2 outside.vars 0
execute if score #main:tests.tmp-2 outside.vars matches 1 if score #main:steps outside.vars matches 2.. run scoreboard players set #main:tests.if-2 outside.vars 1
execute if score #main:tests.if-2 outside.vars matches 1 run say and
execute if score #main:tests.if-2 outside.vars matches 0 run say otherwise
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/tests/macro-3 with storage outside:_beacon macro
execute if score #main:tests.tmp-3 outside.vars matches 1 run return 0
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/tests/macro-4 with storage outside:_beacon macro
execute store success score #main:tests.near outside.vars if score #main:tests.tmp-4 outside.vars matches 1
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/tests/macro-5 with storage outside:_beacon macro
execute if score #main:tests.tmp-5 outside.vars matches 1 run scoreboard players set #main:tests.near outside.vars 1
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:tests.near outside.vars
function outside:_beacon/main/tests/macro-6 with storage outside:_beacon macro
