# src/main.bcon:7  void against_numbers()
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches ..4
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches ..5
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches 6..
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches 5..
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches 5
execute store success score #main:against_numbers.r cmp.vars unless score #main:a cmp.vars matches 5
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches 6..
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches ..5
execute store success score #main:against_numbers.r cmp.vars if score #main:a cmp.vars matches 5
scoreboard players set #main:against_numbers.r cmp.vars 0
scoreboard players set #main:against_numbers.r cmp.vars 1
scoreboard players set #main:against_numbers.r cmp.vars 0
scoreboard players set #main:against_numbers.r cmp.vars 1
scoreboard players set #main:against_numbers.r cmp.vars 1
scoreboard players set #main:against_numbers.r cmp.vars 0
