# src/main.bcon:28  if (@s.mana >= 10 && @s.flying)
resource change @s rt:main/mana -10
resource change @s rt:main/mana 3
resource set @s rt:main/mana 100
resource operation @s rt:main/mana -= @s rt.main.cost
resource operation @s rt:main/mana *= #2 rt.vars
scoreboard players operation #main:cast.tmp-1 rt.vars = @s rt.main.cost
scoreboard players add #main:cast.tmp-1 rt.vars 1
resource operation @s rt:main/mana /= #main:cast.tmp-1 rt.vars
execute store result score #main:cast.tmp-2 rt.vars run resource get @s rt:main/mana
scoreboard players add #main:cast.tmp-2 rt.vars 1
execute as @a run resource operation @s rt:main/mana = #main:cast.tmp-2 rt.vars
execute as @a run resource change @s rt:main/charge -1
scoreboard players set @s rt.main.flying 0
