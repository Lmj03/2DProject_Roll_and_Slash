from player_movement import DOWN, LEFT, RIGHT, UP
from sword_enemy import SwordEnemy


class ArmoredWraith(SwordEnemy):
    WALK_SHEET = 'asset/m1.png'
    ATTACK_SHEET = 'asset/m1_attack.png'
    WALK_FLASH_SHEET = 'asset/hit_flash/m1.png'
    ATTACK_FLASH_SHEET = 'asset/hit_flash/m1_attack.png'
    VERTICAL_TRAIL = 'asset/m1_attack_udtrail.png'
    HORIZONTAL_TRAIL = 'asset/m1_attack_lrtrail.png'
    TRAIL_LENGTH = 180

    CELL_SIZE = 100
    DRAW_SCALE = 1.2
    FEET_TO_CENTER = 44
    # Wind-up varies per frame. The fourth frame is the hit; the fifth is the fading trail.
    ATTACK_FRAME_ENDS = (0.10, 0.20, 0.35, 0.45, 0.55, 0.65)
    ATTACK_COOLDOWN = 0.45
    ATTACK_DAMAGE = 12
    ATTACK_BOX_INSET = 5  # World pixels from each edge.
    MAX_HP = 200
    AGGRO_RADIUS = 190
    MOVE_SPEED = 100

    ROWS = {UP: 0, DOWN: 1, LEFT: 2, RIGHT: 3}
    # Fourth-frame alpha bounds in each trail cell, in Pico2d's bottom-left coordinates.
    TRAIL_BOUNDS = {
        UP: (6, 114, 94, 164),
        DOWN: (6, 14, 94, 72),
        LEFT: (8, 12, 66, 84),
        RIGHT: (116, 12, 172, 84),
    }
