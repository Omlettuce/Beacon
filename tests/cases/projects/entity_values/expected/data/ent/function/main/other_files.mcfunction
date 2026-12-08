# src/main.bcon:105  void other_files()
scoreboard players set @s ent.game.players.lives 3
scoreboard players remove @a ent.game.players.lives 1
execute unless score @s ent.game.players.lives matches ..-1 unless score @s ent.game.players.lives matches 1.. run say out
function ent:game/players/lose_one
