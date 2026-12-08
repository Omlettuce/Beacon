# src/main.bcon:63  the body of while (i < 10; i += 1)
execute if score #main:break_and_continue.i leave.vars matches 2 run return 0
execute if score #main:break_and_continue.i leave.vars matches 5 run return run scoreboard players set #main:break_and_continue.break leave.vars 1
say counting
