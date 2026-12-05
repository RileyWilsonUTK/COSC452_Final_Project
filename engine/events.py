import random


GOOD = "good"
BAD = "bad"


class Event:
    def __init__(self, event_id, kind, title, description,
                 sell_multiplier=1.0, grow_multiplier=1.0, death_chance=0.0):
        self.id = event_id
        self.kind = kind
        self.title = title
        self.description = description
        self.sell_multiplier = sell_multiplier
        self.grow_multiplier = grow_multiplier
        self.death_chance = death_chance

    def to_dict(self):
        return {"id": self.id}

    @classmethod
    def from_dict(cls, data):
        if not data:
            return None
        return EVENTS_BY_ID.get(data.get("id"))


# Neutral baseline used when no event is active.
NEUTRAL = Event("none", "none", "Calm Day", "No special events today.")

EVENTS = [
    # Good
    Event("bumper_market", GOOD, "Bumper Market", "Crops earn 3x today.",
          sell_multiplier=3.0),
    Event("harvest_moon", GOOD, "Harvest Moon", "Crops earn double today.",
          sell_multiplier=2.0),
    Event("sprinter_season", GOOD, "Sprinter Season", "Crops grow 3x faster today.",
          grow_multiplier=3.0),
    # Bad
    Event("low_demand", BAD, "Low Demand", "Crops are worth half price today.",
          sell_multiplier=0.5),
    Event("slow_season", BAD, "Slow Season", "Crops grow 3x slower today.",
          grow_multiplier=1.0 / 3.0),
]

EVENTS_BY_ID = {e.id: e for e in EVENTS}

# Total chance of any event on a given day (10%), split evenly good/bad.
P_EVENT = 0.10
P_GOOD = P_EVENT / 2.0
P_BAD = P_EVENT / 2.0


def roll_event(day, rng=None, used=None):
    """Roll the event for a given day. Day 1 (and finished runs) have none.

    An event never repeats within a run: ids in `used` are excluded.
    """
    rng = rng or random
    used = used or set()
    if day <= 1:
        return None
    available_good = [e for e in EVENTS if e.kind == GOOD and e.id not in used]
    available_bad = [e for e in EVENTS if e.kind == BAD and e.id not in used]
    if not available_good and not available_bad:
        return None

    roll = rng.random()
    if roll < P_GOOD and available_good:
        return _pick(rng, available_good)
    if roll < P_GOOD + P_BAD and available_bad:
        return _pick(rng, available_bad)
    return None


def _pick(rng, options):
    if not options:
        return None
    return options[rng.randrange(len(options))]
