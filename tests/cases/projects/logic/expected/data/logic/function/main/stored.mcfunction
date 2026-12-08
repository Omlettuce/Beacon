# src/main.bcon:12  void stored()
scoreboard players set #main:stored.r logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 run scoreboard players set #main:stored.r logic.vars 1
scoreboard players operation #main:stored.r logic.vars = #main:p logic.vars
execute if score #main:q logic.vars matches 1 run scoreboard players set #main:stored.r logic.vars 1
execute store success score #main:stored.r logic.vars if score #main:p logic.vars matches 0
scoreboard players set #main:stored.tmp-0 logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 run scoreboard players set #main:stored.tmp-0 logic.vars 1
execute store success score #main:stored.r logic.vars if score #main:stored.tmp-0 logic.vars matches 0
scoreboard players set #main:stored.r logic.vars 0
execute if score #main:p logic.vars matches 0 if score #main:q logic.vars matches 0 run scoreboard players set #main:stored.r logic.vars 1
scoreboard players set #main:stored.r logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 if score #main:n logic.vars matches 3.. run scoreboard players set #main:stored.r logic.vars 1
scoreboard players operation #main:stored.r logic.vars = #main:p logic.vars
execute if score #main:q logic.vars matches 1 run scoreboard players set #main:stored.r logic.vars 1
execute if score #main:n logic.vars matches 3.. run scoreboard players set #main:stored.r logic.vars 1
scoreboard players operation #main:stored.tmp-1 logic.vars = #main:q logic.vars
execute if score #main:n logic.vars matches 3.. run scoreboard players set #main:stored.tmp-1 logic.vars 1
scoreboard players set #main:stored.r logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:stored.tmp-1 logic.vars matches 1 run scoreboard players set #main:stored.r logic.vars 1
scoreboard players set #main:stored.r logic.vars 0
execute if score #main:p logic.vars matches 1 if score #main:q logic.vars matches 1 run scoreboard players set #main:stored.r logic.vars 1
execute if score #main:n logic.vars matches 3.. run scoreboard players set #main:stored.r logic.vars 1
execute store success score #main:stored.r logic.vars if score #main:p logic.vars matches 1
scoreboard players set #main:stored.r logic.vars 0
execute if score #main:p logic.vars matches 1 run scoreboard players set #main:stored.r logic.vars 1
scoreboard players set #main:stored.r logic.vars 0
scoreboard players operation #main:stored.r logic.vars = #main:p logic.vars
scoreboard players set #main:stored.r logic.vars 1
