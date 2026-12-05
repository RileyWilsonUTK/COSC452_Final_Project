import numpy as np
from imgui_bundle import imgui, ImVec2
from engine.crops import CROP_DATA, CROP_ORDER
from engine.ui.widgets import text_colored


def _scale(h):
    return h / 1080.0


def world_to_screen(world_pos, mvp, w, h):
    v = np.array([*world_pos, 1.0], dtype='f4')
    clip = mvp @ v
    if abs(clip[3]) < 1e-8:
        return None
    ndc = clip[:3] / clip[3]
    sx = (ndc[0] + 1.0) * w / 2.0
    sy = (1.0 - ndc[1]) * h / 2.0
    if ndc[2] < -1.0 or ndc[2] > 1.0:
        return None
    return int(sx), int(sy)


def crop_status_tag(tile, mvp, w, h):
    """Floating tag above a crop tile: growth progress, or HARVEST when ready."""
    crop = getattr(tile, "crop", None)
    if crop is None:
        return
    top_center = np.array([tile.x, 0.9, tile.z], dtype='f4')
    pos = world_to_screen(top_center, mvp, w, h)
    if not pos:
        return

    s = _scale(h)
    bar_w = int(90 * s)
    px, py = pos
    px -= bar_w // 2
    py -= int(46 * s)

    imgui.set_next_window_pos(ImVec2(px, py), imgui.Cond_.always)
    imgui.set_next_window_bg_alpha(0.8)
    imgui.begin(f"##crop_{tile.tile_id}", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.always_auto_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.no_inputs | imgui.WindowFlags_.no_focus_on_appearing)
    if crop.is_mature:
        text_colored("HARVEST", 0.4, 1.0, 0.4, 1.0)
    else:
        text_colored(f"Growing  {int(crop.progress * 100)}%", 0.9, 0.9, 0.5, 1.0)
        imgui.set_next_item_width(bar_w)
        imgui.progress_bar(crop.progress, ImVec2(bar_w, 8 * s), "")
    imgui.end()


def price_tag(tile, mvp, w, h, cost, affordable=True):
    """Small label floating above a tile showing its buy price."""
    top_center = np.array([tile.x, 0.7, tile.z], dtype='f4')
    pos = world_to_screen(top_center, mvp, w, h)
    if not pos:
        return

    s = _scale(h)
    label = f"Buy ${cost}" if affordable else f"${cost} (need more)"
    wpx = int(len(label) * 8 * s) + 20
    px, py = pos
    px -= wpx // 2
    py -= int(38 * s)

    imgui.set_next_window_pos(ImVec2(px, py), imgui.Cond_.always)
    imgui.set_next_window_bg_alpha(0.75)
    imgui.begin(f"##price_{tile.tile_id}", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.always_auto_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.no_inputs | imgui.WindowFlags_.no_focus_on_appearing)
    if affordable:
        text_colored(label, 1.0, 0.9, 0.4, 1.0)
    else:
        text_colored(label, 1.0, 0.45, 0.45, 1.0)
    imgui.end()


def single_tile_popup(tile, mvp, w, h):
    top_center = np.array([tile.x, 0.5, tile.z], dtype='f4')
    pos = world_to_screen(top_center, mvp, w, h)
    if not pos:
        return None

    s = _scale(h)
    px, py = pos
    px -= int(70 * s)
    py -= int(80 * s)
    imgui.set_next_window_pos(ImVec2(px, py), imgui.Cond_.always)
    imgui.set_next_window_bg_alpha(0.7)
    imgui.begin(f"##popup_{tile.tile_id}", True,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.always_auto_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_resize)
    text_colored(f"{tile.tile_id}", 0.8, 0.8, 0.3, 1.0)
    if tile.crop:
        imgui.text(f"Crop: {tile.crop.name}")
        text_colored(f"Yield: {tile.crop.yield_amount} x ${tile.crop.unit_price} = ${tile.crop.value()}",
                     0.5, 1.0, 0.5, 1.0)
    imgui.separator()
    result = {"action": None, "crop": None}
    imgui.text("Plant Crop")
    for cid in CROP_ORDER:
        data = CROP_DATA[cid]
        label = f"{data['name']}  (${data['cost']})"
        if imgui.button(label):
            result["action"] = "plant"
            result["crop"] = cid
    imgui.separator()
    text_colored("Right-click to deselect", 0.6, 0.6, 0.6, 1.0)
    imgui.end()
    return result


def multi_tile_popup(tiles, mvp, w, h):
    n = len(tiles)
    t0 = tiles[0]
    top_center = np.array([t0.x, 0.5, t0.z], dtype='f4')
    pos = world_to_screen(top_center, mvp, w, h)
    if not pos:
        return None

    s = _scale(h)
    px, py = pos
    px -= int(60 * s)
    py -= int(60 * s)
    imgui.set_next_window_pos(ImVec2(px, py), imgui.Cond_.always)
    imgui.set_next_window_bg_alpha(0.7)
    imgui.begin("##multi", True,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.always_auto_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_resize)
    text_colored(f"{n} tiles selected", 0.8, 0.8, 0.3, 1.0)
    imgui.separator()
    result = {"action": None, "crop": None}
    for cid in CROP_ORDER:
        data = CROP_DATA[cid]
        total = data["cost"] * n
        label = f"Plant {data['name']}  ${total}"
        if imgui.button(label):
            result["action"] = "plant"
            result["crop"] = cid
    imgui.end()
    return result
