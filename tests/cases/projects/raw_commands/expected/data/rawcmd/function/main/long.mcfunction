# src/main.bcon:98  void long()
summon minecraft:block_display ~ ~1 ~ {block_state:{Name:"minecraft:stone"},Tags:["tail"]}
execute as @e[tag=tail] at @s run tp @s ~ ~0.1 ~
