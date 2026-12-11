# src/main.bcon:65  void storage()
data merge entity @s {NoAI:1b, Silent: 1b}
data modify storage rawcmd:data path set value [I;1,2,3]
data modify storage rawcmd:data path set value "text with spaces"
data modify storage rawcmd:data list append value {a:1}
data get entity @s Inventory[{Slot:0b}].id
function rawcmd:main/text
function #rawcmd:group
function rawcmd:main/text {amount:5}
schedule function rawcmd:main/text 5s append
item replace entity @s armor.head with minecraft:carved_pumpkin
loot give @s loot {pools:[{rolls:1,entries:[{type:"minecraft:item",name:"minecraft:stick"}]}]}
