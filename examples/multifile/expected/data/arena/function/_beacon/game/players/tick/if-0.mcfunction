# src/game/players.bcon:15  if (@s.deaths > 0)
scoreboard players set @s arena.game.players.deaths 0
execute if score #game.round:active arena.vars matches 1 run function arena:game/players/lose_life
