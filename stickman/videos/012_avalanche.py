"""#012 avalanche — cena "3D low-poly" à noite (2,5D por código, `lib/lowpoly.py` + `lib/cam3d.py`).

YOU (branco) é o último de 4 a subir uma encosta nevada; a avalanche arrasta-o e soterra-o; no drop (15,0 s)
rebenta a neve como ANGER (aura vermelha), sobe a correr contra bolas de neve e pedras, passa pelos três
cinzentos (que escorregam encosta abaixo) e chega ao cume ao nascer do sol; plano final com o rasto vermelho.

    python3 stickman/videos/012_avalanche.py                 # render completo (4 processos)
    python3 stickman/videos/012_avalanche.py --still 4 15.2  # frames soltos para afinar
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from stickman.lib import cam3d, fx, stick  # noqa: E402
from stickman.lib import lowpoly as lp  # noqa: E402
from stickman.lib.beats import BeatSync  # noqa: E402
from stickman.lib.core import FPS, H, W, clamp, draw_text, ensure_font, lerp, pchip, ramp, smooth, text_width  # noqa

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out")
NAME = "avalanche_v3"
DUR = 35.0
DROP = 15.0
MUSIC = os.path.join(ROOT, "music", "electrosouls.mp3")
BPM_FALLBACK = 140.0

RED = (1.0, 0.13, 0.12)
WHITE = (0.97, 0.97, 0.98)
GREY = (0.60, 0.62, 0.66)
OUTLINE = (0.03, 0.04, 0.08)

# ---------------- montanha ----------------
HP, RM = 128.0, 116.0
MOON = lp.unit((-0.85, 0.40, -0.12))       # luz da lua (sombreado)
MOON_SKY = lp.unit((-0.875, 0.33, 0.25))   # onde a lua aparece no céu (enquadrada no gancho)
SUN = lp.unit((-0.70, -0.03, 0.72))


def h_mount(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    r = np.hypot(x, z)
    th = np.arctan2(z, x)
    rt = RM * (1 + 0.10 * np.sin(3 * th + 0.7) + 0.06 * np.sin(5 * th + 2.1) + 0.04 * np.sin(9 * th + 0.3))
    u = r / rt
    f = np.where(u < 1, 1 - np.maximum(u, 0.035) ** 0.85, 0.0)
    ridge = 1 + 0.07 * np.cos(6 * th + 0.4) * np.clip(u * 3, 0, 1)
    foot = np.where(u >= 1, 6 * np.exp(-((u - 1.25) / 0.2) ** 2) * (1 + np.sin(4 * th)), 0)
    return HP * f * ridge + foot


PATH_TH = -math.pi / 2           # o caminho sobe pela face virada a -z, ao longo de x = 0
R0 = 96.0


def _mount_noise(x, z):
    damp = np.clip((np.abs(x) - 1.5) / 6.0, 0, 1)     # caminho liso (x ~ 0)
    r = np.hypot(x, z)
    top = np.clip(r / 8, 0, 1)
    return (2.2 * lp.vnoise(x, z, 9, 1) + 1.2 * lp.vnoise(x, z, 4, 2)) * damp * top


RADII = np.concatenate([[2.2, 4.0], np.linspace(6.5, RM * 1.15, 30),
                        [150, 175, 205, 240, 280, 330, 390, 460, 540, 640, 760, 900, 1080, 1300, 1600,
                         2000, 2600, 3400, 4500]])


def h_valley(x, z):
    """Vale à volta da montanha: colinas suaves que crescem para longe e sobem para as serras do fundo."""
    r = np.hypot(x, z)
    k = np.clip((r - RM * 1.08) / 70, 0, 1)
    hills = 14 * lp.vnoise(x, z, 150, 7) + 6 * lp.vnoise(x, z, 50, 8) + 2.5 * lp.vnoise(x, z, 18, 9)
    rise = 60 * np.clip((r - 900) / 2500, 0, 1) ** 1.4
    return k * (hills * np.clip(r / 400, 0.4, 2.5) + rise)


def h_mesh(x, z):
    return h_mount(x, z) + _mount_noise(x, z) + h_valley(x, z)


def hpath(r):
    """Altura do caminho = malha ao longo do raio (vértices exatos nos anéis)."""
    rr = np.concatenate([[0.0], RADII])
    hh = h_mount(np.zeros_like(rr), -rr)
    return float(np.interp(r, rr, hh))


def path_pt(s, lat=0.0, up=0.0):
    r = R0 * (1 - s)
    return np.array([lat, hpath(r) + up, -r])


def uphill(s):
    a, b = path_pt(s - 0.004), path_pt(s + 0.004)
    return lp.unit(b - a)


def build_scene():
    V, T = lp.polar_grid(RADII, 64, h_mesh, jitter_th=0.35, seed=3, keep_ray=PATH_TH)
    N = lp.normals(V, T)
    cen = V[T].mean(1)
    r = np.hypot(cen[:, 0], cen[:, 2])
    steep = N[:, 1] < 0.56 + 0.12 * lp.vnoise(cen[:, 0], cen[:, 2], 12, 5)
    nearpath = (np.abs(cen[:, 0]) < 4.5) & (cen[:, 2] < 0)
    rock = steep & ~nearpath & (r < RM * 1.05)
    rock |= (lp.hash01(np.arange(len(T)), 9.1) > 0.93) & ~nearpath & (r < RM) & (r > 10)
    valley = r > RM * 1.12
    alb = np.tile(np.array([0.80, 0.86, 0.98]), (len(T), 1))
    alb[rock] = (0.22, 0.23, 0.29)
    patch = lp.vnoise(cen[:, 0], cen[:, 2], 90, 11) + 0.4 * lp.vnoise(cen[:, 0], cen[:, 2], 30, 12)
    alb[valley] = (0.70, 0.76, 0.90)
    alb[valley & (patch > 0.45)] = (0.30, 0.33, 0.40)          # manchas de rocha/terra sem neve
    alb[valley & (N[:, 1] < 0.88)] *= 0.8                      # encostas das colinas mais escuras
    C = lp.shade(N, alb, MOON, jitter=0.06, seed=1)
    mount = lp.Mesh(V, T, C)
    rng0 = lp.ranges_mesh(22, 720, 55, 125, MOON, seed=2, base_y=-15)       # montanhas vizinhas
    rng = lp.ranges_mesh(46, 1500, 110, 280, MOON, seed=4, base_y=-30)
    rng2 = lp.ranges_mesh(30, 2700, 260, 520, MOON, seed=8, albedo=(0.45, 0.5, 0.64), base_y=-40)
    # pinheiros no vale (fora da encosta do caminho)
    prng = np.random.default_rng(21)
    pts, hs = [], []
    while len(pts) < 520:
        r = RM * 1.12 + (820 - RM * 1.12) * prng.uniform() ** 1.6
        a = prng.uniform(0, 2 * math.pi)
        x, z = r * math.cos(a), r * math.sin(a)
        if lp.vnoise(np.array([x]), np.array([z]), 70, 13)[0] < -0.05:      # árvores em bosques
            continue
        y = float(h_mesh(np.array([x]), np.array([z]))[0]) - 0.5
        pts.append((x, y, z))
        hs.append(prng.uniform(9, 19))
    pines = lp.pines_mesh(pts, hs, MOON, seed=3)
    # pedras a que os cinzentos se agarram + algumas soltas pela encosta
    rocks = []
    for i, s in enumerate(GREY_S):
        c = path_pt(s + 0.022, lat=-0.5)
        rocks.append(lp.rock_mesh(c + (0, 0.25, 0), 0.75, seed=20 + i, squash=(1.2, 0.8, 1.0)))
    rnd = np.random.default_rng(5)
    for i in range(24):
        s = rnd.uniform(0.05, 0.98)
        lat = rnd.choice([-1, 1]) * rnd.uniform(7, 16)
        p = path_pt(s)
        p = np.array([lat, h_mount(lat, p[2]), p[2]])
        rocks.append(lp.rock_mesh(p + (0, 0.2, 0), rnd.uniform(0.6, 1.8), seed=40 + i))
    meshes = [mount, rng0, rng, rng2, pines]
    for (Vr, Tr) in rocks:
        Nr = lp.normals(Vr, Tr)
        meshes.append(lp.Mesh(Vr, Tr, lp.shade(Nr, (0.25, 0.25, 0.30), MOON, jitter=0.1, seed=int(Vr[0, 0] * 10))))
    return lp.Scene(meshes)


# ---------------- personagens / história ----------------
GREY_S = [0.470, 0.445, 0.420]      # os três cinzentos (o da frente primeiro)
YOU_S0 = 0.392                      # o YOU é o último
BURY_S = 0.175
CRACK_S = 0.64
SPACING_WALK = 0.14                 # s por segundo antes da avalanche (lento)


def walk_s(s0, t):
    return s0 + 0.0042 * t           # subida lenta (~0,4 m/s)


# avalanche: frente a descer
def aval_front(t):
    if t < 3.75:
        return CRACK_S
    u = t - 3.75
    return CRACK_S - (0.06 * u + 0.055 * u * u)


def aval_tail(t):
    if t < 4.1:
        return CRACK_S
    u = t - 4.1
    return CRACK_S - 0.05 * u - 0.03 * u * u


# YOU depois do drop: s(t)
RUN_KEYS = [(15.0, BURY_S), (15.55, BURY_S + 0.004), (16.2, BURY_S + 0.025), (20.4, 0.40),
            (21.5, 0.48), (28.9, 0.997), (29.0, 1.0)]
SUMMIT_T = 29.0                     # chega ao cume (tempo da história)
run_s_f = pchip(RUN_KEYS)

# obstáculos (tempo do encontro com ele, tipo, tamanho m)
OBST = [(16.6, "jump", "snow", 0.9), (17.5, "dodge", "rock", 1.0), (18.5, "punch", "snow", 1.4),
        (19.6, "jump", "rock", 0.9), (22.5, "punch", "rock", 1.5), (23.4, "jump", "snow", 0.95),
        (24.3, "dodge", "rock", 1.1), (25.2, "punch", "snow", 1.45), (26.1, "jump", "rock", 1.0),
        (27.0, "punch", "rock", 1.6), (27.9, "dodge", "snow", 1.0), (28.5, "punch", "snow", 1.4)]
OBST_SPEED = 0.05                   # s/segundo a descer


def you_s(t):
    if t < 5.75:
        return walk_s(YOU_S0, t)
    if t < 15.0:
        u = clamp((t - 5.75) / 1.9)
        return lerp(walk_s(YOU_S0, 5.75), BURY_S, 1 - (1 - u) ** 2)
    return run_s_f(t)


def grey_s(i, t):
    s0 = walk_s(GREY_S[i], min(t, 4.7))
    if t < SLIDE_T + i * 0.12:
        return s0
    u = t - SLIDE_T - i * 0.12
    return s0 - 0.03 * u - 0.035 * u * u


SLIDE_T = 21.7


def beats():
    if os.path.exists(MUSIC):
        return BeatSync.from_audio(MUSIC, drop_at=DROP, duration=DUR)
    return BeatSync.grid(BPM_FALLBACK, DROP, DUR)


SYNC = beats()


# câmara lenta curta na queda dos cinzentos: tempo real -> tempo da história
SLOW = (21.6, 23.4, 0.35)
_wt = np.arange(0, DUR + 1, 1 / 600)
_rate = np.array([1 - (1 - SLOW[2]) * min(ramp(x, SLOW[0], SLOW[0] + 0.2), 1 - ramp(x, SLOW[1] - 0.2, SLOW[1]))
                  for x in _wt])
_story = np.concatenate([[0], np.cumsum(_rate[:-1]) / 600])


def warp(t):
    if t <= SLOW[0]:
        return t                     # exato antes da câmara lenta (o drop cai mesmo no frame dos 15,0 s)
    return float(np.interp(t, _wt, _story))


REAL = [0.0]                         # tempo real do frame (a pulsação segue a música, não a câmara lenta)


def pulse(t, decay=0.14):
    t = REAL[0]
    return SYNC.pulse(t, decay) if t >= DROP - 1.6 else 0.0


# ---------------- câmara ----------------
def you_pos(t):
    return path_pt(you_s(t))


G = path_pt(0.43)
C = path_pt(CRACK_S)
B = path_pt(BURY_S)
S = path_pt(1.0)


def _cam_keys():
    P, Tg, F = [], [], []

    def k(t, pos, tgt, f):
        P.append((t, np.asarray(pos, float)))
        Tg.append((t, np.asarray(tgt, float)))
        F.append((t, f))

    k(0.0, G + (150, 22, -150), G + (-14, 16, -36), 760)
    k(1.4, G + (48, 12, -30), G + (0, 4, -2), 900)
    k(2.9, G + (11.5, 3.2, -3.5), G + (0, 1.2, 1.0), 1100)
    k(3.55, G + (22, 8.0, -12), (G + C) / 2 + (0, -2, -4), 950)
    k(4.35, G + (16, 5, -7), G + (0, 2.5, 5), 1050)
    k(5.3, G + (11, 3.2, -6), path_pt(0.41, up=1.0), 1100)
    k(6.4, path_pt(0.31) + (14, 6, -3), path_pt(0.28), 1050)
    k(7.6, path_pt(0.21) + (12, 6, -7), B + (0, 0.5, 0), 1050)
    k(8.4, B + (6.5, 2.6, -3.8), B + (0, 0.4, 0), 1100)
    k(13.4, B + (3.4, 1.4, -1.9), B + (0, 0.3, 0.2), 1100)
    k(14.95, B + (3.0, 1.2, -1.6), B + (0, 0.3, 0.2), 1100)
    k(15.06, B + (4.5, 1.8, -2.4), B + (0, 2.2, 0.6), 1050)
    k(15.35, B + (9, 3.0, -5), B + (0, 3.2, 1.2), 1000)
    # perseguição: câmara ao lado, um pouco atrás e acima
    chase = [(16.5, (9, 3.0, -4)), (17.6, (8, 2.4, -2)), (18.7, (8.5, 2.8, -3)), (19.8, (8, 2.6, -2)),
             (20.9, (7.5, 2.4, 0.5)), (21.7, (6.0, 1.8, -3.5)), (22.3, (6.0, 1.7, -4.0)), (23.2, (8, 2.4, -1)),
             (24.3, (8.5, 2.8, -3)), (25.4, (8, 2.4, -1.5)), (26.5, (8.5, 2.8, -3)), (27.6, (8, 2.4, -2)),
             (28.5, (8.5, 2.6, -3))]
    for t, off in chase:
        y = you_pos(t)
        k(t, y + off, y + (0, 1.0, 1.6), 1100)
    k(29.1, S + (8, 2.6, -6), S + (0, 1.2, 0), 1050)
    k(29.6, S + (9.5, 3.0, -7.2), S + (0, 1.3, 0), 1050)       # breve, sem voltas
    k(31.6, S + (110, 18, -110), path_pt(0.62) + (0, 2, 0), 1000)
    k(33.85, S + (235, 30, -205), path_pt(0.55) + (0, -6, 0), 950)
    return P, Tg, F


_P, _T, _F = _cam_keys()
_cp = [pchip([(t, v[i]) for t, v in _P]) for i in range(3)]
_ct = [pchip([(t, v[i]) for t, v in _T]) for i in range(3)]
_cf = pchip(_F)


def camera(t):
    cam = cam3d.Cam(focal=1100)
    pos = np.array([f(t) for f in _cp])
    tgt = np.array([f(t) for f in _ct])
    # perseguição exata depois do drop: o alvo segue-o
    w = ramp(t, 15.9, 16.5) * (1 - ramp(t, 28.6, 29.1))
    if w > 0:
        tgt = tgt * (1 - w) + (you_pos(t) + (0, 1.0, 1.6)) * w
    w2 = window_(t, SLIDE_T - 0.4, SLIDE_T + 1.0, 0.3)       # queda dos cinzentos: olhar também para eles
    if w2 > 0:
        tgt = tgt * (1 - 0.4 * w2) + path_pt(grey_s(1, min(t, SLIDE_T + 0.6)), up=0.6) * 0.4 * w2
    # nunca abaixo do terreno
    floor = float(h_mesh(np.array([pos[0]]), np.array([pos[2]]))[0]) + 1.0
    pos[1] = max(pos[1], floor)
    sh = 0.0
    sh += 0.010 * window_(t, 3.0, 4.0)
    sh += 0.030 * window_(t, 4.6, 7.4)
    sh += 0.008 * ramp(t, 13.5, 14.95) * (1 - ramp(t, 14.95, 15.0))
    sh += 0.045 * math.exp(-max(0, t - DROP) / 0.35) * (t >= DROP)
    if t >= DROP:
        sh += 0.012 * pulse(t, 0.1)
    dy, dp, dr = cam3d.shake(t, sh, seed=3)
    lp.lookat(cam, pos, tgt + (0, 0, 0), roll=dr, focal=_cf(t))
    cam.set(cam.pos, cam.yaw + dy, cam.pitch + dp, cam.roll)
    return cam


def window_(t, a, b, fade=0.25):
    return min(ramp(t, a, a + fade), 1 - ramp(t, b - fade, b))


# ---------------- desenho de bonecos na encosta ----------------
BASE_PX = 118.0


def fig_frame(cam, foot, s):
    p = cam.pt(foot)
    if p is None:
        return None
    q = cam.pt(foot + uphill(s) * 0.8)
    k = cam.f * 1.8 / p[2] / BASE_PX
    slope, flip = 0.0, False
    if q is not None:
        dx = q[0] - p[0]
        flip = dx < 0
        slope = clamp((q[1] - p[1]) / (abs(dx) if abs(dx) > 1e-3 else 1e-3), -1.3, 0.4)
    return dict(x=p[0], y=p[1], k=k, slope=slope, z=p[2], flip=flip)


def shear_legs(p, slope):
    hx = p["hip"][0]
    q = dict(p)
    for kk in ("kneeL", "footL", "kneeR", "footR"):
        x, y = p[kk]
        q[kk] = (x, y + (x - hx) * slope)
    return q


def rotate_pose(p, c, a):
    ca, sa = math.cos(a), math.sin(a)
    return {kk: (c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca)
            for kk, (x, y) in p.items()}


def climb_pose(fr, ph, crouch=0.0, hands=None):
    stick.set_scale(fr["k"])
    K = fr["k"]
    xh, gy, sl = fr["x"], fr["y"], fr["slope"]
    ground = lambda x: gy + (x - xh) * sl  # noqa: E731
    tgt = hands or (xh + 30 * K, ground(xh + 30 * K) - 8 * K)
    return stick.push_pose(ground, xh, ph, tgt, lean=52 + 10 * crouch, stride=12 * (1 - crouch), lift=8,
                           crouch=crouch)


def flail_pose(cx, cy, K, w):
    stick.set_scale(K)
    p = stick.stand_pose(lambda x: cy + 50 * K, cx, arms="up", t=w)
    s = math.sin(w)
    p["handL"] = (p["handL"][0] - 8 * K * s, p["handL"][1] + 6 * K)
    p["footR"] = (p["footR"][0] + 14 * K, p["footR"][1] - 10 * K * s)
    p["kneeR"] = (p["kneeR"][0] + 10 * K, p["kneeR"][1] - 6 * K)
    return p


def draw_fig(ctx, gctx, p, col, K, alpha=1.0, aura=0.0):
    w = max(2.2, 3.6 * K)
    if aura > 0:
        for wd, a in ((w * 9, 0.10), (w * 5, 0.20)):
            ctx.set_source_rgba(*RED, a * aura * alpha)
            ctx.set_line_width(wd)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            stick._path(ctx, p)
            ctx.stroke()
            ctx.arc(p["head"][0], p["head"][1], stick.HEAD_R + wd / 2, 0, 2 * math.pi)
            ctx.fill()
        gctx.set_source_rgba(*RED, min(1, aura) * alpha)
        gctx.set_line_width(w * 4)
        gctx.set_line_cap(cairo.LINE_CAP_ROUND)
        gctx.set_line_join(cairo.LINE_JOIN_ROUND)
        stick._path(gctx, p)
        gctx.stroke()
        gctx.arc(p["head"][0], p["head"][1], stick.HEAD_R * 1.9, 0, 2 * math.pi)
        gctx.fill()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*OUTLINE, 0.85 * alpha)
    ctx.set_line_width(w * 2.3)
    stick._path(ctx, p)
    ctx.stroke()
    ctx.arc(p["head"][0], p["head"][1], stick.HEAD_R + w * 0.65, 0, 2 * math.pi)
    ctx.fill()
    stick.draw_figure(ctx, p, color=col, width=w, alpha=alpha, core=0)


def outline_text(ctx, txt, x, y, size, fill, ow=6.0, align="center", ocol=OUTLINE, alpha=1.0, halo=None,
                 spacing=0.0):
    w = text_width(ctx, txt, size, spacing)
    if align == "center":
        x -= w / 2
    ctx.save()
    ctx.new_path()
    cx = x
    for ch in txt:
        ctx.move_to(cx, y)
        ctx.text_path(ch)
        cx += ctx.text_extents(ch).x_advance + spacing
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if halo:
        for wd, a in ((ow * 5, 0.10), (ow * 3, 0.20)):
            ctx.set_source_rgba(*halo, a * alpha)
            ctx.set_line_width(wd)
            ctx.stroke_preserve()
    ctx.set_source_rgba(*ocol, alpha)
    ctx.set_line_width(ow)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill()
    ctx.restore()
    return w


def tag(ctx, gctx, p, K, txt, col, alpha=1.0, glow=0.0):
    if alpha <= 0.01:
        return
    size = clamp(30 * K, 30, 60)
    hx, hy = p["head"]
    y = hy - stick.HEAD_R - 0.35 * size
    outline_text(ctx, txt, hx, y, size, col, ow=max(4, size * 0.14), alpha=alpha,
                 halo=RED if glow > 0 else None)
    if glow > 0:
        gctx.set_source_rgba(*RED, 0.8 * glow * alpha)
        draw_text(gctx, txt, hx, y, size, (*RED, 0.8 * glow * alpha), align="center")


# ---------------- avalanche ----------------
def _soft_max(a, b, k=0.03):
    return 0.5 * (a + b + math.sqrt((a - b) ** 2 + k * k))


def front_s(t):
    if t < 3.75:
        return CRACK_S
    u = t - 3.75
    return _soft_max(CRACK_S - (0.045 * u + 0.04 * u * u), 0.06)


def tail_s(t):
    if t < 4.15:
        return CRACK_S
    u = t - 4.15
    return _soft_max(CRACK_S - (0.04 * u + 0.022 * u * u), 0.27)


AV_ON = 3.75
RNG = np.random.default_rng(11)
NCH = 300
CH_U = RNG.uniform(0, 1, NCH) ** 0.8
CH_LAT = RNG.uniform(-8.5, 8.5, NCH)
CH_R = RNG.uniform(0.18, 0.75, NCH)
CH_SP = RNG.uniform(-9, 9, NCH)
CH_B = RNG.uniform(0.62, 1.0, NCH)
CH_PH = RNG.uniform(0, 6.28, NCH)


def flow_motion(t):
    """0..1: quanto a neve ainda se mexe (para parar os blocos quando a avalanche assenta)."""
    return 1 - ramp(t, 6.9, 7.8)


def surf_y(lat, s):
    p = path_pt(s)
    return float(h_mesh(np.array([lat]), np.array([p[2]]))[0]) if abs(lat) > 1.5 else p[1]


def flow_sheet(cam, t, dim):
    """Lençol de neve em movimento / depositado (malha low-poly sem culling)."""
    if t < AV_ON:
        return
    f, tl = front_s(t), tail_s(t)
    if tl - f < 0.004:
        return
    ns, nl = 16, 7
    ss = np.linspace(f, tl, ns)
    lats = np.linspace(-8.8, 8.8, nl)
    V = []
    mv = flow_motion(t)
    for i, s in enumerate(ss):
        z = -R0 * (1 - s)
        for j, lat in enumerate(lats):
            edge = 1 - abs(lat) / 9.2
            front_k = clamp((s - f) / 0.02)
            thick = (0.35 + 0.9 * edge) * front_k * (0.6 + 0.4 * clamp((tl - s) / 0.03))
            bump = 0.35 * math.sin(i * 1.7 + j * 2.3 + t * 7 * mv) + 0.25 * math.sin(i * 0.9 - j * 1.3 + t * 5 * mv)
            y = float(h_mesh(np.array([lat]), np.array([z]))[0]) if abs(lat) > 1.5 else hpath(-z)
            V.append([lat, y + thick + bump * edge * front_k, z])
    V = np.array(V)
    T = []
    for i in range(ns - 1):
        for j in range(nl - 1):
            a, b, c, d = i * nl + j, i * nl + j + 1, (i + 1) * nl + j, (i + 1) * nl + j + 1
            T += [[a, c, b], [b, c, d]] if (i + j) % 2 else [[a, c, d], [a, d, b]]
    T = lp.orient_up(V, np.array(T))
    N = lp.normals(V, T)
    Cc = lp.shade(N, (0.86, 0.9, 1.0), MOON, jitter=0.07, seed=int(t * 7) if mv > 0.01 else 4)
    lp.draw_tris(cam.ctx, cam, V, T, Cc, N, fog=FOG, fog_d=900, dim=dim, cull=True)


def chunk_sprites(cam, t, dim, sprites):
    if t < AV_ON:
        return
    f, tl = front_s(t), tail_s(t)
    mv = flow_motion(t)
    tm = min(t, 7.8)
    for i in range(NCH):
        s = lerp(f, tl, CH_U[i])
        s += 0.006 * math.sin(CH_PH[i] + tm * 3)
        lat = CH_LAT[i] * (0.4 + 0.6 * clamp((tl - f) / 0.12))
        r = CH_R[i] * (0.7 + 0.6 * clamp((s - f) / 0.05 + 0.3)) * (1 if CH_U[i] < 0.9 else 0.6)
        hop = abs(math.sin(CH_PH[i] + tm * 6)) * 0.6 * mv
        r *= 1 - 0.55 * (1 - mv)
        y = surf_y(lat, s) + r * 0.6 + 0.6 * mv + 0.35 + hop
        P = np.array([lat, y, -R0 * (1 - s)])
        p = cam.pt(P)
        if p is None or p[2] < 2.5:
            continue
        rad = min(cam.f * r / p[2], 70)
        if rad < 0.8 or p[0] < -60 or p[0] > W + 60 or p[1] < -60 or p[1] > H + 60:
            continue
        ang = CH_PH[i] + CH_SP[i] * tm
        b = CH_B[i] * dim
        sprites.append((p[2], _chunk_draw(p[0], p[1], rad, ang, b, i)))


def _chunk_draw(x, y, rad, ang, b, i):
    def f(ctx, gctx):
        n = 5
        ctx.move_to(x + rad * math.cos(ang), y + rad * math.sin(ang))
        for j in range(1, n):
            k = 0.7 + 0.5 * ((i * 7 + j * 13) % 10) / 10
            a = ang + 2 * math.pi * j / n
            ctx.line_to(x + rad * k * math.cos(a), y + rad * k * math.sin(a))
        ctx.close_path()
        ctx.set_source_rgb(0.80 * b, 0.86 * b, 0.98 * b)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.35 * b, 0.42 * b, 0.62 * b, 0.6)
        ctx.set_line_width(max(0.6, rad * 0.12))
        ctx.stroke()
    return f


NPUFF = 70
PF_U = RNG.uniform(0, 1, NPUFF)
PF_LAT = RNG.uniform(-10, 10, NPUFF)
PF_R = RNG.uniform(2, 6, NPUFF)


def powder(ctx, cam, t, dim):
    """Nuvem de pó de neve à frente da avalanche (gradientes radiais)."""
    if t < 3.1 or t > 9.5:
        return
    f, tl = front_s(t), tail_s(t)
    fade = 1 - ramp(t, 6.2, 8.0)
    # pó na racha
    if t < 5.0:
        for i in range(18):
            lat = -9 + 18 * i / 17
            P = path_pt(CRACK_S, lat=lat, up=0.5 + 2.5 * ramp(t, 3.2, 4.5) * (0.5 + 0.5 * math.sin(i * 3.1)))
            P[1] = surf_y(lat, CRACK_S) + P[1] - path_pt(CRACK_S)[1]
            p = cam.pt(P)
            if p is None:
                continue
            rr = cam.f * (1.0 + 2.5 * ramp(t, 3.1, 4.6)) / p[2]
            a = 0.35 * window_(t, 3.1, 5.0, 0.4) * dim
            _puff(ctx, p[0], p[1], rr, a)
    if t < AV_ON:
        return
    for i in range(NPUFF):
        s = f + (tl - f) * PF_U[i] * 0.6 + 0.005
        grow = 1 + 1.6 * PF_U[i] + ramp(t, 3.8, 7.5) * 1.5
        lat = PF_LAT[i]
        P = np.array([lat, surf_y(lat, s) + 1.5 + PF_R[i] * 0.5 * grow, -R0 * (1 - s)])
        p = cam.pt(P)
        if p is None or p[2] < 1:
            continue
        rr = cam.f * PF_R[i] * grow * 0.7 / p[2]
        _puff(ctx, p[0], p[1], rr, 0.08 * fade * dim * (1 - 0.5 * PF_U[i]))


def _puff(ctx, x, y, r, a):
    if a <= 0.005 or r < 1:
        return
    rg = cairo.RadialGradient(x, y, 0, x, y, r)
    rg.add_color_stop_rgba(0, 0.86, 0.9, 1.0, a)
    rg.add_color_stop_rgba(0.55, 0.80, 0.86, 0.98, a * 0.55)
    rg.add_color_stop_rgba(1, 0.75, 0.8, 0.95, 0)
    ctx.set_source(rg)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def crack(ctx, cam, t, dim):
    if t < 3.0 or t > 4.6:
        return
    op = ramp(t, 3.0, 3.6)
    a = (1 - ramp(t, 4.1, 4.6))
    pts = []
    rnd = np.random.default_rng(2)
    n = 22
    for i in range(n + 1):
        lat = -9.5 + 19 * i / n
        if abs(lat - 0) / 9.5 > op * 1.05:
            pts.append(None)
            continue
        ds = 0.004 * rnd.uniform(-1, 1)
        P = np.array([lat, surf_y(lat, CRACK_S + ds) + 0.05, -R0 * (1 - CRACK_S - ds)])
        pts.append(cam.pt(P))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for wd, col in ((9, (0.02, 0.03, 0.07)), (4, (0.0, 0.0, 0.02))):
        ctx.set_source_rgba(*col, a)
        ctx.set_line_width(wd * (0.5 + op))
        prev = None
        for p in pts:
            if p is not None and prev is not None:
                ctx.move_to(prev[0], prev[1])
                ctx.line_to(p[0], p[1])
            prev = p
        ctx.stroke()


# ---------------- obstáculos (depois do drop) ----------------
def obst_state(o, t):
    te, kind, mat, r = o
    sm = run_s_f(te)
    s = sm + OBST_SPEED * (te - t) * (1 + 0.5 * r)
    lat = -0.2 if kind != "dodge" else -0.6
    return s, lat


def obst_sprites(cam, t, sprites, dim):
    for idx, o in enumerate(OBST):
        te, kind, mat, r = o
        if t < te - 3.2 or t > te + 2.0:
            continue
        burst = kind == "punch" and t >= te + 0.04
        s, lat = obst_state(o, min(t, te + 0.04) if kind == "punch" else t)
        c = path_pt(s, lat=lat)
        c[1] = surf_y(lat, s) + r
        if not burst:
            dist = (OBST_SPEED * (1 + 0.5 * r) * 130) * (t - te + 3.2)
            ang = dist / r
            Vl, Tl = lp.rock_mesh((0, 0, 0), r, seed=60 + idx, squash=(1, 1, 1) if mat == "snow" else (1, 0.85, 1),
                                  rough=0.12 if mat == "snow" else 0.3)
            V = Vl @ lp.rotm((1, 0, 0), -ang).T + c
            alb = (0.88, 0.92, 1.0) if mat == "snow" else (0.30, 0.29, 0.33)
            p = cam.pt(c)
            if p is None:
                continue
            N = lp.normals(V, Tl)
            Cc = lp.shade(N, alb, MOON, jitter=0.08, seed=idx)

            def f(ctx, gctx, V=V, Tl=Tl, Cc=Cc, N=N):
                lp.draw_tris(ctx, cam, V, Tl, Cc, N, fog=FOG, fog_d=900, dim=dim)
            sprites.append((p[2], f))
        else:
            u = t - te - 0.04
            rnd = np.random.default_rng(100 + idx)
            n = 14
            for j in range(n):
                v = rnd.normal(0, 1, 3) * np.array([3.0, 2.5, 2.0]) + np.array([0, 4.0, -1.0])
                P = c + v * u + np.array([0, -4.9 * u * u, 0])
                P[1] = max(P[1], surf_y(P[0], s) + 0.1)
                rr = r * rnd.uniform(0.15, 0.35)
                p = cam.pt(P)
                if p is None:
                    continue
                rad = cam.f * rr / p[2]
                b = (1.0 if mat == "snow" else 0.4) * dim
                sprites.append((p[2], _chunk_draw(p[0], p[1], rad, j + u * 8, b, j)))


def obst_fx(ctx, gctx, cam, t):
    """Faíscas vermelhas e anel no soco."""
    for idx, o in enumerate(OBST):
        te, kind, mat, r = o
        if kind != "punch" or not (te <= t < te + 0.7):
            continue
        u = t - te
        s, lat = obst_state(o, te)
        c = path_pt(s, lat=lat)
        c[1] = surf_y(lat, s) + r
        p = cam.pt(c)
        if p is None:
            continue
        sc = cam.f / p[2]
        rnd = np.random.default_rng(300 + idx)
        a = 1 - u / 0.7
        for j in range(26):
            ang = rnd.uniform(0, 2 * math.pi)
            sp = rnd.uniform(3, 9) * sc
            d0, d1 = sp * u * 0.6, sp * (u * 0.6 + 0.06)
            x0, y0 = p[0] + math.cos(ang) * d0, p[1] + math.sin(ang) * d0 + 2 * sc * u * u
            x1, y1 = p[0] + math.cos(ang) * d1, p[1] + math.sin(ang) * d1 + 2 * sc * u * u
            for g, wd in ((ctx, 3), (gctx, 7)):
                g.set_source_rgba(1.0, 0.35 + 0.4 * (j % 2), 0.25, a)
                g.set_line_width(wd)
                g.move_to(x0, y0)
                g.line_to(x1, y1)
                g.stroke()
        rr = sc * r * (1 + 4 * u)
        gctx.set_source_rgba(*RED, 0.9 * a)
        gctx.set_line_width(10 * a + 2)
        gctx.arc(p[0], p[1], rr, 0, 2 * math.pi)
        gctx.stroke()
        ctx.set_source_rgba(1, 0.85, 0.8, 0.8 * a * a)
        ctx.set_line_width(4)
        ctx.arc(p[0], p[1], rr, 0, 2 * math.pi)
        ctx.stroke()


# ---------------- o YOU ----------------
def you_lat(t):
    v = 0.0
    for te, kind, mat, r in OBST:
        if kind == "dodge":
            v += 1.6 * (ramp(t, te - 0.45, te - 0.15) - ramp(t, te + 0.25, te + 0.6))
    return v


def you_hop(t):
    v = 0.0
    for te, kind, mat, r in OBST:
        if kind == "jump":
            u = (t - (te - 0.32)) / 0.62
            if 0 <= u <= 1:
                v += (2 * r + 0.5) * 4 * u * (1 - u)
    v += 0.9 * max(0, 1 - abs(t - 15.12) / 0.2) if t >= 15.0 else 0
    return v


def punch_amt(t):
    best = (0.0, None)
    for idx, o in enumerate(OBST):
        te, kind, mat, r = o
        if kind == "punch":
            a = ramp(t, te - 0.18, te - 0.02) * (1 - ramp(t, te + 0.12, te + 0.35))
            if a > best[0]:
                best = (a, o)
    return best


def you_draw(cam, t, sprites):
    if 7.65 <= t < 15.0:
        return
    s = you_s(t)
    foot = path_pt(s, lat=you_lat(t) if t >= 15 else 0.0)
    foot[1] = surf_y(foot[0], s) if abs(foot[0]) > 1.5 else foot[1]
    if 5.75 <= t < 7.65:
        # arrastado a rebolar
        cen = foot + (0, 0.7 + 0.3 * math.sin(t * 9), 0)
        p = cam.pt(cen)
        if p is None:
            return
        K = cam.f * 1.8 / p[2] / BASE_PX
        alpha = 1 - ramp(t, 7.1, 7.6)
        w = (t - 5.75)

        def f(ctx, gctx):
            pose = flail_pose(p[0], p[1], K, t * 14)
            pose = rotate_pose(pose, (p[0], p[1]), -w * 8.5 - w * w * 1.5)
            draw_fig(ctx, gctx, pose, WHITE, K, alpha)
            tag(ctx, gctx, {"head": (p[0], p[1] - 70 * K)}, K, "YOU", WHITE, alpha)
        sprites.append((p[2], f))
        return
    foot = foot + (0, you_hop(t), 0) if t >= 15 else foot
    fr = fig_frame(cam, foot, s)
    if fr is None:
        return

    def f(ctx, gctx):
        K = fr["k"]
        stick.set_scale(K)
        if t < 5.2:
            pose = climb_pose(fr, 2 * math.pi * 0.85 * t + 1.3)
        elif t < 5.75:
            u = ramp(t, 5.2, 5.45)
            base = climb_pose(fr, 2 * math.pi * 0.85 * 5.2 + 1.3)
            stick.set_scale(K)
            look = stick.stand_pose(lambda x: fr["y"], fr["x"], arms="up", t=t * 3)
            look = shear_legs(look, fr["slope"])
            pose = stick.blend(base, look, u)
        elif t < SUMMIT_T:
            if t < 15.45:
                stick.set_scale(K)
                sq = 1 - ramp(t, 15.0, 15.3)
                pose = stick.stand_pose(lambda x: fr["y"], fr["x"], arms="up", t=t * 4)
                pose = stick.offset(pose, 0, 18 * K * sq)
                pose = stick.blend(pose, stick.run_pose(fr["y"], fr["x"], 0, lean=28), ramp(t, 15.3, 15.45))
            else:
                ph = 2 * math.pi * 2.3 * t
                air = you_hop(t) > 0.15
                pose = stick.run_pose(fr["y"], fr["x"], ph, lean=30 if not air else 18, lift=28)
                if air:
                    pose = stick.blend(pose, tuck(fr), 0.6)
            pose = shear_legs(pose, fr["slope"])
            a, o = punch_amt(t)
            if o is not None and a > 0:
                so, lat = obst_state(o, min(t, o[0]))
                c = path_pt(so, lat=lat)
                c[1] = surf_y(lat, so) + o[3]
                pc = cam.pt(c)
                if pc is not None:
                    pose = stick.reach_arm(pose, (pc[0], pc[1]), "R", a)
                    pose["neck"] = (pose["neck"][0] + 6 * K * a, pose["neck"][1])
        else:
            stick.set_scale(K)
            pose = stick.stand_pose(lambda x: fr["y"], fr["x"], arms="up", t=t)
            pose = stick.arms_up(pose, t * 1.5, spread=1.1 + 0.15 * pulse(t))
            pose = shear_legs(pose, fr["slope"] * 0.3)
        if fr["flip"]:
            pose = stick.mirror(pose, fr["x"])
        aura = 0.0
        if t >= 15.0:
            aura = 0.75 + 0.6 * pulse(t) + 1.2 * math.exp(-(t - 15) / 0.3)
        draw_fig(ctx, gctx, pose, WHITE, K, 1.0, aura)
        if t < 15.0:
            tag(ctx, gctx, pose, K, "YOU", WHITE, ramp(K, 0.35, 0.6))
        else:
            tag(ctx, gctx, pose, K, "ANGER", RED, 1.0, glow=0.6 + 0.6 * pulse(t))
        embers(ctx, gctx, cam, t, foot)
    sprites.append((fr["z"], f))


def tuck(fr):
    K = fr["k"]
    xh, gy = fr["x"], fr["y"]
    hip = (xh, gy - 52 * K)
    neck = (xh + 14 * K, hip[1] - 36 * K)
    head = (neck[0] + 6 * K, neck[1] - 15 * K)
    return {"hip": hip, "neck": neck, "head": head, "kneeL": (xh + 22 * K, hip[1] - 4 * K),
            "footL": (xh + 6 * K, hip[1] + 18 * K), "kneeR": (xh + 16 * K, hip[1] + 8 * K),
            "footR": (xh - 8 * K, hip[1] + 24 * K), "elbL": (neck[0] - 14 * K, neck[1] + 8 * K),
            "handL": (neck[0] - 26 * K, neck[1] - 6 * K), "elbR": (neck[0] + 18 * K, neck[1] + 4 * K),
            "handR": (neck[0] + 30 * K, neck[1] - 10 * K)}


def embers(ctx, gctx, cam, t, foot):
    if t < DROP:
        return
    bi = SYNC.beat_index(REAL[0])
    for b in range(max(0, bi - 2), bi + 1):
        if b >= len(SYNC.beats):
            continue
        tb = SYNC.beats[b]
        if tb < DROP:
            continue
        u = REAL[0] - tb
        if u > 0.8:
            continue
        rnd = np.random.default_rng(int(b) * 7 + 1)
        for j in range(9):
            v = rnd.normal(0, 1, 3) * np.array([1.2, 0.8, 1.2]) + np.array([0, 2.2, -1.0])
            P = foot + np.array([0, 1.0, 0]) + v * u
            p = cam.pt(P)
            if p is None:
                continue
            a = (1 - u / 0.8) ** 1.5
            rr = max(1.5, cam.f * 0.05 / p[2])
            for g in (ctx, gctx):
                g.set_source_rgba(1.0, 0.3 + 0.3 * (j % 3) / 2, 0.2, a)
                g.arc(p[0], p[1], rr, 0, 2 * math.pi)
                g.fill()


# ---------------- os cinzentos ----------------
def grey_draw(cam, t, i, sprites):
    s = grey_s(i, t)
    if s < 0.02:
        return
    slide = t >= SLIDE_T + i * 0.12
    alpha = 1 - ramp(t, SLIDE_T + 1.9, SLIDE_T + 2.6) if slide else 1.0
    if alpha <= 0:
        return
    foot = path_pt(s, lat=0.0)
    rock_pt = path_pt(GREY_S[i] + 0.022, lat=-0.5, up=0.45)
    if slide:
        u = t - SLIDE_T - i * 0.12
        cen = foot + (0, 0.6 + 0.2 * abs(math.sin(u * 7)), 0)
        p = cam.pt(cen)
        if p is None:
            return
        K = cam.f * 1.8 / p[2] / BASE_PX

        def f(ctx, gctx):
            pose = flail_pose(p[0], p[1], K, u * 12 + i)
            pose = rotate_pose(pose, (p[0], p[1]), -u * 5.5 - 1.2 * ramp(u, 0, 0.25))
            draw_fig(ctx, gctx, pose, GREY, K, alpha)
        sprites.append((p[2], f))
        return
    fr = fig_frame(cam, foot, s)
    if fr is None:
        return

    def f(ctx, gctx):
        K = fr["k"]
        ph = 2 * math.pi * 0.85 * t + i * 1.9
        if t < 4.55 + 0.1 * i:
            pose = climb_pose(fr, ph)
        else:
            pr = cam.pt(rock_pt)
            hold = (pr[0], pr[1]) if pr is not None else None
            shake = (0.0 if not (5.0 < t < 7.8) else 2.0 * fr["k"] * math.sin(t * 40 + i))
            pose = climb_pose(fr, 2 * math.pi * 0.85 * (4.55 + 0.1 * i) + i * 1.9, crouch=1.0, hands=hold)
            pose = stick.offset(pose, shake, 0)
            if t < 4.85 + 0.1 * i:
                pose = stick.blend(climb_pose(fr, ph), pose, ramp(t, 4.55 + 0.1 * i, 4.85 + 0.1 * i))
            if t > SLIDE_T - 0.6:      # olham para o YOU que passa
                pose["head"] = (pose["head"][0] - 3 * K, pose["head"][1] - 2 * K)
        if fr["flip"]:
            pose = stick.mirror(pose, fr["x"])
        draw_fig(ctx, gctx, pose, GREY, K)
    sprites.append((fr["z"], f))


def mini_slide(cam, t, dim, sprites):
    """Pequeno deslize de neve à frente dos cinzentos quando ele passa (karma cómico)."""
    if not (SLIDE_T - 0.15 <= t < SLIDE_T + 3.0):
        return
    u = t - SLIDE_T + 0.15
    s0 = GREY_S[0] + 0.035
    rnd = np.random.default_rng(77)
    for j in range(70):
        lat = rnd.uniform(-2.5, 2.5)
        du = rnd.uniform(0, 0.03)
        s = s0 - du - 0.03 * u - 0.035 * u * u
        P = np.array([lat, surf_y(lat, s) + 0.35 + 0.3 * abs(math.sin(j + u * 7)), -R0 * (1 - s)])
        p = cam.pt(P)
        if p is None:
            continue
        rad = cam.f * rnd.uniform(0.12, 0.35) / p[2]
        a = 1 - ramp(u, 2.2, 3.0)
        if a <= 0:
            continue
        sprites.append((p[2], _chunk_draw(p[0], p[1], rad, j + u * 6, rnd.uniform(0.7, 1.0) * dim * a + 0.0, j)))
    # pozinho
    for j in range(8):
        s = s0 - 0.03 * u - 0.035 * u * u - 0.01 * j / 8
        P = path_pt(s, up=0.8 + 0.4 * (j % 3))
        p = cam.pt(P)
        if p is not None:
            _puff(cam.ctx, p[0], p[1], cam.f * (1.2 + u) / p[2], 0.18 * (1 - ramp(u, 1.5, 3.0)) * dim)


# ---------------- soterrado / explosão ----------------
BREATHS = [8.75, 10.05, 11.35, 12.7]


def buried_fx(ctx, gctx, cam, t, dim):
    if not (7.6 <= t < 15.0):
        return
    hole = B + (0.25, 0.55, 0.1)
    p = cam.pt(hole)
    if p is None:
        return
    sc = cam.f / p[2]
    # buraquinho escuro na neve
    ctx.set_source_rgba(0.01, 0.01, 0.03, 0.85)
    ctx.save()
    ctx.translate(p[0], p[1])
    ctx.scale(1, 0.45)
    ctx.arc(0, 0, 0.12 * sc, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()
    for tb in BREATHS:
        u = (t - tb) / 1.3
        if 0 <= u <= 1:
            for j in range(3):
                uu = u - j * 0.08
                if uu < 0:
                    continue
                x = p[0] + (0.15 * math.sin(uu * 4 + j)) * sc
                y = p[1] - (0.1 + 0.9 * uu) * sc
                _puff(ctx, x, y, (0.12 + 0.35 * uu) * sc, 0.55 * (1 - uu) ** 1.3 * math.sin(math.pi * min(1, uu * 4)))
    # etiqueta YOU a apagar-se
    a = 1 - 0.88 * ramp(t, 8.4, 13.4)
    if t > 12.6:
        a *= 0.7 + 0.3 * math.sin(t * 23)
    K = sc * 1.8 / BASE_PX
    tag(ctx, gctx, {"head": (p[0], p[1] - 0.6 * sc)}, max(K, 1.2), "YOU", WHITE, a * (1 - ramp(t, 14.7, 14.98)))
    # brilho vermelho a pulsar debaixo da neve
    if t >= 13.5:
        g = ramp(t, 13.5, 14.95)
        pl = SYNC.pulse(t, 0.18)
        k = g * (0.35 + 0.65 * pl) + 0.6 * ramp(t, 14.6, 14.98)
        rg = cairo.RadialGradient(p[0], p[1], 0, p[0], p[1], (0.6 + 1.0 * g) * sc)
        rg.add_color_stop_rgba(0, *RED, 0.85 * k)
        rg.add_color_stop_rgba(1, *RED, 0)
        for c in (ctx, gctx):
            c.set_source(rg)
            c.paint()
        rnd = np.random.default_rng(31)
        for j in range(9):
            ang = rnd.uniform(0, 2 * math.pi)
            L = (0.4 + 1.6 * g) * sc * rnd.uniform(0.6, 1.2)
            x, y = p[0], p[1] + 0.08 * sc
            for c, wd in ((ctx, 2.5), (gctx, 7)):
                c.set_source_rgba(1.0, 0.25, 0.2, min(1, k * 1.2))
                c.set_line_width(wd)
                c.move_to(x, y)
                xx, yy = x, y
                for q in range(4):
                    a2 = ang + 0.5 * math.sin(j * 3 + q * 2)
                    xx += math.cos(a2) * L / 4
                    yy += math.sin(a2) * L / 4 * 0.45
                    c.line_to(xx, yy)
                c.stroke()


def explosion_fx(ctx, gctx, cam, t, sprites, dim):
    if not (DROP <= t < DROP + 2.6):
        return
    u = t - DROP
    rnd = np.random.default_rng(55)
    for j in range(90):
        v = rnd.normal(0, 1, 3) * np.array([4.5, 3.0, 4.5]) + np.array([0, 7.5, 0])
        P = B + (0, 0.6, 0) + v * u + np.array([0, -9.8 * u * u * 0.5, 0])
        if P[1] < surf_y(P[0], BURY_S) - 0.5:
            continue
        p = cam.pt(P)
        if p is None or p[2] < 0.4:
            continue
        rad = cam.f * rnd.uniform(0.08, 0.32) / p[2]
        b = 0.9 * (1 - ramp(u, 1.8, 2.6)) + 0.05
        sprites.append((p[2], _chunk_draw(p[0], p[1], rad, j + u * 9, b, j)))
    p = cam.pt(B + (0, 0.1, 0))
    if p is not None:
        # anel de choque no chão (elipse em perspetiva)
        R = 9 * (1 - math.exp(-u * 3.5))
        a = 1 - ramp(u, 0.2, 1.2)
        if a > 0:
            pts = [cam.pt(B + (R * math.cos(q), 0.15, R * math.sin(q))) for q in np.linspace(0, 2 * math.pi, 48)]
            for c, wd, col in ((gctx, 16, RED), (ctx, 4, (1.0, 0.75, 0.7))):
                c.set_source_rgba(*col, a)
                c.set_line_width(wd)
                first = True
                for q in pts:
                    if q is None:
                        first = True
                        continue
                    (c.move_to if first else c.line_to)(q[0], q[1])
                    first = False
                c.stroke()
        # riscos radiais
        a = 1 - ramp(u, 0.05, 0.6)
        if a > 0:
            for j in range(28):
                ang = 2 * math.pi * j / 28 + 0.3 * math.sin(j * 7)
                r0 = 120 + 900 * u
                r1 = r0 + 260
                for c, wd in ((gctx, 9), (ctx, 3)):
                    c.set_source_rgba(1.0, 0.3, 0.25, a * 0.8)
                    c.set_line_width(wd)
                    c.move_to(p[0] + math.cos(ang) * r0, p[1] + math.sin(ang) * r0)
                    c.line_to(p[0] + math.cos(ang) * r1, p[1] + math.sin(ang) * r1)
                    c.stroke()


# ---------------- rasto vermelho ----------------
def trail(ctx, gctx, cam, t):
    if t < DROP + 0.3:
        return
    s1 = you_s(min(t, SUMMIT_T))
    ss = np.arange(BURY_S + 0.003, s1, 0.0025)
    if len(ss) < 2:
        return
    pts = []
    for s in ss:
        tt = None
        P = path_pt(s, up=0.12)
        pts.append(cam.pt(P))
    pl = pulse(t)
    final = ramp(t, 31.0, 33.0)
    for c, wd, col, a in ((gctx, 12 + 10 * final, RED, 0.75 + 0.4 * pl),
                          (ctx, 5 + 3 * final, (1.0, 0.25, 0.2), 0.9),
                          (ctx, 1.8 + final, (1.0, 0.75, 0.7), 0.8)):
        c.set_source_rgba(*col, min(1, a))
        c.set_line_width(wd)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        first = True
        for q in pts:
            if q is None:
                first = True
                continue
            (c.move_to if first else c.line_to)(q[0], q[1])
            first = False
        c.stroke()


# ---------------- frame ----------------
SCENE = None
STARS = lp.Stars(520, 7)
FOG = (0.07, 0.09, 0.18)


def big_text(ctx, t):
    if not (DROP <= t < DROP + 1.75):
        return
    u = t - DROP
    a = 1 - ramp(t, DROP + 1.5, DROP + 1.72)
    sc = 1.35 - 0.35 * smooth(u / 0.13) + 0.05 * ramp(t, DROP + 1.4, DROP + 1.72)
    jx = 10 * math.sin(u * 70) * math.exp(-u / 0.18)
    cx, cy = 470, 420
    ctx.save()
    ctx.translate(cx + jx, cy)
    ctx.scale(sc, sc)
    outline_text(ctx, "I WILL NEVER", 0, -40, 118, WHITE, ow=12, alpha=a, halo=RED)
    outline_text(ctx, "GIVE UP.", 0, 130, 170, RED, ow=14, alpha=a, halo=RED, ocol=(0.05, 0.0, 0.0))
    ctx.restore()


def render(t_real):
    global SCENE
    REAL[0] = t_real
    t = warp(t_real)
    if SCENE is None:
        SCENE = build_scene()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    gctx = cairo.Context(glow)
    gctx.set_source_rgb(0, 0, 0)
    gctx.paint()
    cam = camera(t)
    cam.ctx = ctx
    sun = ramp(t, 27.5, 31.5)
    dim = 1 - 0.72 * window_(t, 7.7, 15.0, 0.6)
    top = tuple(lerp(a, b, sun) for a, b in zip((0.01, 0.015, 0.05), (0.06, 0.08, 0.22)))
    hor = tuple(lerp(a, b, sun) for a, b in zip((0.09, 0.12, 0.25), (0.42, 0.30, 0.38)))
    top = tuple(c * dim for c in top)
    hor = tuple(c * dim for c in hor)
    with cam.rolled(ctx, gctx):
        lp.sky(ctx, cam, top, hor, glow_dir=SUN, glow_col=(1.0, 0.55, 0.25), glow_k=sun, glow_r=1100)
        STARS.draw(ctx, cam, (1 - 0.8 * sun) * dim, t)
        lp.moon(ctx, cam, MOON_SKY, 52, (1 - 0.8 * sun) * (0.35 + 0.65 * dim), gctx)
        fog = tuple(lerp(a, b, sun) for a, b in zip(FOG, (0.36, 0.28, 0.36)))
        tint = tuple(lerp(1, b, sun) for b in (1.18, 1.0, 0.9))
        SCENE.draw(ctx, cam, fog=fog, fog_d=1100, dim=dim, tint=tint)
        flow_sheet(cam, t, dim)
        crack(ctx, cam, t, dim)
        trail(ctx, gctx, cam, t)
        sprites = []
        chunk_sprites(cam, t, dim, sprites)
        for i in range(3):
            grey_draw(cam, t, i, sprites)
        you_draw(cam, t, sprites)
        obst_sprites(cam, t, sprites, dim)
        mini_slide(cam, t, dim, sprites)
        explosion_fx(ctx, gctx, cam, t, sprites, dim)
        sprites.sort(key=lambda s: -s[0])
        for _, f in sprites:
            f(ctx, gctx)
        powder(ctx, cam, t, dim)
        buried_fx(ctx, gctx, cam, t, dim)
        obst_fx(ctx, gctx, cam, t)
    fx.add_glow_hq(surf, glow, gain=1.0 + 0.3 * pulse(t), seed=int(t * FPS))
    # flash do drop
    if DROP <= t < DROP + 0.45:
        u = t - DROP
        ctx.set_source_rgba(1.0, 0.55, 0.5, 0.6 * math.exp(-u / 0.1))
        ctx.paint()
    # zoom-murro ao ritmo depois do drop
    out = surf
    if t >= DROP:
        z = 1 + 0.022 * pulse(t, 0.12) + 0.05 * math.exp(-(t - DROP) / 0.25)
        out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        o = cairo.Context(out)
        o.translate(W / 2, H / 2)
        o.scale(z, z)
        o.translate(-W / 2, -H / 2)
        o.set_source_surface(surf, 0, 0)
        o.paint()
        ctx = o
    lp.vignette(ctx, 0.55 + 0.35 * window_(t, 7.7, 15.0, 0.6))
    outline_text(ctx, "@ThePsychArena", 60, 262, 30, (1, 1, 1), ow=4, align="left",
                 alpha=0.6 * (1 - window_(t, DROP, DROP + 1.75, 0.1)))
    big_text(ctx, t)
    fx.add_grain(out, 1.5, seed=int(t_real * FPS))
    return out


def render_segment(args):
    i0, i1, path = args
    ensure_font()
    w = cv_writer(path)
    for i in range(i0, i1):
        w.write(render(i / FPS))
    w.close()
    return path


def cv_writer(path):
    from stickman.lib.core import Writer
    return Writer(path, silent_audio=False, crf=18)


def contact_sheet(times, path):
    from PIL import Image
    ims = []
    for t in times:
        s = render(t)
        a = fx.surface_to_np(s)
        ims.append(Image.fromarray(a[:, :, :3]).resize((270, 480)))
    cols = 5 if len(ims) > 6 else len(ims)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 270 + (cols + 1) * 8, rows * 480 + (rows + 1) * 8 + rows * 28), (20, 20, 24))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for k, (im, t) in enumerate(zip(ims, times)):
        x = 8 + (k % cols) * 278
        y = 8 + (k // cols) * 516
        sheet.paste(im, (x, y + 28))
        d.text((x + 4, y + 6), f"{t:.1f} s", fill=(240, 240, 240))
    sheet.save(path)


def main():
    ensure_font()
    os.makedirs(OUT, exist_ok=True)
    if "--still" in sys.argv:
        ts = [float(a) for a in sys.argv[sys.argv.index("--still") + 1:]]
        contact_sheet(ts, os.path.join(OUT, NAME + "_still.png"))
        return
    n = int(DUR * FPS)
    procs = 4
    seg = [(k * n // procs, (k + 1) * n // procs, f"/tmp/claude-0/s/598744129114/scratchpad/{NAME}_{k}.mp4")
           for k in range(procs)]
    with Pool(procs) as pool:
        parts = pool.map(render_segment, seg)
    lst = "/tmp/claude-0/s/598744129114/scratchpad/concat.txt"
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    raw = "/tmp/claude-0/s/598744129114/scratchpad/raw.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    raw], check=True)
    final = os.path.join(OUT, NAME + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-f", "lavfi", "-i",
                    "anullsrc=r=48000:cl=stereo", "-shortest", "-c:v", "libx264", "-preset", "slow", "-crf", "23",
                    "-tune", "grain", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", "-movflags",
                    "+faststart", final], check=True)
    contact_sheet([0, 4, 7, 11, 15, 20, 24, 29, 34], os.path.join(OUT, NAME + "_frames.png"))
    if os.path.exists(MUSIC):
        off = SYNC.offset
        prev = os.path.join(OUT, NAME + "_preview_musica.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", final, "-ss", f"{max(0, off):.3f}", "-i", MUSIC,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        prev], check=True)
        print(f"música: começar aos {off:.2f} s (drop da música {SYNC.info['drop']:.2f} s)")
    print("ok", final)


if __name__ == "__main__":
    main()
