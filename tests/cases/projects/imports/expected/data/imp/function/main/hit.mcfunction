# src/main.bcon:27  void hit()
scoreboard players remove @s imp.game.players.lives 1
execute unless score @s imp.game.players.lives matches 1.. run tag @s remove playing
execute store result storage imp:_beacon macro.v0 int 1 run scoreboard players get @s imp.game.players.lives
function imp:_beacon/main/hit/macro-0 with storage imp:_beacon macro
