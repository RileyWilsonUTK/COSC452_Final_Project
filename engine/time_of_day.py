

import engine.sky

TIMES = ["Morning", "Daytime", "Evening", "Night"]


# How many in-game seconds each time-of-day lasts.
# Day length is 60s total (1 minute) for testing; phases are proportional.
DAY_DURATION = 60.0
TIME_WEIGHTS = {
    "Morning": 0.1875,
    "Daytime": 0.375,
    "Evening": 0.1875,
    "Night": 0.25,
}
TIME_DURATIONS = {name: DAY_DURATION * w for name, w in TIME_WEIGHTS.items()}


class TimeOfDay:
    def __init__(self, start="Daytime"):
        self._index = TIMES.index(start)
        self._elapsed = 0.0
        self.day = 1

    @property
    def current(self):
        return TIMES[self._index]

    def update(self, dt):
        """Advance the clock. Returns True if a full day just completed."""
        self._elapsed += dt
        duration = TIME_DURATIONS[self.current]
        day_rolled = False
        if self._elapsed >= duration:
            self._elapsed -= duration
            self._index = (self._index + 1) % len(TIMES)
            if self._index == 0:
                self.day += 1
                day_rolled = True
        return day_rolled

    def next(self):
        self._elapsed = 0.0
        self._index = (self._index + 1) % len(TIMES)

    def prev(self):
        self._elapsed = 0.0
        self._index = (self._index - 1) % len(TIMES)

    def set(self, name):
        self._elapsed = 0.0
        self._index = TIMES.index(name)
