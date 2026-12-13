# Tracking: runs first every tick. It reads the per-entity values that track data.
execute as @a store result score @s tracked.main.hp run data get entity @s Health 1000
execute as @a store result score @s tracked.main.stacks run data get entity @s Inventory
execute as @e[type=pig] store result score @s tracked.main.ground run data get entity @s OnGround
execute as @e[type=arrow] store result score @s tracked.main.speed.x run data get entity @s Motion[0] 1000
execute as @e[type=arrow] store result score @s tracked.main.speed.y run data get entity @s Motion[1] 1000
execute as @e[type=arrow] store result score @s tracked.main.speed.z run data get entity @s Motion[2] 1000
execute as @a store result score @s tracked.main.first_count run data get entity @s Inventory[{Slot: 0b}].count
execute as @e[type=zombie] store result score @s tracked.mobs.zombie.fire run data get entity @s Fire
