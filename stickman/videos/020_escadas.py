"""#020 escadas — TALENT (escada rolante) vs OBSESSION vs DISCIPLINE. Estilo 2 (natural), lib2/.

Enredo (sem drop, sem pulsação; só história):
- 0 s: todos em movimento. TALENT na escada rolante, encostado ao corrimão, à frente. OBSESSION a correr dois
  degraus de cada vez. DISCIPLINE a ritmo constante. "Easy." / "Faster. FASTER."
- ~3,5–7,4 s a OBSESSION abranda; ~7,4 s tropeça, cai de joelhos e senta-se num degrau ("Can't... breathe.").
  A DISCIPLINE passa por ela (~11,6 s) sem parar e em silêncio.
- 12,5–13,75 s a escada rolante abranda e pára antes do topo. "...wait. Why'd it stop?" TALENT tenta subir, sem jeito.
- ~17,8 s a DISCIPLINE passa o TALENT; ~20 s chega ao topo: a escada fica toda acesa e cai luz dourada de cima.
  TALENT: "Wait... you WALKED?" e corte seco.

Uso: python3 videos/020_escadas.py [--sheet] [--frames 0,5.2,...] [--jobs 4]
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

from lib2 import rig, motion, flights, labels, oblique as ob  # noqa: E402
from lib2 import stage as st  # noqa: E402
from lib2.motion import ease_io, ease_out, wobble, env  # noqa: E402
ob.setup(27)
from lib2.stage import RUN, RISE  # noqa: E402
from lib2.oblique import ZRUN, YRISE  # noqa: E402
from lib.fx import add_grain  # noqa: E402

W, H, FPS = 1080, 1920, 30
DUR = 22.75
OUT = os.path.join(ROOT, "out")
TOP = 27
st.TOP = TOP

# escadarias (profundidade z0, largura) e profundidade a que anda cada boneco
# três escadas lado a lado (largura x): escada rolante à esquerda, OBSESSION ao meio, DISCIPLINE à direita
ESC = ob.Escalator(0.0, 150.0, TOP)
STAIRS_O = ob.Flight(166.0, 336.0, TOP, TOP + 4)
STAIRS_D = ob.Flight(342.0, 512.0, TOP, TOP + 4)
Z_T, Z_O, Z_D = 108.0, 251.0, 427.0          # (posição na largura de cada boneco)

COL = dict(T=labels.TEAL, O=labels.ORANGE_RED, D=labels.WHITE)
NAME = dict(T="TALENT", O="OBSESSION", D="DISCIPLINE")
STY_T = dict(rig.FLAT)
STY_O = dict(rig.FLAT)
STY_D = dict(rig.FLAT)

LINES = [  # (quem, texto, t0, t1)
    ("T", "Easy.", 0.9, 2.3),
    ("O", "Faster. FASTER.", 2.5, 4.2),
    ("O", "Can't... breathe.", 9.9, 11.6),
    ("T", "...wait. Why'd it stop?", 14.0, 15.8),
    ("T", "Wait... you WALKED?", 21.2, DUR + 1),
]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, k):
    return a + (b - a) * k


def piecewise(t, keys):
    """Interpolação suave (ease_io) entre chaves (t, v)."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return lerp(v0, v1, ease_io((t - t0) / (t1 - t0)))
    return keys[-1][1]


def hand_to(p, f, side, T):
    """Ajusta a mão (side 'n'/'f') para o ponto T do mundo (referencial do boneco)."""
    J = rig.solve(p, f)
    sh = J["sh"] if side == "n" else J["shf"]
    lam = p["lean"]
    vx, vy = (T[0] - sh[0]) * f, T[1] - sh[1]
    hx = vx * math.cos(lam) + vy * math.sin(lam)
    hy = -vx * math.sin(lam) + vy * math.cos(lam)
    q = dict(p)
    if side == "n":
        q["hnx"], q["hny"] = hx, hy
    else:
        q["hfx"], q["hfy"] = hx, hy
    return q


