import random
from math import ceil
from ctypes import byref, c_int

from pico2d import TTF_SizeUTF8
from sdl2 import SDL_SetTextureColorMod

from asset_manager import load_font, load_image
from save_game import saved_int, saved_number


DICE_TYPES = {
    # Prefix, title, face scale. The attack face has less transparent padding.
    'sword': ('Sword', 'SWORD', 1.0),
    'attack': ('Attack', 'ATK', 0.9),
    'move': ('Move', 'SPEED', 1.0),
    'critical': ('Critical', 'CRIT', 1.0),
    'defense': ('Defense', 'DEF', 1.0),
}


COOLDOWN_MASK_CELL = 100
COOLDOWN_MASK_STEPS = 120
COOLDOWN_MASK_COLUMNS = 11


def draw_cooldown_mask(mask, remaining_ratio, center_x, center_y, size):
    overlay = min(COOLDOWN_MASK_STEPS, ceil(remaining_ratio * COOLDOWN_MASK_STEPS))
    if overlay <= 0:
        return
    row, column = divmod(overlay, COOLDOWN_MASK_COLUMNS)
    cell = COOLDOWN_MASK_CELL
    bottom = mask.h - (row + 1) * cell
    mask.clip_draw(column * cell, bottom, cell, cell, center_x, center_y, size, size)


class DiceSlot:
    WIDTH, HEIGHT = 128, 156
    CELL_SIZE = 100
    DIE_SIZE = 92
    ROLL_FRAME_TIME = 0.03
    ROLL_DURATION = 0.72

    def __init__(self, kind, left, bottom, key_name=None, *, cooldown=0.0):
        self.kind = None
        self.left = left
        self.bottom = bottom
        self.key_name = key_name
        self.cooldown_duration = cooldown
        self.cooldown_remaining = 0.0
        self.set_type(kind)

    def __getstate__(self):
        return self.face, self.cooldown_remaining, self.roll_elapsed

    def __setstate__(self, state):
        face, cooldown, elapsed = state
        self.face = saved_int(face, 1, 6)
        self.cooldown_remaining = saved_number(cooldown, 0, self.cooldown_duration)
        self.roll_elapsed = None if elapsed is None else saved_number(elapsed, 0, self.ROLL_DURATION)

    def set_type(self, kind):
        if self.kind == kind:
            return
        prefix, title, face_scale = DICE_TYPES[kind]
        faces = load_image(f'asset/{prefix}_Dice.png')
        animation = load_image(f'asset/{prefix}_Dice_Roll.png')
        self.faces, self.animation = faces, animation
        self.kind, self.title = kind, title
        self.face_draw_size = round(self.DIE_SIZE * face_scale)
        self.face = 1
        self.roll_elapsed = None

    def roll(self):
        if self.roll_elapsed is None and self.cooldown_remaining == 0:
            self.roll_elapsed = 0.0
            self.cooldown_remaining = self.cooldown_duration

    def update(self, delta_time):
        if delta_time <= 0:
            return
        self.cooldown_remaining = max(0.0, self.cooldown_remaining - delta_time)
        if self.cooldown_remaining < 1e-9:
            self.cooldown_remaining = 0.0
        if self.roll_elapsed is None:
            return
        self.roll_elapsed += delta_time
        if self.roll_elapsed >= self.ROLL_DURATION - 1e-9:
            self.face = random.randint(1, 6)
            self.roll_elapsed = None
            return self.face

    def contains(self, x, y):
        return (self.left <= x < self.left + self.WIDTH
                and self.bottom <= y < self.bottom + self.HEIGHT)

    def draw(self, frame, font, footer=None, cooldown_mask=None):
        center_x = self.left + self.WIDTH / 2
        cooling_down = self.cooldown_remaining > 0 and self.roll_elapsed is None
        frame_brightness = 160 if cooling_down else 255
        SDL_SetTextureColorMod(frame.texture, frame_brightness, frame_brightness, frame_brightness)
        frame.draw(center_x, self.bottom + self.HEIGHT / 2)
        SDL_SetTextureColorMod(frame.texture, 255, 255, 255)
        self._draw_label(font, self.title, center_x, self.bottom + self.HEIGHT - 20,
                         (240, 225, 194))

        if self.roll_elapsed is None:
            image, index = self.faces, self.face - 1
            draw_size = self.face_draw_size
            if cooling_down:
                seconds = ceil(self.cooldown_remaining * 10) / 10
                label = f'{seconds:.1f}s'
                color = (198, 183, 151)
            else:
                label = 'AUTO' if self.key_name is None else f'[{self.key_name}] ROLL'
                color = (248, 237, 211)
        else:
            image = self.animation
            draw_size = self.DIE_SIZE
            frames = image.w // self.CELL_SIZE
            index = int(self.roll_elapsed / self.ROLL_FRAME_TIME) % frames
            label = 'ROLLING'
            color = (173, 163, 146)
        if footer is not None:
            label = footer
        brightness = 220 if cooling_down else 255
        SDL_SetTextureColorMod(image.texture, brightness, brightness, brightness)
        image.clip_draw(index * self.CELL_SIZE, 0, self.CELL_SIZE, self.CELL_SIZE,
                        center_x, self.bottom + 79, draw_size, draw_size)
        SDL_SetTextureColorMod(image.texture, 255, 255, 255)
        if cooling_down and cooldown_mask is not None:
            remaining = self.cooldown_remaining / self.cooldown_duration
            draw_cooldown_mask(cooldown_mask, remaining, center_x, self.bottom + 79, self.DIE_SIZE)
        self._draw_label(font, label, center_x, self.bottom + 18, color)

    @staticmethod
    def _draw_label(font, text, center_x, y, color):
        width = c_int()
        TTF_SizeUTF8(font.font, text.encode('utf-8'), byref(width), None)
        x = center_x - width.value / 2
        font.draw(x + 1, y - 1, text, (20, 14, 12))
        font.draw(x, y, text, color)


