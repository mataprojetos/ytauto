"""#024 The Herd v2 — mini-história em várias cenas (planos de cinema), ambientes escuros em cinzento, bonecos brancos.

Pedido do dono (22/12/2026) depois de rejeitar a v1 (vista de cima, um só plano): ambientes diferentes, história
melhor contada, começar com a imagem conhecida dos dois caminhos (a manada vai para um lado, dois vão para o outro).
Música para cronometrar: Stakillaz a começar no 0 (drop 20,97 s; quase silêncio 17,5–20,9 s = a mão do BRO;
mini-break 24,2–24,7 s = regresso aos dois caminhos; corte 33,97 s).

Cenas: 1 dois caminhos · 2 garagem (noites a trabalhar) · 3 portas fechadas · 4 paragem à chuva (carro a salpicar) ·
5 apagão · 6 a mão do BRO · 7 a garagem cresce até torre (drop) · 8 os dois caminhos outra vez (a manada vai para a
torre deles) · 9 telhado ao amanhecer, punho com punho.

    python3 videos/024_herd.py --frames 1.0,19.5   # frames soltos em out/024_keys/
    python3 videos/024_herd.py --sheet             # folha de contacto
    python3 videos/024_herd.py                     # vídeo (4 processos) + muda + pré-visualização
"""
import argparse
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib2 import r3d, topdown as td           # noqa: E402
from lib2.hands import draw_hand              # noqa: E402
from lib2.r3d import v                        # noqa: E402

W, H, FPS = 1080, 1920, 30
HW, HH = W // 2, H // 2
VER = "024_herd_v2"
OUT = os.path.join(ROOT, "out")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")

BPM = 129.2
PER = 60 / BPM
DROP = 20.97
B0 = DROP - round(DROP / PER) * PER


def B(k):
    return B0 + k * PER


DUR = 33.97
NF = int(round(DUR * FPS))
ease, ramp = td.ease, td.ramp


def lerp(a, b, k):
    return a + (b - a) * k


def mixc(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def pulse(t, t0, dec=0.12):
    return math.exp(-(t - t0) / dec) if t >= t0 else 0.0


def beat_pulse(t, dec=0.14):
    k = math.floor((t - B0) / PER)
    return math.exp(-(t - B(k)) / dec)


# ---------------------------------------------------------------- cores
WHITE = (0.975, 0.975, 0.97)
WHITE_FAR = (0.84, 0.84, 0.86)
LINE = (0.02, 0.02, 0.025)
GREY = (0.40, 0.41, 0.43)
GREY_FAR = (0.33, 0.34, 0.36)
GREY_LINE = (0.08, 0.08, 0.09)
RED_CAP = (0.88, 0.10, 0.12)
GOLD = (1.0, 0.70, 0.22)
WARM = (1.0, 0.80, 0.52)

# ---------------------------------------------------------------- cenas (início, fim)
S1 = (0.0, 5.18)       # dois caminhos
S2 = (5.18, 8.43)      # garagem
S3 = (8.43, 12.15)     # portas
S4 = (12.15, 15.86)    # paragem à chuva
S5 = (15.86, 17.48)    # apagão
S6 = (17.48, DROP)     # a mão
S7 = (DROP, 24.69)     # a torre cresce
S8 = (24.69, 30.26)    # dois caminhos outra vez
S9 = (30.26, DUR + 0.1)  # telhado


# ================================================================ utilitários de desenho
class Fog:
    def __init__(self, col, dist):
        self.col, self.dist = col, dist

    def __call__(self, c, d):
        k = 1 - math.exp(-max(0.0, d) / self.dist)
        return mixc(c, self.col, k)


def fill_poly(ctx, cam, pts, col, line=None, lw=1.5, a=1.0):
    ctx.new_path()
    if not td.poly(ctx, cam, pts):
        return
    ctx.set_source_rgba(*col, a)
    if line is None:
        ctx.fill()
        return
    ctx.fill_preserve()
    ctx.set_source_rgba(*line, a)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def box(ctx, cam, b, col, fog, top=None, line=(0.04, 0.04, 0.05), lw=0.015, deco=None):
    bx = td.Box(*b, col=col, top=top)
    d = cam.depth(bx.center())
    w = max(0.8, lw * cam.scale(bx.center()))
    for name, n, pts in bx.visible(cam):
        c = td.shade(top or col if name == "top" else col, n, amb=0.62)
        fill_poly(ctx, cam, pts, fog(c, d), fog(line, d), w)
        if deco:
            deco(ctx, cam, name, pts, d)
    return bx


def building(ctx, cam, x0, x1, z0, z1, h, col, fog, lit=0.3, seed=1, warm=WARM, floor_h=3.2, win=1.6,
             pulse_k=0.0, faces=None):
    """Prédio com grelha de janelas nas faces visíveis (algumas acesas)."""
    rng = np.random.default_rng(seed)
    lit_map = rng.random((64, 64))
    bx = td.Box(x0, x1, 0, h, z0, z1, col=col)
    d = cam.depth(bx.center())
    w = max(0.6, 0.012 * cam.scale(bx.center()))
    for name, n, pts in bx.visible(cam):
        c = td.shade(col, n, amb=0.6)
        fill_poly(ctx, cam, pts, fog(c, d), fog((0.03, 0.03, 0.04), d), w)
        if name == "top" or (faces and name not in faces):
            continue
        if name in ("south", "north"):
            a0, a1 = x0, x1
            P = (lambda a, y: v(a, y, z0)) if name == "south" else (lambda a, y: v(a, y, z1))
        else:
            a0, a1 = z0, z1
            P = (lambda a, y: v(x1, y, a)) if name == "east" else (lambda a, y: v(x0, y, a))
        nfl = max(1, int(h / floor_h))
        ncol = max(1, int((a1 - a0) / win))
        cw = (a1 - a0) / ncol
        if cw * cam.scale(bx.center()) < 3:
            continue
        for fl in range(nfl):
            for cc in range(ncol):
                ya, yb = fl * floor_h + 0.9, fl * floor_h + floor_h - 0.5
                aa, ab = a0 + cc * cw + 0.25, a0 + (cc + 1) * cw - 0.25
                on = lit_map[fl % 64, (cc + (7 if name in ("east", "west") else 0)) % 64] < lit
                if on:
                    k = 0.75 + 0.25 * pulse_k * ((fl + cc) % 2)
                    wc = tuple(x * k for x in warm)
                else:
                    wc = (0.10, 0.11, 0.13)
                fill_poly(ctx, cam, [P(aa, ya), P(ab, ya), P(ab, yb), P(aa, yb)], fog(wc, d * (0.9 if on else 1)))
    return bx


def sky_img(cam, top, mid, hor, glow=None):
    """Céu em degradê pela elevação de cada raio (meia resolução) + brilho opcional (dir, cor, largura)."""
    d = cam.rays(HW, HH)
    n = np.linalg.norm(d, axis=-1)
    e = np.arcsin(np.clip(d[..., 1] / n, -1, 1))
    k1 = np.clip(e / 0.10, 0, 1)[..., None]
    k2 = np.clip((e - 0.10) / 0.6, 0, 1)[..., None]
    img = np.asarray(hor, np.float32) * (1 - k1) + np.asarray(mid, np.float32) * k1
    img = img * (1 - k2) + np.asarray(top, np.float32) * k2
    if glow is not None:
        gd, gc, gw = glow
        gd = r3d.norm(np.asarray(gd, float))
        cosang = (d @ gd) / n
        g = np.exp(-(1 - cosang) / gw)[..., None]
        img = img + g * np.asarray(gc, np.float32)
    return img.astype(np.float32)


def noise_tex(n, seed, sigma):
    rng = np.random.default_rng(seed)
    a = rng.standard_normal((n, n))
    F = np.fft.fft2(a)
    fx = np.fft.fftfreq(n)[:, None]
    fy = np.fft.fftfreq(n)[None, :]
    b = np.real(np.fft.ifft2(F * np.exp(-(fx ** 2 + fy ** 2) * (sigma ** 2) * 20)))
    return ((b - b.mean()) / (b.std() + 1e-9)).astype(np.float32)


NZ1 = noise_tex(256, 11, 2.0)
NZ2 = noise_tex(256, 12, 9.0)


def samp(tex, x, z, scale):
    n = tex.shape[0]
    return tex[np.mod((z / scale * n).astype(np.int64), n), np.mod((x / scale * n).astype(np.int64), n)]


def ground_noise(gx, gz, dist, cam):
    fp = np.where(np.isfinite(dist), dist, 1e3) / (cam.focal / 2)
    wd = np.clip(1 - fp / 0.04, 0, 1)
    wm = np.clip(1 - fp / 0.25, 0, 1)
    X = np.nan_to_num(gx)
    Z = np.nan_to_num(gz)
    return samp(NZ1, X, Z, 5.0) * wd, samp(NZ2, X, Z, 14.0) * wm


def fog_img(img, dist, fog):
    k = 1 - np.exp(-np.nan_to_num(dist, nan=1e4) / fog.dist)
    return img * (1 - k[..., None]) + np.asarray(fog.col, np.float32) * k[..., None]


def screen_light(cam, lights, amb):
    """Mapa de luz em ecrã (meia resolução): ambiente + luzes 3D (posição, raio em m, cor, força) como manchas."""
    L = np.empty((HH, HW, 3), np.float32)
    L[...] = np.asarray(amb, np.float32)
    ys, xs = np.mgrid[0:HH, 0:HW].astype(np.float32)
    for p, rad, col, st, *rest in lights:
        if st <= 0.003 or cam.depth(p) < 0.2:
            continue
        cx, cy = cam.px(p)
        r = rad * cam.scale(p) / 2
        sq = rest[0] if rest else 1.0
        d2 = ((xs - cx / 2) ** 2 + ((ys - cy / 2) / sq) ** 2) / (r * r + 1e-6)
        k = np.exp(-d2 * 2.2) * st
        L += k[..., None] * np.asarray(col, np.float32)
    return L


def draw_person(ctx, cam, J, hands, capped=False, tint=1.0, col=None):
    c = col or tuple(x * tint for x in WHITE)
    f = tuple(x * tint for x in WHITE_FAR)
    r3d.draw_figure(ctx, cam, J, white=c, far=f, line=LINE, far_side=td.far_side(cam, J))
    for side in ("L", "R"):
        kind, curl = hands.get(side, ("auto", 0.3))
        fwd = r3d.norm(J["hand" + side] - J["elb" + side])
        if kind == "fist":
            curl = 1.0
        elif kind == "grip":
            curl = 0.75
        elif kind == "flat":
            fwd = r3d.norm(fwd + v(0, -0.6, 0))
        draw_hand(ctx, cam, J, side, fwd, curl, col=tuple(x * tint for x in (0.95, 0.96, 0.97)))
    if capped:
        td.cap(ctx, cam, J, tuple(x * min(1, tint * 1.05) for x in RED_CAP), LINE)


def shoulder(pose, side):
    f, r = r3d.basis(pose["yaw"])
    sg = 1 if side == "R" else -1
    up = r3d.norm(v(0, 1, 0) * math.cos(pose.get("lean", 0)) + f * math.sin(pose.get("lean", 0)))
    return np.asarray(pose["pel"], float) + up * (r3d.TORSO - 0.05) + r * (r3d.SH_W * sg)


def sit_on(x, z, yaw, seat=0.45, lean=0.15, head=0.15):
    f, r = r3d.basis(yaw)
    pel = v(x, seat + 0.09, z)
    p = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head)
    for side, sg in (("R", 1), ("L", -1)):
        ft = pel + f * 0.48 + r * (0.14 * sg)
        ft[1] = 0.07
        p["foot" + side] = ft
        p["knee_t" + side] = pel + f * 0.45 + r * (0.15 * sg) + v(0, 0.2, 0)
        p["hand" + side] = pel + f * 0.32 + r * (0.16 * sg) + v(0, 0.12, 0)
    return p


