# src/main.bcon:40  void conditions()
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 run say and
scoreboard players operation #main:conditions.tmp-0 logic.vars = #main:p logic.vars
execute if score #main:q logic.vars matches 1 run scoreboard players set #main:conditions.tmp-0 logic.vars 1
execute if score #main:conditions.tmp-0 logic.vars matches 1 run say or
execute if score #main:p logic.vars matches 0 run say not
execute if score #main:p logic.vars matches 0 if score #main:q logic.vars matches 0 run say neither
scoreboard players set #main:conditions.tmp-1 logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 run scoreboard players set #main:conditions.tmp-1 logic.vars 1
execute if score #main:conditions.tmp-1 logic.vars matches 0 run say not both
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 0 if score #main:n logic.vars matches 3.. run say three
scoreboard players set #main:conditions.if-6 logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 run scoreboard players set #main:conditions.if-6 logic.vars 1
execute if score #main:conditions.if-6 logic.vars matches 1 run say yes
execute if score #main:conditions.if-6 logic.vars matches 0 run say no
execute if score #main:p logic.vars matches 1 if score #main:n logic.vars matches ..9 run function logic:_beacon/main/conditions/while-0
