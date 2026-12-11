# src/main.bcon:19  void scores()
scoreboard players set #fake rawcmd.vars 5
scoreboard players set $temp rawcmd.vars -5
scoreboard players operation #x rawcmd.vars >< #y rawcmd.vars
scoreboard players reset * rawcmd.vars
scoreboard objectives add deaths deathCount "Deaths so far"
scoreboard objectives setdisplay sidebar.team.red deaths