def sit_floor(x, z, yaw, slump=1.0):
    f, r = r3d.basis(yaw)
    pel = v(x, 0.13, z)
    p = dict(pel=pel, yaw=yaw, lean=0.30 + 0.40 * slump, roll=0.0, head=0.30 + 0.55 * slump)
    for side, sg in (("R", 1), ("L", -1)):
        p["foot" + side] = pel + f * 0.55 + r * (0.15 * sg) + v(0, -0.06, 0)
        p["knee_t" + side] = pel + f * 0.32 + r * (0.17 * sg) + v(0, 0.65, 0)
        p["hand" + side] = pel + f * 0.40 + r * (0.10 * sg) + v(0, 0.55 - 0.08 * slump, 0)
    return p


def impact_lines(ctx, cam, p, u, size, col=(1, 1, 1), a=0.9):
    if u >= 1 or u < 0:
        return
    c = cam.px(p)
    sc = cam.scale(p)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for n in range(8):
        ang = n / 8 * 2 * math.pi + 0.3
        r0 = (0.15 + 0.35 * u) * size * sc
        r1 = r0 + (0.25 * (1 - u) + 0.05) * size * sc
        ctx.move_to(c[0] + math.cos(ang) * r0, c[1] + math.sin(ang) * r0)
        ctx.line_to(c[0] + math.cos(ang) * r1, c[1] + math.sin(ang) * r1)
    ctx.set_source_rgba(*col, a * (1 - u))
    ctx.set_line_width(max(2, 0.035 * sc))
    ctx.stroke()
    ctx.restore()


# ================================================================ composição
class Shot:
    """Uma cena: câmara, chão, céu, ambiente (antes da luz), luzes, bonecos e primeiro plano (depois da luz)."""
    fog = Fog((0.2, 0.2, 0.22), 60.0)

    def cam(self, t):
        raise NotImplementedError

    def ground(self, gx, gz, dist, cam, t):
        nf, nm = ground_noise(gx, gz, dist, cam)
        g = np.array([0.20, 0.20, 0.21], np.float32)
        return g * (1 + 0.06 * nf + 0.05 * nm)[..., None]

    def sky(self, cam, t):
        return sky_img(cam, (0.10, 0.10, 0.12), (0.16, 0.16, 0.18), (0.24, 0.24, 0.26))

    def env(self, ctx, cam, t):
        pass

    def lights(self, cam, t):
        return []

    def ground_lights(self, t):
        return []

    def amb(self, t):
        return (1.0, 1.0, 1.0)

    def chars(self, ctx, cam, t):
        pass

    def fg(self, ctx, cam, t):
        pass

    def over(self, ctx, cam, t):
        pass

    def render(self, t):
        cam = self.cam(t)
        gx, gz, dist = td.ground_coords(cam, HW, HH)
        ok = np.isfinite(gx)
        g = self.ground(gx, gz, dist, cam, t)
        g = fog_img(g, dist, self.fog)
        s = self.sky(cam, t)
        img = np.where(ok[..., None], g, s)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        big = np.repeat(np.repeat(np.clip(img, 0, 1), 2, 0), 2, 1)
        buf[..., 0] = (big[..., 2] * 255).astype(np.uint8)
        buf[..., 1] = (big[..., 1] * 255).astype(np.uint8)
        buf[..., 2] = (big[..., 0] * 255).astype(np.uint8)
        buf[..., 3] = 255
        surf.mark_dirty()
        ctx = cairo.Context(surf)
        self.env(ctx, cam, t)
        surf.flush()
        L = screen_light(cam, self.lights(cam, t), self.amb(t))
        gl = self.ground_lights(t)
        if gl:
            L += td.light_map(gx, gz, (0, 0, 0), gl)
        Lb = np.repeat(np.repeat(L, 2, 0), 2, 1)
        A = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        rgb = A[..., [2, 1, 0]].astype(np.float32) / 255.0 * Lb
        rgb = np.clip(rgb, 0, 1)
        A[..., 0] = (rgb[..., 2] * 255).astype(np.uint8)
        A[..., 1] = (rgb[..., 1] * 255).astype(np.uint8)
        A[..., 2] = (rgb[..., 0] * 255).astype(np.uint8)
        surf.mark_dirty()
        ctx = cairo.Context(surf)
        self.chars(ctx, cam, t)
        self.fg(ctx, cam, t)
        self.over(ctx, cam, t)
        surf.flush()
        return surf


# ================================================================ manada (cenas 1 e 8)
H_STRIDE = 0.62
HV = H_STRIDE / PER                # 1 passo por batida
LANES = [-2.0, -1.0, 0.0, 1.0, 2.0]
ROWS = 1.0
TH_R = math.radians(20)            # estrada da manada vira à direita
D_PATH = r3d.norm(v(-0.36, 0, 0.93))
O_PATH = v(-2.3, 0, 0.4)


def _center(theta_max, sgn):
    us = np.linspace(0, 90, 900)
    th = sgn * theta_max * np.array([ease(u / 6.0) for u in us])
    du = us[1] - us[0]
    x = np.cumsum(np.sin(th)) * du
    z = np.cumsum(np.cos(th)) * du
    return us, x - x[0], z - z[0], th


CR = _center(TH_R, 1)


def road_pos(u, lane):
    """Posição (x, z) e rumo de um lugar na manada da estrada da direita (u = metros, 0 = bifurcação)."""
    if u < 0:
        return lane, u, 0.0
    us, X, Z, TH = CR
    x = float(np.interp(u, us, X))
    z = float(np.interp(u, us, Z))
    th = float(np.interp(u, us, TH))
    return x + math.cos(th) * lane, z - math.sin(th) * lane, th


def path_pos(u, lane, width=0.45):
    """Mesma manada mas a seguir pelo caminho da esquerda (cena 8): entra no trilho e segue até à torre."""
    if u < 0:
        return lane, u, 0.0
    k = ease(u / 5.0)
    th = math.atan2(D_PATH[0], D_PATH[2])
    tgt = O_PATH + D_PATH * max(0.0, u - 2.0) + v(math.cos(th), 0, -math.sin(th)) * lane * width
    x = lerp(lane, float(tgt[0]), k)
    z = lerp(u, float(tgt[2]), k)
    return x, z, th * k


def herd_members(cam, t, posfn, u_shift=0.0, zrange=(-18, 70), skip=None):
    s_h = (t - B0) / PER + 0.5
    base = td.walk_local(s_h, H_STRIDE, amp=0.2)
    J0 = td.solve(base)
    out = []
    j_lo = math.floor((zrange[0] - HV * t - u_shift) / ROWS)
    j_hi = math.ceil((zrange[1] - HV * t - u_shift) / ROWS)
    for j in range(j_lo, j_hi + 1):
        u = j * ROWS + HV * t + u_shift
        for li, lane in enumerate(LANES):
            if skip and skip(li, j):
                continue
            x, z, th = posfn(u, lane)
            p, dd = cam.pxs(np.array([[x, 1.0, z]]))
            if dd[0] < 1.0 or not (-150 < p[0, 0] < W + 150 and -250 < p[0, 1] < H + 200):
                continue
            out.append((li, j, x, z, th, base, J0))
    return out


# ================================================================ CENA 1 / 8: os dois caminhos
class Fork(Shot):
    def __init__(self, dawn=False):
        self.dawn = dawn
        self.fog = Fog((0.20, 0.20, 0.22) if not dawn else (0.36, 0.34, 0.33), 38.0)
        rng = np.random.default_rng(3)
        self.trees = []
        for _ in range(140):
            x = rng.uniform(-40, -3)
            z = rng.uniform(4, 70)
            p = v(x, 0, z)
            if np.dot(p - O_PATH, v(-D_PATH[2], 0, D_PATH[0])) ** 2 < 4.0 and np.dot(p - O_PATH, D_PATH) > 0:
                continue
            self.trees.append((x, z, rng.uniform(2.5, 6.0), rng.integers(0, 1000)))
        self.city = []
        us, X, Z, TH = CR
        for k in range(26):
            u = rng.uniform(42, 85)
            side = rng.choice([-1, 1])
            x = float(np.interp(u, us, X)) + side * rng.uniform(5, 18)
            z = float(np.interp(u, us, Z)) - side * rng.uniform(1, 8)
            self.city.append((x, z, rng.uniform(3, 6), rng.uniform(3, 6), rng.uniform(8, 30), int(rng.integers(0, 99))))
        self.tower = O_PATH + D_PATH * 30

    def cam(self, t):
        if not self.dawn:
            u = ease(t / 5.18)
            pos = lerp(v(-0.6, 9.5, -12.5), v(-1.4, 7.6, -9.0), u)
            tgt = lerp(v(-1.6, 0.0, 10.0), v(-2.2, 0.4, 9.0), u)
            return td.TopCam.look(pos, tgt, 56)
        u = ease((t - S8[0]) / (S8[1] - S8[0]))
        pos = lerp(v(-2.5, 8.0, -11.0), v(-3.5, 10.0, -14.0), u)
        tgt = lerp(v(-10.0, 9.0, 27.0), v(-11.0, 12.0, 28.0), u)
        return td.TopCam.look(pos, tgt, 56)

    def sky(self, cam, t):
        if self.dawn:
            gd = (self.tower - cam.pos) * v(1, 0, 1) + v(0, 6, 0)
            return sky_img(cam, (0.30, 0.31, 0.36), (0.50, 0.47, 0.46), (0.70, 0.60, 0.50),
                           glow=(gd, (0.35, 0.24, 0.10), 0.02))
        return sky_img(cam, (0.07, 0.07, 0.085), (0.13, 0.13, 0.15), (0.24, 0.24, 0.27),
                       glow=(v(0.8, 0.05, 1), (0.10, 0.10, 0.11), 0.03))

    def ground(self, gx, gz, dist, cam, t):
        nf, nm = ground_noise(gx, gz, dist, cam)
        X, Z = np.nan_to_num(gx), np.nan_to_num(gz)
        grass = np.array([0.14, 0.15, 0.14] if not self.dawn else [0.21, 0.22, 0.19], np.float32)
        img = grass * (1 + 0.10 * nf + 0.08 * nm)[..., None]
        # estrada principal + ramo da direita
        trunk = (Z < 0.5) & (np.abs(X) < 2.7)
        us, CX, CZ, TH = CR
        P = np.stack([CX[::15], CZ[::15]], 1)
        dmin = np.full(X.shape, 1e9, np.float32)
        for a, b in zip(P[:-1], P[1:]):
            ab = b - a
            L2 = float(ab @ ab)
            tt = np.clip(((X - a[0]) * ab[0] + (Z - a[1]) * ab[1]) / L2, 0, 1)
            dx = X - (a[0] + ab[0] * tt)
            dz = Z - (a[1] + ab[1] * tt)
            dmin = np.minimum(dmin, dx * dx + dz * dz)
        right = dmin < 2.7 ** 2
        road = trunk | right
        asph = np.array([0.27, 0.27, 0.28], np.float32) * (1 + 0.05 * nf + 0.04 * nm)[..., None]
        if self.dawn:
            asph = asph * 0.85
        img = np.where(road[..., None], asph, img)
        edge = road & ((np.abs(np.sqrt(dmin) - 2.6) < 0.08) & right | (trunk & (np.abs(np.abs(X) - 2.6) < 0.08)))
        img = np.where(edge[..., None], np.array([0.55, 0.55, 0.53], np.float32), img)
        # trilho da esquerda (terra, estreito; na cena 8 alarga e acende)
        rx, rz = X - O_PATH[0], Z - O_PATH[2]
        along = rx * D_PATH[0] + rz * D_PATH[2]
        across = np.abs(rx * D_PATH[2] - rz * D_PATH[0])
        wpath = 0.65 + (0.03 * np.clip(along, 0, None) if not self.dawn else 1.5)
        pth = (along > -0.6) & (across < wpath)
        dirt = np.array([0.30, 0.27, 0.22] if not self.dawn else [0.50, 0.44, 0.34], np.float32) * \
            (1 + 0.12 * nf + 0.08 * nm)[..., None]
        img = np.where(pth[..., None], dirt, img)
        return img

    def env(self, ctx, cam, t):
        fog = self.fog
        items = []
        for (x, z, wx, wz, h, sd) in self.city:
            items.append((cam.depth(v(x, h / 2, z)), "b", (x, z, wx, wz, h, sd)))
        for (x, z, h, sd) in self.trees:
            items.append((cam.depth(v(x, h, z)), "t", (x, z, h, sd)))
        tw = self.tower
        if self.dawn:
            items.append((cam.depth(tw + v(0, 20, 0)), "T", None))
        else:
            items.append((cam.depth(tw + v(0, 1.5, 0)), "G", None))
        items.append((cam.depth(SIGN + v(0, 1.5, 0)), "S", None))
        # postes de luz ao longo da estrada da direita
        us, X, Z, TH = CR
        for u in np.arange(4, 80, 8.0):
            x = float(np.interp(u, us, X)) + math.cos(float(np.interp(u, us, TH))) * 3.2
            z = float(np.interp(u, us, Z)) - math.sin(float(np.interp(u, us, TH))) * 3.2
            items.append((cam.depth(v(x, 2.5, z)), "l", (x, z)))
        # manada
        posfn = road_pos if not self.dawn else path_pos
        skip = None if self.dawn else (lambda li, j: (li, j) in PAIR_SLOTS)
        for (li, j, x, z, th, base, J0) in herd_members(cam, t, posfn, skip=skip):
            ox, oz = (0.0, 0.0) if self.dawn else sim_off(li, j, t)
            x, z = x + ox, z + oz
            m = None if self.dawn else MOCK.get((li, j))
            Jm = None
            if m is not None:
                lp = mock_pose(base, m[0], t, m[1], x, z)
                if lp is not None:
                    Jm = td.transform(td.solve(lp), th, v(x, 0, z))
            if Jm is None:
                Jm = td.transform(J0, th, v(x, 0, z))
            items.append((cam.depth(Jm["chest"]), "h", Jm))
        items.sort(key=lambda it: -it[0])
        for d, kind, data in items:
            if kind == "b":
                x, z, wx, wz, h, sd = data
                building(ctx, cam, x - wx / 2, x + wx / 2, z - wz / 2, z + wz / 2, h,
                         (0.30, 0.30, 0.32) if not self.dawn else (0.22, 0.22, 0.24), fog,
                         lit=0.35 if not self.dawn else 0.04, seed=sd)
            elif kind == "t":
                tree(ctx, cam, *data, fog, bare=not self.dawn)
            elif kind == "l":
                lamp_post(ctx, cam, data[0], data[1], fog, on=not self.dawn)
            elif kind == "T":
                tw = self.tower
                building(ctx, cam, tw[0] - 4.5, tw[0] + 4.5, tw[2] - 4.5, tw[2] + 4.5, 34, (0.28, 0.30, 0.34), fog,
                         lit=0.7, seed=5, warm=(1.0, 0.78, 0.42), pulse_k=beat_pulse(t, 0.2))
                top = tw + v(0, 34, -4.52)
                td.plane_text(ctx, cam, "OFFROAD", top + v(0, -2.2, 0), v(1, 0, 0), v(0, -1, 0), 1.8,
                              (*GOLD, 1.0), stroke=((0.05, 0.04, 0.02, 1), 0.1))
            elif kind == "G":
                tw = self.tower
                box(ctx, cam, (tw[0] - 2, tw[0] + 2, 0, 2.8, tw[2] - 2.5, tw[2] + 2.5), (0.24, 0.24, 0.26), fog,
                    top=(0.30, 0.30, 0.32))
                fill_poly(ctx, cam, [tw + v(-1.2, 0, -2.52), tw + v(1.2, 0, -2.52), tw + v(1.2, 2.0, -2.52),
                                     tw + v(-1.2, 2.0, -2.52)], (1.0, 0.82, 0.52))
            elif kind == "S":
                signpost(ctx, cam, fog, self.dawn)
            else:
                td.draw_crowd_member(ctx, cam, data, fog(GREY, d * 0.6), fog(GREY_FAR, d * 0.6), GREY_LINE,
                                     lod_px=22)

    def lights(self, cam, t):
        L = []
        if self.dawn:
            L.append((self.tower + v(0, 25, 0), 30, (0.35, 0.22, 0.08), 0.5))
        else:
            L.append((self.tower + v(0, 1.0, -3.0), 6.0, (0.9, 0.65, 0.35), 0.7, 0.6))
            us, X, Z, TH = CR
            for u in np.arange(4, 80, 8.0):
                x = float(np.interp(u, us, X)) + math.cos(float(np.interp(u, us, TH))) * 2.2
                z = float(np.interp(u, us, Z)) - math.sin(float(np.interp(u, us, TH))) * 2.2
                L.append((v(x, 0.3, z), 7.0, (0.30, 0.26, 0.18), 0.6, 0.6))
        return L

    def amb(self, t):
        return (0.92, 0.93, 0.98) if not self.dawn else (1.02, 0.98, 0.92)

    def chars(self, ctx, cam, t):
        if self.dawn:
            return
        for who in ("you", "bro"):
            p, hands = fork_pose(who, t)
            J = td.solve(p)
            r3d.shadow(ctx, cam, v(p["pel"][0], 0, p["pel"][2]), r=0.33, a=0.5)
            draw_person(ctx, cam, J, hands, capped=(who == "bro"), tint=1.0)
        if 2.39 <= t < 2.8:
            impact_lines(ctx, cam, FIST1, (t - 2.39) / 0.4, 0.5)


