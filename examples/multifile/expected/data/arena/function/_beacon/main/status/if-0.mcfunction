# src/main.bcon:24  if (game.round.active)
execute store result storage arena:_beacon macro.v0 int 1 run scoreboard players get #game.round:number arena.vars
function arena:_beacon/main/status/macro-0 with storage arena:_beacon macro
execute store result storage arena:_beacon macro.v0 int 1 run scoreboard players get @s arena.game.players.lives
function arena:_beacon/main/status/macro-1 with storage arena:_beacon macro
