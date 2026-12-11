# src/main.bcon:34  void in_game()
scoreboard players set #main:in_game.x consts.vars 3
scoreboard players set #main:in_game.x consts.vars 7
scoreboard players add #main:in_game.x consts.vars 3
scoreboard players add #main:in_game.x consts.vars 20
scoreboard players set #main:doubled.x consts.vars 3
function consts:main/doubled
scoreboard players operation #main:in_game.x consts.vars = #return consts.vars
scoreboard players set @s consts.main.score 1800
execute if score #main:in_game.x consts.vars matches 4.. run say more than the lives
execute if score #main:lives consts.vars matches 3 if score #main:long_round consts.vars matches 1 run say untouched
execute if score #main:in_game.x consts.vars matches ..899 run function consts:_beacon/main/in_game/while-0
