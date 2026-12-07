# src/helpers.bcon:19  int max(int a, int b)
execute if score #helpers:max.a maths.vars > #helpers:max.b maths.vars run return run scoreboard players operation #return maths.vars = #helpers:max.a maths.vars
scoreboard players operation #return maths.vars = #helpers:max.b maths.vars