def foot_to(p, f, side, T):
    q = dict(p)
    vx, vy = (T[0] - p["px"]) * f, T[1] - p["py"]
    if side == "n":
        q["fnx"], q["fny"] = vx, vy
    else:
        q["ffx"], q["ffy"] = vx, vy
    return q


# ================================================================ DISCIPLINE (passo constante)
V_D = 1.36
S_D0 = -0.5                   # começa no chão, a caminho do 1.º degrau
TD0 = 19.9                     # começa a abrandar no topo
SD0 = S_D0 + V_D * TD0
SD_END = 27.45                 # os dois pés no patamar
TDD = (SD_END - SD0) * 2 / V_D
T_TOP = (TOP - S_D0) / V_D   # chega ao último degrau


def s_D(t):
    if t < TD0:
        return S_D0 + V_D * t
    u = min(t - TD0, TDD)
    return SD0 + V_D * u - V_D / TDD * u * u / 2


def pose_D(t):
    s = s_D(t)
    p = motion.climb(s, lean=0.17, arm_amp=0.50)
    k = ease_io((t - (TD0 + TDD - 0.15)) / 0.45)
    if k > 0:
        J = rig.solve(p, 1)
        stand = rig.P(px=p["px"], py=st.ground(p["px"]) - 121.0, lean=0.0, head=-0.28,
                      fnx=8, fny=112, ffx=-10, ffy=112, hnx=-2, hny=86, hfx=4, hfy=86)
        p = rig.blend(p, stand, k)
    return p, 1


# ================================================================ OBSESSION (corre, abranda, cai, senta-se)
T_O1, T_O2 = 3.5, 7.35          # sprint até T_O1; abranda até T_O2 (tropeça)
V_O1, V_O2 = 2.3, 1.0


def s_O(t):
    s0 = -0.9
    if t < T_O1:
        return s0 + V_O1 * t
    s1 = s0 + V_O1 * T_O1
    if t < T_O2:
        u = t - T_O1
        L = T_O2 - T_O1
        return s1 + V_O1 * u + (V_O2 - V_O1) * u * u / (2 * L)
    s2 = s1 + (V_O1 + V_O2) / 2 * (T_O2 - T_O1)
    u = min(t - T_O2, 0.45)
    return s2 + V_O2 * u - V_O2 / 0.9 * u * u


S_FALL = s_O(T_O2 + 1.0)
N_K = int(math.floor(S_FALL + 0.6))       # degrau dos joelhos / onde se senta


