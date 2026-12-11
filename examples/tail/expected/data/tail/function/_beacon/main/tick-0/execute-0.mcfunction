# src/main.bcon:35  as @a[tag=${shape.OWNER},limit=1] at @s rotated ~ 0
execute store success score #main:tick-0.if-0 tail.vars if predicate tail:main/sneaking
execute if score #main:tick-0.if-0 tail.vars matches 1 run tp @e[tag=tail_0,limit=1] ^ ^0.5 ^-0.4 ~ ~
execute if score #main:tick-0.if-0 tail.vars matches 0 run tp @e[tag=tail_0,limit=1] ^ ^0.8 ^-0.4 ~ ~
