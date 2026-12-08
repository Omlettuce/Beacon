# src/main.bcon:25  void against_values()
execute store success score #main:against_values.r cmp.vars if score #main:a cmp.vars < #main:b cmp.vars
execute store success score #main:against_values.r cmp.vars if score #main:a cmp.vars <= #main:b cmp.vars
execute store success score #main:against_values.r cmp.vars if score #main:a cmp.vars > #main:b cmp.vars
execute store success score #main:against_values.r cmp.vars if score #main:a cmp.vars >= #main:b cmp.vars
execute store success score #main:against_values.r cmp.vars if score #main:a cmp.vars = #main:b cmp.vars
execute store success score #main:against_values.r cmp.vars unless score #main:a cmp.vars = #main:b cmp.vars
scoreboard players operation #main:against_values.tmp-0 cmp.vars = #main:a cmp.vars
scoreboard players add #main:against_values.tmp-0 cmp.vars 1
scoreboard players operation #main:against_values.tmp-1 cmp.vars = #main:b cmp.vars
scoreboard players operation #main:against_values.tmp-1 cmp.vars *= #2 cmp.vars
execute store success score #main:against_values.r cmp.vars if score #main:against_values.tmp-0 cmp.vars < #main:against_values.tmp-1 cmp.vars
execute store success score #main:against_values.r cmp.vars if score #main:flag cmp.vars = #main:against_values.r cmp.vars
execute store success score #main:against_values.r cmp.vars unless score #main:flag cmp.vars matches 1
execute store success score #main:against_values.tmp-2 cmp.vars if score #main:a cmp.vars < #main:b cmp.vars
execute store success score #main:against_values.tmp-3 cmp.vars if score #main:b cmp.vars < #main:a cmp.vars
execute store success score #main:against_values.r cmp.vars if score #main:against_values.tmp-2 cmp.vars = #main:against_values.tmp-3 cmp.vars
