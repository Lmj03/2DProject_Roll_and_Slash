from math import hypot, isclose, isfinite
from random import random

from pico2d import SDL_KEYDOWN, SDL_KEYUP, SDLK_1, SDLK_6, SDLK_LSHIFT, SDLK_a
from transitions import Machine

from buffs import BUFF_DURATION, BUFF_SPECS, BuffState
from camera import ScreenShake
from damage_popups import POPUP_DURATION, add_damage_popup, update_damage_popups
import player_movement as movement
from flash_strike import FlashPath, find_flash_landing
from forge_upgrades import FORGE_UPGRADES
from player_dash import PlayerDash
from player_rendering import DOWN_ATTACK_WIDTH_SCALE, PlayerRenderer
from save_game import saved_int, saved_number


class player:
    UP, RIGHT, DOWN, LEFT = movement.UP, movement.RIGHT, movement.DOWN, movement.LEFT
    MOVE_SPEED = 360.0  # Pixels per second.
    MAX_MOVE_STEP = 6.0
    IDLE_FRAME_TIME = 0.1
    RUN_FRAME_DISTANCE = 16.0  # World pixels per run frame.
    RUN_FRAME_COUNT = 10
    ATTACK_FRAME_TIME = 0.05
    ATTACK_FRAME_COUNT = 10
    ATTACK_STARTUP_FRAMES = (5, 0, 7)  # Frames before the first hit of each swing.
    ATTACK_STARTUP_FRAME_TIME = 0.03
    ATTACK_RECOVERY_START_FRAMES = (9, 7, 9)  # First frame after the last active frame of each swing.
    ATTACK_RECOVERY_FRAME_TIME = 0.02
    SWORD_SKILL_TIMINGS = {
        'QUICK_THRUST': (0.05, 6),        # Frame time in seconds, frame count.
        'HORIZONTAL_SLASH': (0.065, 6),
        'DASH_CHOP': (0.06, 8),
        'PARRY': (0.065, 5),
        'PARRY_COUNTER': (0.052, 5),
        'SWORD_SPIN': (0.05, 8),
        'FLASH_STRIKE': (0.06, 4),
    }
    ATTACK_STATES = ('ATTACK', *SWORD_SKILL_TIMINGS)
    DASH_CHOP_DISTANCE = 96.0  # World pixels on open ground.
    PARRY_SKILL_INDEX = 3
    PARRY_ACTIVE_FRAMES = (1, 2)
    PARRY_STUN_DURATION = 1.0
    SPIN_DURATION = 2.0
    SPIN_HIT_INTERVAL = 0.25
    SPIN_DAMAGE_MULTIPLIER = 0.25
    FLASH_STRIKE_DISTANCE = 350.0
    FLASH_STRIKE_HALF_WIDTH = 22.0
    FLASH_STRIKE_DAMAGE_MULTIPLIER = 3.0
    DASH_CHOP_MOVE_FRAMES = (2, 4)  # Start moving on frame 2 and plant the feet on frame 4.
    ANIMATION_EPSILON = 1e-9  # Tolerance for floating-point frame boundaries.
    HIT_FLASH_TIME = 0.16
    DEFENSE_DAMAGE_SCALE = 100.0
    HIT_STOP_TIMES = {
        'ATTACK': 0.060,
        'QUICK_THRUST': 0.060,
        'HORIZONTAL_SLASH': 0.060,
        'DASH_CHOP': 0.100,
        'PARRY_COUNTER': 0.100,
        'FLASH_STRIKE': 0.080,
    }
    DAMAGE_POPUP_TIME = POPUP_DURATION
    FOOT_OFFSET_Y = 36  # Distance below the center of an unscaled sprite.
    STARTING_MAX_HP = 100
    STARTING_ATTACK_POWER = 50
    STARTING_CRIT_DAMAGE = 1.50
    SAVED_STATS = ('max_hp', 'base_attack_power', 'base_crit_chance', 'crit_damage_multiplier',
                   'base_defense', 'base_move_speed')

    def __init__(self):
        self.max_hp = self.STARTING_MAX_HP
        self.hp = self.max_hp
        self.coin_count = 0
        self.hit_flash_remaining = 0.0
        self.hit_stop_remaining = 0.0
        self._last_hit_feedback_attack_id = None
        self.hit_shake = ScreenShake()
        self.damage_popups = []
        self.buffs = BuffState()
        self.base_attack_power = self.STARTING_ATTACK_POWER
        self.base_crit_chance = 0.30  # Probability from 0 to 1.
        self.crit_damage_multiplier = self.STARTING_CRIT_DAMAGE
        self.base_defense = 50
        self.base_move_speed = self.MOVE_SPEED  # Pixels per second.
        # Skill order: thrust, sweep, dash, counter, spin, flash. Caps are provisional.
        self.sword_max_stacks = (5, 4, 3, 3, 2, 2)
        self.sword_stacks = [0] * 6
        self.in_lobby = True
        self.buff_dice_type = 'attack'
        self.extra_buff_dice_type = None
        self.dice_cooldown_reduction = 0.0
        self.forge_crit_bonus = 0.0
        self.buff_dice_capacity = 1
        self.forge_purchases = {}
        self.x = 400
        self.y = 300
        self.frame = 0
        self._animation_time = 0.0
        self._run_distance = 0.0
        self._attack_key_down = False
        self._attack_queued = False
        self._parry_queued = False
        self._dash_queued = False
        self.dash = PlayerDash()
        self.attack_combo = 0
        self.attack_id = 0
        self.flash_path = None
        self.renderer = PlayerRenderer()
        self.dir = self.UP
        self.pressed_keys = set()
        self.move_x = 0
        self.move_y = 0
        self.machine = Machine(
            model=self,
            states=['IDLE', 'RUN', 'DASH', *self.ATTACK_STATES],
            transitions=[
                {'trigger': 'start_running', 'source': 'IDLE', 'dest': 'RUN'},
                {'trigger': 'stop_running', 'source': 'RUN', 'dest': 'IDLE'},
                {'trigger': 'start_dash', 'source': ['IDLE', 'RUN'], 'dest': 'DASH', 'after': '_begin_dash'},
                {'trigger': 'stop_dash', 'source': 'DASH', 'dest': 'IDLE'},
                {'trigger': 'start_attack', 'source': ['IDLE', 'RUN'], 'dest': 'ATTACK'},
                {'trigger': 'chain_attack', 'source': 'ATTACK', 'dest': 'ATTACK'},
                {'trigger': 'start_quick_thrust', 'source': ['IDLE', 'RUN'], 'dest': 'QUICK_THRUST'},
                {'trigger': 'start_horizontal_slash', 'source': ['IDLE', 'RUN'], 'dest': 'HORIZONTAL_SLASH'},
                {'trigger': 'start_dash_chop', 'source': ['IDLE', 'RUN'], 'dest': 'DASH_CHOP'},
                {'trigger': 'start_parry', 'source': ['IDLE', 'RUN'], 'dest': 'PARRY'},
                {'trigger': 'start_parry_counter', 'source': 'PARRY', 'dest': 'PARRY_COUNTER'},
                {'trigger': 'start_sword_spin', 'source': ['IDLE', 'RUN'], 'dest': 'SWORD_SPIN'},
                {'trigger': 'start_flash_strike', 'source': ['IDLE', 'RUN'], 'dest': 'FLASH_STRIKE'},
                {'trigger': 'stop_attack', 'source': list(self.ATTACK_STATES), 'dest': 'IDLE'},
            ],
            initial='IDLE',
            auto_transitions=False,
            after_state_change='_reset_animation',
        )

    def __getstate__(self):
        return {
            'stats': {name: getattr(self, name) for name in self.SAVED_STATS},
            'hp': self.hp,
            'coin_count': self.coin_count,
            'position': (self.x, self.y),
            'direction': self.dir,
            'sword_stacks': tuple(self.sword_stacks),
            'buff_dice_type': self.buff_dice_type,
            'extra_buff_dice_type': self.extra_buff_dice_type,
            'active_buffs': tuple((buff.kind, buff.face, buff.remaining) for buff in self.buffs.effects),
            'forge_purchases': dict(self.forge_purchases),
            'dice_cooldown_reduction': self.dice_cooldown_reduction,
            'forge_crit_bonus': self.forge_crit_bonus,
            'attack_combo': self.attack_combo,
        }

    def __setstate__(self, state):
        stats = state['stats']
        for name in self.SAVED_STATS:
            setattr(self, name, saved_number(stats[name], 0, 1 if name == 'base_crit_chance' else float('inf')))
        if self.max_hp <= 0:
            raise ValueError('Saved max health must be positive.')
        self.hp = saved_number(state['hp'], 0, self.max_hp)
        self.coin_count = saved_int(state.get('coin_count', 0), 0, 2**63 - 1)
        x, y = state['position']
        self.x, self.y = saved_number(x), saved_number(y)
        self.dir = saved_int(state['direction'], 0, len(movement.FACING_AXES) - 1)
        stacks = state['sword_stacks']
        if len(stacks) != len(self.sword_max_stacks):
            raise ValueError('Unexpected sword stack count.')
        self.sword_stacks[:] = [saved_int(count, 0, cap) for count, cap in zip(stacks, self.sword_max_stacks)]
        kind = state['buff_dice_type']
        if kind not in BUFF_SPECS:
            raise ValueError('Unknown saved buff die.')
        self.buff_dice_type = kind
        purchases = state.get('forge_purchases', ())
        purchased = set(purchases)
        upgrades = {upgrade.attribute: upgrade for upgrade in FORGE_UPGRADES}
        if not purchased <= upgrades.keys():
            raise ValueError('Unknown saved upgrade.')
        # One-time upgrades in older saves gave 10% cooldown reduction and 5 pp critical chance.
        previous_cooldown = 0.10 if 'dice_cooldown_reduction' in purchased else 0.0
        previous_crit = 0.05 if 'base_crit_chance' in purchased else 0.0
        self.dice_cooldown_reduction = saved_number(
            state.get('dice_cooldown_reduction', previous_cooldown), 0, upgrades['dice_cooldown_reduction'].limit,
        )
        self.forge_crit_bonus = saved_number(
            state.get('forge_crit_bonus', previous_crit), 0, min(upgrades['base_crit_chance'].limit, self.base_crit_chance),
        )
        self.buff_dice_capacity = (1 + upgrades['buff_dice_capacity'].amount
                                  if 'buff_dice_capacity' in purchased else 1)
        if isinstance(purchases, dict):
            self.forge_purchases = {
                attribute: saved_int(count, 1, 2**63 - 1)
                for attribute, count in purchases.items()
            }
        else:
            self.forge_purchases = self._restore_legacy_forge_counts(state, purchased, upgrades)
        extra = state.get('extra_buff_dice_type')
        if self.buff_dice_capacity == 2:
            if extra not in BUFF_SPECS or extra == kind:
                raise ValueError('Invalid saved second buff die.')
        elif extra is not None:
            raise ValueError('Second buff die is unavailable.')
        self.extra_buff_dice_type = extra
        self.buffs.clear()
        records = state.get('active_buffs')
        if records is None:
            legacy = state.get('active_buff')
            records = () if legacy is None else (legacy,)
        if len(records) > self.buff_dice_capacity:
            raise ValueError('Too many saved buff effects.')
        for kind, face, duration in records:
            duration = saved_number(duration, 0, BUFF_DURATION)
            if duration > 0:
                self.buffs.apply(kind, face, keep_other=True).remaining = duration
        self.attack_combo = saved_int(state['attack_combo'], 0, len(self.ATTACK_STARTUP_FRAMES) - 1)

    def _restore_legacy_forge_counts(self, state, purchased, upgrades):
        # Recover counts from cumulative effects where older saves recorded only ownership.
        steps = {
            'base_attack_power': (self.base_attack_power - self.STARTING_ATTACK_POWER)
                                 / upgrades['base_attack_power'].amount,
            'max_hp': (self.max_hp - self.STARTING_MAX_HP) / upgrades['max_hp'].amount,
            'crit_damage_multiplier': (self.crit_damage_multiplier - self.STARTING_CRIT_DAMAGE)
                                      / upgrades['crit_damage_multiplier'].amount,
        }
        if 'dice_cooldown_reduction' in state:
            steps['dice_cooldown_reduction'] = self.dice_cooldown_reduction / upgrades['dice_cooldown_reduction'].amount
        if 'forge_crit_bonus' in state:
            amount = upgrades['base_crit_chance'].amount
            count = self.forge_crit_bonus / amount
            if self.forge_crit_bonus >= 0.05 and not isclose(count, round(count)):
                # A legacy 5 pp purchase can be followed by purchases of 3 pp each.
                count = 1 + (self.forge_crit_bonus - 0.05) / amount
            steps['base_crit_chance'] = count
        return {attribute: max(1, round(steps.get(attribute, 1))) for attribute in purchased}

    @property
    def buff_dice_types(self):
        if self.extra_buff_dice_type is None:
            return (self.buff_dice_type,)
        return self.buff_dice_type, self.extra_buff_dice_type

    def equip_buff_die(self, kind, slot):
        kinds = list(self.buff_dice_types)
        if kind in kinds:
            other = kinds.index(kind)
            kinds[other] = kinds[slot]
        kinds[slot] = kind
        self.buff_dice_type = kinds[0]
        if self.buff_dice_capacity > 1:
            self.extra_buff_dice_type = kinds[1]
            self.buffs.keep_equipped(kinds)

    def forge_upgrade_progress(self, upgrade):
        return getattr(self, upgrade.progress_attribute or upgrade.attribute)

    def forge_upgrade_gain(self, upgrade):
        if upgrade.limit is None:
            return upgrade.amount

        remaining = upgrade.limit - self.forge_upgrade_progress(upgrade)
        if upgrade.attribute == 'base_crit_chance':
            remaining = min(remaining, 1.0 - self.base_crit_chance)
        return max(0, min(upgrade.amount, round(remaining, 10)))

    def buy_forge_upgrade(self, index):
        upgrade = FORGE_UPGRADES[index]
        gain = self.forge_upgrade_gain(upgrade)
        if gain == 0 or self.coin_count < upgrade.cost:
            return False

        attribute = upgrade.attribute
        value = getattr(self, attribute) + gain
        setattr(self, attribute, round(value, 10) if upgrade.limit is not None else value)
        if upgrade.progress_attribute is not None:
            progress = self.forge_upgrade_progress(upgrade) + gain
            setattr(self, upgrade.progress_attribute, round(progress, 10))
        if attribute == 'max_hp':
            self.hp += gain
        elif attribute == 'buff_dice_capacity':
            self.extra_buff_dice_type = next(kind for kind in BUFF_SPECS if kind != self.buff_dice_type)
            self.buffs.keep_equipped(self.buff_dice_types)
        self.coin_count -= upgrade.cost
        self.forge_purchases[attribute] = self.forge_purchases.get(attribute, 0) + 1
        return True

    def revive(self):
        self.hp = self.max_hp
        self.sword_stacks[:] = [0] * len(self.sword_stacks)
        self.machine.set_state('IDLE')
        self.reset_inputs()
        self._reset_animation()
        self.dir = self.UP
        self.attack_combo = 0
        self.buffs.clear()
        self.dash = PlayerDash()
        self.damage_popups.clear()
        self.hit_flash_remaining = 0.0
        self.hit_stop_remaining = 0.0
        self.hit_shake.reset()

    def take_damage(self, amount, *, attacker=None, apply_defense=False):
        """Apply damage with optional armor reduction and a parry target."""
        if not isfinite(amount) or amount <= 0 or self.hp <= 0 or self.state == 'DASH':
            return 0
        if (attacker is not None and self.state == 'PARRY'
                and self.frame in self.PARRY_ACTIVE_FRAMES):
            self.start_parry_counter()
            damage, critical = self.roll_attack_damage()
            attacker.receive_parry(damage, self.PARRY_STUN_DURATION, critical=critical)
            self.confirm_hit()
            return 0
        if apply_defense:
            scale = self.DEFENSE_DAMAGE_SCALE
            amount *= scale / (scale + max(0.0, self.defense))
        damage = min(self.hp, amount)
        self.hp = max(0, self.hp - damage)
        if self.hp == 0:
            self.sword_stacks[:] = [0] * len(self.sword_stacks)
        self.hit_flash_remaining = self.HIT_FLASH_TIME
        add_damage_popup(self.damage_popups, damage, self.x, self.y + 55, self.DAMAGE_POPUP_TIME)
        return damage

    def roll_attack_damage(self, multiplier=1.0):
        damage = self.attack_power * multiplier
        critical = random() < self.crit_chance
        if critical:
            damage *= self.crit_damage_multiplier
        return damage, critical

    def confirm_hit(self):
        direction = movement.FACING_AXES[self.dir]
        if self.state == 'SWORD_SPIN':
            # Each spin contact gives a gentler jolt without interrupting movement.
            self.hit_shake.start(direction, strength=2, duration=0.09)
        elif self._last_hit_feedback_attack_id != self.attack_id:
            self.hit_stop_remaining = self.HIT_STOP_TIMES.get(self.state, 0.0)
            self.hit_shake.start(direction, strength=4, duration=0.14)
            self._last_hit_feedback_attack_id = self.attack_id

    @property
    def attack_power(self):
        return self.buffs.value('attack_power', self.base_attack_power)

    @property
    def crit_chance(self):
        return self.buffs.value('crit_chance', self.base_crit_chance)

    @property
    def defense(self):
        return self.buffs.value('defense', self.base_defense)

    @property
    def move_speed(self):
        return self.buffs.value('move_speed', self.base_move_speed)

    def _reset_animation(self):
        self.frame = 0
        self._animation_time = 0.0
        self._run_distance = 0.0
        self._attack_queued = False
        self._parry_queued = False
        self._dash_queued = False
        if self.state in self.ATTACK_STATES:
            self.attack_id += 1
        self.flash_path = None

    def reset_inputs(self):
        self.pressed_keys.clear()
        self._attack_key_down = False
        self._attack_queued = False
        self._parry_queued = False
        self._dash_queued = False
        self._sync_movement()

    def handle_events(self, event):
        if event.type not in (SDL_KEYDOWN, SDL_KEYUP):
            return

        if event.key == SDLK_LSHIFT:
            if event.type == SDL_KEYDOWN and self.hp > 0 and self.dash.ready:
                if self.state in ('IDLE', 'RUN'):
                    self.start_dash()
                elif self.state == 'ATTACK':
                    self._dash_queued = True
            return

        if event.key == SDLK_a:
            if event.type == SDL_KEYUP:
                self._attack_key_down = False
            elif not self._attack_key_down:
                self._attack_key_down = True
                if self.state in ('IDLE', 'RUN'):
                    self.start_attack()
                elif self.state == 'ATTACK':
                    self._attack_queued = True
            return

        if event.type == SDL_KEYDOWN and SDLK_1 <= event.key <= SDLK_6:
            index = event.key - SDLK_1
            if index == self.PARRY_SKILL_INDEX and self.state == 'ATTACK':
                self._parry_queued = True
                return
            skill_starters = {
                0: self.start_quick_thrust,
                1: self.start_horizontal_slash,
                2: self.start_dash_chop,
                self.PARRY_SKILL_INDEX: self.start_parry,
                4: self.start_sword_spin,
                5: self.start_flash_strike,
            }
            self._try_sword_skill(index, skill_starters[index])
            return

        if event.key not in movement.MOVEMENT_KEYS:
            return

        if event.type == SDL_KEYDOWN:
            self.pressed_keys.add(event.key)
        else:
            self.pressed_keys.discard(event.key)

        if self.state == 'DASH' or (self.state in self.ATTACK_STATES and self.state != 'SWORD_SPIN'):
            return
        self._sync_movement()

    def _can_use_sword_skill(self, index):
        return self.in_lobby or self.sword_stacks[index] > 0

    def _try_sword_skill(self, index, start_skill):
        if self.state not in ('IDLE', 'RUN') or not self._can_use_sword_skill(index):
            return
        start_skill()
        if not self.in_lobby:
            self.sword_stacks[index] -= 1

    def _sync_movement(self):
        self.move_x, self.move_y = movement.movement_axes(self.pressed_keys)
        if self.move_x or self.move_y:
            if self.move_x:
                self.dir = self.RIGHT if self.move_x > 0 else self.LEFT
            else:
                self.dir = self.UP if self.move_y > 0 else self.DOWN
            if self.state == 'IDLE':
                self.start_running()
        elif self.state == 'RUN':
            self.stop_running()

    def update(self, delta_time, can_move=None):
        if delta_time <= 0:
            return

        self.hit_flash_remaining = max(0.0, self.hit_flash_remaining - delta_time)
        update_damage_popups(self.damage_popups, delta_time)

        # Split at expiry so movement uses the buff only for its actual remaining time.
        while delta_time > 0 and self.buffs.effects:
            active_time = min(delta_time, self.buffs.next_expiry)
            self._update_motion(active_time, can_move)
            self.buffs.update(active_time)
            delta_time -= active_time
        if delta_time > 0:
            self._update_motion(delta_time, can_move)

    def _update_motion(self, delta_time, can_move):
        self.dash.update(delta_time)
        if self.state != 'RUN':
            self._animation_time += delta_time
        if self.state == 'ATTACK':
            delta_time = self._advance_normal_attack(delta_time)
            if delta_time is None:
                return
        if self.state == 'DASH':
            delta_time = self.dash.advance(
                delta_time,
                move=lambda distance: self._move_along(self.dash.axes, distance, can_move),
                position=lambda: (self.x, self.y),
            )
            if delta_time is None:
                return
            self.stop_dash()
            self._sync_movement()
            self._animation_time = delta_time
        if self.state in self.SWORD_SKILL_TIMINGS:
            frame_time, frame_count = self.SWORD_SKILL_TIMINGS[self.state]
            if self.state == 'DASH_CHOP':
                self._advance_dash_chop(delta_time, frame_time, can_move)
            duration = frame_time * frame_count
            if self.state == 'SWORD_SPIN':
                duration = self.SPIN_DURATION
                if self.move_x or self.move_y:
                    # Apply only the movement up to the end of the spin on a crossing update.
                    active = min(delta_time, max(0.0, duration - (self._animation_time - delta_time)))
                    self._move_along((self.move_x, self.move_y), self.move_speed * active, can_move)
            if self._animation_time < duration - self.ANIMATION_EPSILON:
                self.frame = int((self._animation_time + self.ANIMATION_EPSILON) / frame_time) % frame_count
                return

            # Use the rest of this frame after the attack for idle or resumed movement.
            delta_time = max(0.0, self._animation_time - duration)
            self.stop_attack()
            self._sync_movement()
            self._animation_time = delta_time

        if self.state == 'RUN':
            self._advance_run(delta_time, can_move)
            return

        self._animation_time %= self.IDLE_FRAME_TIME * 6
        self.frame = int((self._animation_time + self.ANIMATION_EPSILON) / self.IDLE_FRAME_TIME) % 6

    def _advance_run(self, delta_time, can_move):
        start_x, start_y = self.x, self.y
        self._move_along((self.move_x, self.move_y), self.move_speed * delta_time, can_move)
        moved = hypot(self.x - start_x, self.y - start_y)
        cycle_distance = self.RUN_FRAME_DISTANCE * self.RUN_FRAME_COUNT
        self._run_distance = (self._run_distance + moved) % cycle_distance
        self.frame = int((self._run_distance + self.ANIMATION_EPSILON) /
                         self.RUN_FRAME_DISTANCE) % self.RUN_FRAME_COUNT

    def _advance_normal_attack(self, delta_time):
        while True:
            startup_frames = self.ATTACK_STARTUP_FRAMES[self.attack_combo]
            recovery_frame = self.ATTACK_RECOVERY_START_FRAMES[self.attack_combo]
            startup_end = startup_frames * self.ATTACK_STARTUP_FRAME_TIME
            recovery_start = startup_end + (recovery_frame - startup_frames) * self.ATTACK_FRAME_TIME
            duration = recovery_start + (self.ATTACK_FRAME_COUNT - recovery_frame) * self.ATTACK_RECOVERY_FRAME_TIME
            elapsed = self._animation_time + self.ANIMATION_EPSILON
            if elapsed < startup_end:
                self.frame = int(elapsed / self.ATTACK_STARTUP_FRAME_TIME)
                return None
            if elapsed < recovery_start:
                self.frame = startup_frames + int((elapsed - startup_end) / self.ATTACK_FRAME_TIME)
                return None

            parry = self._parry_queued and self._can_use_sword_skill(self.PARRY_SKILL_INDEX)
            dash = self._dash_queued and self.hp > 0
            move = not self._attack_queued and any(movement.movement_axes(self.pressed_keys))
            cancel_recovery = parry or dash or move
            if elapsed < duration and not cancel_recovery:
                self.frame = recovery_frame + int((elapsed - recovery_start) / self.ATTACK_RECOVERY_FRAME_TIME)
                return None

            # A cancel typed during recovery takes effect now. Only carry time from this update.
            transition_time = recovery_start if cancel_recovery else duration
            delta_time = min(delta_time, max(0.0, self._animation_time - transition_time))
            self.attack_combo = (self.attack_combo + 1) % len(self.ATTACK_RECOVERY_START_FRAMES)
            if self._attack_queued and not (parry or dash):
                self._sync_movement()
                self.chain_attack()
                self._animation_time = delta_time
                continue

            self.stop_attack()
            self._sync_movement()
            if parry:
                self._try_sword_skill(self.PARRY_SKILL_INDEX, self.start_parry)
            elif dash:
                self.start_dash()
            self._animation_time = delta_time
            return delta_time

    def _begin_dash(self):
        self._sync_movement()
        axes = (self.move_x, self.move_y)
        if axes == (0, 0):
            axes = movement.FACING_AXES[self.dir]
        self.dash.start(axes, self.dir)

    def resolve_flash_strike(self, can_travel, can_land):
        start = (self.x, self.y)
        end = find_flash_landing(start, movement.FACING_AXES[self.dir], self.FLASH_STRIKE_DISTANCE,
                                 can_travel=can_travel, can_land=can_land, foot_offset_y=self.FOOT_OFFSET_Y)
        self.x, self.y = end
        self.flash_path = FlashPath(start, end, self.FLASH_STRIKE_HALF_WIDTH)

    def _advance_dash_chop(self, delta_time, frame_time, can_move):
        start_frame, plant_frame = self.DASH_CHOP_MOVE_FRAMES
        start_time = start_frame * frame_time
        plant_time = plant_frame * frame_time
        # Count only the part of the update spent dashing, including slow frames.
        dash_time = min(self._animation_time, plant_time) - max(self._animation_time - delta_time, start_time)
        if dash_time > 0:
            distance = self.DASH_CHOP_DISTANCE * dash_time / (plant_time - start_time)
            self._move_along(movement.FACING_AXES[self.dir], distance, can_move)

    def _move_along(self, axes, distance, can_move):
        self.x, self.y = movement.move_position(
            (self.x, self.y), axes, distance,
            can_move=can_move, foot_offset_y=self.FOOT_OFFSET_Y, max_step=self.MAX_MOVE_STEP,
        )

    def draw(self, camera=None):
        self.renderer.draw(self, camera)
