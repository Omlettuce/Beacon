# src/main.bcon:127  void beside_a_macro_mark()
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/beside_a_macro_mark/macro-0 with storage outside:_beacon macro
scoreboard players operation #main:beside_a_macro_mark.tmp-0 outside.vars = @e[name="$(not_filled_in)",limit=1] outside.main.lives
execute store result storage outside:_beacon macro.v0 int 1 run scoreboard players get #main:steps outside.vars
function outside:_beacon/main/beside_a_macro_mark/macro-1 with storage outside:_beacon macro
execute if entity @e[name="$(not_filled_in)"] run function outside:_beacon/main/beside_a_macro_mark/while-0
