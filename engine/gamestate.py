from enum import Enum, auto


class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    DAY_END = auto()
    FINISHED = auto()
    LEADERBOARD = auto()
