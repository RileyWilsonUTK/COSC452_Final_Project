from imgui_bundle import imgui, ImVec2, ImVec4
from engine.ui.widgets import text_colored
from engine.ui.modes import MODES


def draw_mode_bar(io, current_mode):
    """Left-side vertical mode selector. Returns a mode id if one was clicked."""
    imgui.set_next_window_pos(ImVec2(10, 10), imgui.Cond_.always)
    imgui.set_next_window_bg_alpha(0.45)
    imgui.begin("Modes", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.always_auto_resize | imgui.WindowFlags_.no_move)
    text_colored("Modes", 0.9, 0.9, 0.3, 1.0)
    imgui.separator()

    requested = None
    for m in MODES:
        active = m["id"] == current_mode
        label = f"[{m['key']}] {m['label']}"
        if active:
            imgui.push_style_color(imgui.Col_.button, ImVec4(0.30, 0.55, 0.25, 1.0))
        if imgui.button(label, ImVec2(150, 0)):
            requested = m["id"]
        if active:
            imgui.pop_style_color()
    imgui.end()
    return requested


def draw_event_box(io, event):
    """Top-center banner showing the current random event (if any)."""
    if event is None:
        return
    imgui.set_next_window_pos(
        ImVec2(io.display_size.x * 0.5, 10),
        imgui.Cond_.always,
        ImVec2(0.5, 0.0),
    )
    imgui.set_next_window_bg_alpha(0.55)
    imgui.begin("##event_box", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.always_auto_resize | imgui.WindowFlags_.no_move)
    if event.kind == "good":
        text_colored(f"Today's Event  —  {event.title}", 0.4, 1.0, 0.4, 1.0)
    elif event.kind == "bad":
        text_colored(f"Today's Event  —  {event.title}", 1.0, 0.45, 0.45, 1.0)
    else:
        text_colored(f"Today's Event  —  {event.title}", 0.8, 0.9, 1.0, 1.0)
    imgui.text_wrapped(event.description)
    imgui.end()


def draw_hud(io, economy, time_of_day, hovered_tile, selected_count,
             mode="plot", status_message="", buy_cost=None, event=None):
    imgui.set_next_window_pos(ImVec2(io.display_size.x - 10, 10),
                              imgui.Cond_.always, ImVec2(1.0, 0.0))
    imgui.set_next_window_bg_alpha(0.35)
    imgui.begin("HUD", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.always_auto_resize | imgui.WindowFlags_.no_move)
    text_colored(f"Day {time_of_day.day} / 7", 0.9, 0.9, 0.3, 1.0)
    text_colored(f"${economy.money:.0f}", 0.5, 1.0, 0.5, 1.0)
    imgui.text(f"{time_of_day.current}")
    imgui.separator()
    text_colored(f"FPS: {io.framerate:.0f}", 0.5, 0.7, 1.0, 1.0)
    for m in MODES:
        if m["id"] == mode:
            text_colored(f"Mode: {m['label']}  [{m['key']}]", 1.0, 0.85, 0.3, 1.0)
            break
    if status_message:
        text_colored(status_message, 0.8, 0.9, 1.0, 1.0)
    if hovered_tile:
        t = hovered_tile
        imgui.separator()
        imgui.text(f"Tile: {t.tile_id}")
        imgui.text(f"Pos: ({t.x:.1f}, {t.z:.1f})")
        if not t.owned and buy_cost is not None:
            text_colored(f"Buy: ${buy_cost}", 1.0, 0.9, 0.5, 1.0)
    if selected_count > 0:
        text_colored(f"Selected: {selected_count} tiles", 1.0, 0.5, 0.5, 1.0)
    imgui.separator()
    text_colored("Esc: Pause", 0.6, 0.6, 0.6, 1.0)
    imgui.end()
