import json
import os
import tempfile

SAVE_DIR_NAME = "saves"
SAVE_FILE_NAME = "save.json"
SCHEMA_VERSION = 2


def saves_dir(base):
    """The project-local saves folder (created on demand)."""
    return os.path.join(base, SAVE_DIR_NAME)


def save_path(base):
    return os.path.join(saves_dir(base), SAVE_FILE_NAME)


def has_active_save(base):
    return os.path.isfile(save_path(base))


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


def write_save(base, data):
    data = dict(data)
    data["version"] = SCHEMA_VERSION
    _atomic_write(save_path(base), json.dumps(data, indent=2))


def read_save(base):
    path = save_path(base)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    if data.get("version") != SCHEMA_VERSION:
        return None
    return data


def delete_save(base):
    path = save_path(base)
    if os.path.isfile(path):
        os.remove(path)
