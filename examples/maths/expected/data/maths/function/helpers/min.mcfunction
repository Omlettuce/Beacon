# src/helpers.bcon:12  int min(int a, int b)
execute if score #helpers:min.a maths.vars < #helpers:min.b maths.vars run return run scoreboard players operation #return maths.vars = #helpers:min.a maths.vars
scoreboard players operation #return maths.vars = #helpers:min.b maths.vars
