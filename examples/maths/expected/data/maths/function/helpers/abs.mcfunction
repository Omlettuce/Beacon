# src/helpers.bcon:5  int abs(int x)
execute if score #helpers:abs.x maths.vars matches ..-1 run return run function maths:_beacon/helpers/abs/if-0
scoreboard players operation #return maths.vars = #helpers:abs.x maths.vars