def pose_O(t):
    tt = t
    if tt < T_O2 + 0.05:
        s = s_O(tt)
        tired = clamp((tt - T_O1) / (T_O2 - T_O1))
        p = motion.climb(s, lean=0.30 + 0.22 * tired, arm_amp=0.95 - 0.45 * tired, stride=2, sway=1.0 + 0.4 * tired)
        p["head"] += 0.25 * tired
        p["py"] += 5 * tired
        return p, 1
    # tropeção -> mãos e joelhos -> virar e sentar
    g = -N_K * RISE
    crawl = rig.P(lean=1.0, head=-0.15, px=(N_K + 0.35) * RUN, py=g - 56)
    crawl = foot_to(crawl, 1, "n", (crawl["px"] - 44, g - 5))
    crawl = foot_to(crawl, 1, "f", (crawl["px"] - 52, g - 7))
    crawl["tn"], crawl["tf"] = 1.3, 1.3
    gh = -(N_K + 1) * RISE
    crawl = hand_to(crawl, 1, "n", ((N_K + 1.65) * RUN, gh - 6))
    crawl = hand_to(crawl, 1, "f", ((N_K + 1.45) * RUN, gh - 6))
    pant = math.sin(2 * math.pi * 1.7 * t)
    crawl["py"] += 3.5 * pant
    crawl["head"] += 0.08 * pant
    crawl["sq"] = 1.0 + 0.02 * pant
    if tt < T_O2 + 0.55:
        # a cair para a frente: do último passo para mãos e joelhos (queda com ressalto)
        p0 = motion.climb(s_O(T_O2 + 0.05), lean=0.52, arm_amp=0.5, stride=2)
        p0["head"] += 0.25
        k = (tt - T_O2) / 0.5
        mid = rig.blend(p0, motion.trip_fall(), ease_io(k * 1.6))
        p = rig.blend(mid, crawl, ease_io((k - 0.35) / 0.65))
        return p, 1
    if tt < 9.25:
        return crawl, 1
    # agachar, virar e sentar (de frente para baixo)
    gs = -N_K * RISE
    crouch_f = 1 if tt < 9.6 else -1
    crouch = rig.P(lean=0.35, head=0.2, px=(N_K + 0.45) * RUN, py=gs - 60)
    crouch = foot_to(crouch, crouch_f, "n", (crouch["px"] + 6 * crouch_f, gs - 9))
    crouch = foot_to(crouch, crouch_f, "f", (crouch["px"] - 10 * crouch_f, gs - 9))
    crouch["hnx"], crouch["hny"] = 30, 60
    crouch["hfx"], crouch["hfy"] = 24, 64
    sit = rig.P(lean=0.48, head=0.45, px=(N_K + 0.30) * RUN, py=gs - 17)
    sit = foot_to(sit, -1, "n", ((N_K - 0.62) * RUN, -(N_K - 1) * RISE - 9))
    sit = foot_to(sit, -1, "f", ((N_K - 0.45) * RUN, -(N_K - 1) * RISE - 9))
    sit["tn"], sit["tf"] = 0.0, 0.0
    J = rig.solve(sit, -1)
    kn, kf = J["kn"], J["kf"]
    sit = hand_to(sit, -1, "n", (kn[0] - 10, kn[1] + 30))
    sit = hand_to(sit, -1, "f", (kf[0] - 4, kf[1] + 34))
    heave = math.sin(2 * math.pi * 1.25 * t)
    slow = clamp((t - 12.0) / 6.0)
    amp = 1.0 - 0.5 * slow
    sit["py"] += 2.5 * heave * amp
    sit["lean"] += 0.05 * heave * amp + 0.10 * slow
    sit["head"] += 0.10 * heave * amp + 0.15 * slow
    sit["sq"] = 1.0 + 0.025 * heave * amp
    if tt < 9.6:
        return rig.blend(crawl, crouch, ease_io((tt - 9.25) / 0.35)), 1
    if tt < 10.1:
        return rig.blend(crouch, sit, ease_io((tt - 9.6) / 0.5)), -1
    return sit, -1


# ================================================================ TALENT (escada rolante)
Q_T0 = 2.2
V_E = (23 - Q_T0) / (12.5 + 0.625)    # pára com os degraus alinhados com a grelha (q = 23)
T_E1 = 12.5                   # começa a abrandar
T_E2 = 13.75                  # parado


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


Q_STOP = Q_T0 + esc_off(T_E2)    # = 23
S_T_KEYS = [(16.0, 23.4), (17.3, 24.0), (18.1, 24.0), (19.3, 24.9), (19.7, 24.45), (20.9, 25.4)]


def s_T_climb(t):
    return piecewise(t, S_T_KEYS)


