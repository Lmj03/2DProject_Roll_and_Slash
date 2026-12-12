from enum import Enum, auto

from pico2d import (
    SDL_BUTTON_LEFT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_QUIT,
    SDLK_DOWN, SDLK_ESCAPE, SDLK_RETURN, SDLK_UP, draw_rectangle, get_events,
)
from sdl2 import SDLK_KP_ENTER

from asset_manager import load_font, load_image
from bounding_box import BoundingBox
from dice_ui import DiceSlot
from lobby_map import CANVAS_HEIGHT, CANVAS_WIDTH
from result_backdrop import ResultBackdrop


class PauseAction(Enum):
    RESUME = auto()
    LOBBY = auto()
    MAIN_MENU = auto()
    QUIT = auto()


class PauseMenu:
    OPTIONS = ((PauseAction.RESUME, 'Resume'), (PauseAction.LOBBY, 'Lobby'), (PauseAction.MAIN_MENU, 'Main Menu'))
    WIDTH, HEIGHT = 320, 300

    def __init__(self):
        self.x, self.y = CANVAS_WIDTH / 2, CANVAS_HEIGHT / 2
        self.focus = 0
        self.buttons = tuple(
            BoundingBox(self.x - 116, self.y + offset - 23, self.x + 116, self.y + offset + 23)
            for offset in (55, -14, -83)
        )
        self.backdrop = ResultBackdrop()
        self.frame = load_image('asset/health_bar_frame.png')
        self.title_font = load_font(27)
        self.font = load_font(23)

    def close(self):
        self.backdrop.close()

    def handle_events(self):
        events = get_events()
        if any(event.type == SDL_QUIT for event in events):
            return PauseAction.QUIT
        for event in events:
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    return PauseAction.RESUME
                if event.key in (SDLK_RETURN, SDLK_KP_ENTER):
                    return self.OPTIONS[self.focus][0]
                if event.key in (SDLK_UP, SDLK_DOWN):
                    step = 1 if event.key == SDLK_DOWN else -1
                    self.focus = (self.focus + step) % len(self.OPTIONS)
            elif event.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN):
                y = CANVAS_HEIGHT - 1 - event.y
                for index, box in enumerate(self.buttons):
                    if box.contains(event.x, y):
                        self.focus = index
                        if event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
                            return self.OPTIONS[index][0]
                        break
        return None

    def draw(self, draw_scene):
        self.backdrop.draw(draw_scene)
        left, right = self.x - self.WIDTH / 2, self.x + self.WIDTH / 2
        bottom, top = self.y - self.HEIGHT / 2, self.y + self.HEIGHT / 2
        draw_rectangle(left, bottom, right, top, 24, 19, 17, filled=True)
        draw_rectangle(left, bottom, right, top, 172, 125, 68)
        draw_rectangle(left + 3, bottom + 3, right - 3, top - 3, 83, 58, 37)
        DiceSlot._draw_label(self.title_font, 'PAUSED', self.x, top - 37, (248, 222, 179))
        draw_rectangle(left + 36, top - 65, right - 36, top - 64, 136, 100, 65, filled=True)

        for index, (_, label) in enumerate(self.OPTIONS):
            box = self.buttons[index]
            y = (box.bottom + box.top) / 2
            focused = index == self.focus
            if focused:
                self.frame.draw(self.x, y, box.right - box.left, box.top - box.bottom)
            color = (255, 229, 177) if focused else (207, 192, 175)
            DiceSlot._draw_label(self.font, label, self.x, y, color)
