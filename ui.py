from ctypes import byref, c_int
from math import ceil

from buffs import BUFF_SPECS
from coin_drops import COIN_SPRITE_PATH
from damage_popups import format_health_value
from dice_ui import DiceSlot, draw_cooldown_mask

from pico2d import TTF_SizeUTF8
from sdl2 import SDL_SetTextureColorMod

from asset_manager import load_font, load_image


class HealthBar:
    SCALE = 1.2
    FILL_OFFSET_X = 5
    FILL_RIGHT_INSET = 1
    FILL_OFFSET_Y = 11

    def __init__(self, target, left=32, bottom=32):
        self.target = target
        self.left = left
        self.bottom = bottom
        self.frame = load_image('asset/health_bar_frame.png')
        self.fill = load_image('asset/health_bar_fill.png')
        self.font = load_font(round(14 * self.SCALE))

    @property
    def width(self):
        return round(self.frame.w * self.SCALE)

    @property
    def height(self):
        return round(self.frame.h * self.SCALE)

    @property
    def max_hp(self):
        return self.target.max_hp

    def draw(self):
        frame_width, frame_height = self.width, self.height
        self.frame.draw(self.left + frame_width / 2, self.bottom + frame_height / 2,
                        frame_width, frame_height)

        max_hp = max(0, self.max_hp)
        hp = max(0, min(self.target.hp, max_hp))
        ratio = hp / max_hp if max_hp else 0
        horizontal_scale = frame_width / self.frame.w
        fill_left = self.left + round(self.FILL_OFFSET_X * horizontal_scale)
        fill_bottom = self.bottom + round(self.FILL_OFFSET_Y * self.SCALE)
        fill_width = round((self.frame.w - self.FILL_OFFSET_X - self.FILL_RIGHT_INSET) * horizontal_scale)
        fill_height = round(self.fill.h * self.SCALE)
        width = round(self.fill.w * ratio)
        draw_width = round(fill_width * ratio)
        if width:
            self.fill.clip_draw(
                0, 0, width, self.fill.h,
                fill_left + draw_width / 2,
                fill_bottom + fill_height / 2,
                draw_width, fill_height,
            )

        text = f'{format_health_value(hp)} / {format_health_value(max_hp)}'
        text_width = c_int()
        TTF_SizeUTF8(self.font.font, text.encode('utf-8'), byref(text_width), None)
        x = fill_left + (fill_width - text_width.value) / 2
        y = fill_bottom + fill_height / 2
        self.font.draw(x + 1, y - 1, text, (25, 17, 15))
        self.font.draw(x, y, text, (248, 237, 211))


class BossHealthBar(HealthBar):
    WIDTH = 640
    SCALE = 1.05

    def __init__(self, boss, name, *, center_x, top):
        super().__init__(boss, left=center_x - self.WIDTH / 2)
        self.bottom = top - self.height
        self.center_x = center_x
        self.name_y = self.bottom - 15
        self.name = name
        self.name_font = load_font(16)

    @property
    def width(self):
        return self.WIDTH

    @property
    def max_hp(self):
        return self.target.MAX_HP

    def draw(self):
        if self.target.hp > 0:
            super().draw()
            DiceSlot._draw_label(self.name_font, self.name, self.center_x, self.name_y, (248, 221, 177))


class CoinCounter:
    HEIGHT = 38
    ICON_SIZE = 28
    PADDING = 8

    def __init__(self, player, frame, *, left, top):
        self.player = player
        self.frame = frame
        self.left = left
        self.top = top
        self.icon = load_image(COIN_SPRITE_PATH)
        self.font = load_font(19)

    def draw(self):
        text = f'{self.player.coin_count:,}'
        text_width = c_int()
        TTF_SizeUTF8(self.font.font, text.encode('utf-8'), byref(text_width), None)
        text_x = self.left + self.ICON_SIZE + 2 * self.PADDING
        width = max(96, text_x - self.left + text_width.value + self.PADDING)
        y = self.top - self.HEIGHT / 2

        self.frame.draw(self.left + width / 2, y, width, self.HEIGHT)
        self.icon.draw(self.left + self.PADDING + self.ICON_SIZE / 2, y, self.ICON_SIZE, self.ICON_SIZE)
        self.font.draw(text_x + 1, y - 1, text, (20, 14, 12))
        self.font.draw(text_x, y, text, (248, 221, 177))


