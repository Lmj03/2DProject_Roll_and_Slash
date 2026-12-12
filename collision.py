from lobby_map import (
    CANVAS_HEIGHT, COURTYARD, FOOT_RADIUS, FORGE_WALLS, SOLID_ELLIPSES,
    CAMPFIRE_POSITION, CAMPFIRE_DAMAGE_RADII,
    ANVIL_FOOTPRINT, ANVIL_INTERACTION_MARGIN, WELL_FOOTPRINT, WELL_INTERACTION_MARGIN,
)


def can_interact_with_well(x, foot_y):
    return _can_reach_lobby_obstacle(x, foot_y, WELL_FOOTPRINT, WELL_INTERACTION_MARGIN)


def can_interact_with_anvil(x, foot_y):
    return _can_reach_lobby_obstacle(x, foot_y, ANVIL_FOOTPRINT, ANVIL_INTERACTION_MARGIN)


def _can_reach_lobby_obstacle(x, foot_y, footprint, margin):
    cx, cy, rx, ry = footprint
    y = CANVAS_HEIGHT - foot_y
    return can_walk_in_lobby(x, foot_y) and (
        ((x - cx) / (rx + margin)) ** 2 + ((y - cy) / (ry + margin)) ** 2 <= 1
    )


def _polygon_location(x, y, polygon):
    inside = False
    near_edge = False
    for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1]):
        dx, dy = bx - ax, by - ay
        if (ay > y) != (by > y) and x < ax + (y - ay) * dx / dy:
            inside = not inside

        projection = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)
        t = max(0, min(1, projection))
        distance_sq = (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2
        near_edge = near_edge or distance_sq <= FOOT_RADIUS ** 2
    return inside, near_edge


def can_walk_in_lobby(x, foot_y):
    y = CANVAS_HEIGHT - foot_y
    inside, near_edge = _polygon_location(x, y, COURTYARD)
    if not inside or near_edge:
        return False

    for wall in FORGE_WALLS:
        if any(_polygon_location(x, y, wall)):
            return False

    return not any(
        ((x - cx) / (rx + FOOT_RADIUS)) ** 2 + ((y - cy) / (ry + FOOT_RADIUS)) ** 2 <= 1
        for cx, cy, rx, ry in SOLID_ELLIPSES
    )


def touches_campfire(x, foot_y, center=CAMPFIRE_POSITION):
    # All values here use bottom-left world coordinates, like the player's feet.
    cx, cy = center
    rx, ry = CAMPFIRE_DAMAGE_RADII
    return ((x - cx) / rx) ** 2 + ((foot_y - cy) / ry) ** 2 <= 1
