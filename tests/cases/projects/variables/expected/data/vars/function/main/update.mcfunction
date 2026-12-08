# src/main.bcon:9  void update()
scoreboard players set #main:update.step vars.vars 2
scoreboard players set #main:update.first vars.vars 0
scoreboard players operation #main:total vars.vars = #main:score vars.vars
scoreboard players operation #main:score vars.vars = #main:update.step vars.vars
scoreboard players operation #main:done vars.vars = #main:running vars.vars
scoreboard players operation #main:running vars.vars = #main:update.first vars.vars
scoreboard players set #main:lowest vars.vars -2147483648
