# src/main.bcon:65  void changes_its_condition()
execute store success score #main:changes_its_condition.if-0 branch.vars if score #main:n branch.vars matches 0
execute if score #main:changes_its_condition.if-0 branch.vars matches 1 run scoreboard players set #main:n branch.vars 1
execute if score #main:changes_its_condition.if-0 branch.vars matches 0 run scoreboard players set #main:n branch.vars 0
