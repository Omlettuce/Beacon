# src/main.bcon:38  void as_conditions()
execute if score #main:a cmp.vars matches ..4 run say less
execute unless score #main:a cmp.vars = #main:b cmp.vars run say different
execute if score #main:a cmp.vars >= #main:b cmp.vars run say not less
execute unless score #main:a cmp.vars matches 5 run say not five
execute store success score #main:as_conditions.if-4 cmp.vars if score #main:a cmp.vars = #main:b cmp.vars
execute if score #main:as_conditions.if-4 cmp.vars matches 1 run say same
execute if score #main:as_conditions.if-4 cmp.vars matches 0 run say other
