from random import randint

from pico2d import load_image

from save_game import saved_number


class CoinDrops:
    DRAW_SIZE = 26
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
            self.image = load_image('asset/sangpyeong_tongbo_coin.png')
        for x, foot_y in self.positions:
            if camera is not None:
                x, foot_y = camera.project(x, foot_y)
            self.image.draw(x, foot_y + 3, self.DRAW_SIZE, self.DRAW_SIZE)
