# src/helpers.bcon:34  int power(int base, int exponent)
scoreboard players set #helpers:power.result maths.vars 1
scoreboard players set #helpers:power.i maths.vars 0
execute if score #helpers:power.i maths.vars < #helpers:power.exponent maths.vars run function maths:_beacon/helpers/power/for-0
scoreboard players operation #return maths.vars = #helpers:power.result maths.vars
