# src/main.bcon:82  for (int i = 0; i < 100; i += 1)
scoreboard players operation #main:first_square_over.tmp-0 leave.vars = #main:first_square_over.i leave.vars
scoreboard players operation #main:first_square_over.tmp-0 leave.vars *= #main:first_square_over.i leave.vars
execute if score #main:first_square_over.tmp-0 leave.vars > #main:first_square_over.limit leave.vars run return run function leave:_beacon/main/first_square_over/if-0
scoreboard players add #main:first_square_over.i leave.vars 1
execute if score #main:first_square_over.i leave.vars matches ..99 run function leave:_beacon/main/first_square_over/for-0
