from pico2d import SDL_BUTTON_LEFT, SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDLK_ESCAPE, draw_rectangle

from asset_manager import load_font, load_image
from bounding_box import BoundingBox
from dice_ui import DiceSlot
from forge_upgrades import FORGE_UPGRADES
from lobby_map import CANVAS_HEIGHT, CANVAS_WIDTH


class ForgeUpgradeMenu:
    WIDTH, HEIGHT = 852, 472
    COLUMNS = 2
    CELL_SIZE = 100
    ICON_SIZE = 82
    ROW_GAP = 103
    COLUMN_GAP = 394

    def __init__(self, player):
        self.player = player
        self.is_open = False
        self.center_x = CANVAS_WIDTH / 2
        self.bottom = (CANVAS_HEIGHT - self.HEIGHT) / 2
        button_y = self.bottom + 40
        self.close_button = BoundingBox(self.center_x - 88, button_y - 17,
                                        self.center_x + 88, button_y + 17)
        self.icons = load_image('asset/forge_upgrade_icons.png')
        self.button_frame = load_image('asset/health_bar_frame.png')
        self.title_font = load_font(26)
        self.font = load_font(16)
        self.upgrade_font = load_font(19)

    def open(self):
        self.is_open = True

    def close(self):
        self.is_open = False

    def handle_event(self, event):
        if not self.is_open:
            return False
        if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            self.close()
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            y = CANVAS_HEIGHT - 1 - event.y
            if self.close_button.contains(event.x, y):
                self.close()
            else:
                for index in range(len(FORGE_UPGRADES)):
                    if self._buy_button(*self._entry_position(index)).contains(event.x, y):
                        self.player.buy_forge_upgrade(index)
                        break
        return True

    def _entry_position(self, index):
        row, column = divmod(index, self.COLUMNS)
        icon_left = self.center_x - self.WIDTH / 2 + 32 + column * self.COLUMN_GAP
        center_y = self.bottom + self.HEIGHT - 125 - row * self.ROW_GAP
        return icon_left, center_y

    def _buy_button(self, icon_left, center_y):
        left = icon_left + self.ICON_SIZE + 15
        return BoundingBox(left, center_y - 36, left + 178, center_y - 13)

    def draw(self):
        if not self.is_open:
            return
        left, right = self.center_x - self.WIDTH / 2, self.center_x + self.WIDTH / 2
        top = self.bottom + self.HEIGHT
        draw_rectangle(left, self.bottom, right, top, 30, 24, 22, filled=True)
        draw_rectangle(left, self.bottom, right, top, 172, 125, 68)
        draw_rectangle(left + 3, self.bottom + 3, right - 3, top - 3, 83, 58, 37)
        DiceSlot._draw_label(self.title_font, 'FORGE UPGRADES', self.center_x, top - 38, (248, 237, 211))
        draw_rectangle(left + 32, top - 67, right - 32, top - 66, 136, 100, 65, filled=True)
        for index, upgrade in enumerate(FORGE_UPGRADES):
            self._draw_upgrade(index, *self._entry_position(index), upgrade)

        box = self.close_button
        center_y = (box.bottom + box.top) / 2
        self.button_frame.draw(self.center_x, center_y, box.right - box.left, box.top - box.bottom)
        DiceSlot._draw_label(self.font, '[ESC] CLOSE', self.center_x, center_y, (248, 237, 211))

    def _draw_upgrade(self, index, icon_left, center_y, upgrade):
        size = self.ICON_SIZE
        bottom = center_y - size / 2
        draw_rectangle(icon_left, bottom, icon_left + size, bottom + size, 19, 15, 14, filled=True)
        draw_rectangle(icon_left, bottom, icon_left + size, bottom + size, 136, 100, 65)
        cell = self.CELL_SIZE
        self.icons.clip_draw(index * cell, 0, cell, cell,
                             icon_left + size / 2, center_y, size - 8, size - 8)

        box = self._buy_button(icon_left, center_y)
        count = self.player.forge_purchases.get(upgrade.attribute, 0)
        name = f'{upgrade.name}(+{count})' if count else upgrade.name
        self.upgrade_font.draw(box.left, center_y + 24, name, (248, 237, 211))
        gain = self.player.forge_upgrade_gain(upgrade)
        effect = upgrade.describe(gain or upgrade.amount)
        if upgrade.attribute in ('base_crit_chance', 'dice_cooldown_reduction'):
            progress = self.player.forge_upgrade_progress(upgrade)
            limit_progress = f'{progress:.0%}/{upgrade.limit:.0%}'
            effect = f'{effect} ({limit_progress})' if gain else f'Upgrade bonus {limit_progress}'
        self.font.draw(box.left, center_y, effect, (213, 200, 181))

        if gain == 0:
            label = 'Purchased' if upgrade.attribute == 'buff_dice_capacity' else 'Maxed'
            color = (160, 184, 146)
        elif self.player.coin_count < upgrade.cost:
            label, color = f'Need {upgrade.cost} coins', (173, 159, 138)
        else:
            label, color = f'Buy - {upgrade.cost} coins', (231, 178, 103)
        self.button_frame.draw((box.left + box.right) / 2, (box.bottom + box.top) / 2,
                               box.right - box.left, box.top - box.bottom)
        DiceSlot._draw_label(self.font, label, (box.left + box.right) / 2, (box.bottom + box.top) / 2, color)
