# src/main.bcon:26  as @a
scoreboard players set #main:each.tmp-0 older.vars 0
scoreboard players operation #main:each.tmp-0 older.vars = @s older.main.lives
tellraw @s {"text":"","extra":["Lives: ",{"score":{"name":"#main:each.tmp-0","objective":"older.vars"}}]}
