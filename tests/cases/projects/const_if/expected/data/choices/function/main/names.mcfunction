# src/main.bcon:62  void names()
scoreboard players operation #main:names.bonus choices.vars = #main:counter choices.vars
scoreboard players operation #main:names.bonus choices.vars *= #2 choices.vars
scoreboard players operation #main:names.tmp-0 choices.vars = #main:names.bonus choices.vars
scoreboard players add #main:names.tmp-0 choices.vars 1
scoreboard players operation #main:counter choices.vars += #main:names.tmp-0 choices.vars
scoreboard players set #main:names.bonus choices.vars 1
scoreboard players operation #main:counter choices.vars += #main:names.bonus choices.vars
