# Part of Beacon: `float atan2(float y, float x)`. It reads #built-in:atan2.y and #built-in:atan2.x and leaves its answer in #built-in:atan2.out.
scoreboard players operation #built-in:atan2.larger mf.vars = #built-in:atan2.x mf.vars
execute if score #built-in:atan2.larger mf.vars matches ..-1 run scoreboard players operation #built-in:atan2.larger mf.vars *= #-1 mf.vars
scoreboard players operation #built-in:atan2.smaller mf.vars = #built-in:atan2.y mf.vars
execute if score #built-in:atan2.smaller mf.vars matches ..-1 run scoreboard players operation #built-in:atan2.smaller mf.vars *= #-1 mf.vars
execute store success score #built-in:atan2.swapped mf.vars if score #built-in:atan2.smaller mf.vars > #built-in:atan2.larger mf.vars
execute if score #built-in:atan2.swapped mf.vars matches 1 run scoreboard players operation #built-in:atan2.smaller mf.vars >< #built-in:atan2.larger mf.vars
execute if score #built-in:atan2.larger mf.vars matches 0 run return run scoreboard players set #built-in:atan2.out mf.vars 0
scoreboard players operation #built-in:atan2.out mf.vars = #built-in:atan2.larger mf.vars
scoreboard players operation #built-in:atan2.out mf.vars /= #65536 mf.vars
scoreboard players add #built-in:atan2.out mf.vars 1
scoreboard players operation #built-in:atan2.larger mf.vars /= #built-in:atan2.out mf.vars
scoreboard players operation #built-in:atan2.smaller mf.vars /= #built-in:atan2.out mf.vars
scoreboard players operation #built-in:atan2.smaller mf.vars *= #32768 mf.vars
scoreboard players operation #built-in:atan2.smaller mf.vars /= #built-in:atan2.larger mf.vars
scoreboard players operation #built-in:atan2.larger mf.vars = #built-in:atan2.smaller mf.vars
scoreboard players operation #built-in:atan2.larger mf.vars *= #built-in:atan2.smaller mf.vars
scoreboard players operation #built-in:atan2.larger mf.vars /= #-90000 mf.vars
scoreboard players operation #built-in:atan2.out mf.vars = #built-in:atan2.larger mf.vars
scoreboard players add #built-in:atan2.out mf.vars 49480
scoreboard players operation #built-in:atan2.out mf.vars *= #built-in:atan2.larger mf.vars
scoreboard players operation #built-in:atan2.out mf.vars /= #8192 mf.vars
scoreboard players add #built-in:atan2.out mf.vars 153952
scoreboard players operation #built-in:atan2.out mf.vars *= #built-in:atan2.larger mf.vars
scoreboard players operation #built-in:atan2.out mf.vars /= #32768 mf.vars
scoreboard players add #built-in:atan2.out mf.vars 103146
scoreboard players operation #built-in:atan2.out mf.vars *= #built-in:atan2.larger mf.vars
scoreboard players operation #built-in:atan2.out mf.vars /= #65536 mf.vars
scoreboard players add #built-in:atan2.out mf.vars 56874
scoreboard players operation #built-in:atan2.out mf.vars *= #built-in:atan2.smaller mf.vars
scoreboard players add #built-in:atan2.out mf.vars 16265
scoreboard players operation #built-in:atan2.out mf.vars /= #32531 mf.vars
execute if score #built-in:atan2.swapped mf.vars matches 1 run scoreboard players operation #built-in:atan2.out mf.vars *= #-1 mf.vars
execute if score #built-in:atan2.swapped mf.vars matches 1 run scoreboard players add #built-in:atan2.out mf.vars 90000
execute if score #built-in:atan2.x mf.vars matches ..-1 run scoreboard players operation #built-in:atan2.out mf.vars *= #-1 mf.vars
execute if score #built-in:atan2.x mf.vars matches ..-1 run scoreboard players add #built-in:atan2.out mf.vars 180000
execute if score #built-in:atan2.y mf.vars matches ..-1 run scoreboard players operation #built-in:atan2.out mf.vars *= #-1 mf.vars
