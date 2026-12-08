from bounding_box import BoundingBox
from collision import _polygon_location
from map_layout import depth_sprite_placement, load_layout, points, sprite_placement


NAME = 'boss_seal_sanctum'
_LAYOUT = load_layout(NAME)
SIZE = tuple(_LAYOUT['map']['size'])
ENTRY = tuple(_LAYOUT['map']['entry'])
BOSS_SPAWN = tuple(_LAYOUT['boss']['spawn'])
_RELEASE = _LAYOUT['boss']['release']
RELEASE_CENTER = tuple(_RELEASE['center'])
RELEASE_RADII = tuple(_RELEASE['radii'])
RELEASE_BAND = tuple(_RELEASE['band'])
_PASSAGES = tuple(
    (BoundingBox(*passage['bounds']), tuple(passage['opening']), tuple(passage['approach']))
    for passage in _LAYOUT['boss']['passages'].values()
)
RETURN_AREA = BoundingBox(*_LAYOUT['doors']['return_to_lobby'])
WALKABLE = points(_LAYOUT['collision']['walkable'])
_GATE_LAYERS = _LAYOUT['obstacles']
GATE_LINTEL = sprite_placement(_GATE_LAYERS['gate_lintel'])
GATE_PIERS = tuple(depth_sprite_placement(layer, SIZE[1]) for layer in _GATE_LAYERS.values() if 'depth_y' in layer)


def can_walk(x, foot_y):
    inside, near_edge = _polygon_location(x, SIZE[1] - foot_y, WALKABLE)
    return inside and not near_edge


def chase_waypoint(x, foot_y, target_x, target_y):
    # The south gate and north steps meet the main courtyard through narrow openings.
    for region, (opening_left, opening_right), approach in _PASSAGES:
        if region.contains(x, foot_y) and not region.contains(target_x, target_y):
            if not opening_left <= target_x <= opening_right:
                return approach
    for region, (opening_left, opening_right), approach in _PASSAGES:
        if region.contains(target_x, target_y) and not region.contains(x, foot_y):
            if not opening_left <= x <= opening_right:
                return approach
    return target_x, target_y
