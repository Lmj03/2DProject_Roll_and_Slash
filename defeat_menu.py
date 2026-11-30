from ctypes import byref, c_int
from enum import Enum, auto

from pico2d import (
    SDL_BUTTON_LEFT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_RETURN,
    TTF_SizeUTF8, draw_rectangle, get_events,
)
from pico2d import pico2d as canvas
from sdl2 import SDL_Color, SDL_FPoint, SDL_RenderGeometry, SDL_Vertex, SDLK_KP_ENTER

from asset_manager import load_font, load_image
from bounding_box import BoundingBox
from dice_ui import DiceSlot
from lobby_map import CANVAS_HEIGHT, CANVAS_WIDTH
from result_backdrop import ResultBackdrop


class DefeatAction(Enum):
    CONTINUE = auto()
    QUIT = auto()


class DefeatMenu:
    DIVIDER_TOP_X = round(CANVAS_WIDTH * 0.51)
    DIVIDER_BOTTOM_X = round(CANVAS_WIDTH * 0.63)
    PANEL_COLOR = (11, 11, 12, 255)
    PANEL_INDICES = (c_int * 6)(0, 1, 2, 0, 2, 3)
    DEATH_CELL = 100
    DEATH_SIZE = 324
    DEATH_FRAME_TIME = 0.12

    def __init__(self, player, *, stage, kills, coins, duration):
        hours, remainder = divmod(int(duration + 1e-7), 3600)
        minutes, seconds = divmod(remainder, 60)
        self.rows = (
            ('PLAY TIME', f'{hours:02}:{minutes:02}:{seconds:02}'),
            ('FINAL STAGE', f'Stage {stage}' if stage else 'Lobby'),
            ('ENEMIES DEFEATED', f'{kills:,}'),
            ('COINS COLLECTED', f'{coins:,}'),
        )
        self.content_left = self.DIVIDER_BOTTOM_X + 25
        self.content_right = CANVAS_WIDTH - 80
        self.center_x = (self.content_left + self.content_right) / 2
        corners = ((self.DIVIDER_TOP_X, 0), (CANVAS_WIDTH, 0),
                   (CANVAS_WIDTH, CANVAS_HEIGHT), (self.DIVIDER_BOTTOM_X, CANVAS_HEIGHT))
        color = SDL_Color(*self.PANEL_COLOR)
        self.panel = (SDL_Vertex * 4)(*(SDL_Vertex(SDL_FPoint(*point), color, SDL_FPoint()) for point in corners))
        self.character_x = CANVAS_WIDTH * 0.30
        self.character_y = CANVAS_HEIGHT / 2
        self.death = load_image('asset/Player_Death.png')
        self.death_last_frame = self.death.w // self.DEATH_CELL - 1
        self.death_frame = 0
        self.death_elapsed = 0.0
        self.shadow = player.renderer.shadow
        self.backdrop = ResultBackdrop()
        button_y = CANVAS_HEIGHT * 0.16
        self.button = BoundingBox(self.center_x - 150, button_y - 22, self.center_x + 150, button_y + 22)
        self.frame = load_image('asset/health_bar_frame.png')
        self.font = load_font(18)
        self.value_font = load_font(22)
        self.title_font = load_font(36)

    def update(self, delta_time):
        self.death_elapsed += delta_time
        self.death_frame = min(int(self.death_elapsed / self.DEATH_FRAME_TIME), self.death_last_frame)

    def close(self):
        self.backdrop.close()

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

    def draw(self, draw_scene):
        self.backdrop.draw(draw_scene)
        self._draw_death()
        self._draw_panel()

    def _draw_death(self):
        scale = self.DEATH_SIZE / self.DEATH_CELL
        self.shadow.draw(self.character_x, self.character_y - 36 * scale,
                         (47 + 4 * self.death_frame) * scale, 6 * scale)
        self.death.clip_draw(self.death_frame * self.DEATH_CELL, 0, self.DEATH_CELL, self.DEATH_CELL,
                             self.character_x, self.character_y, self.DEATH_SIZE, self.DEATH_SIZE)

    def _draw_panel(self):
        SDL_RenderGeometry(canvas.renderer, None, self.panel, len(self.panel), self.PANEL_INDICES, len(self.PANEL_INDICES))
        left, right = self.content_left, self.content_right
        title_y = CANVAS_HEIGHT * 0.81
        DiceSlot._draw_label(self.title_font, 'RUN RESULTS', self.center_x, title_y, (250, 221, 176))
        draw_rectangle(left, title_y - 43, right, title_y - 41, 136, 100, 65, filled=True)

        first_row_y = CANVAS_HEIGHT * 0.67
        row_spacing = CANVAS_HEIGHT * 0.10
        for index, (label, value) in enumerate(self.rows):
            y = first_row_y - index * row_spacing
            self.font.draw(left, y, label, (196, 173, 141))
            width = c_int()
            TTF_SizeUTF8(self.value_font.font, value.encode('utf-8'), byref(width), None)
            self.value_font.draw(right - width.value, y, value, (248, 234, 208))
            draw_rectangle(left, y - 29, right, y - 28, 58, 47, 38, filled=True)

        box = self.button
        center_y = (box.bottom + box.top) / 2
        self.frame.draw(self.center_x, center_y, box.right - box.left, box.top - box.bottom)
        DiceSlot._draw_label(self.font, '[ENTER] RETURN TO LOBBY', self.center_x, center_y, (249, 222, 171))