def pose_T(t):
    q = Q_T0 + esc_off(t)
    g = ESC.ground(q)
    px = (q + 0.5) * RUN
    idle = math.sin(2 * math.pi * 0.35 * t)
    ride = rig.P(lean=-0.07 + 0.015 * idle, head=0.06 + 0.03 * math.sin(2 * math.pi * 0.22 * t + 1),
                 px=px, py=g - 121.0 + 1.5 * idle, fnx=-7, fny=112, ffx=12, ffy=112, tn=0.0, tf=0.1)
    ride["hfx"], ride["hfy"] = -16, 64          # mão de lá no bolso
    # "Easy.": encolher de ombros com a cabeça
    k_easy = env(t, 1.2, 0.25, 0.4, 0.45)
    ride["head"] -= 0.18 * k_easy
    ride["lean"] -= 0.05 * k_easy
    # bocejo / espreguiçar (~5,6–7,2 s)
    k_y = env(t, 6.1, 0.5, 0.55, 0.55)
    if t < T_E1 - 0.2:
        # mão de cá pousada no corrimão da frente (relativo ao boneco: ESC.z0 está à frente dele)
        rp = ESC.rail_point((q + 1.05) * ZRUN)
        p = hand_to(ride, 1, "n", ob.rig_point(rp, Z_T))
        if k_y > 0:
            up = dict(p)
            a = rig.arm(2.85, 0.25)
            b = rig.arm(2.75, 0.35)
            up.update(hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1], lean=-0.16, head=-0.32)
            p = rig.blend(p, up, k_y)
        return p, 1
    # a escada abranda e pára: solavanco para a frente, braços a abrir
    p = dict(ride)
    p["px"] = (q + 0.5) * RUN
    jolt = 0.0
    if t >= T_E2:
        jolt = wobble(t - T_E2, freq=1.6, damp=3.2)
    k_dec = clamp((t - T_E1) / (T_E2 - T_E1))
    p["lean"] += 0.10 * k_dec + 0.38 * jolt
    p["head"] += 0.20 * jolt
    rail_p = hand_to(ride, 1, "n", ob.rig_point(ESC.rail_point((q + 1.05) * ZRUN), Z_T))
    arms_out = dict(p)
    a, b = rig.arm(1.25, -0.35), rig.arm(0.9, -0.2)
    arms_out.update(hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1])
    p = rig.blend(rail_p if t < T_E2 else p, arms_out, ease_io((t - (T_E2 - 0.1)) / 0.25)) if t >= T_E2 - 0.1 else rail_p
    p["lean"] = ride["lean"] + 0.10 * k_dec + 0.38 * jolt
    p["head"] = ride["head"] + 0.20 * jolt
    if t < 16.0:
        # confuso: olha para baixo, vira-se para trás, encolhe os ombros
        f = 1
        k_look = env(t, 14.55, 0.3, 0.75, 0.3)
        if 14.4 < t < 15.45:
            f = -1
        shrug = env(t, 15.0, 0.3, 0.5, 0.3)
        p["head"] += 0.25 * env(t, 14.1, 0.25, 0.2, 0.25) - 0.1 * shrug
        sh_a, sh_b = rig.arm(0.75, -1.2), rig.arm(0.6, -1.1)
        p2 = dict(p)
        p2.update(hnx=sh_a[0], hny=sh_a[1], hfx=sh_b[0], hfy=sh_b[1])
        p = rig.blend(p, p2, shrug)
        # transição para a subida desajeitada
        k_c = ease_io((t - 15.55) / 0.45)
        if k_c > 0:
            c = _clumsy(16.0)
            p = rig.blend(p, c, k_c)
            p["px"] = lerp(px, c["px"], k_c)
        return p, f
    p = _clumsy(t)
    # parado no fim, a olhar para a DISCIPLINE
    k_end = ease_io((t - 20.9) / 0.4)
    if k_end > 0:
        stand = dict(p)
        stand.update(lean=-0.04, head=-0.30, rot=0.0)
        a, b = rig.arm(0.35, 0.3), rig.arm(0.25, 0.4)
        stand.update(hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1])
        p = rig.blend(p, stand, k_end)
        p["rot"] = p.get("rot", 0.0) * (1 - k_end)
    return p, 1


def _to_char(pt, z_pt, z_char):
    """Ponto absoluto do mundo -> referencial do boneco desenhado com translate(zoff(z_char))."""
    return (pt[0] - flights.D[0] * z_char, pt[1] - flights.D[1] * z_char)


