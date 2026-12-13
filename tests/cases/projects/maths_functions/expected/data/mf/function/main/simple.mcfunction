# src/main.bcon:13  void simple()
scoreboard players operation #main:simple.size mf.vars = #main:speed mf.vars
execute if score #main:simple.size mf.vars matches ..-1 run scoreboard players operation #main:simple.size mf.vars *= #-1 mf.vars
scoreboard players operation #main:simple.n mf.vars = #main:count mf.vars
execute if score #main:simple.n mf.vars matches ..-1 run scoreboard players operation #main:simple.n mf.vars *= #-1 mf.vars
scoreboard players operation #main:simple.low mf.vars = #main:speed mf.vars
scoreboard players operation #main:simple.low mf.vars < #1500 mf.vars
scoreboard players operation #main:simple.most mf.vars = #main:count mf.vars
scoreboard players operation #main:simple.most mf.vars > #7 mf.vars
scoreboard players operation #main:simple.mixed mf.vars = #main:count mf.vars
scoreboard players operation #main:simple.mixed mf.vars *= #1000 mf.vars
scoreboard players operation #main:simple.mixed mf.vars > #main:speed mf.vars
scoreboard players operation #main:speed mf.vars > #0 mf.vars
scoreboard players operation #main:speed mf.vars < #10000 mf.vars
scoreboard players operation #main:count mf.vars > #-5 mf.vars
scoreboard players operation #main:count mf.vars < #main:simple.most mf.vars
scoreboard players operation #main:simple.low mf.vars < #main:target mf.vars
