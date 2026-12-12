from map_layout import load_layout, points, sprite_placement


_LAYOUT = load_layout('lobby')
_OBSTACLES = _LAYOUT['obstacles']
_WELL = _OBSTACLES['well']
_ANVIL = _OBSTACLES['anvil']

CANVAS_WIDTH, CANVAS_HEIGHT = _LAYOUT['map']['size']
PLAYER_START = tuple(_LAYOUT['map']['entry'])
NORTH_DOOR_AREA = tuple(_LAYOUT['doors']['north_door_area'])
NORTH_DOOR_RETURN = tuple(_LAYOUT['doors']['north_door_return'])
SOUTH_SAVE_AREA = tuple(_LAYOUT['doors']['south_save_area'])
FOOT_RADIUS = 9

CAMPFIRE_POSITION = tuple(_OBSTACLES['campfire']['position_world'])
CAMPFIRE_DAMAGE_RADII = tuple(_OBSTACLES['campfire']['damage_radii'])
TRAINING_DUMMY_POSITION = tuple(_OBSTACLES['training_dummy']['position_world'])
ANVIL_FOOTPRINT = tuple(_ANVIL['ellipse'])
ANVIL_INTERACTION_MARGIN = _ANVIL['interaction_margin']
ANVIL_PROMPT_POSITION = tuple(_ANVIL['prompt_world'])
WELL_FOOTPRINT = tuple(_WELL['ellipse'])
WELL_INTERACTION_MARGIN = _WELL['interaction_margin']
WELL_PROMPT_POSITION = tuple(_WELL['prompt_world'])

COURTYARD = points(_LAYOUT['collision']['walkable'])
FORGE_WALLS = tuple(points(wall) for wall in _LAYOUT['collision']['wall_polygons'])
SOLID_ELLIPSES = tuple(tuple(obstacle['ellipse']) for obstacle in _OBSTACLES.values() if 'ellipse' in obstacle)

BACKGROUND_SPRITES = tuple(map(sprite_placement, _LAYOUT['layers']['background']))
FORGE_OBJECTS = (
    (*sprite_placement(_OBSTACLES['forge_pillar_left']), _OBSTACLES['forge_pillar_left']['depth_y']),
    (*sprite_placement(_OBSTACLES['forge_pillar_right']), _OBSTACLES['forge_pillar_right']['depth_y']),
    (*sprite_placement(_OBSTACLES['anvil']), ANVIL_FOOTPRINT[1]),
)
FOREGROUND_SPRITES = tuple(map(sprite_placement, _LAYOUT['layers']['foreground']))
