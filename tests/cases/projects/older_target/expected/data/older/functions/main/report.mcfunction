# src/main.bcon:34  int report()
execute store success score #main:report.tmp-0 older.vars if score #main:count older.vars matches 3..
execute if score #main:report.tmp-0 older.vars matches 1 run function older:_beacon/main/report/if-0
execute if score #main:report.tmp-0 older.vars matches 1 run return 0
scoreboard players set #return older.vars 0
