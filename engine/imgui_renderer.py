import ctypes

import moderngl
from imgui_bundle import imgui

VERTEX_SHADER = """
    #version 330
    uniform mat4 ProjMtx;
    in vec2 Position;
    in vec2 UV;
    in vec4 Color;
    out vec2 Frag_UV;
    out vec4 Frag_Color;
    void main() {
        Frag_UV = UV;
        Frag_Color = Color;
        gl_Position = ProjMtx * vec4(Position.xy, 0, 1);
    }
"""

FRAGMENT_SHADER = """
    #version 330
    uniform sampler2D Texture;
    in vec2 Frag_UV;
    in vec4 Frag_Color;
    out vec4 Out_Color;
    void main() {
        Out_Color = Frag_Color * texture(Texture, Frag_UV.st);
    }
"""


class ImGuiRenderer:
    """moderngl renderer for imgui-bundle 1.93+ (RendererHasTextures API)."""

    def __init__(self, wnd, ui_scale=1.5):
        if not imgui.get_current_context():
            raise RuntimeError("Call imgui.create_context() before creating the renderer")

        self.wnd = wnd
        self.ctx = wnd.ctx
        self.io = imgui.get_io()
        self.io.delta_time = 1.0 / 60.0

        # Global UI scale (fonts + spacing) for high-resolution displays.
        self.ui_scale = ui_scale
        if ui_scale != 1.0:
            style = imgui.get_style()
            style.font_scale_main = ui_scale
            style.scale_all_sizes(ui_scale)

        self._textures = {}
        self._refresh_pending = False

        self._prog = self.ctx.program(
            vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER
        )
        self._proj_mtx = self._prog["ProjMtx"]
        self._prog["Texture"].value = 0
        self._vbo = self.ctx.buffer(reserve=imgui.VERTEX_SIZE * 65536)
        self._ibo = self.ctx.buffer(reserve=imgui.INDEX_SIZE * 65536)
        self._vao = self.ctx.vertex_array(
            self._prog,
            [(self._vbo, "2f 2f 4f1", "Position", "UV", "Color")],
            index_buffer=self._ibo,
            index_element_size=imgui.INDEX_SIZE,
        )

        self.io.backend_flags |= imgui.BackendFlags_.renderer_has_textures
        max_size = self.ctx.info.get("GL_MAX_TEXTURE_SIZE", 4096)
        platform_io = imgui.get_platform_io()
        platform_io.renderer_texture_max_width = int(max_size)
        platform_io.renderer_texture_max_height = int(max_size)

        self._init_key_maps()
        self.resize(*self.wnd.size)

    def _init_key_maps(self):
        keys = self.wnd.keys
        self._keymap = {
            keys.TAB: imgui.Key.tab,
            keys.LEFT: imgui.Key.left_arrow,
            keys.RIGHT: imgui.Key.right_arrow,
            keys.UP: imgui.Key.up_arrow,
            keys.DOWN: imgui.Key.down_arrow,
            keys.PAGE_UP: imgui.Key.page_up,
            keys.PAGE_DOWN: imgui.Key.page_down,
            keys.HOME: imgui.Key.home,
            keys.END: imgui.Key.end,
            keys.DELETE: imgui.Key.delete,
            keys.SPACE: imgui.Key.space,
            keys.BACKSPACE: imgui.Key.backspace,
            keys.ENTER: imgui.Key.enter,
            keys.ESCAPE: imgui.Key.escape,
        }

    def resize(self, width, height):
        self.io.display_size = self.wnd.size
        pixel_ratio = self.wnd.pixel_ratio
        self.io.display_framebuffer_scale = (pixel_ratio, pixel_ratio)

    def _update_textures(self, draw_data):
        for tex in imgui.get_platform_io().textures:
            if tex.status == imgui.ImTextureStatus.want_create:
                self._create_texture(tex)
            elif tex.status == imgui.ImTextureStatus.want_updates:
                self._update_texture(tex)
            elif tex.status == imgui.ImTextureStatus.want_destroy:
                self._destroy_texture(tex)

    def _create_texture(self, tex):
        pixels = tex.get_pixels_array()
        texture = self.ctx.texture((tex.width, tex.height), 4, bytes(pixels))
        texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
        texture.repeat_x = False
        texture.repeat_y = False
        self._textures[texture.glo] = texture
        tex.set_tex_id(texture.glo)
        tex.set_status(imgui.ImTextureStatus.ok)

    def _update_texture(self, tex):
        texture = self._textures.get(tex.tex_id)
        if texture is None:
            self._create_texture(tex)
            return
        pixels = tex.get_pixels_array()
        full = bytes(pixels)
        for rect in tex.updates:
            row = tex.width * 4
            region = b"".join(
                full[(rect.y + r) * row + rect.x * 4:(rect.y + r) * row + (rect.x + rect.w) * 4]
                for r in range(rect.h)
            )
            texture.write(region, viewport=(rect.x, rect.y, rect.w, rect.h))
        tex.set_status(imgui.ImTextureStatus.ok)

    def _destroy_texture(self, tex):
        texture = self._textures.pop(tex.tex_id, None)
        if texture is not None:
            texture.release()
        tex.set_tex_id(0)
        tex.set_status(imgui.ImTextureStatus.destroyed)

    def render(self, draw_data):
        self._update_textures(draw_data)

        io = self.io
        display_width, display_height = io.display_size
        fb_width = int(display_width * io.display_framebuffer_scale[0])
        fb_height = int(display_height * io.display_framebuffer_scale[1])
        if fb_width == 0 or fb_height == 0:
            return

        self._proj_mtx.value = (
            2.0 / display_width, 0.0, 0.0, 0.0,
            0.0, 2.0 / -display_height, 0.0, 0.0,
            0.0, 0.0, -1.0, 0.0,
            -1.0, 1.0, 0.0, 1.0,
        )

        draw_data.scale_clip_rects(io.display_framebuffer_scale)

        self.ctx.enable_only(moderngl.BLEND)
        self.ctx.blend_equation = moderngl.FUNC_ADD
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA

        for commands in draw_data.cmd_lists:
            vtx = ctypes.c_byte * commands.vtx_buffer.size() * imgui.VERTEX_SIZE
            idx = ctypes.c_byte * commands.idx_buffer.size() * imgui.INDEX_SIZE
            self._vbo.write((vtx).from_address(commands.vtx_buffer.data_address()))
            self._ibo.write((idx).from_address(commands.idx_buffer.data_address()))

            index_pos = 0
            for command in commands.cmd_buffer:
                texture = self._textures.get(command.tex_ref.get_tex_id())
                if texture is not None:
                    texture.use(0)
                x, y, z, w = command.clip_rect
                self.ctx.scissor = int(x), int(fb_height - w), int(z - x), int(w - y)
                self._vao.render(
                    moderngl.TRIANGLES,
                    vertices=command.elem_count,
                    first=index_pos,
                )
                index_pos += command.elem_count

        self.ctx.scissor = None

    def key_event(self, key, action, modifiers):
        imgui_key = self._keymap.get(key)
        if imgui_key is not None:
            down = action == self.wnd.keys.ACTION_PRESS
            self.io.add_key_event(imgui_key, down)

    def unicode_char_entered(self, char):
        self.io.add_input_character(ord(char))

    def mouse_position_event(self, x, y, dx, dy):
        self.io.add_mouse_pos_event(x, y)

    def mouse_drag_event(self, x, y, dx, dy):
        self.io.add_mouse_pos_event(x, y)

    def mouse_scroll_event(self, x_offset, y_offset):
        self.io.add_mouse_wheel_event(x_offset, y_offset)

    def mouse_press_event(self, x, y, button):
        self.io.add_mouse_pos_event(x, y)
        self.io.add_mouse_button_event(button - 1, True)

    def mouse_release_event(self, x, y, button):
        self.io.add_mouse_pos_event(x, y)
        self.io.add_mouse_button_event(button - 1, False)

    def shutdown(self):
        for texture in self._textures.values():
            texture.release()
        self._textures.clear()
        self._vao.release()
        self._vbo.release()
        self._ibo.release()
        self._prog.release()
        self.io.backend_flags &= ~imgui.BackendFlags_.renderer_has_textures
