"""#020 escadas — TALENT (escada rolante) vs OBSESSION vs DISCIPLINE. v3: cena 3D a sério (lib2/r3d.py),
câmara e bonecos como na referência (`ref/escadas/`).

Enredo (sem drop, sem pulsação; só história):
- 0 s: todos ao pé das escadas e já em movimento. TALENT na escada rolante, encostado ao corrimão. OBSESSION a
  correr. DISCIPLINE a ritmo constante. "Easy." / "Faster. FASTER."
- ~3,5–7,4 s a OBSESSION abranda; ~7,4 s tropeça, cai de mãos e joelhos, vira-se e senta-se ("Can't... breathe.").
  A DISCIPLINE passa por ela sem parar e em silêncio.
- 12,5–13,75 s a escada rolante abranda e pára antes do topo. "...wait. Why'd it stop?" TALENT tenta subir, sem jeito.
- ~20 s a DISCIPLINE chega ao topo: a escada fica toda acesa e cai luz dourada de cima. "Wait... you WALKED?" e corte.

Uso: python3 videos/020_escadas.py [--sheet] [--frames 0,5.2,...] [--jobs 4] [--name ...] [--audio]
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

from lib2 import r3d, flights, labels  # noqa: E402
from lib2.r3d import v, H as SH, D as SD, basis, tread_y  # noqa: E402
from lib.fx import add_grain  # noqa: E402

W, H, FPS = 1080, 1920, 30
OUT = os.path.join(ROOT, "out")
TOP = 27

# três escadas lado a lado: rolante à esquerda, OBSESSION ao meio, DISCIPLINE à direita (mais perto da câmara)
ESC = r3d.Escalator(0.0, 1.0, TOP)
STAIRS_O = r3d.Flight(1.12, 2.22, TOP, TOP + 5)
STAIRS_D = r3d.Flight(2.24, 3.34, TOP, TOP + 5)
X_T, X_O, X_D = 0.66, 1.67, 2.79

COL = dict(T=labels.TEAL, O=labels.ORANGE_RED, D=labels.WHITE)
NAME = dict(T="TALENT", O="OBSESSION", D="DISCIPLINE")

LINES = []          # sem falas (decisão do dono, v4)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def env(t, t0, a, h, r):
    if t < t0 - a or t > t0 + h + r:
        return 0.0
    if t < t0:
        return ease((t - (t0 - a)) / a)
    if t < t0 + h:
        return 1.0
    return 1 - ease((t - t0 - h) / r)


def wobble(t, freq=3.0, damp=4.0):
    return 0.0 if t <= 0 else math.exp(-damp * t) * math.sin(2 * math.pi * freq * t)


def piecewise(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return keys[-1][1]


def stand(x, y, z, yaw=0.0, lean=0.0, head=0.0, spread=0.10, hip=0.86, cross=0.0):
    """Pose de pé (pés juntos no chão/degrau a y)."""
    f, r = basis(yaw)
    pel = v(x, y + hip, z) + f * 0.0
    fL = v(x, y + 0.07, z) - r * spread + f * (0.04 + cross)
    fR = v(x, y + 0.07, z) + r * spread - f * (0.02 + cross)
    nb = pel + v(0, r3d.TORSO, 0)
    hL = nb - v(0, 0.62, 0) - r * 0.22
    hR = nb - v(0, 0.62, 0) + r * 0.22
    return dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, footL=fL, footR=fR, handL=hL, handR=hR, head=head,
                fdirL=f, fdirR=f)


def arms(p, kind, k=1.0):
    """Muda os braços para uma pose: 'up' (espreguiçar), 'shrug', 'out' (equilíbrio), 'pocket'."""
    f, r = basis(p["yaw"])
    nb = np.asarray(p["pel"]) + v(0, r3d.TORSO, 0)
    q = dict(p)
    if kind == "up":
        hL, hR = nb + v(0, 0.62, 0) - r * 0.18 + f * 0.05, nb + v(0, 0.62, 0) + r * 0.18 + f * 0.05
    elif kind == "shrug":
        hL, hR = nb - v(0, 0.22, 0) - r * 0.48 + f * 0.25, nb - v(0, 0.22, 0) + r * 0.48 + f * 0.25
    elif kind == "out":
        hL, hR = nb - v(0, 0.10, 0) - r * 0.66 + f * 0.05, nb - v(0, 0.10, 0) + r * 0.66 + f * 0.05
    elif kind == "down":
        hL, hR = nb - v(0, 0.62, 0) - r * 0.20, nb - v(0, 0.62, 0) + r * 0.20
    else:
        return q
    q["handL"] = np.asarray(p["handL"]) + (hL - np.asarray(p["handL"])) * k
    q["handR"] = np.asarray(p["handR"]) + (hR - np.asarray(p["handR"])) * k
    return q


# ================================================================ DISCIPLINE (passo constante)
V_D = 1.45
S_D0 = -0.6
TD0 = 19.4
SD0 = S_D0 + V_D * TD0
SD_END = 28.4
TDD = (SD_END - SD0) * 2 / V_D
T_TOP = (TOP - S_D0) / V_D


def s_D(t):
    if t < TD0:
        return S_D0 + V_D * t
    u = min(t - TD0, TDD)
    return SD0 + V_D * u - V_D / TDD * u * u / 2


def pose_D(t):
    s = s_D(t)
    p = r3d.walk(s, X_D, TOP, lean=0.10, arm=0.20)
    k = ease((t - (TD0 + TDD - 0.2)) / 0.5)
    if k > 0:
        z = np.asarray(p["pel"])[2]
        st = stand(X_D, (TOP + 1) * SH, z, head=-0.35)
        p = r3d.blend(p, st, k)
    return p


# ================================================================ OBSESSION (corre, tropeça nas últimas escadas,
# magoa-se e sobe de gatas até ao topo — não desiste)
V_O = 1.68
S_O0 = -0.9
N_TRIP = 23                                  # tropeça aqui (nas últimas escadas)
T_O2 = (N_TRIP - S_O0) / V_O                 # instante do tropeção
T_HURT = T_O2 + 0.55                         # já no chão, de gatas
T_CRAWL = T_HURT + 1.15                      # recomeça a subir de gatas
S_CRAWL0 = N_TRIP - 0.4
V_CRAWL = 0.95
S_CRAWL_END = TOP + 1.3                      # já no patamar
T_ARRIVE = T_CRAWL + (S_CRAWL_END - S_CRAWL0) / V_CRAWL
DUR = round(T_ARRIVE + 0.45, 2)              # corte seco logo a seguir à chegada


def s_O(t):
    if t < T_O2:
        return S_O0 + V_O * t
    if t < T_CRAWL:
        return N_TRIP + 0.3 * ease((t - T_O2) / 0.5)
    return min(S_CRAWL0 + V_CRAWL * (t - T_CRAWL), S_CRAWL_END) + 0.0


def crawl_s(t):
    """Progresso a gatinhar com esforço (avança aos empurrões)."""
    u = t - T_CRAWL
    base = S_CRAWL0 + V_CRAWL * u - 0.06 * math.sin(2 * math.pi * 0.8 * u)
    return min(base, S_CRAWL_END)


def pose_O(t):
    x = X_O
    if t < T_O2:
        s = S_O0 + V_O * t
        p = r3d.walk(s, x, TOP, lean=0.14, arm=0.26, run=0.85)
        p["head"] -= 0.05
        return p
    c0 = r3d.crawl(S_CRAWL0, x, TOP)
    if t < T_HURT:
        # tropeça: o pé prende no nariz do degrau e cai para a frente, mãos à frente
        p0 = r3d.walk(S_O0 + V_O * T_O2, x, TOP, lean=0.3, arm=0.3, run=0.6)
        k = (t - T_O2) / (T_HURT - T_O2)
        trip = dict(p0)
        trip["lean"] = 1.1
        trip["handL"] = c0["handL"] + v(0, 0.25, 0.1)
        trip["handR"] = c0["handR"] + v(0, 0.25, 0.1)
        mid = r3d.blend(p0, trip, ease(k * 1.7))
        return r3d.blend(mid, c0, ease((k - 0.35) / 0.65))
    if t < T_CRAWL:
        # magoou-se: senta-se no degrau a agarrar o joelho com as duas mãos, cabeça em baixo, a arfar
        n = N_TRIP
        hurt = dict(pel=v(x, tread_y(n + 1, TOP) + 0.12, (n + 1.35) * SD), yaw=0.0, lean=0.35, roll=0.0,
                    footR=v(x + 0.10, tread_y(n + 2, TOP) + 0.07, (n + 2.45) * SD),
                    footL=v(x - 0.10, tread_y(n, TOP) + 0.07, (n + 0.55) * SD),
                    fdirL=v(0, 0, 1), fdirR=v(0, 0, 1), head=0.6, knee_tL=None, knee_tR=None)
        J = r3d.solve(dict(hurt, handL=hurt["pel"], handR=hurt["pel"]))
        hurt["handR"] = J["kneeR"] + v(0.05, 0.03, -0.02)
        hurt["handL"] = J["kneeR"] + v(-0.07, 0.05, -0.04)
        pant = math.sin(2 * math.pi * 1.8 * t)
        hurt["head"] += 0.08 * pant
        hurt["pel"] = hurt["pel"] + v(0, 0.01 * pant, 0)
        k_in = ease((t - T_HURT) / 0.35)
        k_out = ease((t - (T_CRAWL - 0.35)) / 0.35)
        return r3d.blend(r3d.blend(c0, hurt, k_in), c0, k_out)
    s = crawl_s(t)
    p = r3d.crawl(s, x, TOP)
    # esforço: cabeça a levantar e a baixar, coxeia (perna magoada arrasta)
    p["head"] += 0.25 * math.sin(2 * math.pi * 0.8 * (t - T_CRAWL))
    p["footR"] = np.asarray(p["footR"]) + v(0, -0.02, -0.05)
    k_end = ease((t - (T_ARRIVE - 0.35)) / 0.45)
    if k_end > 0:
        # chega ao patamar: endireita o tronco de joelhos e levanta a cabeça
        up = dict(p)
        up["lean"] = 0.25
        up["head"] = -0.45
        up["pel"] = np.asarray(p["pel"]) + v(0, 0.12, 0.05)
        up["handL"] = np.asarray(p["handL"]) + v(0, 0.05, -0.15)
        up["handR"] = np.asarray(p["handR"]) + v(0, 0.05, -0.15)
        p = r3d.blend(p, up, k_end)
    return p


def blood_k(t):
    return ease((t - (T_O2 + 0.4)) / 0.6)


# ================================================================ TALENT (escada rolante; quando pára, dá meia
# volta e senta-se nos degraus com as mãos na cabeça)
T_E1, T_E2 = 11.6, 12.85
Q_T0 = 1.0
Q_STOP = 22
V_E = (Q_STOP - Q_T0) / (T_E1 + (T_E2 - T_E1) / 2)
T_TURN0, T_TURN1 = 13.2, 14.0
T_SIT0, T_SIT1 = 14.0, 14.7


def esc_off(t):
    if t < T_E1:
        return V_E * t
    u = min(t - T_E1, T_E2 - T_E1)
    L = T_E2 - T_E1
    return V_E * T_E1 + V_E * u - V_E / L * u * u / 2


def esc_speed(t):
    if t < T_E1:
        return V_E
    return V_E * max(0.0, 1 - (t - T_E1) / (T_E2 - T_E1))


def pose_T(t):
    q = Q_T0 + esc_off(t)
    y = ESC.y(q)
    z = (q + 0.45) * SD
    idle = math.sin(2 * math.pi * 0.35 * t)
    ride = stand(X_T, y, z, yaw=0.35, lean=-0.06 + 0.015 * idle, head=0.05, spread=0.07, cross=0.06)
    ride["pel"] = ride["pel"] + v(0.04, 0.0, 0.0)
    f, r = basis(0.35)
    ride["handL"] = np.asarray(ride["pel"]) + v(-0.02, 0.02, 0) - r * 0.13 - f * 0.05   # mão no bolso
    rail = ESC.rail_point(z + 0.25)
    ride["handR"] = rail + v(0, 0.03, 0)
    if t < T_E1:
        k_y = env(t, 5.6, 0.5, 0.55, 0.55)               # espreguiça-se, à vontade
        if k_y > 0:
            up = arms(ride, "up")
            up["lean"] = -0.15
            up["head"] = -0.35
            return r3d.blend(ride, up, k_y)
        return ride
    # a escada abranda e pára: solavanco, braços a abrir
    p = dict(ride)
    k_dec = clamp((t - T_E1) / (T_E2 - T_E1))
    jolt = wobble(t - T_E2, freq=1.6, damp=3.2) if t >= T_E2 else 0.0
    p["lean"] = ride["lean"] + 0.10 * k_dec + 0.35 * jolt
    p["head"] = ride["head"] + 0.2 * jolt
    if t >= T_E2 - 0.1:
        p = arms(p, "out", ease((t - (T_E2 - 0.1)) / 0.3) * 0.6)
    if t < T_TURN0:
        return p
    # meia volta (rotação contínua) e senta-se no degrau, de frente para baixo
    zs = (Q_STOP + 0.45) * SD
    ys = tread_y(Q_STOP, TOP)
    k_turn = ease((t - T_TURN0) / (T_TURN1 - T_TURN0))
    yaw = 0.35 + (math.pi - 0.35) * k_turn
    turned = stand(X_T, ys, zs, yaw=yaw, head=0.2, spread=0.09)
    turned = arms(turned, "down")
    if t < T_TURN1:
        return r3d.blend(p, turned, ease(k_turn * 1.5))
    sit = dict(pel=v(X_T, ys + 0.11, zs + 0.02), yaw=math.pi, lean=0.22, roll=0.0, head=0.30,
               footL=v(X_T - 0.14, tread_y(Q_STOP - 1, TOP) + 0.07, (Q_STOP - 1 + 0.35) * SD),
               footR=v(X_T + 0.14, tread_y(Q_STOP - 1, TOP) + 0.07, (Q_STOP - 1 + 0.25) * SD),
               fdirL=v(0, 0, -1), fdirR=v(0, 0, -1))
    rock = math.sin(2 * math.pi * 0.55 * (t - T_SIT1))
    sit["lean"] += 0.05 * rock
    J = r3d.solve(dict(sit, handL=sit["pel"], handR=sit["pel"]))
    hd, fwd, rr = J["head"], J["f"], J["r"]
    on_head = dict(sit)
    on_head["handL"] = hd - rr * 0.13 + v(0, 0.06, 0) + fwd * 0.02
    on_head["handR"] = hd + rr * 0.13 + v(0, 0.06, 0) + fwd * 0.02
    on_knees = dict(sit)
    on_knees["handL"] = J["kneeL"] + v(0, 0.04, -0.06)
    on_knees["handR"] = J["kneeR"] + v(0, 0.04, -0.06)
    if t < T_SIT1:
        return r3d.blend(turned, on_knees, ease((t - T_SIT0) / (T_SIT1 - T_SIT0)))
    return r3d.blend(on_knees, on_head, ease((t - T_SIT1) / 0.45))


# ================================================================ câmara (como na referência)
CAM_OFF = v(12.4, 6.6, -14.0)       # câmara à direita, à frente e acima; a olhar para a frente-esquerda
FOV = 31.0
WEIGHTS = None


def anchors(t):
    out = {}
    for key, fn in (("D", pose_D), ("O", pose_O), ("T", pose_T)):
        out[key] = np.asarray(fn(t)["pel"]) + v(0, 0.3, 0)
    return out


def weights(t):
    return dict(D=1.0, O=1.0 + 0.3 * clamp((t - 19.0) / 2.0), T=1.0 - 0.5 * clamp((t - 15.0) / 3.0))


def build_camera():
    n = int(DUR * FPS) + 1
    ts = np.arange(n) / FPS
    tg = np.zeros((n, 3))
    for i, t in enumerate(ts):
        a, w = anchors(t), weights(t)
        sw = sum(w.values())
        tg[i] = sum(a[k] * w[k] for k in a) / sw
    sig = 0.5 * FPS
    rad = int(3 * sig)
    ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sig) ** 2)
    ker /= ker.sum()
    out = np.stack([np.convolve(np.pad(tg[:, j], rad, mode="edge"), ker, "valid") for j in range(3)], 1)
    return ts, out


CAM = None


def cam_at(t):
    global CAM
    if CAM is None:
        CAM = build_camera()
    ts, tg = CAM
    i = min(len(ts) - 1, max(0, int(round(t * FPS))))
    tgt = tg[i] + v(-0.6, -0.2, 0.4)
    zoom = 1.0 - 0.06 * ease((t - 17.5) / 3.5)
    return r3d.Camera(tgt + CAM_OFF * zoom, tgt, FOV)


# ================================================================ desenho
CURTAIN = None


def lit_from(smax, ahead=1.1, soft=1.0):
    return lambda n: clamp((smax + ahead - n) / soft + 1.0)


def lit_D(t):
    base = lit_from(s_D(t))
    k = t - T_TOP
    if k <= 0:
        return base
    return lambda n: max(base(n), clamp((k * 28.0 - (n - TOP)) / 2.0))


def boost_D(t):
    k = t - T_TOP
    if k <= 0:
        return lambda n: 0.0
    c = k * 55.0
    return lambda n: max(math.exp(-((n - c) / 3.0) ** 2) * 0.8, 0.2 * ease(k / 0.8) if n <= TOP + 6 else 0.0)


def draw_char(ctx, cam, p):
    J = r3d.solve(p)
    for side in ("L", "R"):
        a = J["ank" + side]
        r3d.shadow(ctx, cam, v(a[0], a[1] - 0.07, a[2]), r=0.16, a=0.45)
    far = "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"
    r3d.draw_figure(ctx, cam, J, far_side=far)
    return J


def render(t, grain=True):
    global CURTAIN
    if CURTAIN is None:
        CURTAIN = flights.curtain_tile()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    cam = cam_at(t)
    flights.draw_curtains(ctx, CURTAIN, cam.pos[2] * 18.0 - cam.pos[0] * 10.0, W, H)
    r3d.floor(ctx, cam)
    pT, pO, pD = pose_T(t), pose_O(t), pose_D(t)
    # escada rolante + TALENT + vidro da frente
    ESC.draw_back(ctx, cam, off=esc_off(t))
    JT = draw_char(ctx, cam, pT)
    ESC.draw_front(ctx, cam)
    # OBSESSION
    smax_O = s_O(t) if t < T_CRAWL else max(N_TRIP + 0.3, crawl_s(t) + 1.0)
    STAIRS_O.draw(ctx, cam, lit=lit_from(smax_O))
    n_o = max(0, int(math.floor(smax_O + 0.3)))
    r3d.glow(ctx, cam, v(X_O, tread_y(n_o, TOP), (min(n_o, TOP + 3) + 0.5) * SD), 1.1, clamp(smax_O + 1.0))
    kbo = blood_k(t)
    if kbo > 0:
        # sangue no degrau onde caiu e pingos pelo caminho a gatinhar
        rnd = np.random.default_rng(7)
        n_hi = int(math.floor(crawl_s(t))) if t >= T_CRAWL else N_TRIP
        for n in range(N_TRIP, max(N_TRIP, n_hi) + 1):
            for _ in range(3 if n == N_TRIP + 1 else 1):
                dx, dz = rnd.uniform(-0.25, 0.25), rnd.uniform(0.08, 0.32)
                r3d.blood(ctx, cam, v(X_O + dx, tread_y(n, TOP) + 0.002, (n + dz) * SD), r=0.04, a=kbo * 0.9)
    k_arr = ease((t - (T_ARRIVE - 0.3)) / 0.5)
    if k_arr > 0:
        fo = v(X_O, (TOP + 1) * SH, np.asarray(pO["pel"])[2])
        r3d.beam(ctx, cam, fo, k_arr * 0.85, t=t, seed=9)
        r3d.glow(ctx, cam, fo, 0.9, k_arr * 1.2, col=(1.0, 0.86, 0.56))
    JO = draw_char(ctx, cam, pO)
    if kbo > 0:
        r3d.blood(ctx, cam, JO["kneeR"] + JO["r"] * 0.05, r=0.035, a=kbo)
        r3d.blood(ctx, cam, JO["head"] + JO["r"] * 0.07 + JO["f"] * 0.05 + v(0, 0.04, 0), r=0.028, a=kbo)
    # DISCIPLINE
    smax_D = s_D(t)
    STAIRS_D.draw(ctx, cam, lit=lit_D(t), boost=boost_D(t))
    n_d = max(0, int(math.floor(smax_D + 0.3)))
    r3d.glow(ctx, cam, v(X_D, tread_y(n_d, TOP), (n_d + 0.5) * SD), 1.2, clamp(smax_D + 1.0))
    kb = ease((t - T_TOP - 0.15) / 0.6)
    if kb > 0:
        pd = np.asarray(pD["pel"])
        foot = v(X_D, (TOP + 1) * SH, pd[2])
        r3d.beam(ctx, cam, foot, kb, t=t)
        r3d.glow(ctx, cam, foot, 1.0, kb * 1.4, col=(1.0, 0.86, 0.56))
    JD = draw_char(ctx, cam, pD)
    if kb > 0:
        hx, hy = cam.px(JD["chest"])
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(hx, hy, 0, hx, hy, 230)
        g.add_color_stop_rgba(0, 1.0, 0.85, 0.55, 0.18 * kb)
        g.add_color_stop_rgba(1, 1.0, 0.85, 0.55, 0.0)
        ctx.set_source(g)
        ctx.paint()
        ctx.restore()
    flights.st.vignette(ctx, W, H, a=0.5)
    # nomes e falas
    heads, rects = label_layout(t, dict(T=JT, O=JO, D=JD), cam)
    for key in ("T", "O", "D"):
        sx, sy = heads[key]
        vis = clamp(min(sx - 20, 1060 - sx) / 60.0) * clamp((1560 - sy) / 80.0) * clamp((sy - 160) / 60.0)
        labels.tag(ctx, NAME[key], sx, sy - 20, COL[key], size=34, a=vis)
    for who, txt, t0, t1 in LINES:
        a, sc = labels.pop(t, t0, t1)
        if a <= 0:
            continue
        sx, sy = heads[who]
        dx, dy = _speech_spot(txt, who, t0)
        w = _MEAS(txt, 27, 1.6)
        x = min(max(sx + dx, 60 + w / 2), 880 - w / 2)
        labels.tag(ctx, txt, x, sy + dy, _light(COL[who]), size=27, a=a, scale=sc, spacing=1.6)
    labels.tag(ctx, "@ThePsychArena", 150, 205, (0.85, 0.85, 0.85), size=22, a=0.55, spacing=1.0, xmin=40)
    if grain:
        add_grain(surf, 2.5, seed=int(t * FPS))
    return surf


_SPOT = {}
SPOT_FIXED = {("O", 2.5): +1}       # fala à direita da cabeça (à esquerda está o corpo do TALENT)
_MC = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))


def _MEAS(txt, size, spacing):
    return labels.measure(_MC, txt, size, spacing)


def label_layout(t, Js=None, cam=None):
    cam = cam or cam_at(t)
    if Js is None:
        Js = dict(T=r3d.solve(pose_T(t)), O=r3d.solve(pose_O(t)), D=r3d.solve(pose_D(t)))
    heads = {k: list(cam.px(r3d.head_top(J))) for k, J in Js.items()}
    keys = ("T", "O", "D")
    for _ in range(2):
        for i in range(3):
            for j in range(i + 1, 3):
                a, b = keys[i], keys[j]
                wa, wb = _MEAS(NAME[a], 34, 4.08), _MEAS(NAME[b], 34, 4.08)
                ox = (wa + wb) / 2 + 14 - abs(heads[a][0] - heads[b][0])
                dy = heads[a][1] - heads[b][1]
                oy = 42 - abs(dy)
                if ox > 0 and oy > 0:
                    k = min(1.0, ox / 30.0)
                    up = a if dy < 0 else b
                    heads[up][1] -= oy * k
    rects = []
    for key in keys:
        sx, sy = heads[key]
        w = _MEAS(NAME[key], 34, 4.08)
        rects.append((sx - w / 2, sy - 20 - 30, sx + w / 2, sy - 20 + 4))
    return heads, rects


def _speech_spot(txt, who, t0):
    if (who, t0) in _SPOT:
        return _SPOT[(who, t0)]
    if (who, t0) in SPOT_FIXED:
        w = _MEAS(txt, 27, 1.6)
        side = SPOT_FIXED[(who, t0)]
        _SPOT[(who, t0)] = (side * (w / 2 + 60), 26)
        return _SPOT[(who, t0)]
    t1 = next(ln[3] for ln in LINES if ln[0] == who and ln[2] == t0)
    samples = [label_layout(x) for x in np.arange(t0, min(t1, DUR), 0.15)]
    w = _MEAS(txt, 27, 1.6)
    best = (0, -62)
    for dx, dy in ((0, -62), (-w / 2 - 70, 12), (w / 2 + 70, 12), (0, -98), (-w / 2 - 70, 60), (0, -134)):
        ok = True
        for heads, rects in samples:
            sx, sy = heads[who]
            x = min(max(sx + dx, 60 + w / 2), 880 - w / 2)
            y = sy + dy
            rr = (x - w / 2 - 14, y - 30, x + w / 2 + 14, y + 10)
            others = [q for kk, q in zip(("T", "O", "D"), rects) if kk != who]
            if any(not (rr[2] < q[0] or rr[0] > q[2] or rr[3] < q[1] or rr[1] > q[3]) for q in others):
                ok = False
                break
        if ok:
            best = (dx, dy)
            break
    _SPOT[(who, t0)] = best
    return best


def _light(c):
    return tuple(min(1.0, x * 0.75 + 0.25) for x in c)


# ================================================================ som (efeitos mínimos, sem música)
def build_audio(path):
    from lib import sfx
    SR = sfx.SR
    mix = sfx.Mix(DUR + 0.5)
    n = int(DUR * SR)
    tt = np.arange(n) / SR
    rng = np.random.default_rng(20)
    # motor da escada rolante: zumbido grave que acompanha a velocidade e se apaga ao parar
    sp = np.array([esc_speed(x) / V_E for x in tt[::480]])
    sp = np.interp(tt, tt[::480], sp)
    f0 = 46 * (0.55 + 0.45 * sp)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    hum = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph + 0.4)) * 0.6
    hiss = sfx._band(rng.standard_normal(n).astype(np.float32), 180, 900, 2) * 0.5
    rattle = (0.5 + 0.5 * np.sin(2 * np.pi * 9.0 * sp * tt)) ** 6
    motor = (hum + hiss * (0.6 + 0.6 * rattle)) * (sp ** 1.3)
    mix.add(motor.astype(np.float32), 0.0, gain_db=-24)
    # paragem: pancada seca da escada
    mix.add(sfx.thud(0.5, freq=62, seed=3), T_E2 - 0.03, gain_db=-17)

    def tap(dur=0.07, lo=90, hi=1400, seed=0):
        m = int(dur * SR)
        nz = np.random.default_rng(seed).standard_normal(m).astype(np.float32)
        return sfx._band(nz, lo, hi, 2) * sfx._env(m, 0.001, 0.018)

    # passos leves da DISCIPLINE (um por degrau) até parar no topo
    k = 0
    tcur = 0.0
    while tcur < TD0 + TDD:
        # pousa o pé quando s passa por x.3
        target = math.floor(s_D(tcur) - 0.3) + 1 + 0.3
        tn = tcur
        while tn < DUR and s_D(tn) < target:
            tn += 1 / 600
        if tn >= TD0 + TDD or tn >= DUR:
            break
        mix.add(tap(seed=k), tn, gain_db=-28 + rng.uniform(-2.5, 1.5))
        tcur = tn + 0.02
        k += 1
    # passos da OBSESSION a correr (dois degraus de cada vez) até tropeçar
    tcur = 0.0
    while True:
        target = 2 * math.floor((s_O(tcur) - 0.6) / 2) + 2 + 0.6
        tn = tcur
        while tn < T_O2 and s_O(tn) < target:
            tn += 1 / 600
        if tn >= T_O2:
            break
        mix.add(tap(0.08, 70, 1800, seed=100 + k), tn, gain_db=-25 + rng.uniform(-2, 1.5))
        tcur = tn + 0.02
        k += 1
    # queda da OBSESSION (joelhos e mãos no degrau)
    mix.add(sfx.thud(0.45, freq=95, seed=7), T_O2 + 0.33, gain_db=-21)
    # escorregadela do TALENT
    sc = sfx._band(rng.standard_normal(int(0.25 * SR)).astype(np.float32), 600, 4000, 2) * sfx._env(
        int(0.25 * SR), 0.01, 0.07)
    tt_ = T_CRAWL
    while tt_ < T_ARRIVE:
        mix.add(sc, tt_, gain_db=-34)
        tt_ += 1.0 / (V_CRAWL * 1.0)
    # luz dourada no topo: acorde quente que cresce devagar
    m = int((DUR - T_TOP) * SR) + 1
    tl = np.arange(m) / SR
    env_ = np.clip(tl / 0.9, 0, 1) ** 1.5
    chord = sum(a * np.sin(2 * np.pi * f * tl + i) for i, (f, a) in
                enumerate(((220.0, 1.0), (329.6, 0.7), (440.0, 0.55), (554.4, 0.35), (880.0, 0.12))))
    chord *= (1 + 0.15 * np.sin(2 * np.pi * 4.5 * tl)) * env_
    mix.add(chord.astype(np.float32) / 2.7, T_TOP + 0.1, gain_db=-23)
    out = mix.render(peak_db=-3.0)[:int(DUR * SR)]
    sfx.write_wav(path, out)
    return path


def mux(video, audio, out, music=None, music_db=-3.0):
    if music:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", audio, "-i", music, "-filter_complex",
               f"[2:a]volume={music_db}dB,atrim=0:{DUR}[m];[1:a][m]amix=inputs=2:normalize=0:duration=first[a]",
               "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR}", out]
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
               "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{DUR}", out]
    subprocess.run(cmd, check=True)
    return out


# ================================================================ saída
# ================================================================ saída
def to_rgb(surf):
    surf.flush()
    buf = np.ndarray((H, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    return buf[:, :W, [2, 1, 0]].copy()


def render_chunk(args):
    i0, i1, path = args
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
           path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1):
        pr.stdin.write(to_rgb(render(i / FPS)).tobytes())
    pr.stdin.close()
    pr.wait()
    return path


def sheet(times, path, cols=4, scale=0.3, guide=True):
    sw, sh = int(W * scale), int(H * scale)
    rows = (len(times) + cols - 1) // cols
    out = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * sw, rows * sh)
    c = cairo.Context(out)
    for k, t in enumerate(times):
        s = render(t, grain=False)
        x, y = (k % cols) * sw, (k // cols) * sh
        c.save()
        c.translate(x, y)
        c.scale(scale, scale)
        c.set_source_surface(s, 0, 0)
        c.paint()
        if guide:
            c.set_source_rgba(0, 1, 1, 0.35)
            c.set_line_width(3)
            c.move_to(540, 0)
            c.line_to(540, H)
            c.stroke()
            # zonas do YouTube: coluna dos botões (x>900) e 18% de baixo
            c.set_source_rgba(1, 0, 0, 0.12)
            c.rectangle(900, 700, 180, 1220)
            c.fill()
            c.rectangle(0, H * 0.82, W, H * 0.18)
            c.fill()
        c.restore()
        c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(20)
        c.set_source_rgb(1, 1, 0)
        c.move_to(x + 8, y + 24)
        c.show_text(f"{t:.2f}s")
    out.write_to_png(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--frames", default="")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--name", default="020_escadas_v1")
    ap.add_argument("--audio", action="store_true", help="só refaz o som e a montagem")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.frames:
        ts = [float(x) for x in a.frames.split(",")]
        sheet(ts, os.path.join(OUT, f"{a.name}_check.png"), cols=min(4, len(ts)), scale=0.32)
        return
    if a.sheet:
        ts = [0.0, 1.5, 3.0, 5.5, 8.0, 10.0, 11.5, 12.4, 12.9, 13.5, 13.8, 14.2,
              14.6, 15.2, 16.0, 17.0, 18.0, 19.0, 19.8, 20.4, 20.9, 21.3, 21.6, DUR - 1 / FPS]
        sheet(ts, os.path.join(OUT, f"{a.name}_folha.png"), cols=6, scale=0.25)
        return
    tmp = os.path.join(OUT, "_tmp020")
    if a.audio:
        video = os.path.join(OUT, f"{a.name}_mudo.mp4")
        wav = build_audio(os.path.join(tmp, "sfx.wav"))
        print(mux(video, wav, os.path.join(OUT, f"{a.name}.mp4")))
        print(mux(video, wav, os.path.join(OUT, f"{a.name}_preview_musica.mp4"),
                  music=os.path.join(ROOT, "music", "x_cool.mp3")))
        return
    n = int(round(DUR * FPS))
    cam_at(0.0)
    k = a.jobs
    bounds = [round(n * i / k) for i in range(k + 1)]
    tmp = os.path.join(OUT, "_tmp020")
    os.makedirs(tmp, exist_ok=True)
    jobs = [(bounds[i], bounds[i + 1], os.path.join(tmp, f"part{i}.mp4")) for i in range(k)]
    with Pool(k) as pool:
        parts = pool.map(render_chunk, jobs)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        for p in parts:
            fh.write(f"file '{p}'\n")
    video = os.path.join(OUT, f"{a.name}_mudo.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    video], check=True)
    wav = build_audio(os.path.join(tmp, "sfx.wav"))
    final = mux(video, wav, os.path.join(OUT, f"{a.name}.mp4"))
    prev = mux(video, wav, os.path.join(OUT, f"{a.name}_preview_musica.mp4"),
               music=os.path.join(ROOT, "music", "x_cool.mp3"))
    print("final (sem música, só efeitos):", final)
    print("pré-visualização com música:", prev)


if __name__ == "__main__":
    main()
