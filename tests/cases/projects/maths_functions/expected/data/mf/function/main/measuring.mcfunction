# src/main.bcon:36  void measuring()
scoreboard players operation #built-in:sqrt.x mf.vars = #main:speed mf.vars
function mf:_beacon/built-in/sqrt
scoreboard players operation #main:measuring.root mf.vars = #built-in:sqrt.out mf.vars
scoreboard players operation #main:measuring.tmp-0 mf.vars = #main:pos mf.vars
scoreboard players operation #main:measuring.tmp-1 mf.vars = #main:measuring.tmp-0 mf.vars
scoreboard players operation #main:measuring.tmp-1 mf.vars /= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-0 mf.vars %= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-2 mf.vars = #main:pos mf.vars
scoreboard players operation #main:measuring.tmp-2 mf.vars /= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-3 mf.vars = #main:pos mf.vars
scoreboard players operation #main:measuring.tmp-3 mf.vars %= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-1 mf.vars *= #main:pos mf.vars
scoreboard players operation #main:measuring.tmp-2 mf.vars *= #main:measuring.tmp-0 mf.vars
scoreboard players operation #main:measuring.tmp-0 mf.vars *= #main:measuring.tmp-3 mf.vars
scoreboard players operation #main:measuring.tmp-0 mf.vars /= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-0 mf.vars += #main:measuring.tmp-1 mf.vars
scoreboard players operation #main:measuring.tmp-0 mf.vars += #main:measuring.tmp-2 mf.vars
scoreboard players operation #main:measuring.tmp-4 mf.vars = #main:target mf.vars
scoreboard players operation #main:measuring.tmp-5 mf.vars = #main:measuring.tmp-4 mf.vars
scoreboard players operation #main:measuring.tmp-5 mf.vars /= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-4 mf.vars %= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-6 mf.vars = #main:target mf.vars
scoreboard players operation #main:measuring.tmp-6 mf.vars /= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-7 mf.vars = #main:target mf.vars
scoreboard players operation #main:measuring.tmp-7 mf.vars %= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-5 mf.vars *= #main:target mf.vars
scoreboard players operation #main:measuring.tmp-6 mf.vars *= #main:measuring.tmp-4 mf.vars
scoreboard players operation #main:measuring.tmp-4 mf.vars *= #main:measuring.tmp-7 mf.vars
scoreboard players operation #main:measuring.tmp-4 mf.vars /= #1000 mf.vars
scoreboard players operation #main:measuring.tmp-4 mf.vars += #main:measuring.tmp-5 mf.vars
scoreboard players operation #main:measuring.tmp-4 mf.vars += #main:measuring.tmp-6 mf.vars
scoreboard players operation #main:measuring.tmp-0 mf.vars += #main:measuring.tmp-4 mf.vars
scoreboard players operation #built-in:sqrt.x mf.vars = #main:measuring.tmp-0 mf.vars
function mf:_beacon/built-in/sqrt
scoreboard players operation #main:measuring.far mf.vars = #built-in:sqrt.out mf.vars
scoreboard players operation #built-in:sin.x mf.vars = #main:pos mf.vars
function mf:_beacon/built-in/sin
scoreboard players operation #main:measuring.up mf.vars = #built-in:sin.out mf.vars
scoreboard players operation #main:measuring.tmp-8 mf.vars = #main:pos mf.vars
scoreboard players operation #main:measuring.tmp-8 mf.vars *= #2 mf.vars
scoreboard players operation #built-in:cos.x mf.vars = #main:measuring.tmp-8 mf.vars
function mf:_beacon/built-in/cos
scoreboard players operation #main:measuring.along mf.vars = #built-in:cos.out mf.vars
scoreboard players operation #built-in:atan2.y mf.vars = #main:measuring.up mf.vars
scoreboard players operation #built-in:atan2.x mf.vars = #main:measuring.along mf.vars
function mf:_beacon/built-in/atan2
scoreboard players operation #main:measuring.angle mf.vars = #built-in:atan2.out mf.vars
scoreboard players operation #main:measuring.tmp-9 mf.vars = #main:pos mf.vars
function mf:main/next
scoreboard players operation #built-in:atan2.y mf.vars = #main:measuring.tmp-9 mf.vars
scoreboard players operation #built-in:atan2.x mf.vars = #return mf.vars
function mf:_beacon/built-in/atan2
scoreboard players operation #main:measuring.turned mf.vars = #built-in:atan2.out mf.vars
scoreboard players operation #built-in:sqrt.x mf.vars = #main:target mf.vars
function mf:_beacon/built-in/sqrt
scoreboard players operation #main:measuring.tmp-10 mf.vars = #built-in:sqrt.out mf.vars
scoreboard players operation #built-in:sqrt.x mf.vars = #main:measuring.tmp-10 mf.vars
function mf:_beacon/built-in/sqrt
scoreboard players operation #main:measuring.deep mf.vars = #built-in:sqrt.out mf.vars
