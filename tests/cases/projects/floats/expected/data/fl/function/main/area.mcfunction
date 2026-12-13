# src/main.bcon:18  float area(float width, float height)
scoreboard players operation #return fl.vars = #main:area.width fl.vars
scoreboard players operation #main:area.tmp-0 fl.vars = #return fl.vars
scoreboard players operation #main:area.tmp-0 fl.vars /= #1000 fl.vars
scoreboard players operation #return fl.vars %= #1000 fl.vars
scoreboard players operation #main:area.tmp-1 fl.vars = #main:area.height fl.vars
scoreboard players operation #main:area.tmp-1 fl.vars /= #1000 fl.vars
scoreboard players operation #main:area.tmp-2 fl.vars = #main:area.height fl.vars
scoreboard players operation #main:area.tmp-2 fl.vars %= #1000 fl.vars
scoreboard players operation #main:area.tmp-0 fl.vars *= #main:area.height fl.vars
scoreboard players operation #main:area.tmp-1 fl.vars *= #return fl.vars
scoreboard players operation #return fl.vars *= #main:area.tmp-2 fl.vars
scoreboard players operation #return fl.vars /= #1000 fl.vars
scoreboard players operation #return fl.vars += #main:area.tmp-0 fl.vars
scoreboard players operation #return fl.vars += #main:area.tmp-1 fl.vars
