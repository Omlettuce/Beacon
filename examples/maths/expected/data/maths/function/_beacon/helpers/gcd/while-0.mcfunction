# src/helpers.bcon:44  while (b != 0)
scoreboard players operation #helpers:gcd.rest maths.vars = #helpers:gcd.a maths.vars
scoreboard players operation #helpers:gcd.rest maths.vars %= #helpers:gcd.b maths.vars
scoreboard players operation #helpers:gcd.a maths.vars = #helpers:gcd.b maths.vars
scoreboard players operation #helpers:gcd.b maths.vars = #helpers:gcd.rest maths.vars
execute unless score #helpers:gcd.b maths.vars matches 0 run function maths:_beacon/helpers/gcd/while-0
