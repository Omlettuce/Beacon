# src/main.bcon:54  void comparing()
execute store success score #main:comparing.b fl.vars if score #main:speed fl.vars matches ..2499
execute store success score #main:comparing.b fl.vars if score #main:speed fl.vars matches 2000..
execute store success score #main:comparing.b fl.vars if score #main:speed fl.vars matches ..1999
execute store success score #main:comparing.b fl.vars if score #main:speed fl.vars = #main:start fl.vars
execute store success score #main:comparing.b fl.vars unless score #main:speed fl.vars matches 1500
scoreboard players operation #main:comparing.tmp-0 fl.vars = #main:count fl.vars
scoreboard players operation #main:comparing.tmp-0 fl.vars *= #1000 fl.vars
execute store success score #main:comparing.b fl.vars if score #main:speed fl.vars < #main:comparing.tmp-0 fl.vars
scoreboard players operation #main:comparing.tmp-1 fl.vars = #main:count fl.vars
scoreboard players operation #main:comparing.tmp-1 fl.vars *= #1000 fl.vars
execute store success score #main:comparing.b fl.vars if score #main:comparing.tmp-1 fl.vars = #main:speed fl.vars
execute if score #main:speed fl.vars matches 1.. if score #main:speed fl.vars matches ..10000 run say moving
execute if score #main:rest fl.vars matches ..999 run function fl:_beacon/main/comparing/while-0
