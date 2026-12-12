from buff_dice_menu import BuffDiceMenu
from collision import can_interact_with_well
from lobby_interaction import LobbyInteraction
from lobby_map import WELL_PROMPT_POSITION


class WellInteraction(LobbyInteraction):
    def __init__(self, player):
        super().__init__(player, BuffDiceMenu(player), can_reach=can_interact_with_well,
                         prompt='[E] Choose Buff Dice', prompt_position=WELL_PROMPT_POSITION)
