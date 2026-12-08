# src/main.bcon:28  void else_if()
execute store success score #main:else_if.if-0 branch.vars if score #main:n branch.vars matches 61..
execute if score #main:else_if.if-0 branch.vars matches 1 run say high
execute if score #main:else_if.if-0 branch.vars matches 0 run function branch:_beacon/main/else_if/else-0
