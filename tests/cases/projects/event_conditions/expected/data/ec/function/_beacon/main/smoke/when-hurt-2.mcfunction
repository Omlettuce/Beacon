# src/main.bcon:25  the test in a `when`: !(count == 2)
execute unless score #main:count ec.vars matches 2 run return 1
return 0
