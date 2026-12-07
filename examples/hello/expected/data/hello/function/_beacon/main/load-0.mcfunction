# src/main.bcon:7  on load
scoreboard objectives add hello_ticks dummy
scoreboard players set #ticks hello_ticks 0
tellraw @a {"text":"Hello from Beacon","color":"gold"}
