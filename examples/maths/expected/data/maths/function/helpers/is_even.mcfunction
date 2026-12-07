# src/helpers.bcon:30  bool is_even(int x)
scoreboard players operation #helpers:is_even.tmp-0 maths.vars = #helpers:is_even.x maths.vars
scoreboard players operation #helpers:is_even.tmp-0 maths.vars %= #2 maths.vars
execute store success score #return maths.vars if score #helpers:is_even.tmp-0 maths.vars matches 0