def _clumsy(t):
    s = s_T_climb(t)
    p = motion.climb(s, lean=0.40, arm_amp=0.25, sway=1.6)
    stall = env(t, 17.4, 0.2, 0.55, 0.25)
    slip = env(t, 19.55, 0.12, 0.15, 0.35)
    # braços abertos para equilibrar (e a rodar no desequilíbrio)
    wav = math.sin(2 * math.pi * 1.4 * t)
    a = rig.arm(1.55 + 0.7 * wav * (0.5 + stall), -0.25)
    b = rig.arm(1.35 - 0.8 * wav * (0.5 + stall), -0.15)
    bal = dict(p)
    bal.update(hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1])
    p = rig.blend(p, bal, 0.75)
    p["rot"] = 0.075 * math.sin(2 * math.pi * 0.9 * t) + 0.15 * stall * math.sin(2 * math.pi * 2.2 * t) - 0.12 * slip
    p["lean"] += -0.25 * slip + 0.08 * stall * math.sin(2 * math.pi * 1.1 * t)
    p["head"] += 0.22 - 0.3 * slip
    if slip > 0:
        a = rig.arm(2.6, 0.2)
        b = rig.arm(2.3, 0.4)
        up = dict(p)
        up.update(hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1])
        p = rig.blend(p, up, slip)
    return p


# ================================================================ câmara
def anchors(t):
    """Pontos (mundo, com a profundidade) de cada boneco: peito."""
    out = {}
    for key, fn, z in (("D", pose_D, Z_D), ("O", pose_O, Z_O), ("T", pose_T, Z_T)):
        p, f = fn(t)
        zx, zy = ob.char_offset(z)
        out[key] = (p["px"] + zx, p["py"] - 55 + zy)
    return out


def weights(t):
    wO = 1.0 - 0.75 * clamp((t - 10.5) / 3.0)
    wT = 1.0
    wD = 1.0 + 0.5 * clamp((t - 18.0) / 2.5)
    return dict(D=wD, O=wO, T=wT)


def build_camera():
    n = int(DUR * FPS) + 1
    ts = np.arange(n) / FPS
    cx, cy = np.zeros(n), np.zeros(n)
    for i, t in enumerate(ts):
        a = anchors(t)
        w = weights(t)
        sw = sum(w.values())
        cx[i] = sum(a[k][0] * w[k] for k in a) / sw
        cy[i] = sum(a[k][1] * w[k] for k in a) / sw
    # suavizar (gaussiana ~0,45 s) com bordas estendidas
    sig = 0.45 * FPS
    r = int(3 * sig)
    ker = np.exp(-0.5 * (np.arange(-r, r + 1) / sig) ** 2)
    ker /= ker.sum()
    cxs = np.convolve(np.pad(cx, r, mode="edge"), ker, "valid")
    cys = np.convolve(np.pad(cy, r, mode="edge"), ker, "valid")
    return ts, cxs, cys


CAM = None
ZOOM0, CAM_DX, CAM_DY = 1.18, 10.0, 0.0


def cam_at(t):
    global CAM
    if CAM is None:
        CAM = build_camera()
    ts, cxs, cys = CAM
    i = min(len(ts) - 1, max(0, int(round(t * FPS))))
    zoom = ZOOM0 + 0.06 * ease_io((t - 17.0) / 4.0)
    return st.Cam(cxs[i] + CAM_DX, cys[i] + CAM_DY, zoom=zoom, ax=540, ay=980)


# ================================================================ desenho
CURTAIN = None


def lit_fn(smax, t, final=False):
    base = flights.lit_from_progress(smax, ahead=1.1, soft=1.0)
    if not final:
        return base
    k = t - T_TOP

    def f(n):
        wave = clamp((k * 28.0 - (n - TOP)) / 2.0) if k > 0 else 0.0
        return max(base(n), wave)
    return f


def boost_fn(t):
    k = t - T_TOP
    if k <= 0:
        return lambda n: 0.0
    c = k * 55.0

    def f(n):
        wv = math.exp(-((n - c) / 3.0) ** 2) * 0.8
        hold = 0.22 * ease_io(k / 0.8) if n <= TOP + 12 else 0.0
        return max(wv, hold)
    return f


