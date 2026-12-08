# src/main.bcon:31  else
execute store success score #main:else_if.if-1 branch.vars if score #main:n branch.vars matches 1..
execute if score #main:else_if.if-1 branch.vars matches 1 run say low
execute if score #main:else_if.if-1 branch.vars matches 0 run say none
