# src/main.bcon:12  the code after `origins add_velocity`
resource change @s al:main/mana -5
execute if score #main:leap/on-key_primary.before al.vars matches 51.. run tellraw @s "plenty left"
