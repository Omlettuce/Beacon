# src/main.bcon:90  void moves()
scoreboard players set #main:moves.i outside.vars 0
execute if score #main:moves.i outside.vars matches ..2 run function outside:_beacon/main/moves/for-0
execute if entity @s[distance=..5] run function outside:_beacon/main/moves/while-0
scoreboard players operation #main:moves.tmp-1 outside.vars = @s outside.main.lives
execute if score #main:moves.tmp-1 outside.vars = #main:steps outside.vars run function outside:_beacon/main/moves/while-1