SIGN = v(-2.9, 0, 4.6)


def signpost(ctx, cam, fog, dawn):
    d = cam.depth(SIGN + v(0, 1.5, 0))
    ctx.move_to(*cam.px(SIGN))
    ctx.line_to(*cam.px(SIGN + v(0, 2.6, 0)))
    ctx.set_line_width(max(2, 0.10 * cam.scale(SIGN + v(0, 1.5, 0))))
    ctx.set_source_rgb(*fog((0.18, 0.14, 0.10), d))
    ctx.stroke()
    th = TH_R
    for y, dirv, txt in ((2.3, v(math.cos(th), 0, -math.sin(th) + 0.3), "EASY"),
                         (1.85, v(D_PATH[0], 0, D_PATH[2] * 0.2) * -1 * -1, "HARD")):
        dirv = r3d.norm(dirv)
        if txt == "HARD":
            dirv = r3d.norm(v(-1, 0, 0.25))
        base = SIGN + v(0, y, 0)
        a, b = base - dirv * 0.1, base + dirv * 1.1
        up = v(0, 0.16, 0)
        pts = [a - up, b - up, b + dirv * 0.22, b + up, a + up]
        fill_poly(ctx, cam, pts, fog((0.42, 0.34, 0.24) if not dawn else (0.52, 0.42, 0.30), d), LINE, 2)
        mid = (a + b) / 2
        td.plane_text(ctx, cam, txt, mid, dirv if cam.facing(mid, r3d.norm(np.cross(dirv, v(0, 1, 0)) * -1)) else -dirv,
                      v(0, -1, 0), 0.17, (*fog((0.95, 0.92, 0.85), d * 0.5), 1.0))


def tree(ctx, cam, x, z, h, sd, fog, bare=True):
    rng = np.random.default_rng(int(sd))
    d = cam.depth(v(x, h * 0.6, z))
    col = fog((0.08, 0.08, 0.09) if bare else (0.13, 0.15, 0.12), d)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    sc = cam.scale(v(x, h * 0.5, z))
    base, top = v(x, 0, z), v(x, h, z)

    def br(p, dirv, ln, wdt, lvl):
        q = p + dirv * ln
        ctx.move_to(*cam.px(p))
        ctx.line_to(*cam.px(q))
        ctx.set_line_width(max(1.0, wdt * sc))
        ctx.set_source_rgb(*col)
        ctx.stroke()
        if lvl < 3:
            for _ in range(2):
                nd = r3d.norm(dirv + v(rng.uniform(-0.9, 0.9), rng.uniform(0.0, 0.5), rng.uniform(-0.9, 0.9)))
                br(q, nd, ln * 0.62, wdt * 0.6, lvl + 1)
    br(base, v(0, 1, 0), h * 0.55, 0.18, 0)
    if not bare:
        for _ in range(6):
            p = top + v(rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 0.3), rng.uniform(-1.2, 1.2))
            q = cam.px(p)
            rr = rng.uniform(0.7, 1.2) * cam.scale(p)
            ctx.arc(q[0], q[1], rr, 0, 2 * math.pi)
            ctx.set_source_rgb(*col)
            ctx.fill()


def lamp_post(ctx, cam, x, z, fog, on=True):
    d = cam.depth(v(x, 2.5, z))
    a, b = v(x, 0, z), v(x, 4.6, z)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*cam.px(a))
    ctx.line_to(*cam.px(b))
    ctx.set_line_width(max(1.0, 0.10 * cam.scale(b)))
    ctx.set_source_rgb(*fog((0.06, 0.06, 0.07), d))
    ctx.stroke()
    q = cam.px(b)
    rr = max(1.5, 0.22 * cam.scale(b))
    ctx.arc(q[0], q[1], rr, 0, 2 * math.pi)
    ctx.set_source_rgb(*((1.0, 0.86, 0.6) if on else fog((0.3, 0.3, 0.3), d)))
    ctx.fill()


# encontrões (pré-cálculo) e os que apontam/riem
PAIR_SLOTS = {(0, -3), (1, -3)}       # os lugares dos dois na manada


def pair_u0():
    return -3 * ROWS


def you_track():
    u_stop = -0.35
    t_stop = B(2)
    keys = [(-1.0, -2.0, u_stop - HV * (t_stop + 1.0)), (t_stop - 0.25, -2.0, u_stop - HV * 0.25),
            (t_stop, -2.0, u_stop), (t_stop + 0.2, -2.0, u_stop + 0.02), (B(6), -2.02, u_stop + 0.02)]
    pt = O_PATH + D_PATH * 0.3
    keys += [(B(6) + 0.5, -2.35, 0.05), (B(6) + 0.9, float(pt[0]), float(pt[2]))]
    for k in range(1, 6):
        q = O_PATH + D_PATH * (0.3 + 0.75 * k)
        keys.append((B(6) + 0.9 + 0.42 * k, float(q[0]), float(q[2])))
    yaw = [(-1, 0.0), (B(3), 0.0), (B(3) + 0.3, 1.5708), (B(5) + 0.1, 1.5708), (B(6) + 0.3, -1.2),
           (B(6) + 0.9, math.atan2(D_PATH[0], D_PATH[2])), (30, math.atan2(D_PATH[0], D_PATH[2]))]
    return td.Track(keys, yaw, stride=0.62, s0=0.5, s_at=t_stop)


def bro_track():
    u_stop = -0.35
    t_stop = B(2)
    keys = [(-1.0, -1.0, u_stop - HV * (t_stop + 1.0)), (t_stop - 0.25, -1.0, u_stop - HV * 0.25),
            (t_stop, -1.0, u_stop), (t_stop + 0.2, -1.0, u_stop - 0.02), (B(6) + 0.15, -1.0, u_stop - 0.02)]
    perp = v(D_PATH[2], 0, -D_PATH[0])
    for k in range(0, 6):
        q = O_PATH + D_PATH * (-0.35 + 0.75 * k) + perp * 0.55
        keys.append((B(6) + 0.75 + 0.42 * k + (0.3 if k == 0 else 0.0), float(q[0]), float(q[2])))
    yaw = [(-1, 0.0), (B(3), 0.0), (B(3) + 0.3, -1.5708), (B(5) + 0.1, -1.5708), (B(6) + 0.35, -1.0),
           (B(6) + 1.1, math.atan2(D_PATH[0], D_PATH[2])), (30, math.atan2(D_PATH[0], D_PATH[2]))]
    return td.Track(keys, yaw, stride=0.62, s0=0.5, s_at=t_stop)


TY, TBR = you_track(), bro_track()
FIST1 = v(-1.5, 1.2, -0.35)


def fork_pose(who, t):
    tr = TY if who == "you" else TBR
    p = tr.pose(t)
    hands = {}
    jx, jz = jostle(0 if who == "you" else 1, t)
    p["pel"] = p["pel"] + v(jx * 0.08, 0, jz * 0.08)
    p["roll"] = p.get("roll", 0) + 0.2 * jx
    k = ramp(t, B(4) - 0.25, B(4)) * (1 - ramp(t, B(4) + 0.25, B(4) + 0.5))
    if k > 0:
        tgt = FIST1 + v(-0.06 if who == "you" else 0.06, 0, 0)
        p["handR"] = r3d.lerp(p["handR"], tgt, k)
        hands["R"] = ("fist", 1.0)
    # o YOU olha para trás para a manada antes de sair
    if who == "you":
        p["head_yaw"] = 0.0
    return p, hands


