from bounding_box import BoundingBox
from collision import _polygon_location
from map_layout import depth_sprite_placement, load_layout, patrol_areas, patrol_routes, points, sprite_placement


_LAYOUT = load_layout('stage_01_outer_fortress')
_AREAS = patrol_areas(_LAYOUT)
_OBSTACLES = _LAYOUT['obstacles']

SIZE = tuple(_LAYOUT['map']['size'])
ENTRY = tuple(_LAYOUT['map']['entry'])
RETURN_AREA = BoundingBox(*_LAYOUT['doors']['return_area'])
GALLERY_EXIT_AREA = BoundingBox(*_LAYOUT['doors']['gallery_exit_area'])

WRAITH_PATROLS = patrol_routes(_LAYOUT, _AREAS, 'armored_wraith')
HOUND_PATROLS = patrol_routes(_LAYOUT, _AREAS, 'skull_hound')
STATUE_PATROLS = patrol_routes(_LAYOUT, _AREAS, 'talisman_statue')

WALKABLE = points(_LAYOUT['collision']['walkable'])
GATE_LINTEL = sprite_placement(_OBSTACLES['gate_lintel'])
GATE_PIERS = tuple(depth_sprite_placement(layer, SIZE[1]) for layer in _OBSTACLES.values() if 'depth_y' in layer)


def can_walk(x, foot_y):
    inside, near_edge = _polygon_location(x, SIZE[1] - foot_y, WALKABLE)
    return inside and not near_edge
