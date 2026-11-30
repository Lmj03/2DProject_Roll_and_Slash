from random import randint

from asset_manager import load_image
from lobby_map import FOOT_RADIUS
from save_game import saved_number


COIN_SPRITE_PATH = 'asset/sangpyeong_tongbo_coin.png'


class CoinDrops:
    DRAW_SIZE = 26
    PICKUP_RADIUS = FOOT_RADIUS + DRAW_SIZE / 2
    OFFSETS = ((0, 0), (26, -4), (-26, -4), (0, 26), (0, -26),
               (21, 21), (-21, 21), (21, -21), (-21, -21))

    def __init__(self, can_walk):
        self.can_walk = can_walk
        self.positions = []
        self.image = None

    def spawn(self, x, foot_y):
        remaining = randint(1, 3)
        for dx, dy in self.OFFSETS:
            target = x + dx, foot_y + dy
            # Keep the spread on the same walkable patch, even near a wall.
            if not self.can_walk(x + dx / 2, foot_y + dy / 2) or not self.can_walk(*target):
                continue
            self.positions.append(target)
            remaining -= 1
            if remaining == 0:
                return
        self.positions.extend([(x, foot_y)] * remaining)

    def collect_at(self, x, foot_y):
        radius_squared = self.PICKUP_RADIUS ** 2
        remaining = []
        for coin_x, coin_y in self.positions:
            touching = (coin_x - x) ** 2 + (coin_y - foot_y) ** 2 <= radius_squared
            if not touching or not self.can_walk((x + coin_x) / 2, (foot_y + coin_y) / 2):
                remaining.append((coin_x, coin_y))
        count = len(self.positions) - len(remaining)
        self.positions[:] = remaining
        return count

    def restore(self, positions):
        self.positions.clear()
        for x, foot_y in positions:
            point = saved_number(x), saved_number(foot_y)
            if self.can_walk(*point):
                self.positions.append(point)

    def draw(self, camera=None):
        if not self.positions:
            return
        if self.image is None:
            self.image = load_image(COIN_SPRITE_PATH)
        for x, foot_y in self.positions:
            if camera is not None:
                x, foot_y = camera.project(x, foot_y)
            self.image.draw(x, foot_y + 3, self.DRAW_SIZE, self.DRAW_SIZE)
