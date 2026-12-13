# src/shapes.bcon:7  float dot(float a, float b)
scoreboard players operation #return vec.vars = #shapes:dot.a vec.vars
scoreboard players operation #shapes:dot.tmp-0 vec.vars = #return vec.vars
scoreboard players operation #shapes:dot.tmp-0 vec.vars /= #1000 vec.vars
scoreboard players operation #return vec.vars %= #1000 vec.vars
scoreboard players operation #shapes:dot.tmp-1 vec.vars = #shapes:dot.b vec.vars
scoreboard players operation #shapes:dot.tmp-1 vec.vars /= #1000 vec.vars
scoreboard players operation #shapes:dot.tmp-2 vec.vars = #shapes:dot.b vec.vars
scoreboard players operation #shapes:dot.tmp-2 vec.vars %= #1000 vec.vars
scoreboard players operation #shapes:dot.tmp-0 vec.vars *= #shapes:dot.b vec.vars
scoreboard players operation #shapes:dot.tmp-1 vec.vars *= #return vec.vars
scoreboard players operation #return vec.vars *= #shapes:dot.tmp-2 vec.vars
scoreboard players operation #return vec.vars /= #1000 vec.vars
scoreboard players operation #return vec.vars += #shapes:dot.tmp-0 vec.vars
scoreboard players operation #return vec.vars += #shapes:dot.tmp-1 vec.vars
