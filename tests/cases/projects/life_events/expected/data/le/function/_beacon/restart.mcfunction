# Restart: runs on load, after setup. It runs `on stop`, then `on start`, for each entity whose powers have started.
execute as @e[scores={le.main.legs-started=1}] at @s run function le:_beacon/main/legs/restart
execute as @e[scores={le.main.tail-started=1}] at @s run function le:_beacon/main/tail/restart
