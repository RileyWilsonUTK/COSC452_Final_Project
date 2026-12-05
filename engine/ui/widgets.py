from imgui_bundle import imgui, ImVec4


def text_colored(fmt, r, g, b, a=1.0):
    imgui.text_colored(ImVec4(r, g, b, a), fmt)
