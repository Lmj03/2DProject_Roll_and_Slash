from math import hypot

from pico2d import draw_rectangle

from asset_manager import load_image
from boss_seal_sanctum import chase_waypoint
from bounding_box import BoundingBox
from lobby_map import FOOT_RADIUS
from player_movement import DOWN, FACING_AXES, LEFT, RIGHT, UP, move_position
from sword_enemy import SwordAttack, SwordEnemy


class SealedGeneral(SwordEnemy):
    WALK_SHEET = 'asset/monsters/sealed_general/walk.png'
    ATTACK_SHEET = 'asset/monsters/sealed_general/sweep.png'
    WALK_FLASH_SHEET = 'asset/monsters/sealed_general/flash_walk.png'
    ATTACK_FLASH_SHEET = 'asset/monsters/sealed_general/flash_sweep.png'
    VERTICAL_TRAIL = 'asset/monsters/sealed_general/sweep_ud.png'
    HORIZONTAL_TRAIL = 'asset/monsters/sealed_general/sweep_lr.png'
    TRAIL_LENGTH = 352
    TRAIL_FRAMES = 3
    TRAIL_BEHIND = (UP,)

    CELL_SIZE = 200
    DRAW_SCALE = 1.0
    FEET_TO_CENTER = 71
    SHADOW_SIZE = (85, 14)
    FOOTPRINT_HALF_WIDTH = 32
    FOOTPRINT_HALF_HEIGHT = 16
    BODY_HALF_WIDTH = 44
    BODY_HEIGHT = 135
    HEALTH_BAR_WIDTH = 110
    HEALTH_BAR_HEIGHT = 10
    HEALTH_BAR_OFFSET_Y = 157

    MAX_HP = 600
    AGGRO_RADIUS = float('inf')
    MOVE_SPEED = 115
    WALK_FRAME_TIME = 0.13
    ATTACK_FRAME_ENDS = (0.13, 0.31, 0.55, 0.64, 0.78, 0.99)
    ATTACK_COOLDOWN = 0.95
    ATTACK_DAMAGE = 36
    ATTACK_BOX_INSET = 7
    # Fourth-frame alpha bounds in bottom-left coordinates, including the forward offset baked into the art.
    TRAIL_BOUNDS = {
        UP: (13, 201, 186, 343),
        DOWN: (14, 9, 187, 151),
        LEFT: (9, 13, 151, 186),
        RIGHT: (201, 14, 343, 187),
    }

    CHOP_WINDUP = 0.70
    CHOP_IMPACT = 0.84
    CHOP_FRAME_ENDS = (0.13, 0.34, CHOP_WINDUP, CHOP_IMPACT, 0.945, 1.205)
    CHOP_DAMAGE = 48
    CHOP_RECOVERY = 1.25
    CHOP_COOLDOWN = 3.0
    CHOP_RANGE = (150, 280)
    CHOP_DASH_DISTANCE = 210
    CHOP_IMPACT_HALF_WIDTH = 45
    CHOP_IMPACT_HALF_HEIGHT = 32
    CHOP_LANE_HALF_WIDTH = 24
    # Ground contact points relative to the boss's feet after the impact effect is offset.
    CHOP_CONTACT = {UP: (24, 86), DOWN: (0, -40), LEFT: (-66, -7), RIGHT: (66, -7)}
    CHOP_TRAIL_OFFSET = {UP: (-36, -37), DOWN: (0, -35), LEFT: (0, -2), RIGHT: (0, -2)}

    def __init__(self, position):
        super().__init__(position)
        art = 'asset/monsters/sealed_general'
        self._chop = SwordAttack(
            load_image(f'{art}/chop.png'), load_image(f'{art}/flash_chop.png'),
            load_image(f'{art}/chop_ud.png'), load_image(f'{art}/chop_lr.png'),
            self.CHOP_FRAME_ENDS, self.CHOP_DAMAGE, self.CHOP_RECOVERY,
            hit_frame=4, trail_start=3, trail_frames=3,
        )
        self._chop_cooldown = 0.0

    def update(self, delta_time):
        super().update(delta_time)
        self._chop_cooldown = max(0.0, self._chop_cooldown - delta_time)

    def _chase(self, dx, dy, distance, delta_time, can_step):
        x, y = chase_waypoint(self.x, self.foot_y, self.x + dx, self.foot_y + dy)
        dx, dy = x - self.x, y - self.foot_y
        self.facing = self._facing_toward(dx, dy)
        super()._chase(dx, dy, hypot(dx, dy), delta_time, can_step)

    def _try_attack(self, body, dx, dy, can_move):
        target = self.x + dx, self.foot_y + dy
        if chase_waypoint(self.x, self.foot_y, *target) != target:
            return False
        if hypot(dx, dy) < self.CHOP_RANGE[0]:
            return super()._try_attack(body, dx, dy, can_move)
        if self._cooldown > 0 or self._chop_cooldown > 0:
            return False

        axis_x, axis_y = FACING_AXES[self.facing]
        forward = dx * axis_x + dy * axis_y
        lateral = abs(dx * axis_y - dy * axis_x)
        if not self.CHOP_RANGE[0] <= forward <= self.CHOP_RANGE[1] or lateral > self.CHOP_IMPACT_HALF_WIDTH:
            return False

        lead_x, lead_y = self.CHOP_CONTACT[self.facing]
        travel = min(self.CHOP_DASH_DISTANCE, forward - lead_x * axis_x - lead_y * axis_y)
        start = (self.x, self.foot_y)
        destination = move_position(
            start, (axis_x, axis_y), travel, foot_offset_y=0, max_step=6, can_move=can_move,
        )
        if not self._chop_bounds(*destination).expanded(FOOT_RADIUS).contains(self.x + dx, self.foot_y + dy):
            return False

        self._chop_start, self._chop_destination = start, destination
        self._chop_distance = hypot(destination[0] - self.x, destination[1] - self.foot_y)
        self._chop_cooldown = self.CHOP_COOLDOWN
        self._start_attack(self._chop)
        return True

    def _advance_attack(self, player, body, delta_time, can_move):
        if self._attack is self._chop:
            player_foot_y = player.y - player.FOOT_OFFSET_Y
            self._advance_chop_dash(delta_time, self._movement_check(player.x, player_foot_y, can_move))
            body = BoundingBox(player.x - FOOT_RADIUS, player_foot_y - FOOT_RADIUS,
                               player.x + FOOT_RADIUS, player_foot_y + FOOT_RADIUS)
        super()._advance_attack(player, body, delta_time, can_move)

    def _advance_chop_dash(self, delta_time, can_step):
        start = max(self.CHOP_WINDUP, self._attack_time)
        end = min(self.CHOP_IMPACT, self._attack_time + delta_time)
        if end <= start or self._chop_distance <= 0:
            return
        distance = self._chop_distance * (end - start) / (self.CHOP_IMPACT - self.CHOP_WINDUP)
        old_x, old_y = self.x, self.foot_y
        self.x, self.foot_y = move_position(
            (old_x, old_y), FACING_AXES[self.facing], distance,
            foot_offset_y=0, max_step=6, can_move=can_step,
        )
        if hypot(self.x - old_x, self.foot_y - old_y) < distance - 1e-6:
            self._chop_destination = (self.x, self.foot_y)
            self._chop_distance = 0.0

    def _chop_bounds(self, x, foot_y):
        offset_x, offset_y = self.CHOP_CONTACT[self.facing]
        x, y = x + offset_x, foot_y + offset_y
        return BoundingBox(x - self.CHOP_IMPACT_HALF_WIDTH, y - self.CHOP_IMPACT_HALF_HEIGHT,
                           x + self.CHOP_IMPACT_HALF_WIDTH, y + self.CHOP_IMPACT_HALF_HEIGHT)

    def attack_box(self):
        if self._attack is not self._chop:
            return super().attack_box()
        if self._attack_time is not None and self._attack_frame() == self._chop.hit_frame:
            return self._chop_bounds(self.x, self.foot_y)
        return None

    def _draw_trail(self, frame, x, y):
        if self._attack is self._chop and frame >= self._chop.hit_frame:
            offset_x, offset_y = self.CHOP_TRAIL_OFFSET[self.facing]
            x, y = x + offset_x, y + offset_y
        super()._draw_trail(frame, x, y)

    def draw_chop_warning(self, camera):
        if self._attack_time is None or self._attack is not self._chop or self._attack_time >= self.CHOP_IMPACT:
            return
        x, y = self._chop_start
        end_x, end_y = self._chop_destination
        half_width = self.CHOP_LANE_HALF_WIDTH
        horizontal = self.facing in (LEFT, RIGHT)
        offset_x, offset_y = self.CHOP_CONTACT[self.facing]
        if horizontal:
            lane = BoundingBox(min(x, end_x + offset_x), y - half_width,
                               max(x, end_x + offset_x), y + half_width)
        else:
            lane = BoundingBox(x - half_width, min(y, end_y + offset_y),
                               x + half_width, max(y, end_y + offset_y))
        for box, color in ((lane, (182, 68, 39)), (self._chop_bounds(end_x, end_y), (238, 128, 65))):
            left, bottom = camera.project(box.left, box.bottom)
            right, top = camera.project(box.right, box.top)
            draw_rectangle(left, bottom, right, top, *color)


class ChopWarning:
    def __init__(self, boss):
        self.boss = boss

    def draw(self, camera):
        self.boss.draw_chop_warning(camera)
