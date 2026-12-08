from bounding_box import BoundingBox
from collision import _polygon_location
from map_layout import depth_sprite_placement, load_layout, points, sprite_placement


NAME = 'boss_seal_sanctum'
_LAYOUT = load_layout(NAME)
SIZE = tuple(_LAYOUT['map']['size'])
ENTRY = tuple(_LAYOUT['map']['entry'])
BOSS_SPAWN = tuple(_LAYOUT['boss']['spawn'])
BOSS_PATROL_AREA = BoundingBox(*_LAYOUT['boss']['patrol_area'])
RETURN_AREA = BoundingBox(*_LAYOUT['doors']['return_to_lobby'])
WALKABLE = points(_LAYOUT['collision']['walkable'])
_GATE_LAYERS = _LAYOUT['obstacles']
GATE_LINTEL = sprite_placement(_GATE_LAYERS['gate_lintel'])
GATE_PIERS = tuple(depth_sprite_placement(layer, SIZE[1]) for layer in _GATE_LAYERS.values() if 'depth_y' in layer)


def can_walk(x, foot_y):
    inside, near_edge = _polygon_location(x, SIZE[1] - foot_y, WALKABLE)
    return inside and not near_edge
