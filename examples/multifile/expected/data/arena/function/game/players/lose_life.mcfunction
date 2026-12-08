# src/game/players.bcon:25  void lose_life()
execute if score @s arena.game.players.lives matches 1.. run scoreboard players remove @s arena.game.players.lives 1
scoreboard players set #game.players:lose_life.if-1 arena.vars 0
execute unless score @s arena.game.players.lives matches ..-1 unless score @s arena.game.players.lives matches 1.. run scoreboard players set #game.players:lose_life.if-1 arena.vars 1
execute if score #game.players:lose_life.if-1 arena.vars matches 1 run gamemode spectator @s
execute if score #game.players:lose_life.if-1 arena.vars matches 0 run function arena:_beacon/game/players/lose_life/else-1
