from imgui_bundle import imgui, ImVec2, ImVec4
from engine.ui.widgets import text_colored


def draw_main_menu(io, has_save=False):
    """Full-screen main menu drawn over the sky. Returns an action id or None."""
    display_w, display_h = io.display_size

    panel_w = 460
    panel_h = 400
    imgui.set_next_window_pos(
        ImVec2((display_w - panel_w) * 0.5, (display_h - panel_h) * 0.5),
        imgui.Cond_.always,
    )
    imgui.set_next_window_bg_alpha(0.55)
    imgui.begin("##main_menu", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_collapse)
    imgui.set_window_size(ImVec2(panel_w, panel_h))

    text_colored("One Week Farmer", 1.0, 0.85, 0.35, 1.0)
    imgui.text_wrapped("Grow as much as you can in 7 days.")
    imgui.separator()
    imgui.spacing()
    imgui.spacing()

    action = None
    button_size = ImVec2(-1, 48)

    if imgui.button("New Game", button_size):
        action = "new"
    imgui.spacing()

    if not has_save:
        imgui.begin_disabled()
    if imgui.button("Load Game", button_size):
        action = "load"
    if not has_save:
        imgui.end_disabled()
    imgui.spacing()

    if imgui.button("Leaderboard", button_size):
        action = "leaderboard"
    imgui.spacing()

    if imgui.button("Exit", button_size):
        action = "exit"

    imgui.end()
    return action