def draw_char(ctx, p, f, z, style):
    ctx.save()
    ctx.translate(*ob.char_offset(z))
    J = rig.solve(p, f)
    rig.contact_shadow(ctx, J, st.ground)
    rig.draw(ctx, p, style, f=f, J=J)
    ctx.restore()
    zx, zy = ob.char_offset(z)
    return J, (zx, zy)


def render(t, grain=True):
    global CURTAIN
    if CURTAIN is None:
        CURTAIN = flights.curtain_tile()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    cam = cam_at(t)
    # fundo: cortinas (parallax lento)
    flights.draw_curtains(ctx, CURTAIN, cam.cx * 0.18, W, H)

    pT, fT = pose_T(t)
    pO, fO = pose_O(t)
    pD, fD = pose_D(t)
    smax_D = s_D(t)
    smax_O = s_O(min(t, T_O2 + 0.45))

    ctx.save()
    cam.apply(ctx)
    ob.floor(ctx, cam)
    # escada rolante + TALENT + vidro da frente
    ESC.draw_back(ctx, cam, off=esc_off(t), t=t, plate_glow=1.0)
    JT, oT = draw_char(ctx, pT, fT, Z_T, STY_T)
    ESC.draw_front(ctx, cam)
    # escada da OBSESSION
    STAIRS_O.draw(ctx, cam, lit=flights.lit_from_progress(smax_O, ahead=1.1, soft=1.0))
    n_o = max(0, int(math.floor(smax_O + 0.3)))
    gx, gy = ob.P(Z_O, STAIRS_O.ytop(n_o), (n_o + 0.5) * ZRUN)
    ob.char_glow(ctx, gx, gy, inten=(0.9 if t < T_O2 + 1 else 0.55) * clamp(smax_O + 1.0))
    JO, oO = draw_char(ctx, pO, fO, Z_O, STY_O)
    # escada da DISCIPLINE
    final = t > T_TOP
    STAIRS_D.draw(ctx, cam, lit=lit_fn(smax_D, t, final), boost=boost_fn(t))
    n_d = max(0, int(math.floor(smax_D + 0.3)))
    gx, gy = ob.P(Z_D, STAIRS_D.ytop(n_d), (min(n_d, TOP + 3) + 0.5) * ZRUN)
    ob.char_glow(ctx, gx, gy, inten=clamp(smax_D + 1.0))
    # luz dourada a cair de cima no topo
    kb = ease_io((t - T_TOP - 0.15) / 0.6)
    if kb > 0:
        zf = (s_D(DUR) + 0.55) * ZRUN
        bx, by = ob.P(Z_D, (TOP + 1) * YRISE, zf)
        ob.beam(ctx, bx, by, kb, top_y=by - 2600, w_top=70, w_bot=150, t=t)
        ob.pool(ctx, bx, by, 170, 40, kb)
    JD, oD = draw_char(ctx, pD, fD, Z_D, STY_D)
    if kb > 0:
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        hx, hy = JD["hc"][0] + oD[0], JD["hc"][1] + oD[1]
        g = cairo.RadialGradient(hx, hy + 60, 0, hx, hy + 60, 210)
        g.add_color_stop_rgba(0, 1.0, 0.85, 0.55, 0.20 * kb)
        g.add_color_stop_rgba(1, 1.0, 0.85, 0.55, 0.0)
        ctx.set_source(g)
        ctx.paint()
        ctx.restore()
    ctx.restore()

    # atmosfera
    st.vignette(ctx, W, H, a=0.55)

    # nomes e falas (ecrã)
    heads, rects = label_layout(t)
    for key in ("T", "O", "D"):
        sx, sy = heads[key]
        # o nome só aparece com a cabeça dentro do quadro (desvanece ao sair)
        vis = clamp(min(sx - 20, 1060 - sx) / 60.0) * clamp((1560 - sy) / 80.0)
        labels.tag(ctx, NAME[key], sx, sy - 22, COL[key], size=33, a=vis)
    for who, txt, t0, t1 in LINES:
        a, sc = labels.pop(t, t0, t1)
        if a <= 0:
            continue
        sx, sy = heads[who]
        dx, dy = _speech_spot(txt, who, t0)
        x = min(max(sx + dx, 60 + _MEAS(txt, 27, 1.6) / 2), 880 - _MEAS(txt, 27, 1.6) / 2)
        labels.tag(ctx, txt, x, sy + dy, _light(COL[who]), size=27, a=a, scale=sc, spacing=1.6)
    # marca
    labels.tag(ctx, "@ThePsychArena", 150, 205, (0.85, 0.85, 0.85), size=22, a=0.55, spacing=1.0, xmin=40)
    if grain:
        add_grain(surf, 2.5, seed=int(t * FPS))
    return surf


