from collections import defaultdict, deque

import boss_seal_sanctum
from key_handle_events import GameInputAction, handle_events
from run_result_menu import ResultAction, RunResultMenu
from dice_ui import DiceRollUI
from game_audio import play_music
from lobby_map import CANVAS_HEIGHT, CANVAS_WIDTH, PLAYER_START
from pause_menu import PauseAction, PauseMenu
from save_game import SaveError, save_game, saved_int, saved_number
from scenes import (
    create_boss_seal_sanctum_scene,
    create_lobby_scene,
    create_outer_fortress_scene,
    create_seal_forecourt_scene,
    create_talisman_gallery_scene,
)


class SceneManager:
    STAGES = ('lobby', 'outer_fortress', 'talisman_gallery', 'seal_forecourt', boss_seal_sanctum.NAME)

    def __init__(self, player):
        self.player = player
        self._start_run()

    def _start_run(self):
        player = self.player
        player.in_lobby = True
        player.x, player.y = PLAYER_START
        self.dice_ui = DiceRollUI(player, right=CANVAS_WIDTH - 32, top=CANVAS_HEIGHT - 32)
        self._scenes = {
            'lobby': create_lobby_scene(player, self.dice_ui),
            'outer_fortress': create_outer_fortress_scene(player, self.dice_ui),
            'talisman_gallery': create_talisman_gallery_scene(player, self.dice_ui),
            'seal_forecourt': create_seal_forecourt_scene(player, self.dice_ui),
            boss_seal_sanctum.NAME: create_boss_seal_sanctum_scene(player, self.dice_ui),
        }
        self.current = self._scenes['lobby']
        play_music('lobby')
        self.result_menu = None
        self.pause_menu = None
        self.return_to_main_menu = False
        self._furthest_stage = 0
        self._starting_coins = player.coin_count
        self._spent_coins = 0
        self._run_seconds = 0.0

    def __getstate__(self):
        return {
            'player': self.player.__getstate__(),
            'run': (self._furthest_stage, self._starting_coins),
            'run_seconds': self._run_seconds,
            'dice': tuple(slot.__getstate__() for slot in self.dice_ui.slots),
            'coins_spent': self._spent_coins,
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
            self.dice_ui.sync_equipment()
            slots, dice = self.dice_ui.slots, state['dice']
            if len(slots) != len(dice):
                raise ValueError('Unexpected saved dice count.')
            for slot, record in zip(slots, dice):
                slot.__setstate__(record)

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

            self._run_seconds = saved_number(state.get('run_seconds', 0.0), 0)
            self._spent_coins = saved_int(state.get('coins_spent', 0), 0, 2**63 - 1)
            if 'run' in state:
                stage, coins = state['run']
                self._furthest_stage = saved_int(stage, 0, len(self.STAGES) - 1)
                self._starting_coins = saved_int(coins, 0, self.player.coin_count + self._spent_coins)
            else:
                # Older saves can still indicate which stage the player reached.
                self._furthest_stage = max((
                    self.STAGES.index(name) for name, scene in self._scenes.items()
                    if scene.coin_drops.positions or any(enemy.hp < enemy.MAX_HP for enemy in scene.enemies)
                ), default=0)
                self._starting_coins = self.player.coin_count
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as error:
            raise SaveError('Save file contains invalid game state.') from error

    def _enter_scene(self, name):
        self.current = self._scenes[name]
        self.player.in_lobby = name == 'lobby'
        self.dice_ui.set_enabled(not self.player.in_lobby)
        self.current.enter(self.player)
        play_music('lobby' if self.player.in_lobby else 'dungeon')
        self._furthest_stage = max(self._furthest_stage, self.STAGES.index(name))

    def _show_result(self, *, cleared=False):
        if cleared:
            # Collect the boss drops before the result screen freezes the arena.
            drops = self.current.coin_drops.positions
            self.player.coin_count += len(drops)
            drops.clear()
        kills = sum(enemy.hp <= 0 for scene in self._scenes.values() for enemy in scene.enemies)
        coins = self.player.coin_count + self._spent_coins - self._starting_coins
        stage = self._furthest_stage
        stage_label = f'Stage {stage}' if stage else 'Lobby'
        if self.STAGES[stage] == boss_seal_sanctum.NAME:
            stage_label = 'Boss Arena'
        self.result_menu = RunResultMenu(self.player, stage=stage_label, kills=kills,
                                         coins=coins, duration=self._run_seconds, cleared=cleared)

    def _advance_pause_menu(self):
        action = self.pause_menu.handle_events()
        if action is None:
            return True
        self.pause_menu.close()
        self.pause_menu = None
        if action == PauseAction.QUIT:
            return False

        if action == PauseAction.LOBBY:
            self.player.revive()
            self._start_run()
        elif action == PauseAction.MAIN_MENU:
            self.return_to_main_menu = True
        else:
            self.player.reset_inputs()
        return True

    def advance(self, delta_time):
        if self.pause_menu is not None:
            return self._advance_pause_menu()
        if self.result_menu is not None:
            action = self.result_menu.handle_events()
            if action == ResultAction.QUIT:
                self.result_menu.close()
                return False
            if action == ResultAction.CONTINUE:
                self.result_menu.close()
                self.player.revive()
                self._start_run()
            else:
                self.result_menu.update(delta_time)
            return True

        if self.player.hp <= 0:
            self._show_result()
            return True

        scene = self.current
        interactions = scene.interactions
        menu_was_open = any(interaction.menu.is_open for interaction in interactions)
        coins_before_input = self.player.coin_count
        action = handle_events(self.player, interactions=interactions, doors=scene.doors)
        self._spent_coins += coins_before_input - self.player.coin_count
        if action == GameInputAction.QUIT:
            return False
        if action == GameInputAction.PAUSE:
            self.pause_menu = PauseMenu()
            return True

        door = next((door for door in scene.doors if door.take_request()), None)
        if door is not None and door is scene.save_door:
            try:
                save_game(self.__getstate__())
            except SaveError:
                door.show_result(False)
            else:
                door.show_result(True)
        elif door is not None:
            self._enter_scene(door.destination)
        else:
            menu_is_open = any(interaction.menu.is_open for interaction in interactions)
            simulation_delta = 0.0 if menu_was_open or menu_is_open else delta_time
            self._run_seconds += scene.advance(self.player, self.dice_ui, simulation_delta)
        if self.player.hp <= 0:
            self._show_result()
        elif self.current is self._scenes[boss_seal_sanctum.NAME] and all(
            enemy.hp <= 0 for enemy in self.current.enemies
        ):
            self._show_result(cleared=True)
        return True

    def _draw_current(self):
        self.current.world.draw(self.current.camera, shake=self.player.hit_shake.offset)

    def draw(self):
        if self.pause_menu is not None:
            self.pause_menu.draw(self._draw_current)
        elif self.result_menu is not None:
            self.result_menu.draw(self._draw_current)
        else:
            self._draw_current()
