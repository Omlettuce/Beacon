# src/main.bcon:5  void break_at_once()
scoreboard players set #main:break_at_once.i leave.vars 0
execute if score #main:break_at_once.i leave.vars matches ..9 run function leave:_beacon/main/break_at_once/for-0
say after
