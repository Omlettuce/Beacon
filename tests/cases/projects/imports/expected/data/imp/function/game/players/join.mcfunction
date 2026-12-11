# src/game/players.bcon:16  void join()
scoreboard players add #game.players:count imp.vars 1
scoreboard players set @s imp.game.players.lives 3
tag @s add playing