SIM_DT = 1 / 120
SIM_T = np.arange(0.0, 6.0, SIM_DT)


def _simulate():
    slots = [(li, j) for li in range(len(LANES)) for j in range(-14, 2) if (li, j) not in PAIR_SLOTS]
    n = len(slots)
    off = np.zeros((n, 2))
    vel = np.zeros((n, 2))
    OFF = np.zeros((len(SIM_T), n, 2), np.float32)
    jost = np.zeros((len(SIM_T), 2, 2), np.float32)
    for k, t in enumerate(SIM_T):
        base = np.array([road_pos(j * ROWS + HV * t, LANES[li])[:2] for li, j in slots])
        px, pz = base[:, 0] + off[:, 0], base[:, 1] + off[:, 1]
        F = -14.0 * off - 5.5 * vel
        for q, tr in enumerate((TY, TBR)):
            x, z = tr.pos(t)
            dx, dz = px - x, pz - z
            d = np.hypot(dx, dz) + 1e-6
            push = np.clip(0.85 - d, 0, None)
            F[:, 0] += 120 * push * dx / d
            F[:, 1] += 120 * push * dz / d
            jost[k, q] = (float(np.sum(-push * dx / d)), float(np.sum(-push * dz / d)))
        D = np.hypot(px[:, None] - px[None, :], pz[:, None] - pz[None, :]) + np.eye(n) * 9
        near = np.clip(0.6 - D, 0, None)
        F[:, 0] += 60 * np.sum(near * (px[:, None] - px[None, :]) / D, 1)
        F[:, 1] += 60 * np.sum(near * (pz[:, None] - pz[None, :]) / D, 1)
        vel += F * SIM_DT
        off = np.clip(off + vel * SIM_DT, -1.2, 1.2)
        OFF[k] = off
    kern = np.exp(-np.arange(40) / 10.0)
    kern /= kern.sum()
    J = np.stack([np.stack([np.convolve(jost[:, q, a], kern)[:len(SIM_T)] for a in range(2)], 1)
                  for q in range(2)], 1)
    return {s: i for i, s in enumerate(slots)}, OFF, J


SIM_IDX, SIM_OFF, SIM_J = _simulate()


def sim_off(li, j, t):
    i = SIM_IDX.get((li, j))
    if i is None or t < 0 or t >= SIM_T[-1]:
        return 0.0, 0.0
    a = int(t / SIM_DT)
    return float(SIM_OFF[a, i, 0]), float(SIM_OFF[a, i, 1])


def jostle(q, t):
    if t < 0 or t >= SIM_T[-1]:
        return 0.0, 0.0
    j = SIM_J[int(t / SIM_DT), q]
    return float(j[0]), float(j[1])


def _mockers():
    t = B(7)
    px, pz = TY.pos(t)
    cand = []
    for li in range(len(LANES)):
        for j in range(-12, 4):
            if (li, j) in PAIR_SLOTS:
                continue
            x, z, _ = road_pos(j * ROWS + HV * t, LANES[li])
            d = math.hypot(x - px, z - pz)
            if 1.2 < d < 4.5 and li <= 2:
                cand.append((d, li, j))
    cand.sort()
    kinds = ["point", "laugh", "point", "laugh", "point", "laugh"]
    return {(li, j): (kinds[n], B(6) + 0.15 * n) for n, (d, li, j) in enumerate(cand[:6])}


MOCK = _mockers()


def mock_pose(base, kind, t, t0, x, z):
    k = ramp(t, t0, t0 + 0.25) * (1 - ramp(t, t0 + 2.2, t0 + 2.6))
    if k <= 0:
        return None
    pose = dict(base)
    tx, tz = TY.pos(t)
    dx, dz = tx - x, tz - z
    ang = math.atan2(dx, dz)
    pose["head_yaw"] = max(-1.5, min(1.5, ang)) * k
    sh = shoulder(dict(pel=pose["pel"], yaw=0.0, lean=pose["lean"]), "L")
    dirn = r3d.norm(v(dx, -0.1, dz))
    if kind == "point":
        pose["handL"] = r3d.lerp(np.asarray(pose["handL"], float), sh + dirn * 0.6, k)
    else:
        belly = np.asarray(pose["pel"], float) + v(0, 0.22, 0.16)
        pose["handR"] = r3d.lerp(np.asarray(pose["handR"], float), belly + v(0.05, 0, 0), k)
        pose["handL"] = r3d.lerp(np.asarray(pose["handL"], float), belly + v(-0.08, 0.05, 0), k)
        pose["lean"] = pose["lean"] - 0.3 * k + 0.08 * k * math.sin(t * 34)
        pose["head"] = pose.get("head", 0) - 0.5 * k
    return pose


# ================================================================ CENAS 2, 5, 6: a garagem
GX0, GX1, GZ1 = -3.2, 3.2, 6.0       # paredes: esquerda, direita, fundo (frente aberta)
GH = 3.0


