# src/main.bcon:50  the test that repeats while (n * 2 < 10; n += 1, positioned ^ ^ ^1)
scoreboard players operation #main:move_then_work.tmp-0 loops.vars = #main:n loops.vars
scoreboard players operation #main:move_then_work.tmp-0 loops.vars *= #2 loops.vars
execute if score #main:move_then_work.tmp-0 loops.vars matches ..9 run function loops:_beacon/main/move_then_work/while-0
