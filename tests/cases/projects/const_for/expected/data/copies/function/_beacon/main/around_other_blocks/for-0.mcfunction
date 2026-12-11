# src/main.bcon:71  for (int n = 0; n < 3; n += 1)
function copies:_beacon/main/around_other_blocks/body-0
scoreboard players add #main:around_other_blocks.n copies.vars 1
execute if score #main:around_other_blocks.n copies.vars matches ..2 run function copies:_beacon/main/around_other_blocks/for-0
