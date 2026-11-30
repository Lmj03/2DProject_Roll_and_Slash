from asset_manager import ASSET_DIR, load_toml
from bounding_box import BoundingBox


MAPS = ASSET_DIR / 'maps'


def load_layout(name):
    return load_toml(MAPS / f'{name}.toml')


def points(vertices):
    return tuple(map(tuple, vertices))


def patrol_areas(layout):
    return {name: BoundingBox(*bounds) for name, bounds in layout.get('patrol_areas', {}).items()}


def patrol_routes(layout, areas, kind):
    patrols = layout.get('patrols', {}).get(kind, ())
    return tuple((areas[patrol['area']], points(patrol['waypoints'])) for patrol in patrols)


def sprite_placement(layer):
    return (layer['sprite'], *layer['image_origin'])


def depth_sprite_placement(layer, map_height):
    return (*sprite_placement(layer), map_height - layer['depth_y'])
