import time

from pico2d import clear_canvas, update_canvas

import Player
from asset_manager import asset_canvas
from game_audio import audio_session, play_music
from lobby_map import CANVAS_HEIGHT, CANVAS_WIDTH
from main_menu import MainMenu, MenuAction
from save_game import SaveError, has_save, load_game
from scene_manager import SceneManager


TARGET_FPS = 60


def main():
    with asset_canvas(CANVAS_WIDTH, CANVAS_HEIGHT), audio_session():
        play_music('lobby')
        menu = MainMenu(CANVAS_WIDTH, CANVAS_HEIGHT, save_available=has_save())
        manager = None
        previous_time = time.perf_counter()

        while True:
            frame_start = time.perf_counter()
            delta_time = frame_start - previous_time
            previous_time = frame_start

            if manager is None:
                action = menu.handle_events()
                if action == MenuAction.QUIT:
                    break
                if action == MenuAction.START:
                    manager = SceneManager(Player.player())
                elif action == MenuAction.LOAD:
                    try:
                        state = load_game()
                        candidate = SceneManager(Player.player())
                        candidate.__setstate__(state)
                        manager = candidate
                    except SaveError:
                        candidate = None
                        menu.load_failed = True
                if manager is not None:
                    menu = None
                    previous_time = time.perf_counter()
            else:
                if not manager.advance(delta_time):
                    break
                if manager.return_to_main_menu:
                    manager = None
                    menu = MainMenu(CANVAS_WIDTH, CANVAS_HEIGHT, save_available=has_save())
                    play_music('lobby')

            clear_canvas()
            if manager is None:
                menu.draw()
            else:
                manager.draw()
            update_canvas()

            remaining_time = 1.0 / TARGET_FPS - (time.perf_counter() - frame_start)
            if remaining_time > 0:
                time.sleep(remaining_time)


if __name__ == "__main__":
    main()
