from dataclasses import dataclass


@dataclass(frozen=True)
class DashAfterimage:
    x: float
    y: float
    facing: int
    expires_at: float


class PlayerDash:
    DURATION = 0.16
    DISTANCE = 128.0
    COOLDOWN = 0.60  # Begins when the dash ends.
    POSE_FRAME = 3
    AFTERIMAGE_INTERVAL = 0.032
    AFTERIMAGE_LIFETIME = 0.18
    EPSILON = 1e-9

    def __init__(self):
        self.time = 0.0
        self._ready_at = 0.0
        self.axes = (0, 0)
        self.afterimages = []

    @property
    def ready(self):
        return self._ready_at is not None and self.cooldown_remaining == 0.0

    @property
    def cooldown_remaining(self):
        if self._ready_at is None:
            return 0.0
        remaining = self._ready_at - self.time
        return remaining if remaining > self.EPSILON else 0.0

    def update(self, delta_time):
        self.time += delta_time
        if self.afterimages:
            self.afterimages[:] = [image for image in self.afterimages if image.expires_at > self.time]

    def start(self, axes, facing):
        self.axes = axes
        self._ready_at = None
        self._facing = facing
        self._elapsed = 0.0
        self._next_sample = 0.0
        self._last_sample_position = None

    def advance(self, delta_time, move, position):
        """Advance the dash and return unused time once it ends."""
        start = self._elapsed
        end = min(start + delta_time, self.DURATION)
        speed = self.DISTANCE / self.DURATION
        # Sample along the collision-checked path, including on slow frames.
        while self._next_sample < self.DURATION - self.EPSILON and self._next_sample <= end:
            move((self._next_sample - self._elapsed) * speed)
            self._elapsed = self._next_sample
            point = position()
            sample_time = self.time - delta_time + (self._elapsed - start)
            expires_at = sample_time + self.AFTERIMAGE_LIFETIME
            if point != self._last_sample_position and expires_at > self.time:
                self.afterimages.append(DashAfterimage(*point, self._facing, expires_at))
            self._last_sample_position = point
            self._next_sample += self.AFTERIMAGE_INTERVAL

        move((end - self._elapsed) * speed)
        self._elapsed = end
        if end < self.DURATION - self.EPSILON:
            return None
        remaining = max(0.0, delta_time - (end - start))
        self._ready_at = self.time - remaining + self.COOLDOWN
        return remaining