class DashCooldown:
    GAP = 12

    def __init__(self, player, health_bar, cooldown_mask):
        self.player = player
        self.size = health_bar.height
        self.x = health_bar.left + health_bar.width + self.GAP + self.size / 2
        self.y = health_bar.bottom + self.size / 2
        self.icon = load_image('asset/dash_icon.png')
        self.cooldown_mask = cooldown_mask

    def draw(self):
        dash = self.player.dash
        self.icon.draw(self.x, self.y, self.size, self.size)
        remaining = 1.0 if self.player.state == 'DASH' else dash.cooldown_remaining / dash.COOLDOWN
        draw_cooldown_mask(self.cooldown_mask, remaining, self.x, self.y, self.size)


class SwordStackBar:
    CELL_SIZE = 100
    DRAW_SIZE = 80
    GAP = 6
    EMPTY_BRIGHTNESS = 96

    def __init__(self, player, right, bottom=32):
        self.player = player
        self.right = right
        self.bottom = bottom
        self.sheet = load_image('asset/sword_stack_sheet.png')
        self.font = load_font(12)

    def draw(self):
        count = len(self.player.sword_max_stacks)
        total_width = count * self.DRAW_SIZE + (count - 1) * self.GAP
        left = self.right - total_width

        for index, maximum in enumerate(self.player.sword_max_stacks):
            maximum = max(0, maximum)
            stacks = max(0, min(self.player.sword_stacks[index], maximum))
            brightness = 255 if stacks else self.EMPTY_BRIGHTNESS
            center_x = left + index * (self.DRAW_SIZE + self.GAP) + self.DRAW_SIZE / 2
            center_y = self.bottom + self.DRAW_SIZE / 2

            SDL_SetTextureColorMod(self.sheet.texture, brightness, brightness, brightness)
            self.sheet.clip_draw(
                index * self.CELL_SIZE, 0, self.CELL_SIZE, self.CELL_SIZE,
                center_x, center_y, self.DRAW_SIZE, self.DRAW_SIZE,
            )
            SDL_SetTextureColorMod(self.sheet.texture, 255, 255, 255)

            text = f'{stacks} / {maximum}'
            text_width = c_int()
            TTF_SizeUTF8(self.font.font, text.encode('utf-8'), byref(text_width), None)
            x = center_x - text_width.value / 2
            y = self.bottom + self.DRAW_SIZE * 0.19
            color = (248, 237, 211) if stacks else (155, 150, 143)
            self.font.draw(x + 1, y - 1, text, (18, 14, 12))
            self.font.draw(x, y, text, color)


class BuffStatusBar:
    CELL_SIZE = 100
    DRAW_SIZE = 48
    DURATION_STEPS = 120
    MASK_COLUMNS = 11

    def __init__(self, player, left=32, bottom=94, duration_mask=None):
        self.player = player
        self.left = left
        self.bottom = bottom
        self.sheet = load_image('asset/buff_status_sheet.png')
        self.duration_mask = duration_mask if duration_mask is not None else load_image('asset/dice_cooldown_mask.png')
        self.font = load_font(12)

    def draw(self):
        for index, active in enumerate(self.player.buffs.effects):
            self._draw_buff(active, self.left + index * 146)

    def _draw_buff(self, active, left):
        spec = BUFF_SPECS[active.kind]
        center_x = left + self.DRAW_SIZE / 2
        center_y = self.bottom + self.DRAW_SIZE / 2
        self.sheet.clip_draw(
            spec.icon_index * self.CELL_SIZE, 0, self.CELL_SIZE, self.CELL_SIZE,
            center_x, center_y, self.DRAW_SIZE, self.DRAW_SIZE,
        )
        self._draw_duration(active, center_x, center_y)
        amount = spec.amount_per_face * active.face * 100
        unit = '%' if spec.multiplicative else '%p'
        text_left = left + self.DRAW_SIZE + 8
        self._draw_text(f'{spec.label} +{amount:g}{unit}', text_left, self.bottom + 33)
        seconds = ceil(active.remaining * 10) / 10
        self._draw_text(f'{seconds:.1f}s', text_left, self.bottom + 13)

    def _draw_duration(self, active, center_x, center_y):
        overlay = min(self.DURATION_STEPS, int(active.elapsed_ratio * self.DURATION_STEPS))
        if overlay == 0:
            return
        column, row = overlay % self.MASK_COLUMNS, overlay // self.MASK_COLUMNS
        bottom = self.duration_mask.h - (row + 1) * self.CELL_SIZE
        # Mirror the cooldown sector: elapsed darkness grows clockwise from twelve o'clock.
        self.duration_mask.clip_composite_draw(
            column * self.CELL_SIZE, bottom, self.CELL_SIZE, self.CELL_SIZE,
            0, 'h', center_x, center_y, self.DRAW_SIZE, self.DRAW_SIZE,
        )

    def _draw_text(self, text, x, y):
        self.font.draw(x + 1, y - 1, text, (20, 14, 12))
        self.font.draw(x, y, text, (248, 237, 211))
