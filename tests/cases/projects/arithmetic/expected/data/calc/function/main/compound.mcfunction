# src/main.bcon:36  void compound()
scoreboard players set #main:compound.x calc.vars 10
scoreboard players add #main:compound.x calc.vars 1
scoreboard players remove #main:compound.x calc.vars 1
scoreboard players operation #main:compound.x calc.vars *= #2 calc.vars
scoreboard players operation #main:compound.x calc.vars /= #3 calc.vars
scoreboard players operation #main:compound.x calc.vars %= #4 calc.vars
scoreboard players operation #main:compound.x calc.vars += #main:a calc.vars
scoreboard players operation #main:compound.tmp-0 calc.vars = #main:a calc.vars
scoreboard players operation #main:compound.tmp-0 calc.vars *= #main:b calc.vars
scoreboard players operation #main:compound.x calc.vars -= #main:compound.tmp-0 calc.vars
scoreboard players operation #main:compound.x calc.vars *= #main:compound.x calc.vars
scoreboard players operation #main:compound.x calc.vars -= #-2147483648 calc.vars
scoreboard players add #main:a calc.vars 1
scoreboard players operation #main:b calc.vars -= #main:compound.x calc.vars
