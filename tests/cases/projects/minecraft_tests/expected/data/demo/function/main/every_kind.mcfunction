# src/main.bcon:23  void every_kind()
execute if block ~ ~ ~ minecraft:stone run say block
execute if blocks ~ ~ ~ ~1 ~1 ~1 ~ ~5 ~ all run say blocks
execute if biome ~ ~ ~ minecraft:plains run say biome
execute if dimension minecraft:overworld run say dimension
execute if loaded ~ ~ ~ run say loaded
execute if items entity @s weapon.mainhand minecraft:stick run say items
