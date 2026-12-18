"""Make a looping fire flipbook: 8x8 frames, each 128x256 -> 1024x2048 PNG.
Noise is periodic in time and in y, so the loop is seamless."""
import numpy as np
from PIL import Image

FW, FH, COLS, ROWS = 128, 256, 8, 8
N = COLS * ROWS
rng = np.random.default_rng(7)
PERM = rng.permutation(256)
PERM = np.concatenate([PERM, PERM])
GRAD = rng.normal(size=(256, 3))
GRAD /= np.linalg.norm(GRAD, axis=1, keepdims=True)


def fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def perlin3(x, y, z, px, py, pz):
    """periodic gradient noise; periods are lattice cells in each axis"""
    xi, yi, zi = np.floor(x).astype(int), np.floor(y).astype(int), np.floor(z).astype(int)
    xf, yf, zf = x - xi, y - yi, z - zi
    u, v, w = fade(xf), fade(yf), fade(zf)
    out = 0
    res = {}
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = PERM[(PERM[(PERM[(xi + dx) % px] + (yi + dy) % py) % 256] + (zi + dz) % pz) % 256]
                g = GRAD[h]
                d = g[..., 0] * (xf - dx) + g[..., 1] * (yf - dy) + g[..., 2] * (zf - dz)
                res[(dx, dy, dz)] = d
    def lerp(a, b, t):
        return a + (b - a) * t
    x00 = lerp(res[(0, 0, 0)], res[(1, 0, 0)], u)
    x10 = lerp(res[(0, 1, 0)], res[(1, 1, 0)], u)
    x01 = lerp(res[(0, 0, 1)], res[(1, 0, 1)], u)
    x11 = lerp(res[(0, 1, 1)], res[(1, 1, 1)], u)
    return lerp(lerp(x00, x10, v), lerp(x01, x11, v), w)


def fbm(x, y, t, base_px, base_py, base_pz, oct=4):
    s, a, tot = 1.0, 1.0, 0.0
    for o in range(oct):
        tot = tot + a * perlin3(x * s, y * s, t * s, int(base_px * s), int(base_py * s), int(base_pz * s))
        s *= 2.0
        a *= 0.5
    return tot


yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
nx = xx / FW            # 0..1 across
ny = 1.0 - yy / FH      # 0 at bottom, 1 at top
PX, PY, PZ = 4, 8, 4    # lattice periods (x across frame, y, time)
sheet = np.zeros((FH * ROWS, FW * COLS, 4), np.float32)

for f in range(N):
    t = f / N
    # noise rises: shift y by a whole period over the loop
    sx = nx * PX
    sy = (ny * 2.0 - t * 2.0) * (PY / 2.0) % PY
    sz = t * PZ
    warp = fbm(sx * 0.5 + 11.3, sy * 0.5, sz * 0.5 % PZ, PX, PY, PZ, 2)
    n = fbm(sx + warp * 0.8, sy, sz, PX, PY, PZ, 4)
    n2 = fbm(sx * 1.0 + 5.1, sy, (sz + 1.7) % PZ, PX, PY, PZ, 3)
    # flame body: wide at the bottom, thin flickering tip
    cx = 0.5 + 0.06 * n2 * ny * 2.0
    width = 0.30 * (1.0 - ny) ** 0.6 + 0.02
    dx = np.abs(nx - cx) / np.maximum(width, 1e-3)
    body = np.clip(1.0 - dx ** 1.6, 0, 1)
    vert = np.clip((1.0 - ny) * 1.25, 0, 1) ** 0.7
    base_fade = np.clip(ny / 0.08, 0, 1)
    heat = body * vert * base_fade
    env = np.exp(-((nx - cx) / (width * 1.7 + 0.04)) ** 2) * np.clip(1.0 - ny ** 2.2, 0, 1)
    heat = heat + (n * 0.9 + n2 * 0.3) * (0.35 + ny * 0.9) * env
    heat = np.clip(heat * 1.25 - 0.18, 0, 1) * env ** 0.35
    edge = np.clip(np.minimum(nx, 1 - nx) / 0.08, 0, 1) * np.clip((1 - ny) / 0.06, 0, 1)
    heat = heat * edge
    # rare sparks at the top
    heat = heat ** 1.2
    # colour ramp: dark red -> orange -> yellow -> pale core
    r = np.clip(heat * 2.2, 0, 1)
    g = np.clip(heat * 1.7 - 0.55, 0, 1) * 0.8
    b = np.clip(heat * 2.8 - 2.1, 0, 1) * 0.5
    a = np.clip(heat * 1.6, 0, 1)
    rgba = np.stack([r * a, g * a, b * a, a], -1)
    row, col = divmod(f, COLS)
    sheet[row * FH:(row + 1) * FH, col * FW:(col + 1) * FW] = rgba

img = (np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8)
Image.fromarray(img, "RGBA").save("T_FireFlipbook.png")
# preview strip of 8 frames
Image.fromarray(img[0:FH * 1, :, :3]).save("preview_row0.png")
print("done", img.shape)
