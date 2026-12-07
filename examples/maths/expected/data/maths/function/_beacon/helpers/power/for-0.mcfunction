# src/helpers.bcon:36  for (int i = 0; i < exponent; i += 1)
scoreboard players operation #helpers:power.result maths.vars *= #helpers:power.base maths.vars
scoreboard players add #helpers:power.i maths.vars 1
execute if score #helpers:power.i maths.vars < #helpers:power.exponent maths.vars run function maths:_beacon/helpers/power/for-0
