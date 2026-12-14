# src/main.bcon:25  the test in a `when`: count > 0 && @s.glow
execute if score #main:count ec.vars matches 1.. if score @s ec.main.glow matches 1 run return 1
return 0
