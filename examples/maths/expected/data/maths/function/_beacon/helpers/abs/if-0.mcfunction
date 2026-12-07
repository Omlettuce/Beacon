# src/helpers.bcon:6  if (x < 0)
scoreboard players set #return maths.vars 0
scoreboard players operation #return maths.vars -= #helpers:abs.x maths.vars
