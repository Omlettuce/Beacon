# src/main.bcon:21  the `data` command for `@e[tag=part_${number}].scale.x = 0.5`
$execute as @e[tag=part_$(v0)] run data modify entity @s start_interpolation set value 0
