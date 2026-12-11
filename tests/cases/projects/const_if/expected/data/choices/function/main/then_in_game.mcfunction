# src/main.bcon:34  void then_in_game()
execute store success score #main:then_in_game.if-0 choices.vars if score #main:counter choices.vars matches 11..
execute if score #main:then_in_game.if-0 choices.vars matches 1 run say a low level and a high counter
execute if score #main:then_in_game.if-0 choices.vars matches 0 run say a low level and a low counter
execute store success score #main:then_in_game.if-1 choices.vars if score #main:counter choices.vars matches 101..
execute if score #main:then_in_game.if-1 choices.vars matches 1 run say very high
execute if score #main:then_in_game.if-1 choices.vars matches 0 run say not very high
