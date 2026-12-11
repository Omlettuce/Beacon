# src/main.bcon:45  void entities()
tp @s @p
tp 0 64 0
tp @s 0.5 64 -0.5 90 0
tp @e[type=cow] ~ ~1 ~ facing entity @p eyes
teleport @s ^ ^ ^5
kill
kill @e[type=item]
give @s minecraft:diamond_sword[minecraft:enchantments={levels:{"minecraft:sharpness":5}}] 1
effect give @s minecraft:speed 10 1 true
effect give @s speed infinite 255
summon minecraft:armor_stand ~ ~ ~ {Invisible:1b,Tags:["tail","seg_0"],Pose:{Head:[0f,90f,0f]}}
summon zombie
gamemode creative @a
gamemode creative @e[type=player]
damage @s 5 minecraft:magic by @p
ride @s mount @e[type=pig,limit=1,sort=nearest]
attribute @s minecraft:generic.max_health base set 40
