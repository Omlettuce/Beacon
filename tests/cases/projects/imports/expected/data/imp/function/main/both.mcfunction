# src/main.bcon:36  void both()
function imp:game/players/join
function imp:game/players/join
scoreboard players operation #main:total imp.vars = #game.rounds:number imp.vars
scoreboard players operation #main:total imp.vars += #game.rounds:number imp.vars
scoreboard players set @s imp.game.players.lives 3
