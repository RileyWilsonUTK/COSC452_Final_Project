import json
import os
import tempfile
from datetime import datetime

LEADERBOARD_FILE = "leaderboard.json"


def _path(base):
    return os.path.join(base, "saves", LEADERBOARD_FILE)


def _atomic_write(path, text):
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def load_entries(base):
    path = _path(base)
    if not os.path.isfile(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return data


def save_entries(base, entries):
    _atomic_write(_path(base), json.dumps(entries, indent=2))


def add_entry(base, money, totals, seed=None, finished_at=None):
    entries = load_entries(base)
    entries.append({
        "money": float(money),
        "planted": int(totals.get("planted", 0)),
        "harvested": int(totals.get("harvested", 0)),
        "earned": int(totals.get("money_earned", 0)),
        "seed": seed,
        "finished_at": finished_at or datetime.now().isoformat(timespec="seconds"),
    })
    save_entries(base, entries)
    return entries


def sorted_entries(base):
    """Entries sorted by final money, highest first."""
    return sorted(load_entries(base), key=lambda e: e.get("money", 0), reverse=True)


def clear(base):
    save_entries(base, [])
