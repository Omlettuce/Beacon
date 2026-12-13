# Setup: runs first on load. It creates the objectives and the starting values.
scoreboard objectives add vec.vars dummy
scoreboard objectives add vec.main.push.x dummy
scoreboard objectives add vec.main.push.y dummy
scoreboard objectives add vec.main.push.z dummy
scoreboard players set #-1 vec.vars -1
scoreboard players set #0 vec.vars 0
scoreboard players set #1 vec.vars 1
scoreboard players set #2 vec.vars 2
scoreboard players set #5 vec.vars 5
scoreboard players set #10 vec.vars 10
scoreboard players set #1000 vec.vars 1000
scoreboard players set #2000 vec.vars 2000
scoreboard players set #26752 vec.vars 26752
scoreboard players set #54750 vec.vars 54750
scoreboard players set #main:home.x vec.vars 500
scoreboard players set #main:home.y vec.vars 64000
scoreboard players set #main:home.z vec.vars -2250
scoreboard players set #main:speed vec.vars 2500
scoreboard players set #main:count vec.vars 3
scoreboard players add #main:velocity.x vec.vars 0
scoreboard players add #main:velocity.y vec.vars 0
scoreboard players add #main:velocity.z vec.vars 0
