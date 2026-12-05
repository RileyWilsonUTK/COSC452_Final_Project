from imgui_bundle import imgui, ImVec2
from engine.ui.widgets import text_colored


def draw_leaderboard(io, entries):
    """Leaderboard screen over the sky.

    Returns an action: "back", "clear", or None. `entries` should already be
    sorted (highest money first).
    """
    display_w, display_h = io.display_size
    panel_w, panel_h = 560, 560
    imgui.set_next_window_pos(
        ImVec2((display_w - panel_w) * 0.5, (display_h - panel_h) * 0.5),
        imgui.Cond_.always,
    )
    imgui.set_next_window_bg_alpha(0.8)
    imgui.begin("##leaderboard", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_collapse)
    imgui.set_window_size(ImVec2(panel_w, panel_h))

    text_colored("Leaderboard", 1.0, 0.85, 0.35, 1.0)
    imgui.separator()

    action = None
    if not entries:
        imgui.text("No completed runs yet.")
    elif imgui.begin_table("##scores", 5,
                           imgui.TableFlags_.row_bg |
                           imgui.TableFlags_.borders_outer |
                           imgui.TableFlags_.borders_v):
        imgui.table_setup_column("#", imgui.TableColumnFlags_.width_fixed)
        imgui.table_setup_column("Final money", imgui.TableColumnFlags_.width_stretch)
        imgui.table_setup_column("Harvested", imgui.TableColumnFlags_.width_stretch)
        imgui.table_setup_column("Earned", imgui.TableColumnFlags_.width_stretch)
        imgui.table_setup_column("Date", imgui.TableColumnFlags_.width_stretch)
        imgui.table_headers_row()

        for i, e in enumerate(entries, start=1):
            imgui.table_next_row()
            imgui.table_next_column()
            if i == 1:
                text_colored(f"{i}", 1.0, 0.85, 0.35, 1.0)
            else:
                imgui.text(f"{i}")
            imgui.table_next_column()
            imgui.text(f"${e.get('money', 0):.0f}")
            imgui.table_next_column()
            imgui.text(str(e.get("harvested", 0)))
            imgui.table_next_column()
            imgui.text(f"${e.get('earned', 0)}")
            imgui.table_next_column()
            imgui.text(str(e.get("finished_at", "")))
        imgui.end_table()

    imgui.spacing()
    imgui.separator()
    if imgui.button("Back", ImVec2(150, 40)):
        action = "back"
    if entries:
        imgui.same_line()
        if imgui.button("Clear Leaderboard", ImVec2(200, 40)):
            action = "clear"
    imgui.end()
    return action


def draw_leaderboard_confirm(io):
    """Confirmation dialog for clearing. Returns 'yes', 'no', or None."""
    display_w, display_h = io.display_size
    w, h = 360, 150
    imgui.set_next_window_pos(ImVec2((display_w - w) * 0.5, (display_h - h) * 0.5),
                              imgui.Cond_.always)
    imgui.set_next_window_bg_alpha(0.9)
    imgui.begin("##confirm_clear", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_collapse)
    imgui.set_window_size(ImVec2(w, h))
    imgui.text("Clear all leaderboard entries?")
    imgui.spacing()
    result = None
    if imgui.button("Yes, clear", ImVec2(120, 36)):
        result = "yes"
    imgui.same_line()
    if imgui.button("Cancel", ImVec2(120, 36)):
        result = "no"
    imgui.end()
    return result
