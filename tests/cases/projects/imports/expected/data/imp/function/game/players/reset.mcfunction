# src/game/players.bcon:10  void reset()
scoreboard players set #game.players:count imp.vars 0
scoreboard players set @a imp.game.players.lives 3
tag @a remove playing