_SPOT = {}
_MC = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))


def _MEAS(txt, size, spacing):
    return labels.measure(_MC, txt, size, spacing)


def label_layout(t):
    """Topo da cabeça de cada boneco no ecrã e retângulos dos nomes."""
    cam = cam_at(t)
    heads, rects = {}, []
    for key, fn, z in (("T", pose_T, Z_T), ("O", pose_O, Z_O), ("D", pose_D, Z_D)):
        p, f = fn(t)
        J = rig.solve(p, f)
        hx, hy = rig.head_top(J)
        o = ob.char_offset(z)
        sx, sy = cam.to_screen(hx + o[0], hy + o[1])
        heads[key] = [sx, sy]
    # nomes que se tocam: o de quem está mais acima no ecrã sobe (afastamento contínuo, sem saltos)
    keys = ("T", "O", "D")
    for _ in range(2):
        for i in range(3):
            for j in range(i + 1, 3):
                a, b = keys[i], keys[j]
                wa, wb = _MEAS(NAME[a], 33, 3.96), _MEAS(NAME[b], 33, 3.96)
                ox = (wa + wb) / 2 + 14 - abs(heads[a][0] - heads[b][0])
                dy = heads[a][1] - heads[b][1]
                oy = 40 - abs(dy)
                if ox > 0 and oy > 0:
                    k = min(1.0, ox / 30.0)
                    up = a if dy < 0 else b
                    heads[up][1] -= oy * k
    for key in keys:
        sx, sy = heads[key]
        w = _MEAS(NAME[key], 33, 3.96)
        rects.append((sx - w / 2, sy - 22 - 30, sx + w / 2, sy - 22 + 4))
    return heads, rects


def _speech_spot(txt, who, t0):
    """Deslocamento da fala em relação ao topo da cabeça: por cima do nome; se tocar noutro nome, ao lado da
    cabeça. Decidido uma vez por fala (no instante t0 + 0,3 s), igual em todos os processos."""
    if (who, t0) in _SPOT:
        return _SPOT[(who, t0)]
    t1 = next(l[3] for l in LINES if l[0] == who and l[2] == t0)
    samples = [label_layout(x) for x in np.arange(t0, min(t1, DUR), 0.15)]
    w = _MEAS(txt, 27, 1.6)
    best = (0, -64)
    for dx, dy in ((0, -64), (0, -100), (w / 2 + 64, 10), (-w / 2 - 64, 10), (0, -136), (w / 2 + 64, 50)):
        ok = True
        for heads, rects in samples:
            sx, sy = heads[who]
            x = min(max(sx + dx, 60 + w / 2), 880 - w / 2)
            y = sy + dy
            r = (x - w / 2 - 14, y - 30, x + w / 2 + 14, y + 10)
            if any(not (r[2] < q[0] or r[0] > q[2] or r[3] < q[1] or r[1] > q[3]) for q in rects):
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
    mix.add(sc, 19.58, gain_db=-30)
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
        ts = [0.0, 1.5, 3.0, 4.5, 6.2, 7.6, 8.4, 9.8, 11.0, 12.2, 13.2, 14.2,
              15.0, 16.5, 17.6, 18.6, 19.7, 20.3, 20.8, 21.4, 21.9, 22.3, 22.55, DUR - 1 / FPS]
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
