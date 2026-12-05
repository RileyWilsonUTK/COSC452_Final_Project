import numpy as np
import moderngl


class Pastel:
    salmon = np.array([0.98, 0.5, 0.45], dtype='f4')
    peach = np.array([1.0, 0.7, 0.5], dtype='f4')
    apricot = np.array([0.98, 0.8, 0.6], dtype='f4')
    lavender = np.array([0.6, 0.5, 0.85], dtype='f4')
    lilac = np.array([0.8, 0.6, 0.9], dtype='f4')
    mauve = np.array([0.7, 0.5, 0.7], dtype='f4')
    periwinkle = np.array([0.65, 0.65, 0.95], dtype='f4')
    sky_blue = np.array([0.5, 0.7, 0.9], dtype='f4')
    baby_blue = np.array([0.6, 0.8, 1.0], dtype='f4')
    powder_blue = np.array([0.65, 0.85, 0.9], dtype='f4')
    cornflower = np.array([0.4, 0.6, 0.8], dtype='f4')
    mint = np.array([0.6, 0.95, 0.7], dtype='f4')
    seafoam = np.array([0.5, 0.85, 0.7], dtype='f4')
    sage = np.array([0.7, 0.8, 0.6], dtype='f4')
    butter = np.array([1.0, 0.95, 0.6], dtype='f4')
    lemon = np.array([0.95, 0.9, 0.5], dtype='f4')
    cream = np.array([1.0, 0.95, 0.8], dtype='f4')
    blush = np.array([1.0, 0.75, 0.8], dtype='f4')
    rose = np.array([0.95, 0.6, 0.7], dtype='f4')
    coral = np.array([0.95, 0.6, 0.55], dtype='f4')
    slate = np.array([0.5, 0.55, 0.6], dtype='f4')
    cloud = np.array([0.85, 0.85, 0.9], dtype='f4')
    twilight = np.array([0.25, 0.2, 0.35], dtype='f4')
    moonstone = np.array([0.35, 0.5, 0.65], dtype='f4')


TIMES_OF_DAY = {
    "Morning": {
        "top": Pastel.powder_blue.copy(),
        "bottom": Pastel.apricot.copy(),
    },
    "Daytime": {
        "top": Pastel.cornflower.copy(),
        "bottom": Pastel.powder_blue.copy(),
    },
    "Evening": {
        "top": Pastel.twilight.copy(),
        "bottom": Pastel.peach.copy(),
    },
    "Night": {
        "top": Pastel.twilight.copy(),
        "bottom": Pastel.moonstone.copy(),
    },
}


class Sky:
    def __init__(self, ctx, shaders_dir="engine/shaders", time_of_day="Daytime"): #Daytime by default
        self.ctx = ctx

        self.prog = ctx.program(
            vertex_shader=open(f"{shaders_dir}/sky.vert").read(),
            fragment_shader=open(f"{shaders_dir}/sky.frag").read(),
        )

        self.vbo = None
        self.vao = None
        self._init_geom()
        self.set_time(time_of_day)

    def _init_geom(self):
        verts = np.array([-1, -1, 3, -1, -1, 3], dtype='f4')
        self.vbo = self.ctx.buffer(verts.tobytes())
        self.vao = self.ctx.vertex_array(self.prog, [(self.vbo, "2f", "in_position")])

    def set_time(self, time_of_day):
        preset = TIMES_OF_DAY.get(time_of_day, TIMES_OF_DAY["Daytime"])
        self.top_color = preset["top"].copy()
        self.bottom_color = preset["bottom"].copy()
        self.prog["topColor"].value = tuple(self.top_color)
        self.prog["bottomColor"].value = tuple(self.bottom_color)

    def render(self):
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.vao.render()
        self.ctx.enable(moderngl.DEPTH_TEST)

    def release(self):
        if self.vbo:
            self.vbo.release()
        if self.vao:
            self.vao.release()
