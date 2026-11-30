from enum import Enum, auto

from pico2d import (
    SDL_BUTTON_LEFT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_QUIT,
    SDLK_DOWN, SDLK_ESCAPE, SDLK_RETURN, SDLK_UP, draw_line, get_events, load_font, load_image,
)
from sdl2 import SDLK_KP_ENTER, SDL_SetTextureColorMod

from bounding_box import BoundingBox
from dice_ui import DiceSlot


class MenuAction(Enum):
    START = auto()
    QUIT = auto()
    LOAD = auto()


# Button bounds on the 1500x700 menu artwork, with a bottom-left origin.
BUTTONS = {
    MenuAction.START: BoundingBox(169, 268, 590, 332),
    MenuAction.QUIT: BoundingBox(184, 187, 578, 248),
    MenuAction.LOAD: BoundingBox(184, 110, 578, 165),
}


class MainMenu:
    def __init__(self, width, height, *, save_available=False):
        self.image = load_image('asset/main_menu.png')
        self.width, self.height = width, height
        self.scale_x = width / self.image.w
        self.scale_y = height / self.image.h
        self.selected = MenuAction.START
        self.options = tuple(BUTTONS) if save_available else (MenuAction.START, MenuAction.QUIT)
        self.load_failed = False
        if save_available:
            self.load_frame = load_image('asset/health_bar_frame.png')
            self.load_font = load_font('asset/fonts/SourceCodePro-Bold.ttf', max(1, round(22 * self.scale_y)))

    def handle_events(self):
        for event in get_events():
            if event.type == SDL_QUIT:
                return MenuAction.QUIT
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    return MenuAction.QUIT
                if event.key in (SDLK_UP, SDLK_DOWN):
                    index = self.options.index(self.selected)
                    step = 1 if event.key == SDLK_DOWN else -1
                    self.selected = self.options[(index + step) % len(self.options)]
                elif event.key in (SDLK_RETURN, SDLK_KP_ENTER):
                    return self.selected
            elif event.type in (SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN):
                target = self._button_at(event.x, self.height - 1 - event.y)
                if target is not None:
                    if event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
                        return target
                    if event.type == SDL_MOUSEMOTION:
                        self.selected = target
        return None

    def _button_at(self, x, y):
        x, y = x / self.scale_x, y / self.scale_y
        return next((action for action in self.options if BUTTONS[action].contains(x, y)), None)

    def draw(self):
        self.image.draw(self.width / 2, self.height / 2, self.width, self.height)
        if MenuAction.LOAD in self.options:
            self._draw_load_button()
        if self.selected != MenuAction.START:
            self._dim_start()
            box = BUTTONS[self.selected]
            center_y = (box.bottom + box.top) / 2
            for edge, direction in ((box.left, 1), (box.right, -1)):
                tip = (edge - 5 * direction) * self.scale_x
                back = (edge - 13 * direction) * self.scale_x
                for offset in (-5, 5):
                    draw_line(back, (center_y + offset) * self.scale_y,
                              tip, center_y * self.scale_y, 236, 186, 112)

    def _draw_load_button(self):
        box = BUTTONS[MenuAction.LOAD]
        x = (box.left + box.right) / 2 * self.scale_x
        y = (box.bottom + box.top) / 2 * self.scale_y
        self.load_frame.draw(x, y, (box.right - box.left) * self.scale_x, (box.top - box.bottom) * self.scale_y)
        DiceSlot._draw_label(self.load_font, 'LOAD GAME', x, y, (248, 221, 177))
        if self.load_failed:
            DiceSlot._draw_label(self.load_font, 'Load failed', x, (box.bottom - 15) * self.scale_y,
                                 (243, 154, 117))

    def _dim_start(self):
        # Dim the three parts of the baked-in gold frame without tinting its corners.
        SDL_SetTextureColorMod(self.image.texture, 158, 158, 158)
        try:
            for left, bottom, width, height in ((186, 270, 387, 61), (170, 282, 16, 36), (573, 282, 16, 36)):
                self.image.clip_draw(
                    left, bottom, width, height,
                    (left + width / 2) * self.scale_x, (bottom + height / 2) * self.scale_y,
                    width * self.scale_x, height * self.scale_y,
                )
        finally:
            SDL_SetTextureColorMod(self.image.texture, 255, 255, 255)
