from contextlib import contextmanager
import json
from pathlib import Path
import tomllib

import pico2d
from sdl2 import SDL_DestroyTexture
from sdl2.sdlttf import TTF_CloseFont


PROJECT_ROOT = Path(__file__).resolve().parent
ASSET_DIR = PROJECT_ROOT / 'asset'
FONT_PATH = ASSET_DIR / 'fonts' / 'THIS.ttf'
_images = {}
_fonts = {}
_cache_active = False


def _asset_path(path):
    return (PROJECT_ROOT / path).resolve()


def load_image(path):
    path = _asset_path(path)
    if not _cache_active:
        return pico2d.load_image(str(path))
    if path not in _images:
        _images[path] = pico2d.load_image(str(path))
    return _images[path]


def load_font(size):
    path = str(FONT_PATH)
    if not _cache_active:
        return pico2d.load_font(path, size)
    if size not in _fonts:
        _fonts[size] = pico2d.load_font(path, size)
    return _fonts[size]


def load_json(path):
    with _asset_path(path).open(encoding='utf-8') as file:
        return json.load(file)


def load_toml(path):
    path = _asset_path(path)
    with path.open('rb') as file:
        try:
            return tomllib.load(file)
        except tomllib.TOMLDecodeError as error:
            raise ValueError(f'{path}: {error}') from error


def _release_graphics():
    for image in _images.values():
        SDL_DestroyTexture(image.texture)
        # Pico2D's Image destructor may run after the canvas closes.
        image.texture = None
    for font in _fonts.values():
        TTF_CloseFont(font.font)
        font.font = None
    _images.clear()
    _fonts.clear()


@contextmanager
def asset_canvas(*args, **kwargs):
    """Keep shared graphics alive for exactly one Pico2D canvas."""
    global _cache_active
    if _cache_active:
        raise RuntimeError('A game canvas is already open.')
    pico2d.open_canvas(*args, **kwargs)
    _cache_active = True
    try:
        yield
    finally:
        try:
            _release_graphics()
        finally:
            _cache_active = False
            pico2d.close_canvas()
