from contextlib import contextmanager
import logging

import pico2d
from sdl2.sdlmixer import Mix_HaltMusic, Mix_QuerySpec

from asset_manager import ASSET_DIR


MUSIC_DIR = ASSET_DIR / 'audio' / 'music'
MUSIC_VOLUME = 54  # SDL_mixer volumes range from 0 to 128.

_music = {}
_current_music = None


@contextmanager
def audio_session():
    """Load and release background music while the Pico2D canvas owns the mixer."""
    global _current_music

    if not Mix_QuerySpec(None, None, None):
        yield
        return

    try:
        for name in ('lobby', 'dungeon'):
            path = MUSIC_DIR / f'{name}.wav'
            try:
                _music[name] = pico2d.load_music(str(path))
            except OSError:
                logging.getLogger(__name__).warning('Could not load music: %s', path)
        yield
    finally:
        Mix_HaltMusic()
        _current_music = None
        _music.clear()


def play_music(name):
    global _current_music

    track = _music.get(name)
    if track is not None and name != _current_music:
        track.set_volume(MUSIC_VOLUME)
        track.repeat_play()
        _current_music = name
