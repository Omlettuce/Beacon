# src/helpers.bcon:26  int clamp(int x, int low, int high)
scoreboard players operation #helpers:min.a maths.vars = #helpers:clamp.x maths.vars
scoreboard players operation #helpers:min.b maths.vars = #helpers:clamp.high maths.vars
function maths:helpers/min
scoreboard players operation #helpers:max.a maths.vars = #helpers:clamp.low maths.vars
scoreboard players operation #helpers:max.b maths.vars = #return maths.vars
function maths:helpers/max
