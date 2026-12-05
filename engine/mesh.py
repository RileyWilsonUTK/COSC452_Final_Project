import numpy as np


def load_obj(path):
    vertices = []
    faces = []

    with open(path) as f:
        for line in f:
            parts = line.strip().split()
            if not parts:
                continue
            if parts[0] == 'v':
                vertices.append([float(p) for p in parts[1:4]])
            elif parts[0] == 'f':
                indices = []
                for p in parts[1:]:
                    idx = p.split('/')[0]
                    indices.append(int(idx) - 1)
                if len(indices) == 3:
                    faces.append(indices)
                else:
                    for i in range(1, len(indices) - 1):
                        faces.append([indices[0], indices[i], indices[i + 1]])

    verts = np.array(vertices, dtype='f4')
    indices = np.array(faces, dtype='i4').flatten()
    return verts, indices


def _face_quad(v0, v1, v2, v3):
    return [v0, v1, v2, v0, v2, v3]


def unit_cube():
    return cube(1.0, 1.0, 1.0)


def cube(w, h, d):
    hw, hh, hd = w / 2.0, h / 2.0, d / 2.0
    verts = np.array([
        [-hw, -hh, -hd], [ hw, -hh, -hd], [ hw, -hh,  hd], [-hw, -hh,  hd],
        [-hw,  hh, -hd], [ hw,  hh, -hd], [ hw,  hh,  hd], [-hw,  hh,  hd],
    ], dtype='f4')
    idx = np.array([
        0, 1, 2,  0, 2, 3,    # bottom
        4, 6, 5,  4, 7, 6,    # top
        0, 4, 1,  1, 4, 5,    # front
        2, 6, 3,  3, 6, 7,    # back
        0, 3, 4,  4, 3, 7,    # left
        1, 5, 2,  2, 5, 6,    # right
    ], dtype='i4')
    return verts, idx


def quad(w, h):
    hw, hh = w / 2.0, h / 2.0
    verts = [
        [-hw, -hh, 0.0], [hw, -hh, 0.0],
        [-hw, hh, 0.0], [hw, hh, 0.0],
    ]
    idx = np.array([0, 1, 2, 2, 1, 3], dtype='i4')
    return np.array(verts, dtype='f4'), idx


def plane(size):
    hs = size / 2.0
    verts = [
        [-hs, 0.0, -hs], [hs, 0.0, -hs],
        [-hs, 0.0, hs], [hs, 0.0, hs],
    ]
    idx = np.array([0, 1, 2, 2, 1, 3], dtype='i4')
    return np.array(verts, dtype='f4'), idx
