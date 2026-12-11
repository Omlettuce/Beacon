# src/main.bcon:10  void text()
say hello there, it's me
tellraw @a {"text":"Score: ","extra":[{"score":{"name":"@s","objective":"kills"}}]}
tellraw @a ["",{"text":"a b"},{"selector":"@e[type=cow, limit=1]"}]
title @a actionbar {"text":"Ready","color":"green"}
title @a times 10 70 20
me waves
