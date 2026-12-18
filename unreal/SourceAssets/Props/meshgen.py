"""Generate Mahasona props as OBJ (cm, Z up) + textures (PNG).
Each OBJ uses 'usemtl <Name>' groups; the Unreal script assigns materials by slot name.

  SM_Sarong    : flared wrap skirt + waist sash        (actor frame: +X front, +Y right, origin at waist)
  SM_Kaduwa    : curved Sri Lankan sword, blade along +Z from guard (z=0), edge on +X side
  SM_Bracelet  : gold ring, axis along +Z
  SM_Mane      : shaggy hair cards for head/neck/shoulders (actor frame, origin at head centre)
  SM_PlayerAxe : axe, handle along +Z (grip at z=0..), head at top, edge toward +X
  SM_PlayerTorch: stick along +Z, cloth head at top (z 40..52)
"""
import math
import numpy as np
from PIL import Image, ImageFilter

rng = np.random.default_rng(5)


# ------------------------------------------------------------------ OBJ writer
class Obj:
    def __init__(self):
        self.v, self.vt, self.groups = [], [], {}

    def add(self, mtl, verts, uvs, faces):
        """verts Nx3, uvs Nx2, faces list of index triples (local)"""
        base_v = len(self.v)
        base_t = len(self.vt)
        self.v.extend([tuple(p) for p in verts])
        self.vt.extend([tuple(t) for t in uvs])
        g = self.groups.setdefault(mtl, [])
        for f in faces:
            g.append(tuple((base_v + i, base_t + i) for i in f))

    def grid(self, mtl, P, U, V, flip=False, close_u=False):
        """P: (nu, nv, 3) grid of points; U,V uv grids (nu, nv)"""
        nu, nv = P.shape[:2]
        verts = P.reshape(-1, 3)
        uvs = np.stack([U.reshape(-1), V.reshape(-1)], 1)
        faces = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                a, b, c, d = i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1
                if flip:
                    faces += [(a, c, b), (a, d, c)]
                else:
                    faces += [(a, b, c), (a, c, d)]
        self.add(mtl, verts, uvs, faces)

    def write(self, path):
        # smooth normals per position
        V = np.array(self.v, float)
        N = np.zeros_like(V)
        for g in self.groups.values():
            for f in g:
                ids = [x[0] for x in f]
                a, b, c = V[ids[0]], V[ids[1]], V[ids[2]]
                n = np.cross(b - a, c - a)
                for i in ids:
                    N[i] += n
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        with open(path, "w") as fh:
            fh.write("# Mahasona prop\n")
            for p in V:
                fh.write(f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
            for t in self.vt:
                fh.write(f"vt {t[0]:.5f} {1 - t[1]:.5f}\n")
            for n in N:
                fh.write(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n")
            for m, g in self.groups.items():
                fh.write(f"g {m}\nusemtl {m}\n")
                for f in g:
                    fh.write("f " + " ".join(f"{vi+1}/{ti+1}/{vi+1}" for vi, ti in f) + "\n")
        print(path, len(V), "verts")


def lathe(obj, mtl, profile, nseg=32, u_rep=1.0, wobble=None):
    """profile: list of (r, z, v). rotate around Z."""
    th = np.linspace(0, 2 * np.pi, nseg + 1)
    P = np.zeros((nseg + 1, len(profile), 3))
    U = np.zeros((nseg + 1, len(profile)))
    Vv = np.zeros_like(U)
    for i, t in enumerate(th):
        for j, (r, z, v) in enumerate(profile):
            rr = r * (wobble(t, j) if wobble else 1.0)
            P[i, j] = (rr * math.cos(t), rr * math.sin(t), z)
            U[i, j] = i / nseg * u_rep
            Vv[i, j] = v
    obj.grid(mtl, P, U, Vv)


# ------------------------------------------------------------------ textures
def noise2(h, w, scale, oct=4, seed=0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp = 1.0
    for o in range(oct):
        sh, sw = max(2, int(h / scale * 2 ** o)), max(2, int(w / scale * 2 ** o))
        n = r.random((sh, sw))
        img = Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(img, float) / 255 * amp
        amp *= 0.5
    out -= out.min()
    return out / out.max()


def save_rgb(name, arr, alpha=None):
    a = np.clip(arr, 0, 1)
    if alpha is not None:
        a = np.dstack([a, np.clip(alpha, 0, 1)])
        Image.fromarray((a * 255).astype(np.uint8), "RGBA").save(name)
    else:
        Image.fromarray((a * 255).astype(np.uint8), "RGB").save(name)
    print(name)


def tex_sarong():
    H, W = 512, 1024
    v = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    u = np.linspace(0, 1, W)[None, :] * np.ones((H, 1))
    n = noise2(H, W, 64, 5, 1)
    weave = 0.92 + 0.08 * (np.sin(u * W * 1.2) * np.sin(v * H * 1.2))
    red = np.array([0.50, 0.035, 0.025])
    col = red[None, None, :] * (0.75 + 0.35 * n)[..., None] * weave[..., None]
    # vertical folds darken
    folds = 0.8 + 0.2 * np.sin(u * 2 * np.pi * 9 + n * 2)
    col *= folds[..., None]
    black = np.array([0.02, 0.012, 0.01])
    gold = np.array([0.75, 0.48, 0.10])

    def band(v0, v1, c, soft=0.004):
        m = np.clip((v - v0) / soft, 0, 1) * np.clip((v1 - v) / soft, 0, 1)
        return m[..., None], c

    for v0, v1, c in ((0.0, 0.07, black), (0.075, 0.09, gold), (0.70, 0.715, gold), (0.73, 0.86, black),
                      (0.875, 0.89, gold), (0.95, 1.0, black)):
        m, cc = band(v0, v1, c)
        col = col * (1 - m) + (cc[None, None, :] * (0.8 + 0.3 * n[..., None])) * m
    # little gold diamonds in the black band
    dm = (np.abs(((u * 48) % 1) - 0.5) + np.abs((v - 0.795) / 0.05)) < 0.35
    dm &= (v > 0.75) & (v < 0.84)
    col[dm] = gold * 0.9
    # dirt at hem
    col *= (1 - 0.35 * np.clip((v - 0.9) / 0.1, 0, 1) * n)[..., None]
    save_rgb("T_Sarong.png", col)


def tex_metal(name, base, edge_bright, spine_dark=0.6, scratches=True):
    H, W = 1024, 256
    u = np.linspace(0, 1, W)[None, :] * np.ones((H, 1))   # across blade: 0 spine -> 1 edge
    v = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    n = noise2(H, W, 32, 4, 3)
    brushed = noise2(H, W // 8, 4, 3, 4)
    brushed = np.asarray(Image.fromarray((brushed * 255).astype(np.uint8)).resize((W, H)), float) / 255
    c = np.array(base)[None, None, :] * (spine_dark + (1 - spine_dark) * u[..., None])
    c *= (0.85 + 0.15 * brushed)[..., None]
    edge = np.clip((u - 0.82) / 0.18, 0, 1)
    c = c * (1 - edge[..., None]) + np.array(edge_bright)[None, None, :] * edge[..., None]
    # dark forge stains and rust spots
    stain = np.clip((n - 0.6) * 3, 0, 1)
    c *= (1 - 0.5 * stain)[..., None]
    c += np.array([0.06, 0.025, 0.0]) * stain[..., None] * (1 - u[..., None])
    if scratches:
        img = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))
        arr = np.asarray(img).copy()
        for _ in range(140):
            x0, y0 = rng.integers(0, W), rng.integers(0, H)
            L = rng.integers(10, 60)
            ang = rng.uniform(-0.3, 0.3)
            for t in range(L):
                x, y = int(x0 + t * math.sin(ang)), int(y0 + t * math.cos(ang))
                if 0 <= x < W and 0 <= y < H:
                    arr[y, x] = np.minimum(arr[y, x].astype(int) + 40, 255)
        c = arr / 255.0
    save_rgb(name, c)


def tex_wood(name, base=(0.23, 0.12, 0.06)):
    H, W = 1024, 256
    v = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    u = np.linspace(0, 1, W)[None, :] * np.ones((H, 1))
    n = noise2(H, W, 48, 4, 7)
    grain = np.sin((u * 40 + n * 6 + np.sin(v * 9) * 0.6) * np.pi)
    c = np.array(base)[None, None, :] * (0.7 + 0.25 * grain[..., None] + 0.25 * n[..., None])
    # hand grime near grip (v 0.55..0.9 = lower part)
    c *= (1 - 0.25 * np.clip((v - 0.5) * 3, 0, 1) * (1 - np.clip((v - 0.95) * 20, 0, 1)))[..., None]
    save_rgb(name, c)


def tex_leather():
    H, W = 256, 256
    n = noise2(H, W, 16, 4, 9)
    wrap = (np.sin(np.linspace(0, 1, H)[:, None] * np.pi * 24 + np.linspace(0, 1, W)[None, :] * 6) > 0.6)
    c = np.array([0.10, 0.055, 0.03])[None, None, :] * (0.7 + 0.5 * n[..., None])
    c *= np.where(wrap, 0.55, 1.0)[..., None]
    save_rgb("T_Leather.png", c)


def tex_gold():
    H, W = 256, 256
    n = noise2(H, W, 24, 4, 11)
    c = np.array([0.85, 0.58, 0.18])[None, None, :] * (0.75 + 0.3 * n[..., None])
    save_rgb("T_Gold.png", c)


def tex_cloth_burnt():
    """torch head: dark oily cloth; alpha = ember glow mask"""
    H, W = 512, 512
    v = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    u = np.linspace(0, 1, W)[None, :] * np.ones((H, 1))
    n = noise2(H, W, 32, 5, 13)
    wraps = 0.75 + 0.25 * np.sin((v * 7 + u * 1.0) * 2 * np.pi)
    c = np.array([0.08, 0.05, 0.03])[None, None, :] * (0.5 + 0.6 * n[..., None]) * wraps[..., None]
    char = np.clip(1 - v * 1.6 + (n - 0.5), 0, 1)       # top (v=0) is charred
    c *= (1 - 0.8 * char)[..., None]
    ember = np.clip((n - 0.62) * 6, 0, 1) * np.clip(1 - v * 1.8, 0, 1)
    save_rgb("T_TorchCloth.png", c, ember)


def tex_hair():
    """hair card: strands on transparent; base colour near-black with grey tips"""
    H, W = 1024, 256
    alpha = np.zeros((H, W))
    col = np.zeros((H, W, 3))
    for _ in range(170):
        x = rng.uniform(4, W - 4)
        w = rng.uniform(1.2, 3.5)
        L = rng.uniform(0.55, 1.0) * H
        curve = rng.uniform(-25, 25)
        shade = rng.uniform(0.02, 0.10)
        ys = np.arange(int(L))
        xs = x + curve * (ys / H) ** 2 + rng.uniform(-3, 3) * np.sin(ys / rng.uniform(40, 120))
        for y, xc in zip(ys, xs):
            taper = w * (1 - (y / L) ** 2.5)
            x0, x1 = int(max(0, xc - taper - 1)), int(min(W, xc + taper + 2))
            xx = np.arange(x0, x1)
            a = np.clip(taper + 0.5 - np.abs(xx - xc), 0, 1)
            alpha[y, x0:x1] = np.maximum(alpha[y, x0:x1], a)
            tip = y / L
            g = shade + 0.12 * tip ** 3
            col[y, x0:x1] = np.maximum(col[y, x0:x1], g)
    save_rgb("T_Hair.png", col, alpha)


# ------------------------------------------------------------------ meshes
def sarong():
    o = Obj()
    prof = []
    L = 50.0
    for j in range(14):
        t = j / 13
        r = 16.5 + 9.0 * t ** 1.2
        prof.append((r, -L * t, 0.09 + 0.91 * t))

    def wob(th, j):
        t = j / 13
        e = 1.0 + 0.18 * math.cos(2 * th) * -1     # flatter front/back than sides
        fold = 1 + (0.02 + 0.06 * t) * math.sin(9 * th + t * 2)
        return e * fold

    lathe(o, "Cloth", prof, 48, 1.0, wob)
    # waist sash: a fat ring
    sash = []
    for j in range(7):
        a = j / 6 * math.pi
        sash.append((17.8 + 1.8 * math.sin(a), 1.5 - 5.5 * j / 6, j / 6))

    def wob2(th, j):
        return 1.0 + 0.18 * math.cos(2 * th) * -1
    lathe(o, "Sash", sash, 48, 6.0, wob2)
    o.write("SM_Sarong.obj")


def kaduwa():
    o = Obj()
    n = 40
    Lb = 72.0
    ts = np.linspace(0, 1, n)
    # spine curve bends back (-X) toward the tip
    spine = np.stack([-9.0 * ts ** 2, np.zeros(n), Lb * ts], 1)
    d = np.gradient(spine, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    perp = np.stack([d[:, 2], np.zeros(n), -d[:, 0]], 1)     # toward edge (+X)
    width = 3.6 + 3.6 * ts ** 1.6
    width[-6:] *= np.linspace(1, 0.05, 6) ** 0.6              # clipped point
    thick = 0.45 * (1 - 0.5 * ts)
    # cross section: spine top, mid top, edge, mid bottom, spine bottom
    sec = [(0.0, 1.0, 0.0), (0.55, 0.7, 0.45), (1.0, 0.0, 1.0), (0.55, -0.7, 0.45), (0.0, -1.0, 0.0)]
    P = np.zeros((n, len(sec) + 1, 3))
    U = np.zeros((n, len(sec) + 1))
    V = np.zeros_like(U)
    for i in range(n):
        for j, (wf, tf, uu) in enumerate(sec + [sec[0]]):
            p = spine[i] + perp[i] * width[i] * wf
            p = p + np.array([0, thick[i] * tf, 0])
            P[i, j] = p
            U[i, j] = uu
            V[i, j] = 1 - ts[i]
    o.grid("Blade", P, U, V, flip=True)
    # guard: flat bar with curled ends
    gp = []
    for j in range(16):
        a = j / 15
        x = -5 + 13 * a
        z = 0.4 * math.sin(a * math.pi) - 1.2 * (abs(a - 0.5) * 2) ** 3
        gp.append((x, z))
    Pg = np.zeros((len(gp), 5, 3))
    Ug = np.zeros((len(gp), 5))
    Vg = np.zeros_like(Ug)
    for i, (x, z) in enumerate(gp):
        for j, ang in enumerate(np.linspace(0, 2 * np.pi, 5)):
            Pg[i, j] = (x, 1.0 * math.cos(ang), z - 0.8 + 0.8 * math.sin(ang))
            Ug[i, j] = j / 4
            Vg[i, j] = i / 15
    o.grid("Brass", Pg, Ug, Vg)
    # grip
    grip = [(1.5, -1.0, 0.0), (1.7, -4.0, 0.2), (1.8, -9.0, 0.5), (1.6, -14.0, 0.85), (1.4, -15.5, 1.0)]
    lathe(o, "Grip", grip, 16, 3.0)
    # pommel: lion-ish knob, just a bulb
    pom = [(0.2, -15.0, 0), (2.4, -16.0, 0.2), (2.8, -18.0, 0.5), (2.0, -20.0, 0.8), (0.1, -21.0, 1.0)]

    def bend(th, j):
        return 1.0
    lathe(o, "Brass", pom, 16, 1.0, bend)
    o.write("SM_Kaduwa.obj")


def bracelet():
    o = Obj()
    R, r = 5.2, 0.8
    nu, nv = 40, 10
    P = np.zeros((nu + 1, nv + 1, 3))
    U = np.zeros((nu + 1, nv + 1))
    V = np.zeros_like(U)
    for i in range(nu + 1):
        a = i / nu * 2 * np.pi
        for j in range(nv + 1):
            b = j / nv * 2 * np.pi
            rr = R + r * math.cos(b) * (1 + 0.15 * math.sin(a * 12))
            P[i, j] = (rr * math.cos(a), rr * math.sin(a), r * math.sin(b) * 1.6)
            U[i, j] = i / nu * 4
            V[i, j] = j / nv
    o.grid("Gold", P, U, V, flip=True)
    o.write("SM_Bracelet.obj")


def mane():
    """hair cards around the back/top/sides of the head and down the neck.
    actor frame, origin = head centre: +X front, +Z up."""
    o = Obj()
    cards = 0
    for k in range(240):
        # root on a sphere, back hemisphere + top + sides
        th = rng.uniform(math.radians(70), math.radians(290))     # around Z, 180 = straight back
        ph = rng.uniform(math.radians(-25), math.radians(75))     # elevation
        R = 11.0
        root = np.array([R * math.cos(ph) * math.cos(th), R * math.cos(ph) * math.sin(th), R * math.sin(ph) + 2])
        outward = root / np.linalg.norm(root)
        L = rng.uniform(22, 48) * (1.25 if ph < math.radians(20) else 1.0)
        W = rng.uniform(3.0, 5.5)
        segs = 6
        pts = [root]
        dirv = outward * 0.8 + np.array([-0.35, 0, 0.15])
        for s in range(segs):
            dirv = dirv + np.array([0, 0, -0.28]) + rng.normal(0, 0.06, 3)    # gravity + messiness
            dirv /= np.linalg.norm(dirv)
            pts.append(pts[-1] + dirv * L / segs)
        pts = np.array(pts)
        side = np.cross(outward, np.array([0, 0, 1.0]))
        if np.linalg.norm(side) < 1e-3:
            side = np.array([0, 1.0, 0])
        side /= np.linalg.norm(side)
        side = side * math.cos(rng.uniform(-0.6, 0.6)) + outward * 0.3
        side /= np.linalg.norm(side)
        P = np.zeros((segs + 1, 2, 3))
        U = np.zeros((segs + 1, 2))
        V = np.zeros_like(U)
        u0 = rng.uniform(0, 0.5)
        for i, p in enumerate(pts):
            w = W * (1 - 0.5 * i / segs)
            P[i, 0] = p - side * w / 2
            P[i, 1] = p + side * w / 2
            U[i] = (u0, u0 + 0.5)
            V[i] = i / segs
        o.grid("Hair", P, U, V)
        cards += 1
    o.write("SM_Mane.obj")


def player_axe():
    o = Obj()
    # handle: slight S-curve, swelling at the end, along +Z from 0 (butt) to 62
    n = 24
    zs = np.linspace(0, 62, n)
    th = np.linspace(0, 2 * np.pi, 13)
    P = np.zeros((n, 13, 3))
    U = np.zeros((n, 13))
    V = np.zeros_like(U)
    for i, z in enumerate(zs):
        t = z / 62
        cx = 1.2 * math.sin(t * math.pi * 1.2)
        rx = 1.7 + (0.5 if t < 0.06 else 0) - 0.35 * t
        ry = rx * 0.75
        for j, a in enumerate(th):
            P[i, j] = (cx + rx * math.cos(a), ry * math.sin(a), z)
            U[i, j] = j / 12
            V[i, j] = 1 - t
    o.grid("Wood", P, U, V)
    # butt cap
    # leather wrap around grip z 4..20
    grip = [(2.05 - 0.1 * (k % 2), 4 + k * 1.6, k / 10) for k in range(11)]
    lathe(o, "Leather", grip, 13, 2.0)
    # axe head: bearded profile in XZ, thick at eye, thin at edge (+X)
    prof_top = [(-3.5, 63.5), (-1, 64.5), (3, 64.0), (7, 65.5), (11, 68.5), (13.5, 70.0)]
    prof_bot = [(-3.5, 54.5), (-1, 54.0), (3, 53.0), (6, 49.0), (9.5, 45.5), (13.0, 44.5)]
    edge = [(13.5, 70.0), (14.6, 64.0), (14.8, 57.0), (14.0, 49.0), (13.0, 44.5)]
    # build as rows from back (x=-3.5) to edge: sample top & bottom profiles by x
    xs = np.linspace(-3.5, 13.2, 18)
    top = np.interp(xs, [p[0] for p in prof_top], [p[1] for p in prof_top])
    bot = np.interp(xs, [p[0] for p in prof_bot], [p[1] for p in prof_bot])
    thick = np.interp(xs, [-3.5, 1.5, 4, 12.5, 13.2], [2.6, 2.6, 1.0, 0.25, 0.08])
    nz = 10
    for side in (1, -1):
        P = np.zeros((len(xs), nz, 3))
        U = np.zeros((len(xs), nz))
        V = np.zeros_like(U)
        for i, x in enumerate(xs):
            for j in range(nz):
                z = bot[i] + (top[i] - bot[i]) * j / (nz - 1)
                P[i, j] = (x, side * thick[i], z)
                U[i, j] = (x + 3.5) / 17
                V[i, j] = 1 - (z - 44) / 27
        o.grid("Iron", P, U, V, flip=(side < 0))
    # rim strips (top, bottom, back) to close the solid
    for prof_z, flip in ((top, False), (bot, True)):
        P = np.zeros((len(xs), 2, 3))
        U = np.zeros((len(xs), 2))
        V = np.zeros_like(U)
        for i, x in enumerate(xs):
            P[i, 0] = (x, thick[i], prof_z[i])
            P[i, 1] = (x, -thick[i], prof_z[i])
            U[i] = (x + 3.5) / 17
            V[i] = (0.0, 0.05)
        o.grid("Iron", P, U, V, flip=flip)
    # sharp edge strip
    P = np.zeros((nz, 2, 3))
    U = np.zeros((nz, 2))
    V = np.zeros_like(U)
    for j in range(nz):
        z = bot[-1] + (top[-1] - bot[-1]) * j / (nz - 1)
        bulge = 0.9 * math.sin(j / (nz - 1) * math.pi)
        P[j, 0] = (xs[-1] + bulge, thick[-1], z)
        P[j, 1] = (xs[-1] + bulge, -thick[-1], z)
        U[j] = (1.0, 1.0)
        V[j] = (j / nz, j / nz)
    o.grid("Iron", P, U, V, flip=True)
    # back poll
    P = np.zeros((nz, 2, 3))
    for j in range(nz):
        z = bot[0] + (top[0] - bot[0]) * j / (nz - 1)
        P[j, 0] = (xs[0], -thick[0], z)
        P[j, 1] = (xs[0], thick[0], z)
    o.grid("Iron", P, np.zeros((nz, 2)), np.tile(np.linspace(0, 1, nz)[:, None], (1, 2)), flip=True)
    o.write("SM_PlayerAxe.obj")


def player_torch():
    o = Obj()
    stick = [(1.6, 0, 1.0), (1.8, 10, 0.8), (1.9, 25, 0.55), (2.1, 40, 0.3), (2.0, 44, 0.2)]
    lathe(o, "Wood", stick, 12, 2.0, lambda t, j: 1 + 0.06 * math.sin(5 * t + j))
    head = []
    for j in range(12):
        a = j / 11
        r = 3.0 + 1.4 * math.sin(a * math.pi) + 0.35 * math.sin(a * math.pi * 6)
        head.append((r, 39 + 15 * a, 1 - a))
    head.append((1.0, 54.5, 0.0))
    lathe(o, "Cloth", head, 18, 2.0, lambda t, j: 1 + 0.08 * math.sin(4 * t + j * 1.7))
    o.write("SM_PlayerTorch.obj")


if __name__ == "__main__":
    tex_sarong()
    tex_metal("T_Steel.png", (0.42, 0.42, 0.44), (0.85, 0.86, 0.88))
    tex_metal("T_Iron.png", (0.16, 0.155, 0.15), (0.70, 0.70, 0.72), spine_dark=0.75)
    tex_wood("T_Wood.png")
    tex_wood("T_WoodDark.png", (0.10, 0.05, 0.025))
    tex_leather()
    tex_gold()
    tex_cloth_burnt()
    tex_hair()
    sarong()
    kaduwa()
    bracelet()
    mane()
    player_axe()
    player_torch()
