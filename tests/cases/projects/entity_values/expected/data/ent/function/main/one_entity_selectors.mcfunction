# src/main.bcon:41  void one_entity_selectors()
scoreboard players operation @p ent.main.cooldown = @s ent.main.cooldown
scoreboard players operation #main:one_entity_selectors.tmp-0 ent.vars = @r ent.main.cooldown
scoreboard players operation #main:one_entity_selectors.tmp-0 ent.vars += @n ent.main.cooldown
scoreboard players operation @e[type=pig,limit=1] ent.main.cooldown = #main:one_entity_selectors.tmp-0 ent.vars
scoreboard players operation #main:one_entity_selectors.nearest ent.vars = @a[limit=1,sort=nearest] ent.main.deaths
