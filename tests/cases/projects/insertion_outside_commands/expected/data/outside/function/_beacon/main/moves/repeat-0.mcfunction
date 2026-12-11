# src/main.bcon:98  the test that repeats while (@s.lives == steps; positioned ^ ^ ^${steps})
scoreboard players operation #main:moves.tmp-0 outside.vars = @s outside.main.lives
execute if score #main:moves.tmp-0 outside.vars = #main:steps outside.vars run function outside:_beacon/main/moves/while-1