class Garage(Shot):
    fog = Fog((0.05, 0.05, 0.06), 80.0)

    def __init__(self, kind):
        self.kind = kind        # "work", "out", "hand"

    def cam(self, t):
        if self.kind == "work":
            u = (t - S2[0]) / (S2[1] - S2[0])
            pos = lerp(v(2.6, 2.9, -2.6), v(1.9, 2.5, -1.4), ease(u))
            return td.TopCam.look(pos, v(-0.1, 1.0, 3.3), 56)
        if self.kind == "out":
            u = (t - S5[0]) / (S5[1] - S5[0])
            pos = lerp(v(0.9, 1.7, 0.4), v(0.7, 1.55, 0.9), ease(u))
            return td.TopCam.look(pos, v(-0.2, 0.85, 3.9), 56)
        u = (t - S6[0]) / (S6[1] - S6[0])
        pos = lerp(v(1.65, 0.95, -0.2), v(1.75, 0.85, 0.6), ease(u))
        tgt = lerp(v(1.65, 0.85, 3.6), v(1.80, 0.80, 3.6), ease(u))
        return td.TopCam.look(pos, tgt, 58)

    def ground(self, gx, gz, dist, cam, t):
        nf, nm = ground_noise(gx, gz, dist, cam)
        X, Z = np.nan_to_num(gx), np.nan_to_num(gz)
        c = np.array([0.26, 0.26, 0.27], np.float32) * (1 + 0.08 * nf + 0.07 * nm)[..., None]
        seam = (np.mod(X, 2.0) < 0.03) | (np.mod(Z, 2.0) < 0.03)
        c = np.where(seam[..., None], c * 0.7, c)
        stain = np.clip(samp(NZ2, X * 0.7, Z * 0.7, 14.0) - 1.4, 0, 1)[..., None]
        c = c * (1 - 0.35 * stain)
        return c

    def sky(self, cam, t):
        return np.full((HH, HW, 3), 0.03, np.float32)

    def bulb(self, t):
        if self.kind == "work":
            return 1.0
        if self.kind == "out":
            if t < 16.33:
                return 1.0
            u = t - 16.33
            return (0.2 + 0.8 * (math.sin(u * 60) > 0.3)) * (1 - ramp(u, 0.2, 0.3)) if u < 0.3 else 0.0
        return 0.0

    def laptop(self, t):
        if self.kind == "hand":
            return 0.0
        if self.kind == "out":
            return 1 - ramp(t, 16.79, 16.85)
        return 1.0

    def env(self, ctx, cam, t):
        fog = self.fog
        wall = (0.30, 0.30, 0.32)
        # paredes (faces interiores)
        fill_poly(ctx, cam, [v(GX0, 0, GZ1), v(GX1, 0, GZ1), v(GX1, GH, GZ1), v(GX0, GH, GZ1)], wall, LINE, 2)
        fill_poly(ctx, cam, [v(GX0, 0, -3), v(GX0, 0, GZ1), v(GX0, GH, GZ1), v(GX0, GH, -3)], mixc(wall, (0, 0, 0), 0.2),
                  LINE, 2)
        fill_poly(ctx, cam, [v(GX1, 0, GZ1), v(GX1, 0, -3), v(GX1, GH, -3), v(GX1, GH, GZ1)], mixc(wall, (0, 0, 0), 0.12),
                  LINE, 2)
        # tijolos/painéis da parede do fundo
        for yy in np.arange(0.5, GH, 0.5):
            ctx.move_to(*cam.px(v(GX0, yy, GZ1 - 0.001)))
            ctx.line_to(*cam.px(v(GX1, yy, GZ1 - 0.001)))
        ctx.set_source_rgba(0, 0, 0, 0.18)
        ctx.set_line_width(1.5)
        ctx.stroke()
        # janela na parede esquerda (luar)
        win = [v(GX0 + 0.01, 1.5, 3.0), v(GX0 + 0.01, 1.5, 4.4), v(GX0 + 0.01, 2.5, 4.4), v(GX0 + 0.01, 2.5, 3.0)]
        fill_poly(ctx, cam, win, (0.42, 0.46, 0.56), LINE, 2.5)
        ctx.move_to(*cam.px(v(GX0 + 0.01, 2.0, 3.0)))
        ctx.line_to(*cam.px(v(GX0 + 0.01, 2.0, 4.4)))
        ctx.move_to(*cam.px(v(GX0 + 0.01, 1.5, 3.7)))
        ctx.line_to(*cam.px(v(GX0 + 0.01, 2.5, 3.7)))
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(3)
        ctx.stroke()
        # quadro branco com o plano (OFFROAD + seta a subir)
        wb = [v(-1.3, 1.1, GZ1 - 0.02), v(1.3, 1.1, GZ1 - 0.02), v(1.3, 2.4, GZ1 - 0.02), v(-1.3, 2.4, GZ1 - 0.02)]
        fill_poly(ctx, cam, wb, (0.78, 0.78, 0.76), LINE, 3)
        drawn = 1.0 if self.kind != "work" else ramp(t, S2[0] + 0.3, S2[0] + 1.6)
        td.plane_text(ctx, cam, "OFFROAD", v(-0.35, 2.05, GZ1 - 0.03), v(1, 0, 0), v(0, -1, 0), 0.24,
                      (0.10, 0.10, 0.12, min(1, drawn * 2)), font="Inter Display Black")
        if drawn > 0.4:
            k = ramp(drawn, 0.4, 1.0)
            pts = [v(-1.0, 1.25, GZ1 - 0.03), v(-0.4, 1.45, GZ1 - 0.03), v(0.1, 1.35, GZ1 - 0.03),
                   v(0.9, 1.95, GZ1 - 0.03)]
            n = max(2, int(k * len(pts)))
            ctx.move_to(*cam.px(pts[0]))
            for p in pts[1:n]:
                ctx.line_to(*cam.px(p))
            ctx.set_source_rgb(0.75, 0.12, 0.12)
            ctx.set_line_width(max(2, 0.03 * cam.scale(pts[0])))
            ctx.stroke()
        # relógio na parede (o tempo voa)
        cc = v(2.2, 2.3, GZ1 - 0.02)
        q = cam.px(cc)
        rr = 0.22 * cam.scale(cc)
        ctx.arc(q[0], q[1], rr, 0, 2 * math.pi)
        ctx.set_source_rgb(0.85, 0.85, 0.82)
        ctx.fill_preserve()
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(2)
        ctx.stroke()
        spin = 0.0
        if self.kind == "work":
            spin = 30 * ease(ramp(t, S2[0] + 1.3, S2[1]))
        a1, a2 = 2 * math.pi * spin + 0.5, 2 * math.pi * spin / 12 + 2.2
        for a, ln in ((a1, 0.85), (a2, 0.55)):
            ctx.move_to(*q)
            ctx.line_to(q[0] + math.sin(a) * rr * ln, q[1] - math.cos(a) * rr * ln)
        ctx.set_line_width(max(1.5, rr * 0.12))
        ctx.stroke()
        # prateleira e pneus
        box(ctx, cam, (GX1 - 0.6, GX1, 0, 1.8, 3.4, 5.6), (0.24, 0.24, 0.26), fog, top=(0.32, 0.32, 0.34))
        for k in range(3):
            c = v(GX0 + 0.6, 0.12 + 0.22 * k, GZ1 - 0.7)
            q = cam.px(c)
            rr = 0.42 * cam.scale(c)
            ctx.save()
            ctx.translate(*q)
            ctx.scale(1, 0.42)
            ctx.arc(0, 0, rr, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgb(0.08, 0.08, 0.09)
            ctx.fill_preserve()
            ctx.set_source_rgb(0.02, 0.02, 0.02)
            ctx.set_line_width(2)
            ctx.stroke()
        # lâmpada
        bp = v(0.0, 2.55, 2.9)
        ctx.move_to(*cam.px(v(0.0, GH, 2.9)))
        ctx.line_to(*cam.px(bp))
        ctx.set_source_rgb(0.05, 0.05, 0.05)
        ctx.set_line_width(2)
        ctx.stroke()
        q = cam.px(bp)
        ctx.arc(q[0], q[1], 0.07 * cam.scale(bp), 0, 2 * math.pi)
        ctx.set_source_rgb(*mixc((0.3, 0.3, 0.3), (1, 0.96, 0.8), self.bulb(t)))
        ctx.fill()

    def table(self, ctx, cam, t):
        k = self.amb(t)[0] * 1.35 + 0.35 * self.bulb(t)
        k = min(1.0, k)
        K = lambda c: tuple(x * k for x in c)          # noqa: E731
        fog = lambda c, d: K(c)                         # noqa: E731
        # mesa (caixote) com portátil, chávenas e papéis
        if self.kind != "hand":
            box(ctx, cam, (-0.85, 0.35, 0, 0.72, 2.9, 3.6), (0.42, 0.32, 0.22), fog, top=(0.52, 0.40, 0.27))
            cups = 1 if self.kind != "work" else 1 + int(5 * ramp(t, S2[0] + 1.4, S2[1] - 0.2))
            if self.kind == "out":
                cups = 6
            for k in range(cups):
                c = v(0.15 - 0.11 * (k % 3), 0.72, 3.45 - 0.11 * (k // 3))
                box(ctx, cam, (c[0] - 0.04, c[0] + 0.04, 0.72, 0.82, c[2] - 0.04, c[2] + 0.04), (0.85, 0.85, 0.82), fog)
            # portátil a ver-se por trás (do lado da câmara)
            lv = self.laptop(t)
            base = [v(-0.55, 0.725, 2.95), v(-0.05, 0.725, 2.95), v(-0.05, 0.725, 3.28), v(-0.55, 0.725, 3.28)]
            fill_poly(ctx, cam, base, K((0.55, 0.56, 0.58)), LINE, 2)
            scr = [v(-0.55, 0.725, 2.95), v(-0.05, 0.725, 2.95), v(-0.05, 1.04, 2.88), v(-0.55, 1.04, 2.88)]
            facing = cam.facing(v(-0.3, 0.88, 2.92), v(0, 0.2, -1))
            fill_poly(ctx, cam, scr, K((0.62, 0.63, 0.66)) if facing else mixc((0.08, 0.08, 0.1), (0.75, 0.88, 1.0), lv),
                      LINE, 2)
            if facing:
                q = cam.px(v(-0.3, 0.9, 2.915))
                ctx.arc(q[0], q[1], 0.03 * cam.scale(v(-0.3, 0.9, 2.9)), 0, 2 * math.pi)
                ctx.set_source_rgb(*K((0.85, 0.85, 0.88)))
                ctx.fill()
            # caixotes onde se sentam
            if self.kind == "work":
                box(ctx, cam, (-0.95, -0.45, 0, 0.42, 3.75, 4.2), (0.42, 0.32, 0.22), fog, top=(0.52, 0.40, 0.27))

    def fg(self, ctx, cam, t):
        self.table(ctx, cam, t)

    def lights(self, cam, t):
        b = self.bulb(t)
        L = [(v(0.0, 1.6, 3.0), 4.2, (1.0, 0.80, 0.52), 1.05 * b)]
        L.append((v(-0.3, 1.0, 3.6), 1.4, (0.40, 0.60, 1.0), 0.85 * self.laptop(t)))
        moon = 1.0 if self.kind != "work" else 0.4
        L.append((v(-1.4, 0.4, 3.9), 2.6, (0.25, 0.32, 0.50), 0.6 * moon, 0.5))
        return L

    def amb(self, t):
        if self.kind == "work":
            return (0.40, 0.40, 0.46)
        if self.kind == "out":
            return mixc((0.40, 0.40, 0.46), (0.30, 0.32, 0.42), ramp(t, 16.3, 16.85))
        return (0.30, 0.32, 0.42)

    def tint(self, t):
        if self.kind == "work":
            return 1.0
        if self.kind == "out":
            return lerp(1.0, 0.80, ramp(t, 16.3, 16.85))
        return 0.80

    def chars(self, ctx, cam, t):
        tint = self.tint(t)
        P = [(who,) + garage_pose(self.kind, who, t) for who in ("you", "bro")]
        P.sort(key=lambda it: -cam.depth(it[1]["pel"]))
        for who, p, hands in P:
            J = td.solve(p)
            r3d.shadow(ctx, cam, v(p["pel"][0], 0, p["pel"][2]), r=0.35, a=0.45)
            draw_person(ctx, cam, J, hands, capped=(who == "bro"), tint=tint)
        if self.kind == "hand" and t >= 20.51:
            impact_lines(ctx, cam, HAND_P(t), (t - 20.51) / 0.35, 0.35, a=0.6)

    def over(self, ctx, cam, t):
        if self.kind == "hand":
            # feixe de luar com pó
            g = cairo.LinearGradient(*cam.px(v(GX0, 2.4, 3.6)), *cam.px(v(0.9, 0.0, 3.6)))
            g.add_color_stop_rgba(0, 0.55, 0.62, 0.85, 0.16)
            g.add_color_stop_rgba(1, 0.55, 0.62, 0.85, 0.0)
            ctx.new_path()
            td.poly(ctx, cam, [v(GX0, 2.5, 3.0), v(GX0, 1.5, 4.4), v(0.9, 0.0, 4.6), v(1.4, 0.0, 3.0)])
            ctx.set_source(g)
            ctx.fill()


def HAND_P(t):
    k = ramp(t, 20.51, 20.97)
    return lerp(v(1.68, 0.78, 3.62), v(1.55, 1.10, 3.62), ease(k))


def garage_pose(kind, who, t):
    hands = {}
    if kind == "work":
        if who == "you":
            p = sit_on(-0.70, 3.98, math.pi, seat=0.55, lean=0.22, head=0.35)
            typ = 0.02 * math.sin(t * 28)
            p["handL"] = v(-0.47, 0.76 + typ, 3.22)
            p["handR"] = v(-0.18, 0.76 - typ, 3.22)
            hands = dict(L=("flat", 0.2), R=("flat", 0.2))
            p["head"] = 0.35 + 0.05 * beat_pulse(t)
            return p, hands
        # BRO: escreve no quadro e depois vem sentar-se ao lado com o telemóvel
        u = t - S2[0]
        if u < 1.7:
            p = td.stand(-0.3, GZ1 - 0.55, 0.0)
            wr = 0.12 * math.sin(u * 9)
            p["handR"] = v(-0.15 + 0.5 * ramp(u, 0.3, 1.6) + wr * 0.3, 1.6 + wr, GZ1 - 0.05)
            hands = dict(R=("fist", 0.8))
            return p, hands
        k = ramp(u, 1.7, 2.3)
        st = td.stand(lerp(-0.3, 0.3, k), lerp(GZ1 - 0.55, 4.0, k), lerp(0.0, math.pi * 1.0, k))
        sp = sit_on(0.45, 4.0, math.pi * 1.08, seat=0.0 + 0.45, lean=0.25, head=0.5)
        sp["handL"] = v(0.38, 0.95, 3.75)
        sp["handR"] = v(0.50, 0.95, 3.75)
        p = r3d.blend(st, sp, ramp(u, 2.3, 2.6))
        return p, dict(L=("auto", 0.5), R=("auto", 0.5))
    if kind == "out":
        if who == "you":
            p = sit_on(-0.70, 3.98, math.pi, lean=0.22, head=0.35)
            k = ramp(t, 16.85, 17.25)
            p["lean"] += 0.55 * k
            p["head"] += 0.6 * k
            p["handL"] = lerp(v(-0.47, 0.76, 3.22), v(-0.62, 0.78, 3.45), k)
            p["handR"] = lerp(v(-0.18, 0.76, 3.22), v(-0.80, 0.80, 3.45), k)
            return p, dict(L=("flat", 0.2), R=("flat", 0.2))
        p = sit_on(0.25, 4.0, math.pi * 1.08, lean=0.2, head=0.35)
        p["handL"] = v(0.15, 0.78, 3.3)
        p["handR"] = v(0.40, 0.95, 3.7)
        k = ramp(t, 16.85, 17.3)
        p["head_yaw"] = 0.6 * k
        return p, {}
    # kind == "hand": YOU no chão encostado à parede direita; BRO entra e estende a mão
    if who == "you":
        lift = ramp(t, 19.4, 19.9)
        fp = sit_floor(2.45, 3.62, -math.pi / 2, slump=1 - 0.6 * lift)
        if t >= 19.9:
            kk = ramp(t, 19.95, 20.45)
            fp["handR"] = r3d.lerp(fp["handR"], HAND_P(t) + v(0.03, 0, 0), kk)
            if t >= 20.45:
                hands["R"] = ("grip", 0.7)
        if t >= 20.51:
            k = ramp(t, 20.51, 20.97)
            st = td.stand(2.2, 3.62, -math.pi / 2)
            st["handR"] = HAND_P(t) + v(0.03, 0, 0)
            fp = r3d.blend(fp, st, ease(k))
            hands["R"] = ("grip", 0.7)
        return fp, hands
    # BRO: entra pela esquerda no luar e pára à frente dele
    tr = BRO_HAND_TRACK
    p = tr.pose(t)
    k = ramp(t, 18.65, 19.1)
    if k > 0:
        p["handR"] = r3d.lerp(p["handR"], HAND_P(t) + v(-0.03, 0, 0), k)
        p["lean"] = p.get("lean", 0) + 0.32 * k * (1 - ramp(t, 20.51, 20.97))
        p["head"] = p.get("head", 0) + 0.45 * k * (1 - 0.6 * ramp(t, 20.51, 20.97))
        hands["R"] = ("open", 0.15) if t < 20.45 else ("grip", 0.7)
    return p, hands


BRO_HAND_TRACK = td.Track([(17.0, -1.6, 3.2), (17.9, -1.6, 3.2), (18.6, 1.0, 3.62), (25, 1.0, 3.62)],
                          [(17.0, 1.5708), (30, 1.5708)], stride=0.62)


# ================================================================ CENA 3: portas a fechar
class Doors(Shot):
    fog = Fog((0.18, 0.18, 0.20), 50.0)
    DOORS = [0.0, 4.2, 8.4]
    T_SLAM = [B(41 - 22), B(43 - 22), B(45 - 22)]

    def __init__(self):
        self.T_SLAM = [9.36 + 0.0, 10.29, 11.22]

    def cam(self, t):
        x = self.you_x(t) + 0.6
        return td.TopCam.look(v(x - 0.2, 2.0, -8.0), v(x - 0.5, 1.15, 0.0), 52)

    def you_x(self, t):
        keys = [(S3[0], -2.6), (S3[0] + 0.55, -0.6), (9.6, -0.6), (9.75, -0.95), (9.95, -0.95), (10.0, -0.9),
                (10.29 - 0.15, 3.6), (10.45, 3.25), (10.6, 3.3), (11.22 - 0.2, 7.8), (11.40, 7.45), (12.2, 7.45)]
        ts = [k[0] for k in keys]
        return float(np.interp(t, ts, [k[1] for k in keys]))

    def ground(self, gx, gz, dist, cam, t):
        nf, nm = ground_noise(gx, gz, dist, cam)
        X, Z = np.nan_to_num(gx), np.nan_to_num(gz)
        side = np.array([0.33, 0.33, 0.34], np.float32) * (1 + 0.05 * nf + 0.05 * nm)[..., None]
        tile = (np.mod(X, 1.2) < 0.04) | (np.mod(Z, 1.2) < 0.04)
        side = np.where(tile[..., None], side * 0.82, side)
        road = np.array([0.17, 0.17, 0.18], np.float32) * (1 + 0.05 * nf + 0.05 * nm)[..., None]
        img = np.where((Z < -2.4)[..., None], road, side)
        curb = (Z < -2.4) & (Z > -2.6)
        img = np.where(curb[..., None], np.array([0.45, 0.45, 0.45], np.float32), img)
        return img

    def sky(self, cam, t):
        return sky_img(cam, (0.14, 0.14, 0.16), (0.20, 0.20, 0.22), (0.26, 0.26, 0.28))

    def door_angle(self, k, t):
        ts = self.T_SLAM[k]
        o = ts - 0.62
        if t < o:
            return 0.0
        if t < ts:
            return 1.2 * ease((t - o) / 0.22)
        u = (t - ts) / 0.07
        if u < 1:
            return 1.2 * (1 - u * u)
        w = t - ts - 0.07
        return abs(0.08 * math.exp(-w * 9) * math.sin(w * 30))

    def env(self, ctx, cam, t):
        fog = self.fog
        # fachada contínua com portas de vidro
        fac = (0.24, 0.24, 0.26)
        fill_poly(ctx, cam, [v(-30, 0, 0), v(40, 0, 0), v(40, 9, 0), v(-30, 9, 0)], fac, None)
        for xx in np.arange(-30, 40, 2.1):
            fill_poly(ctx, cam, [v(xx, 0, -0.01), v(xx + 0.25, 0, -0.01), v(xx + 0.25, 9, -0.01), v(xx, 9, -0.01)],
                      (0.20, 0.20, 0.22))
        for yy in (3.2, 6.4):
            for xx in np.arange(-30, 40, 2.1):
                fill_poly(ctx, cam, [v(xx + 0.45, yy + 0.6, -0.01), v(xx + 1.8, yy + 0.6, -0.01),
                                     v(xx + 1.8, yy + 2.6, -0.01), v(xx + 0.45, yy + 2.6, -0.01)], (0.12, 0.13, 0.15))
        for k, dx in enumerate(self.DOORS):
            a = self.door_angle(k, t)
            # vão: luz quente lá dentro
            fill_poly(ctx, cam, [v(dx - 0.6, 0, 0), v(dx + 0.6, 0, 0), v(dx + 0.6, 2.4, 0), v(dx - 0.6, 2.4, 0)],
                      (0.95, 0.80, 0.55) if a > 0.05 else (0.16, 0.17, 0.19), LINE, 3)
            # placa por cima
            fill_poly(ctx, cam, [v(dx - 0.9, 2.6, -0.02), v(dx + 0.9, 2.6, -0.02), v(dx + 0.9, 3.0, -0.02),
                                 v(dx - 0.9, 3.0, -0.02)], (0.12, 0.12, 0.13), LINE, 2)
            # folha da porta (abre para fora, dobradiça à direita)
            hx = dx + 0.6
            ex, ez = -math.cos(a) * 1.2, -math.sin(a) * 1.2
            pts = [v(hx, 0, 0), v(hx + ex, 0, ez), v(hx + ex, 2.4, ez), v(hx, 2.4, 0)]
            fill_poly(ctx, cam, pts, (0.30, 0.34, 0.40), LINE, 3, a=1.0)
            # vidro + puxador
            gl = [r3d.lerp(pts[0], pts[1], 0.15) + v(0, 0.3, 0), r3d.lerp(pts[0], pts[1], 0.85) + v(0, 0.3, 0),
                  r3d.lerp(pts[3], pts[2], 0.85) - v(0, 0.3, 0), r3d.lerp(pts[3], pts[2], 0.15) - v(0, 0.3, 0)]
            fill_poly(ctx, cam, gl, (0.50, 0.56, 0.64) if a < 0.05 else (0.55, 0.60, 0.68))
            if k == 2 and t > self.T_SLAM[2] + 0.15:
                # placa CLOSED a balançar no vidro
                sw = 0.25 * math.exp(-(t - self.T_SLAM[2] - 0.15) * 3) * math.sin((t - self.T_SLAM[2]) * 14)
                c = r3d.lerp(pts[3], pts[2], 0.5) - v(0, 0.75, 0.02)
                ca, sa = math.cos(sw), math.sin(sw)
                q = [c + v(-0.32 * ca, -0.32 * sa - 0.04, 0), c + v(0.32 * ca, 0.32 * sa - 0.04, 0),
                     c + v(0.32 * ca + 0.14 * sa, 0.32 * sa - 0.04 - 0.28 * ca, 0),
                     c + v(-0.32 * ca + 0.14 * sa, -0.32 * sa - 0.04 - 0.28 * ca, 0)]
                fill_poly(ctx, cam, q, (0.85, 0.15, 0.15), LINE, 2)
                td.plane_text(ctx, cam, "CLOSED", (q[0] + q[2]) / 2, r3d.norm(q[1] - q[0]),
                              r3d.norm(q[3] - q[0]), 0.10, (1, 1, 1, 1))
        # candeeiro e caixote do lixo (primeiro plano da rua)
        for lx in (-4.0, 6.3):
            ctx.move_to(*cam.px(v(lx, 0, -2.2)))
            ctx.line_to(*cam.px(v(lx, 4.2, -2.2)))
            ctx.set_line_width(max(2, 0.09 * cam.scale(v(lx, 2, -2.2))))
            ctx.set_source_rgb(0.06, 0.06, 0.07)
            ctx.stroke()

    def lights(self, cam, t):
        L = []
        for k, dx in enumerate(self.DOORS):
            a = self.door_angle(k, t)
            L.append((v(dx, 0.8, -0.8), 2.6, (1.0, 0.75, 0.42), 0.9 * min(1, a / 0.4)))
        for lx in (-4.0, 6.3):
            L.append((v(lx, 3.6, -2.2), 3.5, (0.55, 0.48, 0.35), 0.45))
        return L

    def amb(self, t):
        return (0.72, 0.72, 0.78)

    def chars(self, ctx, cam, t):
        x = self.you_x(t)
        # YOU: anda até cada porta, bate, recua com a porta na cara
        s = x / 0.62
        p = walk_side(x, -0.55, s, moving=abs(self.you_x(t + 0.05) - x) > 0.01)
        hands = {}
        for k, ts in enumerate(self.T_SLAM):
            o = ts - 0.62
            if o - 0.35 < t < o:          # bate à porta
                kk = ramp(t, o - 0.35, o - 0.25)
                kn = 0.06 * abs(math.sin((t - o) / 0.11 * math.pi))
                p["handR"] = r3d.lerp(p["handR"], v(self.DOORS[k] - 0.2, 1.45, -0.12 - kn), kk)
                p["yaw"] = 0.0
                hands["R"] = ("fist", 1)
            if o <= t < ts + 0.05:        # pede, de mãos abertas
                p["yaw"] = 0.0
                kk = ramp(t, o, o + 0.15)
                for side, sg in (("L", -1), ("R", 1)):
                    p["hand" + side] = r3d.lerp(p["hand" + side], p["pel"] + v(0.24 * sg, 0.32, 0.42), kk)
                hands = dict(L=("open", 0.1), R=("open", 0.1))
                p["lean"] = 0.15
            if ts <= t < ts + 0.6:
                kk = pulse(t, ts, 0.2)
                p["yaw"] = 0.0
                p["lean"] = -0.45 * kk
                p["head"] = -0.6 * kk
                p["pel"] = p["pel"] + v(0, 0, -0.25 * kk)
        if t > self.T_SLAM[2] + 0.3:
            k = ramp(t, self.T_SLAM[2] + 0.3, self.T_SLAM[2] + 0.7)
            p["yaw"] = lerp(0.0, -math.pi * 0.85, k)
            p["head"] = 0.75 * k
            p["lean"] = 0.25 * k
        J = td.solve(p)
        # BRO: segue-o um pouco atrás, encostado ao candeeiro, põe-lhe a mão no ombro no fim
        bx = self.you_x(t - 0.25) - 0.95
        pb = walk_side(bx, -1.05, bx / 0.62, moving=abs(self.you_x(t - 0.2) - self.you_x(t - 0.25)) > 0.01)
        hb = {}
        if t > self.T_SLAM[2] + 0.4:
            k = ramp(t, self.T_SLAM[2] + 0.4, self.T_SLAM[2] + 0.8)
            pb["handR"] = r3d.lerp(pb["handR"], shoulder(p, "L") + v(-0.02, 0.03, -0.04), k)
            hb["R"] = ("open", 0.35)
        Jb = td.solve(pb)
        for JJ, hh, cap in sorted([(J, hands, False), (Jb, hb, True)], key=lambda it: -cam.depth(it[0]["pel"])):
            r3d.shadow(ctx, cam, v(JJ["pel"][0], 0, JJ["pel"][2]), r=0.33, a=0.45)
            draw_person(ctx, cam, JJ, hh, capped=cap)
        for ts, dx in zip(self.T_SLAM, self.DOORS):
            if ts <= t < ts + 0.4:
                impact_lines(ctx, cam, v(dx - 0.6, 1.4, -0.1), (t - ts) / 0.4, 0.8)


def walk_side(x, z, s, moving=True, yaw=math.pi / 2):
    if not moving:
        return td.stand(x, z, yaw)
    tr_pose = td.walk_local(s, 0.62)
    J = dict(tr_pose)
    # rodar a pose local (+z) para o rumo yaw e pôr em x, z
    c, sn = math.cos(yaw), math.sin(yaw)
    Rm = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]])
    for k in ("pel", "footL", "footR", "handL", "handR"):
        J[k] = Rm @ np.asarray(J[k], float) + v(x, 0, z)
    J["yaw"] = yaw
    return J


