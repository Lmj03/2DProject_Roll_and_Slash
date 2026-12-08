from bounding_box import BoundingBox
from collision import _polygon_location
from map_layout import load_layout, points


NAME = 'boss_seal_sanctum'
_LAYOUT = load_layout(NAME)
SIZE = tuple(_LAYOUT['map']['size'])
ENTRY = tuple(_LAYOUT['map']['entry'])
RETURN_AREA = BoundingBox(*_LAYOUT['doors']['return_to_lobby'])
WALKABLE = points(_LAYOUT['collision']['walkable'])


def can_walk(x, foot_y):
    inside, near_edge = _polygon_location(x, SIZE[1] - foot_y, WALKABLE)
    return inside and not near_edge
