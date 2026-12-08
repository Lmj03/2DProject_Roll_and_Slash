from player_movement import DOWN, LEFT, RIGHT, UP
from sword_enemy import SwordEnemy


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
    AGGRO_RADIUS = 315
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
