# src/main.bcon:52  void aliasing()
scoreboard players set #main:aliasing.x calc.vars 3
scoreboard players add #main:aliasing.x calc.vars 1
scoreboard players set #main:aliasing.tmp-0 calc.vars 1
scoreboard players operation #main:aliasing.tmp-0 calc.vars += #main:aliasing.x calc.vars
scoreboard players operation #main:aliasing.x calc.vars = #main:aliasing.tmp-0 calc.vars
scoreboard players operation #main:aliasing.tmp-1 calc.vars = #main:b calc.vars
scoreboard players operation #main:aliasing.tmp-1 calc.vars -= #main:aliasing.x calc.vars
scoreboard players operation #main:aliasing.x calc.vars = #main:aliasing.tmp-1 calc.vars
scoreboard players operation #main:aliasing.x calc.vars *= #-1 calc.vars
scoreboard players operation #main:aliasing.tmp-2 calc.vars = #main:aliasing.x calc.vars
scoreboard players operation #main:aliasing.tmp-2 calc.vars *= #main:aliasing.x calc.vars
scoreboard players operation #main:aliasing.x calc.vars = #main:aliasing.tmp-2 calc.vars
scoreboard players operation #main:aliasing.tmp-3 calc.vars = #main:aliasing.x calc.vars
scoreboard players add #main:aliasing.tmp-3 calc.vars 1
scoreboard players operation #main:aliasing.tmp-4 calc.vars = #main:aliasing.x calc.vars
scoreboard players remove #main:aliasing.tmp-4 calc.vars 1
scoreboard players operation #main:aliasing.tmp-3 calc.vars *= #main:aliasing.tmp-4 calc.vars
scoreboard players operation #main:aliasing.x calc.vars = #main:aliasing.tmp-3 calc.vars
scoreboard players operation #main:a calc.vars -= #main:b calc.vars
scoreboard players operation #main:aliasing.tmp-5 calc.vars = #main:b calc.vars
scoreboard players operation #main:aliasing.tmp-5 calc.vars -= #main:a calc.vars
scoreboard players operation #main:a calc.vars = #main:aliasing.tmp-5 calc.vars
scoreboard players operation #main:aliasing.tmp-6 calc.vars = #main:b calc.vars
scoreboard players operation #main:aliasing.tmp-7 calc.vars = #main:a calc.vars
scoreboard players add #main:aliasing.tmp-7 calc.vars 1
scoreboard players operation #main:aliasing.tmp-6 calc.vars *= #main:aliasing.tmp-7 calc.vars
scoreboard players operation #main:a calc.vars = #main:aliasing.tmp-6 calc.vars
