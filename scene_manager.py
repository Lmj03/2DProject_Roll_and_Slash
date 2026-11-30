from collections import defaultdict, deque

import key_handle_events
from dice_ui import DiceRollUI
from lobby_map import CANVAS_HEIGHT, CANVAS_WIDTH, PLAYER_START
from save_game import SaveError, save_game
from scenes import (
    create_lobby_scene,
    create_outer_fortress_scene,
    create_seal_forecourt_scene,
    create_talisman_gallery_scene,
)


class SceneManager:
    def __init__(self, player):
        self.player = player
        self.player.x, self.player.y = PLAYER_START
        self.dice_ui = DiceRollUI(player, right=CANVAS_WIDTH - 32, top=CANVAS_HEIGHT - 32)
        self._scenes = {
            'lobby': create_lobby_scene(player, self.dice_ui),
            'outer_fortress': create_outer_fortress_scene(player, self.dice_ui),
            'talisman_gallery': create_talisman_gallery_scene(player, self.dice_ui),
            'seal_forecourt': create_seal_forecourt_scene(player, self.dice_ui),
        }
        self.current = self._scenes['lobby']

    def __getstate__(self):
        return {
            'player': self.player.__getstate__(),
            'dice': (self.dice_ui.sword.__getstate__(), self.dice_ui.buff.__getstate__()),
            'coin_drops': {name: tuple(scene.coin_drops.positions) for name, scene in self._scenes.items()},
            'enemies': {
                name: [(enemy.save_key, enemy.progress_state()) for enemy in scene.enemies]
                for name, scene in self._scenes.items()
            },
        }

    def __setstate__(self, state):
        # Restore the saved values into a freshly initialized lobby and dungeon scenes.
        try:
            self.player.__setstate__(state['player'])
            x, foot_y = self.player.x, self.player.y - self.player.FOOT_OFFSET_Y
            if not self.current.can_move(x, foot_y) or self.current.dummy.blocks(x, foot_y):
                self.player.x, self.player.y = PLAYER_START
            sword, buff = state['dice']
            self.dice_ui.buff.set_type(self.player.buff_dice_type)
            self.dice_ui.sword.__setstate__(sword)
            self.dice_ui.buff.__setstate__(buff)

            drops = state.get('coin_drops', {})
            for name, scene in self._scenes.items():
                scene.coin_drops.restore(drops.get(name, ()))
                progress = defaultdict(deque)
                for key, record in state['enemies'].get(name, ()):
                    progress[key].append(record)
                for enemy in scene.enemies:
                    records = progress.get(enemy.save_key)
                    if records:
                        enemy.restore_progress(records.popleft(), scene.can_move)
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as error:
            raise SaveError('Save file contains invalid game state.') from error

    def advance(self, delta_time):
        scene = self.current
        menu_was_open = scene.well is not None and scene.well.menu.is_open
        key_handle_events.handle_events(self.player, self.dice_ui, scene.well, doors=scene.doors)
        if not key_handle_events.running:
            return False

        door = next((door for door in scene.doors if door.take_request()), None)
        if door is not None and door is scene.save_door:
            try:
                save_game(self.__getstate__())
            except SaveError:
                door.show_result(False)
            else:
                door.show_result(True)
        elif door is not None:
            self.current = self._scenes[door.destination]
            self.current.enter(self.player)
        else:
            menu_is_open = scene.well is not None and scene.well.menu.is_open
            simulation_delta = 0.0 if menu_was_open or menu_is_open else delta_time
            scene.advance(self.player, self.dice_ui, simulation_delta)
        return True

    def draw(self):
        self.current.world.draw(self.current.camera, shake=self.player.hit_shake.offset)
