import numpy as np
import moderngl
from engine.mesh import cube


# Maximum plot extents. The full grid is 100x100 cells, addressed by integer
# grid coordinates in [-GRID_HALF, GRID_HALF). Keeping this bounded lets us
# serialise the whole plot into fixed-size arrays for save/load.
GRID_HALF = 50


def in_bounds(ix, iz):
    return -GRID_HALF <= ix < GRID_HALF and -GRID_HALF <= iz < GRID_HALF


HOVER_COLOR = np.array([0.6, 0.8, 0.3], dtype='f4')
SELECTED_COLOR = np.array([0.8, 0.15, 0.15], dtype='f4')
EXPAND_COLOR = np.array([0.95, 0.9, 0.45], dtype='f4')
EXPAND_HOVER_COLOR = np.array([1.0, 0.75, 0.2], dtype='f4')


def grid_coord(value, size=1.0):
    return int(round(value / size))


class Tile:
    def __init__(self, ctx, shader_program, x, y, z, size=1.0, color=None, owned=False):
        self.ctx = ctx
        self.prog = shader_program
        self.x = x
        self.y = y
        self.z = z
        self.size = size
        self._grid_id = (grid_coord(x, size), grid_coord(z, size))
        self.tile_id = f"({self._grid_id[0]},{self._grid_id[1]})"
        self.base_color = np.array(color or [0.62, 0.85, 0.45], dtype='f4')
        self.color = self.base_color.copy()
        self.owned = owned
        self.selected = False
        self.hovered = False
        self.expand_candidate = False
        self.crop = None

        vertices, indices = cube(1.0, 1.0, 1.0)
        self.vbo = ctx.buffer(vertices.tobytes())
        self.ibo = ctx.buffer(indices.tobytes())
        self.vao = ctx.vertex_array(
            shader_program,
            [(self.vbo, "3f", "in_position")],
            self.ibo,
        )

        self.model = np.eye(4, dtype='f4')
        self.model[0:3, 3] = np.array([x, y, z], dtype='f4')

    def grid_pos(self):
        return self._grid_id

    def ring(self):
        ix, iz = self.grid_pos()
        return max(abs(ix), abs(iz))

    def set_owned(self, owned):
        self.owned = owned
        self.expand_candidate = False
        if owned:
            self.selected = False
        self._refresh_color()

    def set_expand_candidate(self, candidate):
        self.expand_candidate = candidate and not self.owned
        self._refresh_color()

    def set_hovered(self, hovered):
        self.hovered = hovered
        self._refresh_color()

    def set_selected(self, selected):
        self.selected = selected
        self._refresh_color()

    def _refresh_color(self):
        if self.expand_candidate:
            self.color = (EXPAND_HOVER_COLOR if self.hovered else EXPAND_COLOR).copy()
        elif self.selected and not self.owned:
            self.color = SELECTED_COLOR.copy()
        elif self.selected or (self.hovered and self.owned):
            self.color = HOVER_COLOR.copy()
        else:
            self.color = self.base_color.copy()

    def render(self, mvp, outline_width=0.04):
        combined = (mvp @ self.model).astype('f4')
        self.prog["mvp"].write(combined.T.copy().tobytes())
        self.prog["color"].value = tuple(self.color)
        self.prog["outlineWidth"].value = outline_width
        self.vao.render()

    def release(self):
        self.vbo.release()
        self.ibo.release()
        self.vao.release()


class TileGenerator:
    def __init__(self, ctx, shader_program):
        self.ctx = ctx
        self.prog = shader_program
        self.tiles = []
        self.tiles_by_id = {}

    def _add(self, ix, iz, x, z, size, color, owned):
        if not in_bounds(ix, iz):
            return None
        t = Tile(self.ctx, self.prog, x, 0.0, z, size, color, owned=owned)
        self.tiles.append(t)
        self.tiles_by_id[(ix, iz)] = t
        return t

    def square_grid(self, radius, size=1.0, color=None, owned_radius=0):
        self.tiles.clear()
        self.tiles_by_id.clear()
        for ix in range(-radius, radius):
            for iz in range(-radius, radius):
                x = ix * size + size / 2.0
                z = iz * size + size / 2.0
                owned = max(abs(ix), abs(iz)) <= owned_radius
                self._add(ix, iz, x, z, size, color, owned)
        return self.tiles

    def circle_grid(self, radius, size=1.0, color=None, owned_radius=1):
        self.tiles.clear()
        self.tiles_by_id.clear()
        r_sq = (radius * size) ** 2
        for ix in range(-radius, radius):
            for iz in range(-radius, radius):
                cx = ix * size
                cz = iz * size
                if cx * cx + cz * cz <= r_sq:
                    owned = max(abs(ix), abs(iz)) <= owned_radius
                    self._add(ix, iz, cx, cz, size, color, owned)
        return self.tiles

    def neighbors(self, tile, radius=1):
        """Tiles within Chebyshev `radius` of `tile` (excluding the tile itself)."""
        ix, iz = tile.grid_pos()
        found = []
        for dx in range(-radius, radius + 1):
            for dz in range(-radius, radius + 1):
                if dx == 0 and dz == 0:
                    continue
                candidate = self.tiles_by_id.get((ix + dx, iz + dz))
                if candidate is not None:
                    found.append(candidate)
        return found

    def render_all(self, mvp, selected_tile=None, hovered_tile=None,
                   default_outline=0.04, selected_outline=0.12, expand_outline=0.1):
        for t in self.tiles:
            if not t.owned and not t.expand_candidate:
                continue
            if t.selected:
                outline = selected_outline
            elif t.expand_candidate:
                outline = expand_outline
            else:
                outline = default_outline
            t.render(mvp, outline)

    def release_all(self):
        for t in self.tiles:
            t.release()
        self.tiles.clear()
        self.tiles_by_id.clear()