# ================================================================ CENA 4: paragem de autocarro à chuva
class Rain(Shot):
    fog = Fog((0.10, 0.11, 0.13), 30.0)
    RAIN = td.Rain(n=900, seed=4, speed=13.0, length=0.55, span=(14.0, 10.0), height=7.0)
    T_CAR = 13.85

    def cam(self, t):
        u = ease((t - S4[0]) / (S4[1] - S4[0]))
        pos = lerp(v(5.2, 2.0, -7.4), v(4.4, 1.8, -6.6), u)
        tgt = lerp(v(-0.4, 1.0, 0.5), v(-0.3, 0.95, 0.55), u)
        sh = 0.05 * pulse(t, self.T_CAR + 0.1, 0.2) * math.sin(t * 60)
        return td.TopCam.look(pos + v(sh, sh, 0), tgt, 52)

    def ground(self, gx, gz, dist, cam, t):
        nf, nm = ground_noise(gx, gz, dist, cam)
        X, Z = np.nan_to_num(gx), np.nan_to_num(gz)
        side = np.array([0.20, 0.20, 0.22], np.float32) * (1 + 0.05 * nf + 0.05 * nm)[..., None]
        road = np.array([0.10, 0.10, 0.11], np.float32) * (1 + 0.04 * nf)[..., None]
        img = np.where((Z < -1.6)[..., None], road, side)
        curb = (Z < -1.6) & (Z > -1.8)
        img = np.where(curb[..., None], np.array([0.30, 0.30, 0.31], np.float32), img)
        # poças a refletir luzes
        pud = np.clip(samp(NZ2, X, Z, 9.0) - 0.6, 0, 1)
        img = img + (pud * 0.10)[..., None] * np.array([0.6, 0.65, 0.8], np.float32)
        return img

    def sky(self, cam, t):
        return sky_img(cam, (0.04, 0.04, 0.05), (0.07, 0.07, 0.09), (0.12, 0.12, 0.15))

    def env(self, ctx, cam, t):
        fog = self.fog
        # prédios ao fundo
        for k, (x, h) in enumerate([(-9, 14), (-3, 22), (3, 12), (8.5, 18), (14, 26), (-15, 20)]):
            building(ctx, cam, x - 2.6, x + 2.6, 9 + (k % 2) * 3, 14 + (k % 2) * 3, h, (0.15, 0.15, 0.17), fog, lit=0.25,
                     seed=k + 10)
        # abrigo: telhado, poste traseiro, vidro, banco
        glass = [v(-1.8, 0.25, 1.0), v(1.8, 0.25, 1.0), v(1.8, 2.3, 1.0), v(-1.8, 2.3, 1.0)]
        fill_poly(ctx, cam, glass, (0.30, 0.34, 0.40), (0.05, 0.05, 0.06), 2, a=0.55)
        fill_poly(ctx, cam, [v(-1.8, 0.25, -0.2), v(-1.8, 0.25, 1.0), v(-1.8, 2.3, 1.0), v(-1.8, 2.3, -0.2)],
                  (0.30, 0.34, 0.40), (0.05, 0.05, 0.06), 2, a=0.45)
        # cartaz iluminado no lado
        fill_poly(ctx, cam, [v(-1.79, 0.7, 0.0), v(-1.79, 0.7, 0.85), v(-1.79, 2.0, 0.85), v(-1.79, 2.0, 0.0)],
                  (0.80, 0.82, 0.85), LINE, 2)
        for x in (-1.8, 1.8):
            for z in (1.0,):
                box(ctx, cam, (x - 0.05, x + 0.05, 0, 2.4, z - 0.05, z + 0.05), (0.12, 0.12, 0.13), fog)
        box(ctx, cam, (-1.4, 1.4, 0.42, 0.48, 0.45, 0.9), (0.28, 0.28, 0.30), fog, top=(0.36, 0.36, 0.38))
        box(ctx, cam, (-2.0, 2.0, 2.4, 2.55, -0.4, 1.15), (0.18, 0.18, 0.20), fog, top=(0.22, 0.22, 0.24))
        # candeeiro da rua
        ctx.move_to(*cam.px(v(3.2, 0, -1.3)))
        ctx.line_to(*cam.px(v(3.2, 4.8, -1.3)))
        ctx.set_line_width(max(2, 0.10 * cam.scale(v(3.2, 2, -1.3))))
        ctx.set_source_rgb(0.05, 0.05, 0.06)
        ctx.stroke()
        q = cam.px(v(3.2, 4.8, -1.3))
        ctx.arc(q[0], q[1], 0.2 * cam.scale(v(3.2, 4.8, -1.3)), 0, 2 * math.pi)
        ctx.set_source_rgb(1, 0.88, 0.62)
        ctx.fill()

    def car_x(self, t):
        return lerp(3.5, -30, (t - (self.T_CAR - 0.12)) / 1.3)

    def lights(self, cam, t):
        L = [(v(3.2, 1.0, -1.3), 4.0, (0.55, 0.47, 0.32), 0.9, 0.6), (v(-1.5, 1.3, 0.4), 2.0, (0.4, 0.45, 0.55), 0.5)]
        cx = self.car_x(t)
        if -22 < cx < 22:
            L.append((v(cx - 3.5, 0.6, -3.4), 5.0, (1.0, 0.95, 0.85), 0.9, 0.5))
        return L

    def amb(self, t):
        return (0.62, 0.64, 0.74)

    def chars(self, ctx, cam, t):
        wet = ramp(t, self.T_CAR + 0.05, self.T_CAR + 0.2)
        shake = 0.05 * wet * math.sin(t * 40) * math.exp(-(t - self.T_CAR - 0.1) * 2.0) if t > self.T_CAR else 0
        py = sit_on(-0.35, 0.72, math.pi, seat=0.48, lean=0.35, head=0.6)
        py["handL"] = v(-0.35 - 0.12, 0.72, 0.38)
        py["handR"] = v(-0.35 + 0.12, 0.72, 0.38)
        py["pel"] = py["pel"] + v(shake, 0, 0)
        pb = sit_on(0.45, 0.72, math.pi, seat=0.48, lean=0.15, head=0.25)
        k = ramp(t, S4[0] + 0.5, S4[0] + 1.0)
        pb["handL"] = r3d.lerp(np.asarray(pb["handR"] - v(0.3, 0, 0), float), shoulder(py, "R") + v(0.02, 0.05, 0.03), k)
        pb["head_yaw"] = -0.5 * k
        if t > self.T_CAR:
            kk = ramp(t, self.T_CAR + 0.25, self.T_CAR + 0.6)
            pb["head_yaw"] = lerp(-0.5, 0.6, kk)
            py["head"] = lerp(0.6, -0.05, ramp(t, self.T_CAR + 0.05, self.T_CAR + 0.3))
            py["lean"] = lerp(0.35, 0.05, ramp(t, self.T_CAR + 0.05, self.T_CAR + 0.3))
        for p, cap, hh in ((py, False, {}), (pb, True, dict(L=("open", 0.4)))):
            J = td.solve(p)
            draw_person(ctx, cam, J, hh, capped=cap, tint=0.92)

    def fg(self, ctx, cam, t):
        # carro a passar na estrada e a levantar uma onda de água
        cx = self.car_x(t)
        if -30 < cx < 3.0:
            box(ctx, cam, (cx - 2.1, cx + 2.1, 0.25, 1.05, -4.2, -2.4), (0.38, 0.38, 0.42), self.fog,
                top=(0.46, 0.46, 0.50))
            box(ctx, cam, (cx - 1.1, cx + 0.9, 1.05, 1.6, -4.0, -2.6), (0.20, 0.22, 0.27), self.fog,
                top=(0.40, 0.40, 0.44))
            for wz in (-2.42, -4.18):
                for wx in (cx - 1.3, cx + 1.3):
                    q = cam.px(v(wx, 0.3, wz))
                    ctx.arc(q[0], q[1], 0.3 * cam.scale(v(wx, 0.3, wz)), 0, 2 * math.pi)
                    ctx.set_source_rgb(0.03, 0.03, 0.03)
                    ctx.fill()
            q = cam.px(v(cx - 2.1, 0.7, -2.6))
            ctx.arc(q[0], q[1], 0.16 * cam.scale(v(cx - 2.1, 0.7, -2.6)), 0, 2 * math.pi)
            ctx.set_source_rgb(1, 0.97, 0.85)
            ctx.fill()
        u = (t - self.T_CAR) / 0.55
        if 0 <= u < 1:
            rng = np.random.default_rng(5)
            for k in range(140):
                x0 = rng.uniform(-2.5, 2.5)
                vz = rng.uniform(3.0, 6.0)
                vy = rng.uniform(2.0, 4.5)
                tt = u * 0.55 + rng.uniform(-0.08, 0.05)
                if tt < 0:
                    continue
                p = v(x0 + rng.uniform(-0.3, 0.3), max(0.0, 0.2 + vy * tt - 4.9 * tt * tt), -1.8 + vz * tt)
                q = cam.px(p)
                ctx.arc(q[0], q[1], max(1.5, 0.035 * cam.scale(p)), 0, 2 * math.pi)
                ctx.set_source_rgba(0.75, 0.82, 0.95, 0.7 * (1 - u))
                ctx.fill()
        self.RAIN.draw(ctx, cam, t, (0.0, 0.0), 1.0, alpha=0.30)
        self.RAIN.splashes(ctx, cam, t, (-1.0, 3.0), 1.0, alpha=0.22,
                           skip=lambda X, Z: (np.abs(X) < 2.0) & (Z > -0.4) & (Z < 1.15))


