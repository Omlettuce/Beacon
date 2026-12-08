# src/main.bcon:54  as @a
execute if score #main:stop_at_the_first.return demo.vars matches 1 run return 0
execute if entity @s[tag=stop] run return run scoreboard players set #main:stop_at_the_first.return demo.vars 1
say still going
