from bounding_box import BoundingBox
from collision import _polygon_location
from map_layout import depth_sprite_placement, load_layout, patrol_areas, patrol_routes, points


_LAYOUT = load_layout('stage_02_talisman_gallery')
_AREAS = patrol_areas(_LAYOUT)
_OBSTACLES = _LAYOUT['obstacles']

SIZE = tuple(_LAYOUT['map']['size'])
ENTRY = tuple(_LAYOUT['map']['entry'])
FORECOURT_EXIT_AREA = BoundingBox(*_LAYOUT['doors']['forecourt_exit_area'])

WRAITH_PATROLS = patrol_routes(_LAYOUT, _AREAS, 'armored_wraith')
HOUND_PATROLS = patrol_routes(_LAYOUT, _AREAS, 'skull_hound')
STATUE_PATROLS = patrol_routes(_LAYOUT, _AREAS, 'talisman_statue')

WALKABLE = points(_LAYOUT['collision']['walkable'])
PILLARS = tuple(points(obstacle['footprint']) for obstacle in _OBSTACLES.values())
PILLAR_SPRITES = tuple(depth_sprite_placement(obstacle, SIZE[1]) for obstacle in _OBSTACLES.values())


def can_walk(x, foot_y):
    top_y = SIZE[1] - foot_y
    inside, near_edge = _polygon_location(x, top_y, WALKABLE)
    return inside and not near_edge and not any(
        any(_polygon_location(x, top_y, pillar)) for pillar in PILLARS
    )
