# src/main.bcon:19  as @a
execute store result score #main:tick-0.tmp-0 mt.vars run power has @s mt:main/smoke
execute if score #main:tick-0.tmp-0 mt.vars matches 1.. run particle minecraft:smoke ~ ~1 ~ 0.2 0.2 0.2 0 2
execute store result score #main:tick-0.tmp-1 mt.vars run power has @s mt:main/smoke_eyes
execute store result score #main:tick-0.tmp-2 mt.vars run origin has @s origins:origin mt:main/fox
execute unless score #main:tick-0.tmp-1 mt.vars matches 1.. if score #main:tick-0.tmp-2 mt.vars matches 1.. run tellraw @s "A fox that cannot see in the dark"
execute store result score #main:tick-0.tmp-4 mt.vars run origin has @s mt:main/extra mt:main/fox
execute store success score #main:tick-0.tmp-3 mt.vars if score #main:tick-0.tmp-4 mt.vars matches 1..
execute store result score #main:tick-0.tmp-5 mt.vars run power has @s origins:no_shield
execute if score #main:tick-0.tmp-5 mt.vars matches 1.. run scoreboard players set #main:tick-0.tmp-3 mt.vars 1
execute if score #main:tick-0.tmp-3 mt.vars matches 1 run say second
