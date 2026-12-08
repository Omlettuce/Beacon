# src/game/round.bcon:21  if (ticks_left <= 0 || !entity @e[tag=arena_mob])
scoreboard players set #game.round:active arena.vars 0
function arena:game/mobs/reset
scoreboard players operation #util.text:round_over.number arena.vars = #game.round:number arena.vars
function arena:util/text/round_over
