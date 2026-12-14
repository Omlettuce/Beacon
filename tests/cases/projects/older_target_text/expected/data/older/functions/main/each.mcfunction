# src/main.bcon:25  void each()
execute as @a run function older:_beacon/main/each/execute-0
function older:main/bonus
execute as @a run tellraw @s ["Bonus: ",{"score":{"name":"#return","objective":"older.vars"}},", kills: ",{"score":{"name":"#main:kills","objective":"older.vars"}}]
