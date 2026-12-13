# src/main.bcon:112  void dividing_by_a_fixed_number()
scoreboard players operation #main:dividing_by_a_fixed_number.x fl.vars = #main:speed fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-0 fl.vars = #main:dividing_by_a_fixed_number.x fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-0 fl.vars %= #3 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-0 fl.vars *= #2 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-0 fl.vars /= #3 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.x fl.vars /= #3 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.x fl.vars *= #2 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.x fl.vars += #main:dividing_by_a_fixed_number.tmp-0 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-1 fl.vars = #main:dividing_by_a_fixed_number.x fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-1 fl.vars %= #3 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-1 fl.vars *= #10 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.tmp-1 fl.vars /= #3 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.x fl.vars /= #3 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.x fl.vars *= #10 fl.vars
scoreboard players operation #main:dividing_by_a_fixed_number.x fl.vars += #main:dividing_by_a_fixed_number.tmp-1 fl.vars
