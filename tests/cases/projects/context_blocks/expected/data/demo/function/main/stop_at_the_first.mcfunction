# src/main.bcon:53  void stop_at_the_first()
execute as @a run function demo:_beacon/main/stop_at_the_first/execute-0
execute if score #main:stop_at_the_first.return demo.vars matches 1 run return run scoreboard players set #main:stop_at_the_first.return demo.vars 0
say nobody stopped
