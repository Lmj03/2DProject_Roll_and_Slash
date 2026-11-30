from pathlib import Path
import tomllib

from bounding_box import BoundingBox


MAPS = Path(__file__).resolve().parent / 'asset' / 'maps'


def load_layout(name):
    path = MAPS / f'{name}.toml'
    with path.open('rb') as file:
        try:
            return tomllib.load(file)
        except tomllib.TOMLDecodeError as error:
            raise ValueError(f'{path}: {error}') from error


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