# ================================================================ CENA 7: a garagem cresce até torre
TOWER_H = 58.0


class Rise(Shot):
    fog = Fog((0.30, 0.29, 0.30), 90.0)

    def h(self, t):
        u = (t - (DROP + 0.12)) / 1.9
        if u <= 0:
            return 3.0
        if u >= 1:
            return TOWER_H
        return 3.0 + (TOWER_H - 3.0) * (1 - (1 - u) ** 2.4)

    def dawn(self, t):
        return ramp(t, DROP, 23.5)

    def cam(self, t):
        u = ease(ramp(t, DROP, 24.4))
        pos = lerp(v(3.5, 2.6, -11.0), v(16, 44, -50), u)
        tgt = lerp(v(0, 1.6, 2.0), v(0, 34, 2.0), ease(ramp(t, DROP + 0.05, 23.6)))
        return td.TopCam.look(pos, tgt, 58)

    def sky(self, cam, t):
        k = self.dawn(t)
        return sky_img(cam, mixc((0.05, 0.05, 0.06), (0.30, 0.31, 0.36), k), mixc((0.08, 0.08, 0.1), (0.52, 0.48, 0.46), k),
                       mixc((0.12, 0.12, 0.15), (0.78, 0.64, 0.50), k), glow=(v(-0.4, 0.06, 1), (0.40 * k, 0.26 * k, 0.1 * k), 0.03))

    def ground(self, gx, gz, dist, cam, t):
        nf, nm = ground_noise(gx, gz, dist, cam)
        X, Z = np.nan_to_num(gx), np.nan_to_num(gz)
        k = self.dawn(t)
        g = np.array(mixc((0.10, 0.11, 0.10), (0.22, 0.23, 0.20), k), np.float32) * (1 + 0.1 * nf + 0.08 * nm)[..., None]
        road = (np.abs(X) < 1.8) & (Z < -2.8) | (np.abs(Z + 4.0) < 1.6)
        g = np.where(road[..., None], np.array(mixc((0.12, 0.12, 0.13), (0.30, 0.30, 0.31), k), np.float32), g)
        return g

    def env(self, ctx, cam, t):
        fog = self.fog
        k = self.dawn(t)
        rng = np.random.default_rng(9)
        items = []
        for n in range(40):
            ang = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(25, 90)
            x, z = math.cos(ang) * r, math.sin(ang) * r + 20
            if z < -10 and abs(x) < 25:
                continue
            items.append((x, z, rng.uniform(4, 8), rng.uniform(6, 26) * ramp(t, DROP + 0.3 + n * 0.02, DROP + 1.4 + n * 0.02), n))
        items.sort(key=lambda it: -cam.depth(v(it[0], 0, it[1])))
        for x, z, w, h, n in items:
            if h > 0.5:
                building(ctx, cam, x - w / 2, x + w / 2, z - w / 2, z + w / 2, h, mixc((0.12, 0.12, 0.14), (0.26, 0.26, 0.28), k),
                         fog, lit=0.15, seed=n)
        hh = self.h(t)
        wgrow = ease(ramp(t, DROP + 0.1, DROP + 0.9))
        x0, x1 = lerp(-2.0, -5.0, wgrow), lerp(2.0, 5.0, wgrow)
        z0, z1 = 0.0, lerp(4.0, 10.0, wgrow)
        building(ctx, cam, x0, x1, z0, z1, hh, mixc((0.24, 0.24, 0.26), (0.26, 0.29, 0.34), k), fog,
                 lit=0.25 + 0.5 * wgrow, seed=5, warm=(1.0, 0.78, 0.42), pulse_k=beat_pulse(t, 0.2))
        if hh < 3.5:
            # porta da garagem aberta com luz
            fill_poly(ctx, cam, [v(-1.2, 0, -0.01), v(1.2, 0, -0.01), v(1.2, 2.2, -0.01), v(-1.2, 2.2, -0.01)],
                      (1.0, 0.85, 0.6))
        else:
            fill_poly(ctx, cam, [v(-1.4, 0, -0.01), v(1.4, 0, -0.01), v(1.4, 3.0, -0.01), v(-1.4, 3.0, -0.01)],
                      (1.0, 0.85, 0.6))
        if hh > 20:
            td.plane_text(ctx, cam, "OFFROAD", v(0, hh - 2.6, -0.05), v(1, 0, 0), v(0, -1, 0), 1.9,
                          (*GOLD, ramp(hh, 20, 40)), stroke=((0.05, 0.04, 0.02, 1), 0.12))

    def lights(self, cam, t):
        hh = self.h(t)
        return [(v(0, 1.0, -1.2), 4.0, (1.0, 0.80, 0.5), 0.9), (v(0, hh, 4.0), 20, (0.3, 0.2, 0.08), 0.4 * self.dawn(t))]

    def amb(self, t):
        return mixc((0.55, 0.55, 0.62), (1.05, 1.0, 0.94), self.dawn(t))

    def over(self, ctx, cam, t):
        fl = 0.6 * pulse(t, DROP, 0.18)
        if fl > 0:
            ctx.set_source_rgba(1, 0.95, 0.85, fl)
            ctx.paint()


