# src/main.bcon:81  int first_square_over(int limit)
scoreboard players set #main:first_square_over.i leave.vars 0
execute if score #main:first_square_over.i leave.vars matches ..99 run function leave:_beacon/main/first_square_over/for-0
execute if score #main:first_square_over.return leave.vars matches 1 run return run scoreboard players set #main:first_square_over.return leave.vars 0
scoreboard players set #return leave.vars -1
