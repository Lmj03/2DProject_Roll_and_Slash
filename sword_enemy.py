from dataclasses import dataclass
from math import hypot

from pico2d import Image

from asset_manager import load_image
from bounding_box import BoundingBox
from enemy import Enemy
from player_movement import DOWN, LEFT, RIGHT, UP


@dataclass(frozen=True)
class SwordAttack:
    motion: Image
    flash: Image
    vertical_trail: Image | None
    horizontal_trail: Image | None
    frame_ends: tuple[float, ...]
    damage: int
    cooldown: float
    hit_frame: int
    trail_start: int
    trail_frames: int


class SwordEnemy(Enemy):
    """Chases and swings in a locked direction through a timed sword animation."""

    HIT_FRAME = 3
    TRAIL_FRAMES = 2
    TRAIL_BEHIND = ()
    SHADOW_SIZE = (49, 8)
    SHOW_OVERHEAD_HEALTH_BAR = True
    ROWS = {UP: 0, DOWN: 1, LEFT: 2, RIGHT: 3}

    def __init__(self, position, *, patrol=(), patrol_area=None):
        super().__init__(position, patrol=patrol, patrol_area=patrol_area)
        self._attack_hit = False

        self.walk_sheet = load_image(self.WALK_SHEET)
        self.walk_flash_sheet = load_image(self.WALK_FLASH_SHEET)
        self._sweep = SwordAttack(
            load_image(self.ATTACK_SHEET), load_image(self.ATTACK_FLASH_SHEET),
            load_image(self.VERTICAL_TRAIL), load_image(self.HORIZONTAL_TRAIL),
            self.ATTACK_FRAME_ENDS, self.ATTACK_DAMAGE, self.ATTACK_COOLDOWN,
            self.HIT_FRAME, self.HIT_FRAME, self.TRAIL_FRAMES,
        )
        self._attack = self._sweep

    @property
    def _sprite_y(self):
        return self.foot_y + self.FEET_TO_CENTER

    def act(self, player, delta_time, can_move):
        if delta_time <= 1e-9:
            return
        if self.hp <= 0 or self.stun_remaining > 0:
            self._attack_time = None
            return

        body = player.renderer.body_box(player) if player.hp > 0 else None
        if body is None:
            self._attack_time = None
        elif self._attack_time is not None:
            self._advance_attack(player, body, delta_time, can_move)
            return

        player_foot_y = player.y - player.FOOT_OFFSET_Y
        dx, dy = player.x - self.x, player_foot_y - self.foot_y
        distance = hypot(dx, dy)
        can_step = self._movement_check(player.x, player_foot_y, can_move)

        if body is None or distance > self.AGGRO_RADIUS or not self._in_patrol_area(player.x, player_foot_y):
            self._patrol_step(delta_time, can_step)
            return

        self.facing = self._facing_toward(dx, dy)
        if not self._try_attack(body, dx, dy, can_move):
            self._chase(dx, dy, distance, delta_time, can_step)

    def _chase(self, dx, dy, distance, delta_time, can_step):
        self._walk_toward(dx, dy, distance, self.MOVE_SPEED, delta_time, can_step)

    def _try_attack(self, body, dx, dy, can_move):
        # Use a small inset when deciding to swing, so the target is in reach before the wind-up.
        if not self._swing_bounds().expanded(-8).overlaps(body):
            return False
        self.walk_frame = 0
        if self._cooldown <= 0:
            self._start_attack(self._sweep)
        return True

    def _start_attack(self, attack):
        self._attack = attack
        self._attack_time = 0.0
        self._attack_hit = False
        self.walk_frame = 0

    def _advance_attack(self, player, body, delta_time, can_move):
        self._attack_time += delta_time
        if self._attack_time >= self._attack.frame_ends[-1] - 1e-9:
            self._attack_time = None
            self._cooldown = self._attack.cooldown
            return

        attack = self.attack_box()
        if not self._attack_hit and attack is not None and body is not None and attack.overlaps(body):
            self._attack_hit = True
            player.take_damage(self._attack.damage, attacker=self, apply_defense=True)

    def _attack_frame(self):
        return sum(self._attack_time + 1e-9 >= end for end in self._attack.frame_ends[:-1])

    def _trail_cell(self, attack):
        if self.facing in (UP, DOWN):
            return attack.vertical_trail, self.ROWS[self.facing], self.CELL_SIZE, self.TRAIL_LENGTH
        return attack.horizontal_trail, self.ROWS[self.facing] - 2, self.TRAIL_LENGTH, self.CELL_SIZE

    def _swing_bounds(self):
        _, _, width, height = self._trail_cell(self._sweep)
        left, bottom, right, top = self.TRAIL_BOUNDS[self.facing]
        scale = self.DRAW_SCALE
        x = self.x - width * scale / 2
        y = self._sprite_y - height * scale / 2
        box = BoundingBox(x + left * scale, y + bottom * scale, x + right * scale, y + top * scale)
        return box.expanded(-self.ATTACK_BOX_INSET)

    def attack_box(self):
        if self._attack_time is not None and self._attack_frame() == self._attack.hit_frame:
            return self._swing_bounds()
        return None

    def draw(self, camera=None):
        if self.hp > 0 or self.hit_flash_remaining > 0:
            x, y, foot_y = self.x, self._sprite_y, self.foot_y
            if camera is not None:
                x, y = camera.project(x, y)
                _, foot_y = camera.project(self.x, foot_y)
            self.shadow.draw(x, foot_y, *self.SHADOW_SIZE)
            attacking = self._attack_time is not None
            sheet = self._attack.motion if attacking else self.walk_sheet
            frame = self._attack_frame() if attacking else self.walk_frame
            cell = self.CELL_SIZE
            draw_size = round(cell * self.DRAW_SCALE)
            flash_sheet = self._attack.flash if attacking else self.walk_flash_sheet
            trail_start = self._attack.trail_start
            trail_active = attacking and trail_start <= frame < trail_start + self._attack.trail_frames
            trail_behind = self.facing in self.TRAIL_BEHIND
            if trail_active and trail_behind:
                self._draw_trail(frame, x, y)
            self._draw_body(sheet, flash_sheet, frame, self.ROWS[self.facing], cell, x, y, draw_size)
            if trail_active and not trail_behind:
                self._draw_trail(frame, x, y)
            if self.hp > 0 and self.SHOW_OVERHEAD_HEALTH_BAR:
                self._draw_health_bar(x, foot_y)
        self._draw_damage_popups(camera)

    def _draw_trail(self, frame, x, y):
        trail, row, width, height = self._trail_cell(self._attack)
        trail.clip_draw(frame * width, row * height, width, height, x, y,
                        round(width * self.DRAW_SCALE), round(height * self.DRAW_SCALE))
