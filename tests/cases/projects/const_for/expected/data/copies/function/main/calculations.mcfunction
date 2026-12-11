# src/main.bcon:34  void calculations()
scoreboard players add #main:total copies.vars 10
scoreboard players set @s copies.main.cooldown 20
say 0 then 1 then 2
execute if score #main:total copies.vars matches 101.. run function copies:_beacon/main/calculations/if-0
scoreboard players add #main:total copies.vars 20
scoreboard players set @s copies.main.cooldown 40
say 1 then 2 then 3
execute if score #main:total copies.vars matches 201.. run function copies:_beacon/main/calculations/if-1
scoreboard players add #main:total copies.vars 30
scoreboard players set @s copies.main.cooldown 60
say 2 then 3 then 4
execute if score #main:total copies.vars matches 301.. run function copies:_beacon/main/calculations/if-2
