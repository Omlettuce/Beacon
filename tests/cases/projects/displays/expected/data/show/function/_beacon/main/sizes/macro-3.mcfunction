# src/main.bcon:21  the `data` command for `@e[tag=part_${number}].scale.x = 0.5`
$execute as @e[tag=part_$(v0)] run data modify entity @s transformation.scale[0] set value 0.5f