# ================================================================ CENA 9: telhado
class Roof(Shot):
    fog = Fog((0.62, 0.55, 0.50), 140.0)

    def cam(self, t):
        u = ease((t - S9[0]) / (S9[1] - S9[0]))
        pos = lerp(v(-2.6, 2.2, -3.4), v(-1.6, 1.9, -2.5), u)
        tgt = lerp(v(0.2, 0.9, 2.2), v(0.3, 1.0, 2.2), u)
        return td.TopCam.look(pos, tgt, 54)

    def ground(self, gx, gz, dist, cam, t):
        nf, nm = ground_noise(gx, gz, dist, cam)
        X, Z = np.nan_to_num(gx), np.nan_to_num(gz)
        roof = (Z < 2.6) & (Z > -8) & (np.abs(X) < 6)
        c = np.array([0.40, 0.39, 0.38], np.float32) * (1 + 0.06 * nf + 0.05 * nm)[..., None]
        seam = (np.mod(X, 1.5) < 0.03) | (np.mod(Z, 1.5) < 0.03)
        c = np.where(seam[..., None], c * 0.85, c)
        return np.where(roof[..., None], c, np.array([0.5, 0.45, 0.42], np.float32))

    def sky(self, cam, t):
        return sky_img(cam, (0.32, 0.33, 0.38), (0.55, 0.50, 0.48), (0.85, 0.68, 0.50),
                       glow=(v(0.2, 0.04, 1), (0.55, 0.34, 0.12), 0.015))

    def env(self, ctx, cam, t):
        fog = self.fog
        # cidade lá em baixo (plano do chão a -58 m)
        rng = np.random.default_rng(21)
        bl = []
        for n in range(70):
            x = rng.uniform(-90, 90)
            z = rng.uniform(15, 220)
            bl.append((x, z, rng.uniform(5, 12), rng.uniform(10, 45), n))
        bl.sort(key=lambda b: -cam.depth(v(b[0], -50, b[1])))
        for x, z, w, h, n in bl:
            y0 = -TOWER_H
            bx = td.Box(x - w / 2, x + w / 2, y0, y0 + h, z - w / 2, z + w / 2, col=(0.3, 0.3, 0.32))
            d = cam.depth(bx.center())
            for name, nn, pts in bx.visible(cam):
                fill_poly(ctx, cam, pts, fog(td.shade((0.30, 0.30, 0.33), nn, 0.6), d))
        # chão lá em baixo (névoa) por trás dos prédios: pintado no céu
        # parapeito do telhado
        box(ctx, cam, (-6, 6, 0, 0.9, 2.6, 2.9), (0.46, 0.45, 0.44), fog, top=(0.56, 0.55, 0.54))
        box(ctx, cam, (5.7, 6.0, 0, 0.9, -8, 2.9), (0.46, 0.45, 0.44), fog, top=(0.56, 0.55, 0.54))

    def lights(self, cam, t):
        return [(v(2.0, 1.0, 40), 60, (0.45, 0.28, 0.10), 0.35)]

    def amb(self, t):
        return (1.0, 0.96, 0.92)

    def chars(self, ctx, cam, t):
        turn = ramp(t, 31.4, 31.9)
        py = td.stand(-0.45, 2.0, lerp(0.0, math.pi / 2, turn))
        pb = td.stand(0.45, 2.0, lerp(0.0, -math.pi / 2, turn))
        k = ramp(t, 32.3, 32.58)
        fp = v(0.0, 1.25, 2.0) + v(0, 0.02 * math.sin(max(0, t - 32.58) * 20) * pulse(t, 32.58, 0.15), 0)
        hy, hb = {}, {}
        if k > 0:
            py["handR"] = r3d.lerp(py["handR"], fp + v(-0.07, 0, 0), k)
            pb["handR"] = r3d.lerp(pb["handR"], fp + v(0.07, 0, 0), k)
            hy["R"] = hb["R"] = ("fist", 1.0)
        for p, cap, hh in sorted([(py, False, hy), (pb, True, hb)], key=lambda it: -cam.depth(it[0]["pel"])):
            J = td.solve(p)
            r3d.shadow(ctx, cam, v(p["pel"][0], 0, p["pel"][2]), r=0.33, a=0.4)
            draw_person(ctx, cam, J, hh, capped=cap)
        if t >= 32.58:
            impact_lines(ctx, cam, fp, (t - 32.58) / 0.45, 0.55, col=(1.0, 0.85, 0.4))


# ================================================================ montagem
SHOTS = [(S1, Fork(False)), (S2, Garage("work")), (S3, Doors()), (S4, Rain()), (S5, Garage("out")),
         (S6, Garage("hand")), (S7, Rise()), (S8, Fork(True)), (S9, Roof())]


def _vign():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((x - W / 2) / (W * 0.72)) ** 2 + ((y - H / 2) / (H * 0.70)) ** 2
    return (1 - 0.32 * np.clip(d, 0, 1.4) ** 1.4).astype(np.float32)


VIGN = _vign()


def render_frame(t):
    for (a, b), sh in SHOTS:
        if a <= t < b:
            break
    surf = sh.render(t)
    A = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    rgb = A[..., :3].astype(np.float32) * VIGN[..., None]
    # cortes: entrada curta (a imagem "abre" em 2 frames) — sem fundidos lentos
    k = (t - a)
    if k < 0.07 and a > 0:
        rgb *= 0.55 + 0.45 * k / 0.07
    A[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    return surf


# ---------------------------------------------------------------- som
def make_sfx(path):
    from lib import sfx
    SR = sfx.SR
    mix = sfx.Mix(DUR + 0.5)
    rng = np.random.default_rng(9)
    n = int((DUR + 0.5) * SR)
    tt = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    steps = sfx._band(noise, 70, 420, 2) * 0.9 + sfx._band(noise, 900, 2400, 2) * 0.12
    ph = ((tt - B0) / PER) % 1.0
    am = 0.55 + 0.45 * np.exp(-ph * 5.5)
    lvl = np.interp(tt, [0, 4.6, 5.18, 5.2, 24.69, 24.72, 30.2, 30.26], [1, 0.8, 0.6, 0, 0, 0.7, 0.7, 0])
    mix.add(steps * am * lvl, 0.0, gain_db=-18)
    for ts in (9.36, 10.29, 11.22):
        mix.add(sfx.thud(0.8, 95, seed=int(ts * 10)), ts, gain_db=-10)
    rain = sfx._band(rng.standard_normal(n).astype(np.float32), 1500, 9000, 2) * 0.7 + \
        sfx._band(rng.standard_normal(n).astype(np.float32), 300, 1400, 2) * 0.35
    rl = np.interp(tt, [12.10, 12.15, 15.86, 15.9, 17.48, 17.5, 20.95, 20.97], [0, 1, 1, 0.25, 0.25, 0.12, 0.12, 0])
    mix.add(rain * rl, 0.0, gain_db=-19)
    # carro + onda
    car = sfx._band(rng.standard_normal(int(1.8 * SR)).astype(np.float32), 80, 900, 2)
    car *= np.sin(np.linspace(0, np.pi, len(car))).astype(np.float32) ** 2
    mix.add(car, Rain.T_CAR - 0.9, gain_db=-16)
    splash = sfx._band(rng.standard_normal(int(0.7 * SR)).astype(np.float32), 400, 6000, 2) * \
        np.exp(-np.arange(int(0.7 * SR)) / (0.18 * SR)).astype(np.float32)
    mix.add(splash, Rain.T_CAR, gain_db=-12)
    # lâmpada a estalar e apagar
    pop = sfx._band(rng.standard_normal(int(0.08 * SR)).astype(np.float32), 1500, 8000, 2) * \
        np.exp(-np.arange(int(0.08 * SR)) / (0.015 * SR)).astype(np.float32)
    mix.add(pop, 16.33, gain_db=-16)
    mix.add(pop, 16.55, gain_db=-14)
    # acorde forte no drop
    m = int(3.2 * SR)
    t2 = np.arange(m) / SR
    chord = np.zeros(m, np.float32)
    for f0, a in ((65.41, 1.0), (130.81, 0.8), (196.0, 0.6), (261.63, 0.5), (329.63, 0.45), (392.0, 0.35)):
        for det in (-0.6, 0.0, 0.6):
            chord += a * np.sign(np.sin(2 * np.pi * (f0 + det) * t2)) * 0.25
    chord = sfx._band(chord, 40, 2200, 2) * (np.minimum(1, t2 / 0.01) * np.exp(-t2 / 1.3)).astype(np.float32)
    chord /= np.abs(chord).max() + 1e-6
    mix.add(chord, DROP, gain_db=-8)
    mix.add(sfx.boom(2.2, seed=2), DROP, gain_db=-8)
    wind = sfx._band(rng.standard_normal(n).astype(np.float32), 200, 1200, 2)
    mix.add(wind * np.interp(tt, [30.2, 30.3, 33.9], [0, 0.5, 0.5]), 0, gain_db=-22)
    mix.add(sfx.thud(0.18, 260, seed=5), B(4), gain_db=-24)
    mix.add(sfx.thud(0.25, 220, seed=6), 32.58, gain_db=-18)
    sfx.write_wav(path, mix.render(peak_db=-3.0))


# ---------------------------------------------------------------- render
def render_range(args):
    a, b, path = args
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "16", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(bytes(render_frame(f / FPS).get_data()))
    p.stdin.close()
    p.wait()
    return path


def sheet(times, path, cols=6, tw=240):
    from PIL import Image, ImageDraw
    th = int(tw * H / W)
    rows = math.ceil(len(times) / cols)
    S = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * (th + 30) + 8), (18, 18, 18))
    d = ImageDraw.Draw(S)
    for n, t in enumerate(times):
        a = np.ndarray((H, W, 4), np.uint8, render_frame(t).get_data())[..., [2, 1, 0]].copy()
        im = Image.fromarray(a).resize((tw, th), Image.LANCZOS)
        x = 8 + (n % cols) * (tw + 8)
        y = 8 + (n // cols) * (th + 30)
        S.paste(im, (x, y + 22))
        d.text((x, y + 4), f"{t:.2f}s", fill=(230, 230, 230))
    S.save(path)
    print("folha:", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--procs", type=int, default=4)
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.frames:
        d = os.path.join(OUT, "024_keys")
        os.makedirs(d, exist_ok=True)
        for t in [float(s) for s in args.frames.split(",")]:
            render_frame(t).write_to_png(os.path.join(d, f"t{t:05.2f}.png"))
            print("frame", t)
        return
    if args.sheet:
        sheet([0.3, 1.5, 2.45, 3.6, 4.8, 5.6, 7.0, 8.2, 9.2, 10.35, 11.6, 12.6, 13.95, 15.2, 16.2, 17.0, 18.0, 19.0,
               20.0, 20.8, 21.4, 22.4, 23.8, 25.5, 27.5, 29.8, 30.8, 32.0, 32.7, 33.9],
              os.path.join(OUT, f"{VER}_frames.png"))
        return
    tmpd = os.path.join(OUT, "_024_tmp")
    os.makedirs(tmpd, exist_ok=True)
    bounds = np.linspace(0, NF, args.procs + 1).astype(int)
    jobs = [(int(bounds[k]), int(bounds[k + 1]), os.path.join(tmpd, f"seg{k}.mp4")) for k in range(args.procs)]
    with Pool(args.procs) as pool:
        segs = pool.map(render_range, jobs)
    lst = os.path.join(tmpd, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{s}'\n" for s in segs)
    mute = os.path.join(OUT, f"{VER}_mudo.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264",
                    "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mute], check=True)
    wav = os.path.join(tmpd, "sfx.wav")
    make_sfx(wav)
    final = os.path.join(OUT, f"{VER}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mute, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    prev = os.path.join(OUT, f"{VER}_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mute, "-i", MUSIC, "-i", wav, "-filter_complex",
                    "[1:a]volume=1.0[m];[2:a]volume=0.5[s];[m][s]amix=inputs=2:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", prev],
                   check=True)
    print("final:", final, "\nmudo:", mute, "\npré-visualização:", prev)


if __name__ == "__main__":
    main()
