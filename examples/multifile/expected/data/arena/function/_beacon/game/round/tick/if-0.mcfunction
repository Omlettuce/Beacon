# src/game/round.bcon:19  if (active)
scoreboard players remove #game.round:ticks_left arena.vars 1
execute store success score #game.round:tick.tmp-0 arena.vars if score #game.round:ticks_left arena.vars matches ..0
execute unless entity @e[tag=arena_mob] run scoreboard players set #game.round:tick.tmp-0 arena.vars 1
execute if score #game.round:tick.tmp-0 arena.vars matches 1 run function arena:_beacon/game/round/tick/if-1
