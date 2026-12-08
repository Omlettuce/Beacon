# src/game/players.bcon:31  else
execute store result storage arena:_beacon macro.v0 int 1 run scoreboard players get @s arena.game.players.lives
function arena:_beacon/game/players/lose_life/macro-0 with storage arena:_beacon macro
