MODES = [
    {"id": "plot", "label": "Plot", "key": "1", "desc": "Buy expansion tiles"},
    {"id": "plant", "label": "Plant", "key": "2", "desc": "Plant crops on owned tiles"},
    {"id": "harvest", "label": "Harvest", "key": "3", "desc": "Harvest grown crops"},
]

MODE_IDS = [m["id"] for m in MODES]


def mode_label(mode_id):
    for m in MODES:
        if m["id"] == mode_id:
            return m["label"]
    return mode_id.title()
