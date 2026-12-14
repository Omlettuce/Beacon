# src/main.bcon:18  the test in a `when`: (@s.cooldown == 0 && entity @s[tag=ready])
execute unless score @s ec.main.cooldown matches ..-1 unless score @s ec.main.cooldown matches 1.. if entity @s[tag=ready] run return 1
return 0
