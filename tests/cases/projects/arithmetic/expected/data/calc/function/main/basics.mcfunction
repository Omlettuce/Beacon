# src/main.bcon:7  void basics()
scoreboard players operation #main:basics.sum calc.vars = #main:a calc.vars
scoreboard players operation #main:basics.sum calc.vars += #main:b calc.vars
scoreboard players operation #main:basics.difference calc.vars = #main:a calc.vars
scoreboard players operation #main:basics.difference calc.vars -= #main:b calc.vars
scoreboard players operation #main:basics.product calc.vars = #main:a calc.vars
scoreboard players operation #main:basics.product calc.vars *= #main:b calc.vars
scoreboard players operation #main:basics.quotient calc.vars = #main:a calc.vars
scoreboard players operation #main:basics.quotient calc.vars /= #main:b calc.vars
scoreboard players operation #main:basics.rest calc.vars = #main:a calc.vars
scoreboard players operation #main:basics.rest calc.vars %= #main:b calc.vars
scoreboard players set #main:basics.negative calc.vars 0
scoreboard players operation #main:basics.negative calc.vars -= #main:a calc.vars
scoreboard players operation #main:basics.mixed calc.vars = #main:a calc.vars
scoreboard players operation #main:basics.tmp-0 calc.vars = #main:b calc.vars
scoreboard players operation #main:basics.tmp-0 calc.vars *= #2 calc.vars
scoreboard players operation #main:basics.mixed calc.vars += #main:basics.tmp-0 calc.vars
scoreboard players operation #main:basics.tmp-1 calc.vars = #main:a calc.vars
scoreboard players remove #main:basics.tmp-1 calc.vars 1
scoreboard players operation #main:basics.tmp-1 calc.vars /= #main:b calc.vars
scoreboard players operation #main:basics.mixed calc.vars -= #main:basics.tmp-1 calc.vars
