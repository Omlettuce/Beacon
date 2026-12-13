# src/shapes.bcon:3  vec3 side(vec3 v)
scoreboard players operation #return.x vec.vars = #shapes:side.v.y vec.vars
scoreboard players operation #return.x vec.vars *= #1 vec.vars
scoreboard players operation #shapes:side.tmp-0 vec.vars = #shapes:side.v.z vec.vars
scoreboard players operation #shapes:side.tmp-0 vec.vars *= #0 vec.vars
scoreboard players operation #return.x vec.vars -= #shapes:side.tmp-0 vec.vars
scoreboard players operation #return.y vec.vars = #shapes:side.v.z vec.vars
scoreboard players operation #return.y vec.vars *= #0 vec.vars
scoreboard players operation #shapes:side.tmp-1 vec.vars = #shapes:side.v.x vec.vars
scoreboard players operation #shapes:side.tmp-1 vec.vars *= #1 vec.vars
scoreboard players operation #return.y vec.vars -= #shapes:side.tmp-1 vec.vars
scoreboard players operation #return.z vec.vars = #shapes:side.v.x vec.vars
scoreboard players operation #return.z vec.vars *= #0 vec.vars
scoreboard players operation #shapes:side.tmp-2 vec.vars = #shapes:side.v.y vec.vars
scoreboard players operation #shapes:side.tmp-2 vec.vars *= #0 vec.vars
scoreboard players operation #return.z vec.vars -= #shapes:side.tmp-2 vec.vars
