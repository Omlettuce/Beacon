# src/game/rounds.bcon:6  void start()
scoreboard players add #game.rounds:number imp.vars 1
function imp:game/players/reset
execute store result storage imp:_beacon macro.v0 int 1 run scoreboard players get #game.rounds:number imp.vars
execute store result storage imp:_beacon macro.v1 int 1 run scoreboard players get #game.players:count imp.vars
function imp:_beacon/game/rounds/start/macro-0 with storage imp:_beacon macro
