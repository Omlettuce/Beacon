# src/main.bcon:17  void numbers()
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players add #main:numbers.x calc.vars 5
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players remove #main:numbers.x calc.vars 5
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players remove #main:numbers.x calc.vars 5
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars *= #3 calc.vars
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars /= #4 calc.vars
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars %= #10 calc.vars
scoreboard players set #main:numbers.x calc.vars 5
scoreboard players operation #main:numbers.x calc.vars += #main:a calc.vars
scoreboard players set #main:numbers.x calc.vars 10
scoreboard players operation #main:numbers.x calc.vars -= #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players set #main:numbers.x calc.vars 1
scoreboard players set #main:numbers.tmp-0 calc.vars 2
scoreboard players operation #main:numbers.tmp-0 calc.vars *= #3 calc.vars
scoreboard players operation #main:numbers.x calc.vars += #main:numbers.tmp-0 calc.vars
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars += #main:b calc.vars
scoreboard players operation #main:numbers.x calc.vars *= #-1 calc.vars
scoreboard players set #main:numbers.x calc.vars 0
scoreboard players operation #main:numbers.x calc.vars -= #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars *= #-1 calc.vars
scoreboard players set #main:numbers.x calc.vars -5
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars -= #-2147483648 calc.vars
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players operation #main:numbers.x calc.vars += #-2147483648 calc.vars
scoreboard players operation #main:numbers.x calc.vars = #main:a calc.vars
scoreboard players add #main:numbers.x calc.vars 2147483647
