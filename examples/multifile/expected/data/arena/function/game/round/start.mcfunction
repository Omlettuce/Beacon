# src/game/round.bcon:9  void start()
scoreboard players add #game.round:number arena.vars 1
scoreboard players set #game.round:ticks_left arena.vars 600
scoreboard players set #game.round:active arena.vars 1
function arena:game/players/reset
scoreboard players operation #util.text:round_started.number arena.vars = #game.round:number arena.vars
function arena:util/text/round_started
scoreboard players operation #game.mobs:spawn_wave.round arena.vars = #game.round:number arena.vars
function arena:game/mobs/spawn_wave
