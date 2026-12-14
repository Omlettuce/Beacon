# src/own.bcon:9  void uses()
scoreboard players set #own:random.low rn.vars 1
scoreboard players set #own:random.high rn.vars 6
function rn:own/random
scoreboard players operation #own:uses.n rn.vars = #return rn.vars
