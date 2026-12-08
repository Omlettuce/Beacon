# src/main.bcon:32  on load
scoreboard players set #main:load-0.started vars.vars 1
scoreboard players operation #main:total vars.vars = #main:load-0.started vars.vars
