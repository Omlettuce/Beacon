# src/main.bcon:5  void look()
scoreboard players set #main:look.steps raycast.vars 0
scoreboard players set #main:look.hit raycast.vars 0
execute anchored eyes positioned ^ ^ ^ if score #main:look.steps raycast.vars matches ..99 if score #main:look.hit raycast.vars matches 0 run function raycast:_beacon/main/look/while-0
scoreboard players operation #main:look.if-1 raycast.vars = #main:look.hit raycast.vars
execute if score #main:look.if-1 raycast.vars matches 1 run function raycast:_beacon/main/look/if-1
execute if score #main:look.if-1 raycast.vars matches 0 run tellraw @s "Nothing within ten blocks"
