from pico2d import SDL_KEYDOWN, SDL_QUIT, SDLK_ESCAPE, get_events

running = True

Player_dir = 0 # 

def handle_events(player, *, interactions=(), doors=()):
    global running
    events = get_events()
    door_requested = False
    for event in events:
        if event.type == SDL_QUIT:
            running = False
            break
        if door_requested:
            continue
        active = next((interaction for interaction in interactions if interaction.menu.is_open), None)
        if active is not None:
            active.handle_event(event)
        elif any(interaction.handle_event(event) for interaction in interactions):
            continue
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            running = False
            break
        elif any(door.handle_event(event) for door in doors):
            door_requested = True
        else:
            player.handle_events(event)
