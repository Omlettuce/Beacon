# src/main.bcon:49  void move_then_work()
scoreboard players operation #main:move_then_work.tmp-1 loops.vars = #main:n loops.vars
scoreboard players operation #main:move_then_work.tmp-1 loops.vars *= #2 loops.vars
execute if score #main:move_then_work.tmp-1 loops.vars matches ..9 run function loops:_beacon/main/move_then_work/while-0
