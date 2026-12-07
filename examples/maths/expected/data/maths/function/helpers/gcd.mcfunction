# src/helpers.bcon:43  int gcd(int a, int b)
execute unless score #helpers:gcd.b maths.vars matches 0 run function maths:_beacon/helpers/gcd/while-0
scoreboard players operation #return maths.vars = #helpers:gcd.a maths.vars
