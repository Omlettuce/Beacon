# src/main.bcon:45  void joined()
execute if entity @s[tag=a] if predicate demo:is_sneaking run say both
execute store success score #main:joined.tmp-0 demo.vars if entity @s[tag=a]
execute if predicate demo:is_sneaking run scoreboard players set #main:joined.tmp-0 demo.vars 1
execute if score #main:joined.tmp-0 demo.vars matches 1 run say either
execute if entity @e[type=zombie,distance=..5] unless score @s demo.main.cooldown matches ..-1 unless score @s demo.main.cooldown matches 1.. if score #main:n demo.vars matches 3.. run say fight
execute unless entity @s[tag=a] if score #main:n demo.vars matches ..0 run say neither
scoreboard players set #main:joined.tmp-1 demo.vars 0
execute if entity @s[tag=a] if score #main:n demo.vars matches 1.. run scoreboard players set #main:joined.tmp-1 demo.vars 1
execute if score #main:joined.tmp-1 demo.vars matches 0 run say not both
