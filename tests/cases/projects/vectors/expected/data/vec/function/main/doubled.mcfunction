# src/main.bcon:17  vec3 doubled(vec3 v)
scoreboard players operation #return.x vec.vars = #main:doubled.v.x vec.vars
scoreboard players operation #return.x vec.vars *= #2 vec.vars
scoreboard players operation #return.y vec.vars = #main:doubled.v.y vec.vars
scoreboard players operation #return.y vec.vars *= #2 vec.vars
scoreboard players operation #return.z vec.vars = #main:doubled.v.z vec.vars
scoreboard players operation #return.z vec.vars *= #2 vec.vars
