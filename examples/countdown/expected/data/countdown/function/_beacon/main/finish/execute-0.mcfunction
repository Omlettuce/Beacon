# src/main.bcon:31  as @a at @s
scoreboard players set #main:finish.i countdown.vars 0
execute if score #main:finish.i countdown.vars matches ..4 run function countdown:_beacon/main/finish/for-0
