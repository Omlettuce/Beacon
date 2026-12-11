# src/main.bcon:79  void world()
setblock ~ ~ ~ minecraft:chest[facing=north]{Items:[]} replace
fill ~-1 ~ ~-1 ~1 ~ ~1 minecraft:air replace #minecraft:logs
particle minecraft:flame ~ ~1 ~ 0 0 0 0.01 5 force @a
particle dust{color:[1.0,0.0,0.0],scale:1} ~ ~ ~
playsound minecraft:block.note_block.pling master @a ~ ~ ~ 1 1.5 0
time set day
time set 6000
time add 1d
weather clear 10s
gamerule doDaylightCycle false
forceload add ~ ~
spreadplayers ~ ~ 1 20 under 100 true @e[type=cow]
setworldspawn 0 64 0 ~
random value 1..6
clone 0 0 0 1 1 1 5 5 5 masked move
