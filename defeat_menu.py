from ctypes import byref, c_int
from enum import Enum, auto

from pico2d import (
    SDL_BUTTON_LEFT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_RETURN,
    TTF_SizeUTF8, draw_rectangle, get_events,
)
from sdl2 import SDLK_KP_ENTER

from asset_manager import load_font, load_image
from bounding_box import BoundingBox
from dice_ui import DiceSlot
from lobby_map import CANVAS_HEIGHT, CANVAS_WIDTH


class DefeatAction(Enum):
    CONTINUE = auto()
    QUIT = auto()


class DefeatMenu:
    WIDTH, HEIGHT = 478, 308

    def __init__(self, stage, kills, coins):
        self.rows = (
            ('FURTHEST STAGE', f'Stage {stage}' if stage else 'Lobby'),
            ('ENEMIES DEFEATED', f'{kills:,}'),
            ('COINS COLLECTED', f'{coins:,}'),
        )
        self.center_x = CANVAS_WIDTH / 2
        self.left = self.center_x - self.WIDTH / 2
        self.bottom = (CANVAS_HEIGHT - self.HEIGHT) / 2
        self.button = BoundingBox(self.center_x - 140, self.bottom + 22, self.center_x + 140, self.bottom + 66)
        self.frame = load_image('asset/health_bar_frame.png')
        self.font = load_font(16)
        self.title_font = load_font(30)

    def handle_events(self):
        for event in get_events():
            if event.type == SDL_QUIT or (event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE):
                return DefeatAction.QUIT
            if event.type == SDL_KEYDOWN and event.key in (SDLK_RETURN, SDLK_KP_ENTER):
                return DefeatAction.CONTINUE
            if event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
                if self.button.contains(event.x, CANVAS_HEIGHT - 1 - event.y):
                    return DefeatAction.CONTINUE
        return None

    def draw(self):
        left, bottom = self.left, self.bottom
        right, top = left + self.WIDTH, bottom + self.HEIGHT
        draw_rectangle(left - 5, bottom - 6, right + 5, top + 4, 15, 11, 10, filled=True)
        draw_rectangle(left, bottom, right, top, 30, 22, 19, filled=True)
        draw_rectangle(left, bottom, right, top, 179, 126, 73)
        draw_rectangle(left + 3, bottom + 3, right - 3, top - 3, 78, 55, 38)
        DiceSlot._draw_label(self.title_font, 'DEFEATED', self.center_x, top - 42, (250, 221, 176))
        for index, (label, value) in enumerate(self.rows):
            y = top - 97 - index * 46
            draw_rectangle(left + 28, y - 17, right - 28, y + 16, 43, 32, 27, filled=True)
            self.font.draw(left + 40, y, label, (196, 173, 141))
            width = c_int()
            TTF_SizeUTF8(self.font.font, value.encode('utf-8'), byref(width), None)
            self.font.draw(right - 40 - width.value, y, value, (248, 234, 208))

        box = self.button
        center_y = (box.bottom + box.top) / 2
        self.frame.draw(self.center_x, center_y, box.right - box.left, box.top - box.bottom)
        DiceSlot._draw_label(self.font, '[ENTER] RETURN TO LOBBY', self.center_x, center_y, (249, 222, 171))
