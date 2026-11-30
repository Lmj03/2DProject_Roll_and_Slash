from enum import Enum, auto

from pico2d import (
    SDL_BUTTON_LEFT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_QUIT,
    SDLK_DOWN, SDLK_ESCAPE, SDLK_RETURN, SDLK_UP, get_events,
)
from sdl2 import SDLK_KP_ENTER, SDL_SetTextureColorMod

from asset_manager import load_font, load_image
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


BUTTON_LABELS = {
    MenuAction.START: 'START GAME',
    MenuAction.QUIT: 'QUIT',
    MenuAction.LOAD: 'LOAD GAME',
}


class MainMenu:
    # The controls sheet contains the reusable button and the patch under the original buttons.
    BUTTON_CELL = (0, 0, 420, 65)
    BACKDROP_CELL = (0, 65, 480, 190)
    BACKDROP_ORIGIN = (146, 348)  # Left, top on main_menu.png.

    def __init__(self, width, height, *, save_available=False):
        self.image = load_image('asset/main_menu.png')
        self.controls = load_image('asset/main_menu_controls.png')
        self.width, self.height = width, height
        self.scale_x = width / self.image.w
        self.scale_y = height / self.image.h
        self.selected = MenuAction.START
        self.options = tuple(BUTTONS) if save_available else (MenuAction.START, MenuAction.QUIT)
        self.load_failed = False
        self.font = load_font(max(1, round(25 * self.scale_y)))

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
        self._draw_backdrop()
        for action in self.options:
            self._draw_button(action)
        if self.load_failed:
            box = BUTTONS[MenuAction.LOAD]
            x = (box.left + box.right) / 2 * self.scale_x
            DiceSlot._draw_label(self.font, 'Load failed', x, (box.bottom - 15) * self.scale_y,
                                 (243, 154, 117))

    def _draw_backdrop(self):
        left, top = self.BACKDROP_ORIGIN
        _, _, width, height = self.BACKDROP_CELL
        self.controls.clip_draw(
            *self.BACKDROP_CELL,
            (left + width / 2) * self.scale_x,
            (self.image.h - top - height / 2) * self.scale_y,
            width * self.scale_x, height * self.scale_y,
        )

    def _draw_button(self, action):
        box = BUTTONS[action]
        x = (box.left + box.right) / 2 * self.scale_x
        y = (box.bottom + box.top) / 2 * self.scale_y
        width = (box.right - box.left) * self.scale_x
        height = (box.top - box.bottom) * self.scale_y
        focused = action == self.selected
        if not focused:
            SDL_SetTextureColorMod(self.controls.texture, 151, 139, 139)
        try:
            self.controls.clip_draw(*self.BUTTON_CELL, x, y, width, height)
        finally:
            if not focused:
                SDL_SetTextureColorMod(self.controls.texture, 255, 255, 255)
        color = (255, 229, 177) if focused else (203, 183, 158)
        DiceSlot._draw_label(self.font, BUTTON_LABELS[action], x, y, color)
