import os

import numpy as np

# We won't be using textures, so we can just use a default material for all meshes.
DEFAULT_MATERIAL = {
    "diffuse": (0.8, 0.8, 0.8),
    "specular": (0.0, 0.0, 0.0),
    "shininess": 1.0,
    "opacity": 1.0,
}


def load_mtl(path):
    """Parse a .mtl file into {material_name: material_dict}."""
    materials = {}
    current = None

    with open(path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.split()
            if not parts or parts[0].startswith("#"):
                continue
            key = parts[0]
            if key == "newmtl":
                current = dict(DEFAULT_MATERIAL)
                materials[" ".join(parts[1:])] = current
            elif current is None:
                continue
            elif key == "Kd":
                current["diffuse"] = tuple(float(v) for v in parts[1:4])
            elif key == "Ks":
                current["specular"] = tuple(float(v) for v in parts[1:4])
            elif key == "Ns":
                current["shininess"] = float(parts[1])
            elif key == "d":
                current["opacity"] = float(parts[1])
            elif key == "Tr":
                current["opacity"] = 1.0 - float(parts[1])

    return materials


class SubMesh:
    def __init__(self, material_name, vertices):
        self.material_name = material_name
        self.vertices = vertices


class ObjModel:
    """A loaded OBJ file split into per-material submeshes.

    The MTL file is resolved from ``materials_dir`` using the filename given in
    the OBJ's ``mtllib`` line, so models and materials live in separate folders.
    """

    def __init__(self, path, materials_dir, scale=1.0, center_xz=True, base_y=0.0):
        self.path = path
        self.materials_dir = materials_dir
        self.scale = scale
        self.center_xz = center_xz
        self.base_y = base_y

        verts, uvs, normals, mtl_libs, faces = self._parse_obj(path)
        self.materials = self._load_materials(mtl_libs)

        self.submeshes = []
        for mtl_name, tris in self._group_faces(faces).items():
            vertices = self._build_vertices(verts, uvs, normals, tris)
            if len(vertices):
                self.submeshes.append(SubMesh(mtl_name, vertices))

        self.bounds_min, self.bounds_max = self._bounds(verts * scale)
        self.offset = self._offset()
        self._gpu_cache = {}

    def _parse_obj(self, path):
        verts, uvs, normals = [], [], []
        mtl_libs = []
        faces = []

        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.split()
                if not parts or parts[0].startswith("#"):
                    continue
                key = parts[0]
                if key == "v":
                    verts.append([float(p) for p in parts[1:4]])
                elif key == "vt":
                    uvs.append([float(p) for p in parts[1:3]])
                elif key == "vn":
                    normals.append([float(p) for p in parts[1:4]])
                elif key == "mtllib":
                    mtl_libs.append(" ".join(parts[1:]))
                elif key == "usemtl":
                    faces.append(("usemtl", " ".join(parts[1:])))
                elif key == "f":
                    faces.append(("f", parts[1:]))

        return (
            np.array(verts, dtype="f4"),
            np.array(uvs, dtype="f4") if uvs else np.zeros((0, 2), dtype="f4"),
            np.array(normals, dtype="f4") if normals else np.zeros((0, 3), dtype="f4"),
            mtl_libs,
            faces,
        )

    def _load_materials(self, mtl_libs):
        materials = {}
        for lib in mtl_libs:
            path = os.path.join(self.materials_dir, os.path.basename(lib))
            if os.path.isfile(path):
                materials.update(load_mtl(path))
        return materials

    @staticmethod
    def _group_faces(faces):
        groups = {}
        current = "default"
        for kind, value in faces:
            if kind == "usemtl":
                current = value
                groups.setdefault(current, [])
            else:
                groups.setdefault(current, []).append(value)
        return groups

    def _build_vertices(self, verts, uvs, normals, tris):
        data = []
        for face in tris:
            corners = []
            for corner in face:
                bits = corner.split("/")
                vi = int(bits[0])
                vi = vi - 1 if vi > 0 else len(verts) + vi
                ti = int(bits[1]) - 1 if len(bits) > 1 and bits[1] else -1
                ni = int(bits[2]) - 1 if len(bits) > 2 and bits[2] else -1
                has_normal = ni >= 0 and ni < len(normals)
                corners.append((vi, ti, ni, has_normal))

            for i in range(1, len(corners) - 1):
                tri = [corners[0], corners[i], corners[i + 1]]
                p0, p1, p2 = (verts[c[0]] for c in tri)
                face_normal = np.cross(p1 - p0, p2 - p0)
                length = np.linalg.norm(face_normal)

                for vi, ti, ni, has_normal in tri:
                    uv = uvs[ti] if 0 <= ti < len(uvs) else np.zeros(2, dtype="f4")
                    if has_normal:
                        n = normals[ni]
                    elif length > 0:
                        n = face_normal / length
                    else:
                        n = np.array([0.0, 1.0, 0.0], dtype="f4")
                    data.append((*(verts[vi] * self.scale), *uv, *n))

        return np.array(data, dtype="f4")

    @staticmethod
    def _bounds(verts):
        if not len(verts):
            return np.zeros(3, dtype="f4"), np.zeros(3, dtype="f4")
        return verts.min(axis=0), verts.max(axis=0)

    def _offset(self):
        offset = np.zeros(3, dtype="f4")
        if self.center_xz:
            offset[0] = -0.5 * (self.bounds_min[0] + self.bounds_max[0])
            offset[2] = -0.5 * (self.bounds_min[2] + self.bounds_max[2])
        offset[1] = self.base_y - self.bounds_min[1]
        return offset

    def gpu_batches(self, ctx, program):
        """Shared (material, vao, vbo) batches for this model, uploaded once."""
        key = id(program)
        if key not in self._gpu_cache:
            batches = []
            for sub in self.submeshes:
                vbo = ctx.buffer(sub.vertices.tobytes())
                vao = ctx.vertex_array(
                    program,
                    [(vbo, "3f 8x 3f", "in_position", "in_normal")],
                )
                mat = self.materials.get(sub.material_name, DEFAULT_MATERIAL)
                batches.append((mat, vao, vbo))
            self._gpu_cache[key] = batches
        return self._gpu_cache[key]

    def release_gpu(self, batches):
        for key, cached in list(self._gpu_cache.items()):
            if cached is batches:
                for _, vao, vbo in cached:
                    vao.release()
                    vbo.release()
                del self._gpu_cache[key]


class ModelInstance:
    """A placed copy of an ObjModel. Geometry buffers are shared per model."""

    def __init__(self, ctx, program, model, position=(0.0, 0.0, 0.0), yaw=0.0):
        self.ctx = ctx
        self.program = program
        self.model = model
        self.position = np.array(position, dtype="f4")
        self.yaw = yaw
        self.scale = 1.0
        self.transform = np.eye(4, dtype="f4")
        self._build_transform()
        self.batches = model.gpu_batches(ctx, program)

    def _build_transform(self):
        c, s = np.cos(self.yaw), np.sin(self.yaw)
        rot = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype="f4")
        self.transform[:3, :3] = rot * self.scale
        self.transform[:3, 3] = self.position + (rot @ self.model.offset) * self.scale

    def set_transform(self, position=None, yaw=None):
        if position is not None:
            self.position = np.array(position, dtype="f4")
        if yaw is not None:
            self.yaw = yaw
        self._build_transform()

    def set_scale(self, scale):
        self.scale = float(scale)
        self._build_transform()

    def render(self, mvp):
        combined = (mvp @ self.transform).astype("f4")
        self.program["mvp"].write(combined.T.copy().tobytes())
        for mat, vao, _ in self.batches:
            self.program["material.diffuse"].value = tuple(mat["diffuse"])
            vao.render()

    def release(self):
        self.model.release_gpu(self.batches)
