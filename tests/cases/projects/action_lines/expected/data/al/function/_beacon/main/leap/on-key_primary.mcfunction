# src/main.bcon:8  on key primary cooldown 40 when (@s.mana >= 5)
execute store result score #main:leap/on-key_primary.before al.vars run resource get @s al:main/mana
particle minecraft:cloud ~ ~ ~ 0.3 0.1 0.3 0 10
