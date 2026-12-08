# src/main.bcon:15  void break_after_work()
scoreboard players set #main:break_after_work.i leave.vars 0
execute if score #main:break_after_work.i leave.vars matches ..9 run function leave:_beacon/main/break_after_work/for-0