class DiceRollUI:
    GAP = 12
    SWORD_COOLDOWN = 5.0
    BUFF_COOLDOWN = 10.0

    def __init__(self, player, right, top):
        self.player = player
        self.enabled = False
        self.frame = load_image('asset/dice_slot_frame.png')
        self.cooldown_mask = load_image('asset/dice_cooldown_mask.png')
        self.font = load_font(14)
        self.right = right
        self.bottom = top - DiceSlot.HEIGHT
        self.sword = DiceSlot('sword', 0, self.bottom, cooldown=self.SWORD_COOLDOWN)
        self.buff = DiceSlot(player.buff_dice_type, 0, self.bottom, cooldown=self.BUFF_COOLDOWN)
        self.extra_buff = None
        self.sync_equipment()

    @property
    def slots(self):
        if self.extra_buff is None:
            return self.sword, self.buff
        return self.sword, self.buff, self.extra_buff

    def sync_equipment(self):
        self.buff.set_type(self.player.buff_dice_type)
        kind = self.player.extra_buff_dice_type
        if kind is None:
            self.extra_buff = None
        elif self.extra_buff is None:
            self.extra_buff = DiceSlot(kind, 0, self.bottom, cooldown=self.BUFF_COOLDOWN)
        else:
            self.extra_buff.set_type(kind)

        slots = self.slots
        stride = DiceSlot.WIDTH + self.GAP
        left = self.right + self.GAP - len(slots) * stride
        for index, slot in enumerate(slots):
            slot.left = left + index * stride
            base = self.SWORD_COOLDOWN if slot is self.sword else self.BUFF_COOLDOWN
            duration = base * (1 - self.player.dice_cooldown_reduction)
            if duration != slot.cooldown_duration:
                slot.cooldown_remaining *= duration / slot.cooldown_duration
                slot.cooldown_duration = duration

    def set_enabled(self, enabled):
        self.enabled = enabled
        self.update(0.0)

    def update(self, delta_time):
        self.sync_equipment()
        if not self.enabled:
            return
        face = self.sword.update(delta_time)
        if face is not None:
            index = face - 1
            self.player.sword_stacks[index] = min(
                self.player.sword_stacks[index] + 1,
                self.player.sword_max_stacks[index],
            )
        for slot in self.slots[1:]:
            face = slot.update(delta_time)
            if face is not None:
                self.player.buffs.apply(slot.kind, face, keep_other=self.extra_buff is not None)
        for slot in self.slots:
            slot.roll()

    def draw(self):
        footer = None if self.enabled else 'LOBBY'
        for slot in self.slots:
            slot.draw(self.frame, self.font, footer=footer, cooldown_mask=self.cooldown_mask)
