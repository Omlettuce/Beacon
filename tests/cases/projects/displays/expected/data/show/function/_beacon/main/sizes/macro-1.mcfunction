# src/main.bcon:18  the `data` command for `@e[tag=part].scale = grown * wave`
$execute as @e[tag=part] run data merge entity @s {transformation:{scale:[$(v0)f,$(v1)f,$(v2)f]},start_interpolation:0}
