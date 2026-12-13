# src/main.bcon:26  void values()
scoreboard players set #main:values.a fl.vars 250
scoreboard players set #main:values.b fl.vars -1
scoreboard players set #main:values.c fl.vars 3000
scoreboard players set #main:values.d fl.vars 300
scoreboard players set #main:values.e fl.vars 1250
scoreboard players set #main:values.f fl.vars 12
scoreboard players set #main:values.g fl.vars 1
scoreboard players operation #main:values.a fl.vars = #main:values.b fl.vars
scoreboard players operation #main:values.a fl.vars = #main:count fl.vars
scoreboard players operation #main:values.a fl.vars *= #1000 fl.vars
scoreboard players set #main:values.a fl.vars 0
scoreboard players operation #main:values.a fl.vars -= #main:values.b fl.vars
scoreboard players operation #main:values.a fl.vars += #main:values.b fl.vars
scoreboard players operation #main:values.a fl.vars *= #-1 fl.vars
