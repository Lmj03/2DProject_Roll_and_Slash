from enum import Enum, auto

from pico2d import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, get_events


class GameInputAction(Enum):
    PAUSE = auto()
    QUIT = auto()


def handle_events(player, *, interactions=(), doors=()):
    events = get_events()
    if any(event.type == SDL_QUIT for event in events):
        return GameInputAction.QUIT
    door_requested = False
    for event in events:
        if door_requested:
            continue
        active = next((interaction for interaction in interactions if interaction.menu.is_open), None)
        if active is not None:
            active.handle_event(event)
        elif any(interaction.handle_event(event) for interaction in interactions):
            continue
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            return GameInputAction.PAUSE
        elif any(door.handle_event(event) for door in doors):
            door_requested = True
        else:
            player.handle_events(event)
    return None
