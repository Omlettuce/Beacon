# src/main.bcon:29  void reads_itself()
scoreboard players set #main:reads_itself.r logic.vars 1
scoreboard players set #main:reads_itself.tmp-0 logic.vars 0
execute if score #main:reads_itself.r logic.vars matches 1 if score #main:p logic.vars matches 1 run scoreboard players set #main:reads_itself.tmp-0 logic.vars 1
scoreboard players operation #main:reads_itself.r logic.vars = #main:reads_itself.tmp-0 logic.vars
scoreboard players set #main:reads_itself.tmp-1 logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:reads_itself.r logic.vars matches 1 run scoreboard players set #main:reads_itself.tmp-1 logic.vars 1
scoreboard players operation #main:reads_itself.r logic.vars = #main:reads_itself.tmp-1 logic.vars
execute if score #main:p logic.vars matches 1 run scoreboard players set #main:reads_itself.r logic.vars 1
scoreboard players operation #main:reads_itself.tmp-2 logic.vars = #main:p logic.vars
execute if score #main:reads_itself.r logic.vars matches 1 run scoreboard players set #main:reads_itself.tmp-2 logic.vars 1
scoreboard players operation #main:reads_itself.r logic.vars = #main:reads_itself.tmp-2 logic.vars
execute store success score #main:reads_itself.r logic.vars if score #main:reads_itself.r logic.vars matches 0
scoreboard players set #main:reads_itself.tmp-3 logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 run scoreboard players set #main:reads_itself.tmp-3 logic.vars 1
scoreboard players operation #main:p logic.vars = #main:reads_itself.tmp-3 logic.vars
scoreboard players operation #main:reads_itself.tmp-4 logic.vars = #main:q logic.vars
execute if score #main:p logic.vars matches 1 run scoreboard players set #main:reads_itself.tmp-4 logic.vars 1
scoreboard players operation #main:p logic.vars = #main:reads_itself.tmp-4 logic.vars
