# src/main.bcon:40  void continue_at_once()
scoreboard players set #main:continue_at_once.i leave.vars 0
execute if score #main:continue_at_once.i leave.vars matches ..9 run function leave:_beacon/main/continue_at_once/for-0
