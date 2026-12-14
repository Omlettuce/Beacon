# src/main.bcon:17  void report()
tellraw @a ["Kills: ",{"score":{"name":"#main:kills","objective":"older.vars"}}]
title @a actionbar {"text":"","color":"red","extra":[{"score":{"name":"#main:kills","objective":"older.vars"}}," kills",{"text":"!"}]}
bossbar set older:kills name ["Ready: ",{"text":"","bold":true,"extra":[{"score":{"name":"#main:ready","objective":"older.vars"}}]}]
scoreboard players operation #main:report.tmp-0 older.vars = #main:kills older.vars
scoreboard players add #main:report.tmp-0 older.vars 10
tellraw @a {"translate":"%s of %s","with":[{"score":{"name":"#main:kills","objective":"older.vars"}},{"score":{"name":"#main:report.tmp-0","objective":"older.vars"}}]}
