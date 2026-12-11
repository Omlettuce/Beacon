# src/main.bcon:16  void show()
scoreboard players operation #main:total imp.vars = #game.players:count imp.vars
scoreboard players operation #main:total imp.vars += #game.rounds:number imp.vars
function imp:game/players/full
execute if score #return imp.vars matches 1 run say the game is full
execute store result storage imp:_beacon macro.v0 int 1 run scoreboard players get #game.players:count imp.vars
execute store result storage imp:_beacon macro.v1 int 1 run scoreboard players get #game.rounds:number imp.vars
function imp:_beacon/main/show/macro-0 with storage imp:_beacon macro
