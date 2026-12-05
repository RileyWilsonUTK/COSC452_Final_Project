TOTAL_DAYS = 7


class DayStats:
    def __init__(self):
        self.planted = 0
        self.harvested = 0
        self.money_earned = 0

    def to_dict(self):
        return {
            "planted": self.planted,
            "harvested": self.harvested,
            "money_earned": self.money_earned,
        }

    @classmethod
    def from_dict(cls, data):
        stats = cls()
        stats.planted = int(data.get("planted", 0))
        stats.harvested = int(data.get("harvested", 0))
        stats.money_earned = int(data.get("money_earned", 0))
        return stats


class Run:
    """Tracks the 7-day run: current day and per-day / cumulative stats."""

    def __init__(self, total_days=TOTAL_DAYS):
        self.total_days = total_days
        self.day = 1
        self.day_stats = {}  # day -> DayStats
        self._ensure(self.day)

    def _ensure(self, day):
        if day not in self.day_stats:
            self.day_stats[day] = DayStats()
        return self.day_stats[day]

    @property
    def current(self):
        return self._ensure(self.day)

    @property
    def is_finished(self):
        return self.day > self.total_days

    @property
    def is_last_day(self):
        return self.day >= self.total_days

    def record_planted(self, count=1):
        self.current.planted += count

    def record_harvested(self, count, money):
        self.current.harvested += count
        self.current.money_earned += money

    def totals(self):
        planted = sum(s.planted for s in self.day_stats.values())
        harvested = sum(s.harvested for s in self.day_stats.values())
        money = sum(s.money_earned for s in self.day_stats.values())
        return {"planted": planted, "harvested": harvested, "money_earned": money}

    def end_day(self):
        """Snapshot the day that just ended (used by the End-of-Day screen)."""
        return self.current.to_dict()

    def advance_day(self):
        self.day += 1
        if self.day <= self.total_days:
            self._ensure(self.day)

    def to_dict(self):
        return {
            "day": self.day,
            "total_days": self.total_days,
            "day_stats": {str(d): s.to_dict() for d, s in self.day_stats.items()},
        }

    @classmethod
    def from_dict(cls, data):
        run = cls(total_days=int(data.get("total_days", TOTAL_DAYS)))
        run.day = int(data.get("day", 1))
        run.day_stats = {
            int(d): DayStats.from_dict(s)
            for d, s in data.get("day_stats", {}).items()
        }
        run._ensure(run.day)
        return run
