from ctypes import byref, c_int

from pico2d import pico2d as canvas
from sdl2 import (
    SDL_CreateRGBSurfaceWithFormat, SDL_CreateTextureFromSurface, SDL_DestroyTexture, SDL_FreeSurface,
    SDL_GetRendererOutputSize, SDL_PIXELFORMAT_RGBA32, SDL_RenderCopy, SDL_RenderReadPixels,
    SDL_ScaleModeLinear, SDL_SetTextureColorMod, SDL_SetTextureScaleMode, SDL_SoftStretchLinear,
)


class ResultBackdrop:
    DOWNSAMPLE_PASSES = 5
    BRIGHTNESS = (137, 129, 122)

    def __init__(self):
        self.texture = None
        self._captured = False

    def draw(self, draw_scene):
        if self.texture:
            SDL_RenderCopy(canvas.renderer, self.texture, None, None)
            return
        draw_scene()
        if not self._captured:
            self._captured = True
            self.texture = self._capture()
            if self.texture:
                SDL_RenderCopy(canvas.renderer, self.texture, None, None)

    def _capture(self):
        renderer = canvas.renderer
        width, height = c_int(), c_int()
        if SDL_GetRendererOutputSize(renderer, byref(width), byref(height)) != 0:
            return None
        surface = SDL_CreateRGBSurfaceWithFormat(0, width.value, height.value, 32, SDL_PIXELFORMAT_RGBA32)
        if not surface:
            return None
        try:
            if SDL_RenderReadPixels(renderer, None, SDL_PIXELFORMAT_RGBA32,
                                    surface.contents.pixels, surface.contents.pitch) != 0:
                return None
            # Halving repeatedly averages neighboring pixels before the final linear upscale.
            for _ in range(self.DOWNSAMPLE_PASSES):
                reduced = SDL_CreateRGBSurfaceWithFormat(
                    0, max(1, surface.contents.w // 2), max(1, surface.contents.h // 2), 32, SDL_PIXELFORMAT_RGBA32,
                )
                if not reduced:
                    return None
                if SDL_SoftStretchLinear(surface, None, reduced, None) != 0:
                    SDL_FreeSurface(reduced)
                    return None
                SDL_FreeSurface(surface)
                surface = reduced
            texture = SDL_CreateTextureFromSurface(renderer, surface)
            if texture:
                SDL_SetTextureScaleMode(texture, SDL_ScaleModeLinear)
                SDL_SetTextureColorMod(texture, *self.BRIGHTNESS)
            return texture
        finally:
            SDL_FreeSurface(surface)

    def close(self):
        if self.texture:
            SDL_DestroyTexture(self.texture)
            self.texture = None
