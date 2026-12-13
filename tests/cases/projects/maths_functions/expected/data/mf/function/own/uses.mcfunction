# src/own.bcon:9  void uses()
scoreboard players set #own:abs.x mf.vars -3
function mf:own/abs
scoreboard players operation #own:uses.n mf.vars = #return mf.vars
