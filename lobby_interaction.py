from pico2d import SDL_KEYDOWN, SDLK_e

from asset_manager import load_font, load_image
from dice_ui import DiceSlot
from lobby_map import CANVAS_HEIGHT


class LobbyInteraction:
    def __init__(self, player, menu, *, can_reach, prompt, prompt_position):
        self.player = player
        self.font = load_font(14)
        self.hint_frame = load_image('asset/health_bar_frame.png')
        self.menu = menu
        self.can_reach = can_reach
        self.prompt = prompt
        self.prompt_position = prompt_position

    def can_interact(self):
        return self.player.state in ('IDLE', 'RUN') and self.can_reach(
            self.player.x, self.player.y - self.player.FOOT_OFFSET_Y,
        )

    def handle_event(self, event):
        if self.menu.is_open:
            handled = self.menu.handle_event(event)
            if not self.menu.is_open:
                self.player.reset_inputs()
            return handled
        if event.type == SDL_KEYDOWN and event.key == SDLK_e and self.can_interact():
            self.player.reset_inputs()
            self.menu.open()
            return True
        return False

    def draw(self):
        if self.menu.is_open:
            self.menu.draw()
            return
        if not self.can_interact():
            return
        x, image_y = self.prompt_position
        y = CANVAS_HEIGHT - image_y
        self.hint_frame.draw(x, y, 246, 32)
        DiceSlot._draw_label(self.font, self.prompt, x, y, (248, 237, 211))
