import numpy as np


def ray_aabb_intersect(origin, direction, box_min, box_max):
    """Slabs method ray-vs-AABB intersection. Returns t (distance) or None."""
    inv_dir = np.array([1.0 / d if d != 0.0 else 1e20 for d in direction], dtype='f4')
    t1 = (box_min - origin) * inv_dir
    t2 = (box_max - origin) * inv_dir
    tmin = np.maximum(np.minimum(t1, t2), np.minimum(t2, t1))
    tmax = np.minimum(np.maximum(t1, t2), np.maximum(t2, t1))
    tmin = tmin.max()
    tmax = tmax.min()
    if tmax >= max(tmin, 0.0):
        return tmin if tmin > 0 else 0.0
    return None


def pick_tile(origin, direction, tiles):
    """Return the closest Tile hit by the ray, or None."""
    best_t = float('inf')
    best_tile = None

    for t in tiles:
        hs = t.size / 2.0
        box_min = np.array([t.x - hs, -hs, t.z - hs], dtype='f4')
        box_max = np.array([t.x + hs, hs, t.z + hs], dtype='f4')

        t_hit = ray_aabb_intersect(origin, direction, box_min, box_max)
        if t_hit is not None and t_hit < best_t:
            best_t = t_hit
            best_tile = t

    return best_tile


def pick_tile_by_plane(origin, direction, tiles, plane_y=0.5):
    """Pick the tile whose top face contains the ray's hit on the plane y=plane_y.

    Avoids the tall side boxes of neighbouring tiles occluding the intended
    top face (which happens with pure AABB picking on a tilted camera).
    """
    if abs(direction[1]) < 1e-6:
        return None
    t = (plane_y - origin[1]) / direction[1]
    if t <= 0:
        return None
    hit = origin + direction * t
    hx, hz = float(hit[0]), float(hit[2])

    for tile in tiles:
        hs = tile.size / 2.0
        if abs(hx - tile.x) <= hs and abs(hz - tile.z) <= hs:
            return tile
    return None


def pick_tile_by_plane_id(origin, direction, tiles_by_id, size=1.0, plane_y=0.5):
    """Same as pick_tile_by_plane but resolves via a {(ix, iz): tile} map."""
    if abs(direction[1]) < 1e-6:
        return None
    t = (plane_y - origin[1]) / direction[1]
    if t <= 0:
        return None
    hit = origin + direction * t
    ix = int(round(float(hit[0]) / size))
    iz = int(round(float(hit[2]) / size))
    return tiles_by_id.get((ix, iz))
