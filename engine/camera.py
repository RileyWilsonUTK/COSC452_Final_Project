import numpy as np


def look_at(eye, target, up):
    f = target - eye
    f = f / np.linalg.norm(f)
    s = np.cross(f, up)
    s = s / np.linalg.norm(s)
    u = np.cross(s, f)

    return np.array([
        [s[0], s[1], s[2], -np.dot(s, eye)],
        [u[0], u[1], u[2], -np.dot(u, eye)],
        [-f[0], -f[1], -f[2], np.dot(f, eye)],
        [0.0,  0.0,  0.0,  1.0],
    ], dtype='f4')


def ortho_projection(left, right, bottom, top, near, far):
    return np.array([
        [2.0 / (right - left), 0.0, 0.0, -(right + left) / (right - left)],
        [0.0, 2.0 / (top - bottom), 0.0, -(top + bottom) / (top - bottom)],
        [0.0, 0.0, -2.0 / (far - near), -(far + near) / (far - near)],
        [0.0, 0.0, 0.0, 1.0],
    ], dtype='f4')


class Camera:
    def __init__(self):
        self.target = np.array([0.0, 0.0, 0.0], dtype='f4')
        self.distance = 8.0
        self.yaw = np.radians(45.0)
        self.pitch = np.radians(35.264)
        self.min_distance = 2.0
        self.max_distance = 50.0
        self.move_speed = 3.0
        self.zoom_speed = 2.0
        self.rotate_speed = 2.0

    @property
    def eye(self):
        y = self.distance * np.sin(self.pitch)
        r = self.distance * np.cos(self.pitch)
        x = r * np.sin(self.yaw)
        z = r * np.cos(self.yaw)
        return self.target + np.array([x, y, z], dtype='f4')

    def view_matrix(self):
        return look_at(self.eye, self.target, np.array([0.0, 1.0, 0.0], dtype='f4'))

    def mvp(self, aspect_ratio):
        half_size = self.distance * 0.8
        half_w = half_size * aspect_ratio
        half_h = half_size
        proj = ortho_projection(-half_w, half_w, -half_h, half_h, 0.5, 100.0)
        return (proj @ self.view_matrix()).astype('f4')

    def ray_from_screen(self, nx, ny, aspect_ratio):
        half_size = self.distance * 0.8
        half_w = half_size * aspect_ratio
        half_h = half_size

        view = self.view_matrix()
        inv_view = np.linalg.inv(view)

        v = np.array([nx * half_w, ny * half_h, -100.0, 1.0], dtype='f4')
        far = (inv_view @ v)[:3]

        v[2] = -0.5
        near = (inv_view @ v)[:3]

        origin = near
        direction = far - near
        direction = direction / np.linalg.norm(direction)
        return origin, direction

    def _ground_dirs(self):
        y = self.distance * np.sin(self.pitch)
        r = self.distance * np.cos(self.pitch)
        x = r * np.sin(self.yaw)
        z = r * np.cos(self.yaw)
        fwd = np.array([x, 0.0, z], dtype='f4')
        fwd = fwd / np.linalg.norm(fwd)
        rgt = np.cross(np.array([0.0, 1.0, 0.0], dtype='f4'), fwd)
        rgt = rgt / np.linalg.norm(rgt)
        return fwd, rgt

    def move_forward(self, dt):
        fwd, _ = self._ground_dirs()
        self.target -= fwd * self.move_speed * dt

    def move_backward(self, dt):
        fwd, _ = self._ground_dirs()
        self.target += fwd * self.move_speed * dt

    def move_left(self, dt):
        _, rgt = self._ground_dirs()
        self.target -= rgt * self.move_speed * dt

    def move_right(self, dt):
        _, rgt = self._ground_dirs()
        self.target += rgt * self.move_speed * dt

    def rotate(self, dx, dy, dt):
        self.yaw -= dx * self.rotate_speed * dt
        self.pitch += dy * self.rotate_speed * dt
        self.pitch = np.clip(self.pitch, 0.05, np.pi * 0.49)

    def zoom(self, amount):
        self.distance -= amount * self.zoom_speed
        self.distance = np.clip(self.distance, self.min_distance, self.max_distance)
