# src/main.bcon:27  void cast()
execute store result score #main:cast.tmp-0 rt.vars run resource get @s rt:main/mana
execute if score #main:cast.tmp-0 rt.vars matches 10.. if score @s rt.main.flying matches 1 run function rt:_beacon/main/cast/if-0
