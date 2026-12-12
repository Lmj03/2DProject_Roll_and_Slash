from bisect import bisect_right
from math import atan2, hypot

from asset_manager import load_image
from boss_seal_sanctum import RELEASE_BAND, RELEASE_CENTER, RELEASE_RADII, chase_waypoint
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
    SHOW_OVERHEAD_HEALTH_BAR = False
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

    SEAL_RANGE = 420
    SEAL_STILL_TIME = 0.40
    SEAL_STILL_RADIUS = 12
    SEAL_PLANT = 0.30
    SEAL_BURST = 1.10
    SEAL_FRAME_ENDS = (0.14, SEAL_PLANT, 0.56, SEAL_BURST, 1.23, 1.58)
    SEAL_GROUND_FRAMES = (SEAL_PLANT, 0.54, 0.82, SEAL_BURST, 1.23, 1.41)
    SEAL_WIDTH, SEAL_HEIGHT = 240, 200
    SEAL_RADIUS_X, SEAL_RADIUS_Y = 78, 45
    SEAL_DAMAGE = 40
    SEAL_RECOVERY = 1.05
    SEAL_COOLDOWN = 4.5

    RELEASE_HP_RATIO = 0.5
    RELEASE_BURST = 1.0
    RELEASE_FRAME_ENDS = (0.23, 0.54, RELEASE_BURST, 1.15, 1.36, 1.78)
    RELEASE_WIDTH, RELEASE_HEIGHT = 640, 440
    RELEASE_DAMAGE = 60
    RELEASE_RECOVERY = 1.2
    RELEASE_COOLDOWN = 9.0

    def __init__(self, position):
        super().__init__(position)
        art = 'asset/monsters/sealed_general'
        self._chop = SwordAttack(
            load_image(f'{art}/chop.png'), load_image(f'{art}/flash_chop.png'),
            load_image(f'{art}/chop_ud.png'), load_image(f'{art}/chop_lr.png'),
            self.CHOP_FRAME_ENDS, self.CHOP_DAMAGE, self.CHOP_RECOVERY,
            hit_frame=4, trail_start=3, trail_frames=3,
        )
        self._chop_warning_lane = load_image(f'{art}/chop_warning_lane.png')
        self._chop_warning_impact = load_image(f'{art}/chop_warning_impact.png')
        self._chop_cooldown = 0.0
        self._seal = SwordAttack(
            load_image(f'{art}/seal.png'), load_image(f'{art}/flash_seal.png'),
            None, None, self.SEAL_FRAME_ENDS, self.SEAL_DAMAGE, self.SEAL_RECOVERY,
            hit_frame=4, trail_start=0, trail_frames=0,
        )
        self._seal_ground = load_image(f'{art}/seal_ground.png')
        self._seal_cooldown = 0.0
        self._seal_target = None
        self._player_anchor = None
        self._player_still_time = 0.0
        self._release = SwordAttack(
            load_image(f'{art}/release.png'), load_image(f'{art}/flash_release.png'),
            None, None, self.RELEASE_FRAME_ENDS, self.RELEASE_DAMAGE, self.RELEASE_RECOVERY,
            hit_frame=3, trail_start=0, trail_frames=0,
        )
        self._release_ring = load_image(f'{art}/release_ring.png')
        self._release_cooldown = 0.0

    def update(self, delta_time):
        super().update(delta_time)
        self._chop_cooldown = max(0.0, self._chop_cooldown - delta_time)
        self._seal_cooldown = max(0.0, self._seal_cooldown - delta_time)
        self._release_cooldown = max(0.0, self._release_cooldown - delta_time)

    def act(self, player, delta_time, can_move):
        position = (player.x, player.y - player.FOOT_OFFSET_Y)
        anchor = self._player_anchor
        if anchor is None or hypot(position[0] - anchor[0], position[1] - anchor[1]) > self.SEAL_STILL_RADIUS:
            self._player_anchor = position
            self._player_still_time = 0.0
        else:
            self._player_still_time += delta_time
        super().act(player, delta_time, can_move)

    def _chase(self, dx, dy, distance, delta_time, can_step):
        x, y = chase_waypoint(self.x, self.foot_y, self.x + dx, self.foot_y + dy)
        dx, dy = x - self.x, y - self.foot_y
        self.facing = self._facing_toward(dx, dy)
        super()._chase(dx, dy, hypot(dx, dy), delta_time, can_step)

    def _try_attack(self, body, dx, dy, can_move):
        if (self.hp <= self.MAX_HP * self.RELEASE_HP_RATIO
                and self._cooldown <= 0 and self._release_cooldown <= 0):
            self._release_cooldown = self.RELEASE_COOLDOWN
            self._start_attack(self._release)
            return True
        target = self.x + dx, self.foot_y + dy
        if chase_waypoint(self.x, self.foot_y, *target) != target:
            return False
        distance = hypot(dx, dy)
        if (self._cooldown <= 0 and self._seal_cooldown <= 0 and distance <= self.SEAL_RANGE
                and self._player_still_time >= self.SEAL_STILL_TIME):
            self._seal_cooldown = self.SEAL_COOLDOWN
            self._seal_target = None
            self._start_attack(self._seal)
            return True
        if distance < self.CHOP_RANGE[0]:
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
        if self._attack is self._release:
            self._advance_release(player, delta_time, can_move)
            return
        if self._attack is self._seal:
            self._advance_seal(player, delta_time, can_move)
            return
        if self._attack is self._chop:
            player_foot_y = player.y - player.FOOT_OFFSET_Y
            self._advance_chop_dash(delta_time, self._movement_check(player.x, player_foot_y, can_move))
            body = self._player_footbox(player.x, player_foot_y)
        super()._advance_attack(player, body, delta_time, can_move)

    @staticmethod
    def _player_footbox(x, y):
        return BoundingBox(x - FOOT_RADIUS, y - FOOT_RADIUS, x + FOOT_RADIUS, y + FOOT_RADIUS)

    def _advance_seal(self, player, delta_time, can_move):
        started = self._attack_time + 1e-9
        end = started + delta_time
        x, y = player.x, player.y - player.FOOT_OFFSET_Y
        if self._seal_target is None and end >= self.SEAL_PLANT:
            self._seal_target = (x, y)
        # A ground burst hits once at ignition and has no attacker for the sword parry.
        if started < self.SEAL_BURST <= end and self._seal_bounds().ellipse_overlaps(self._player_footbox(x, y)):
            player.take_damage(self._seal.damage, apply_defense=True)
        super()._advance_attack(player, None, delta_time, can_move)

    def _advance_release(self, player, delta_time, can_move):
        started = self._attack_time + 1e-9
        if started < self.RELEASE_BURST <= started + delta_time:
            center_x, center_y = RELEASE_CENTER
            radius_x, radius_y = RELEASE_RADII
            foot_y = player.y - player.FOOT_OFFSET_Y
            ratio = hypot((player.x - center_x) / radius_x, (foot_y - center_y) / radius_y)
            inner, outer = RELEASE_BAND
            if inner <= ratio <= outer:
                player.take_damage(self._release.damage, apply_defense=True)
        super()._advance_attack(player, None, delta_time, can_move)

    def _seal_bounds(self):
        x, y = self._seal_target
        return BoundingBox(x - self.SEAL_RADIUS_X, y - self.SEAL_RADIUS_Y,
                           x + self.SEAL_RADIUS_X, y + self.SEAL_RADIUS_Y)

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
        # The arena ring has a clear center, so it has no single rectangular hitbox.
        if self._attack is self._release:
            return None
        if self._attack is self._seal:
            if self._attack_time is not None and self._attack_frame() == self._seal.hit_frame:
                return self._seal_bounds()
            return None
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

    def draw_ground_effects(self, camera):
        if self._attack_time is None:
            return
        if self._attack is self._release:
            x, y = camera.project(*RELEASE_CENTER)
            frame = self._attack_frame()
            self._release_ring.clip_draw(frame * self.RELEASE_WIDTH, 0,
                                         self.RELEASE_WIDTH, self.RELEASE_HEIGHT, x, y)
        elif self._attack is self._seal and self._seal_target is not None:
            frame = bisect_right(self.SEAL_GROUND_FRAMES, self._attack_time + 1e-9) - 1
            if frame >= 0:
                x, y = camera.project(*self._seal_target)
                self._seal_ground.clip_draw(frame * self.SEAL_WIDTH, 0, self.SEAL_WIDTH, self.SEAL_HEIGHT, x, y)
        elif self._attack is self._chop and self._attack_time < self.CHOP_IMPACT:
            self._draw_chop_warning(camera)

    def _draw_chop_warning(self, camera):
        start_x, start_y = self._chop_start
        impact = self._chop_bounds(*self._chop_destination)
        impact_x = (impact.left + impact.right) / 2
        impact_y = (impact.bottom + impact.top) / 2
        axis_x, axis_y = FACING_AXES[self.facing]
        along = (impact_x - start_x) * axis_x + (impact_y - start_y) * axis_y
        half_impact = self.CHOP_IMPACT_HALF_WIDTH if axis_x else self.CHOP_IMPACT_HALF_HEIGHT
        lane_length = max(1, round(along - half_impact + 3))
        lane_x = start_x + axis_x * lane_length / 2
        lane_y = start_y + axis_y * lane_length / 2
        self._chop_warning_lane.composite_draw(
            atan2(axis_y, axis_x), '', *camera.project(lane_x, lane_y),
            lane_length, self.CHOP_LANE_HALF_WIDTH * 2,
        )
        self._chop_warning_impact.draw(
            *camera.project(impact_x, impact_y),
            impact.right - impact.left, impact.top - impact.bottom,
        )


class BossGroundEffects:
    def __init__(self, boss):
        self.boss = boss

    def draw(self, camera):
        self.boss.draw_ground_effects(camera)
