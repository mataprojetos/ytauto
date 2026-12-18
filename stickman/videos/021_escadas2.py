"""#021 escadas 2 — MOTIVATION vs OBSESSION vs DISCIPLINE em três escadarias IGUAIS (mesma cena 3D do #020 v5).

Enredo (sem falas, sem títulos, sem drop nem pulsação; só história):
- 0 s: os três ao pé das escadas, já a arrancar.
- 0–5 s: MOTIVATION dispara à frente, dois degraus de cada vez, braços a bombar; OBSESSION acompanha-a;
  DISCIPLINE sobe a ritmo constante, um degrau de cada vez.
- ~5–9 s: MOTIVATION abranda e pára; olha para cima para os degraus escuros que faltam, os ombros descaem,
  vira-se e senta-se num degrau de queixo nas mãos. ~10,8 s a DISCIPLINE passa por ela sem olhar.
- ~9–14 s: OBSESSION vai à frente, cada vez mais frenética e cada vez mais lenta; esgota-se a 3 degraus do topo
  e cai de bruços nos degraus, um braço esticado para o topo (tenta levantar-se uma vez e volta a cair).
  ~17,3 s a DISCIPLINE passa por ela ao mesmo ritmo.
- ~19 s: DISCIPLINE chega ao topo: a escada dela fica toda acesa e a luz dourada cai sobre ela.
- Final: lá em baixo a MOTIVATION vira-se, vê a luz, levanta-se de um salto e volta a correr escada acima.
  Corte seco logo a seguir.

Uso: python3 videos/021_escadas2.py [--sheet] [--frames 0,5.2,...] [--jobs 4] [--name ...] [--audio]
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

# três escadarias IGUAIS lado a lado: MOTIVATION à esquerda, OBSESSION ao meio, DISCIPLINE à direita (mais perto)
STAIRS_M = r3d.Flight(0.00, 1.10, TOP, TOP + 5)
STAIRS_O = r3d.Flight(1.12, 2.22, TOP, TOP + 5)
STAIRS_D = r3d.Flight(2.24, 3.34, TOP, TOP + 5)
X_M, X_O, X_D = 0.55, 1.67, 2.79

COL = dict(M=labels.BLUE, O=labels.ORANGE_RED, D=labels.WHITE)
NAME = dict(M="MOTIVATION", O="OBSESSION", D="DISCIPLINE")
KEYS = ("M", "O", "D")


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def stand(x, y, z, yaw=0.0, lean=0.0, head=0.0, spread=0.10, hip=0.86):
    """Pose de pé (pés juntos no degrau a y)."""
    f, r = basis(yaw)
    pel = v(x, y + hip, z)
    fL = v(x, y + 0.07, z) - r * spread + f * 0.04
    fR = v(x, y + 0.07, z) + r * spread - f * 0.02
    nb = pel + v(0, r3d.TORSO, 0)
    hL = nb - v(0, 0.62, 0) - r * 0.22
    hR = nb - v(0, 0.62, 0) + r * 0.22
    return dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, footL=fL, footR=fR, handL=hL, handR=hR, head=head,
                fdirL=f, fdirR=f)


def integ(vfun, t, t0, dt=1 / 240):
    """Integral de vfun entre t0 e t (passo fixo; t ≥ t0)."""
    if t <= t0:
        return 0.0
    n = max(1, int((t - t0) / dt))
    h = (t - t0) / n
    xs = t0 + h * (np.arange(n) + 0.5)
    return float(sum(vfun(x) for x in xs) * h)


# ================================================================ DISCIPLINE (passo constante, nunca muda)
V_D = 1.45
S_D0 = -0.6
TD0 = 19.4
SD0 = S_D0 + V_D * TD0
SD_END = 28.4
TDD = (SD_END - SD0) * 2 / V_D
T_TOP = (TOP - S_D0) / V_D                    # ~19,0 s


def s_D(t):
    if t < TD0:
        return S_D0 + V_D * t
    u = min(t - TD0, TDD)
    return SD0 + V_D * u - V_D / TDD * u * u / 2


def pose_D(t):
    p = r3d.walk(s_D(t), X_D, TOP, lean=0.10, arm=0.20)
    k = ease((t - (TD0 + TDD - 0.2)) / 0.5)
    if k > 0:
        z = np.asarray(p["pel"])[2]
        st = stand(X_D, (TOP + 1) * SH, z, head=-0.35)
        p = r3d.blend(p, st, k)
    return p


# ================================================================ MOTIVATION (dispara, pára, senta-se; volta a correr
# quando vê a luz)
S_M0 = -0.8
V_M = 2.50
T_MA = 5.0                                    # até aqui: dois degraus de cada vez, a toda a força
S_MA = S_M0 + V_M * T_MA
M_STOP = 15                                   # degrau onde pára (fica com os pés aqui)
T_MS = T_MA + 2 * (M_STOP + 0.15 - S_MA) / V_M  # desacelera até parar
T_LOOK0, T_LOOK1 = T_MS + 0.05, T_MS + 0.55   # olha para cima, para os degraus escuros
T_SLUMP = T_MS + 1.15                         # baixa a cabeça, ombros descaem
T_TURN0, T_TURN1 = T_MS + 1.55, T_MS + 2.25   # meia-volta
T_SIT0, T_SIT1 = T_TURN1, T_TURN1 + 0.55      # senta-se, queixo nas mãos
T_SEE = T_TOP + 0.40                          # vê a luz: roda o tronco e levanta a cabeça
T_UP0, T_UP1 = T_SEE + 0.55, T_SEE + 0.95     # salta de pé e vira-se
T_RUN = T_UP1
V_M2 = 3.0
DUR = round(T_RUN + 1.15, 2)                  # corte seco pouco depois de recomeçar a correr


def s_M(t):
    if t < T_MA:
        return S_M0 + V_M * t
    if t < T_MS:
        u = t - T_MA
        L = T_MS - T_MA
        return S_MA + V_M * u - V_M / L * u * u / 2
    if t < T_RUN:
        return M_STOP + 0.15
    u = t - T_RUN
    return M_STOP + 0.15 + V_M2 * u * ease(u / 0.35 + 0.3)


def _sit_M(t):
    zs = (M_STOP + 0.45) * SD
    ys = tread_y(M_STOP, TOP)
    sit = dict(pel=v(X_M, ys + 0.11, zs + 0.02), yaw=math.pi, lean=0.42, roll=0.0, head=0.32,
               footL=v(X_M + 0.13, tread_y(M_STOP - 1, TOP) + 0.07, (M_STOP - 1 + 0.38) * SD),   # virada para
               footR=v(X_M - 0.13, tread_y(M_STOP - 1, TOP) + 0.07, (M_STOP - 1 + 0.30) * SD),   # baixo: L = +x
               fdirL=v(0, 0, -1), fdirR=v(0, 0, -1))
    breathe = math.sin(2 * math.pi * 0.4 * t)
    sit["lean"] += 0.03 * breathe
    J = r3d.solve(dict(sit, handL=sit["pel"], handR=sit["pel"]))
    hd, fwd, rr, tu = J["head"], J["f"], J["r"], J["tu"]
    # queixo nas mãos (cotovelos nos joelhos)
    sit["handL"] = hd - tu * 0.12 + fwd * 0.06 - rr * 0.05
    sit["handR"] = hd - tu * 0.12 + fwd * 0.06 + rr * 0.05
    return sit


def pose_M(t):
    if t < T_MS:
        s = s_M(t)
        k_run = clamp(1 - (t - T_MA) / (T_MS - T_MA))
        run2 = r3d.walk(s, X_M, TOP, lean=0.16, arm=0.34, run=1.0, stride=2)
        run2["head"] -= 0.05
        if t < T_MA:
            return run2
        slow = r3d.walk(s, X_M, TOP, lean=0.10 + 0.10 * k_run, arm=0.14 + 0.16 * k_run, run=0.5 * k_run)
        return r3d.blend(run2, slow, ease((t - T_MA) / 0.6))
    z = (M_STOP + 0.15 + 0.62) * SD
    y = tread_y(M_STOP, TOP)
    if t < T_TURN0:
        last = r3d.walk(M_STOP + 0.15, X_M, TOP, lean=0.10, arm=0.14, run=0.0)
        st = stand(X_M, y, z - 0.08, head=-0.10)
        p = r3d.blend(last, st, ease((t - T_MS) / 0.35))
        # olha para cima (degraus escuros que faltam)
        look = dict(p)
        look["head"] = -1.0
        look["lean"] = -0.22
        look["pel"] = np.asarray(p["pel"]) + v(0, 0, -0.04)
        p = r3d.blend(p, look, ease((t - T_LOOK0) / (T_LOOK1 - T_LOOK0)))
        # ombros descaem: cabeça em baixo, tronco curvado, braços pendurados
        slump = dict(p)
        slump["head"] = 0.55
        slump["lean"] = 0.30
        slump["pel"] = np.asarray(p["pel"]) + v(0, -0.04, 0)
        f, r = basis(0.0)
        nb = np.asarray(slump["pel"]) + v(0, r3d.TORSO, 0)
        slump["handL"] = nb - v(0, 0.66, 0) - r * 0.17 + f * 0.12
        slump["handR"] = nb - v(0, 0.66, 0) + r * 0.17 + f * 0.12
        return r3d.blend(p, slump, ease((t - T_SLUMP) / 0.45))
    sit = _sit_M(t)
    if t < T_SIT1:
        k = ease((t - T_TURN0) / (T_TURN1 - T_TURN0))
        yaw = math.pi * k
        turned = stand(X_M, y, z - 0.08 - 0.08 * k, yaw=yaw, lean=0.25, head=0.45)
        if t < T_TURN1:
            return turned
        return r3d.blend(turned, sit, ease((t - T_SIT0) / (T_SIT1 - T_SIT0)))
    if t < T_SEE:
        return sit
    # vê a luz no topo: roda o tronco para trás e levanta a cabeça
    see = dict(sit)
    see["yaw"] = math.pi - 1.25
    see["head"] = -0.55
    see["lean"] = 0.05
    fs, rs = basis(see["yaw"])
    see["handL"] = np.asarray(see["pel"]) - rs * 0.26 - fs * 0.05 + v(0, -0.08, 0)   # mãos no degrau, a apoiar
    see["handR"] = np.asarray(see["pel"]) + rs * 0.26 - fs * 0.05 + v(0, -0.08, 0)
    p = r3d.blend(sit, see, ease((t - T_SEE) / 0.35))
    if t < T_UP0:
        return p
    # salta de pé, braços para cima, vira-se para a escada
    up = stand(X_M, y, z - 0.10, yaw=0.0, lean=-0.05, head=-0.5)
    up["pel"] = np.asarray(up["pel"]) + v(0, 0.10, 0)
    f, r = basis(0.0)
    nb = np.asarray(up["pel"]) + v(0, r3d.TORSO, 0)
    up["handL"] = nb + v(0, 0.40, 0) - r * 0.25 + f * 0.10
    up["handR"] = nb + v(0, 0.48, 0) + r * 0.22 + f * 0.12
    up["footL"] = np.asarray(up["footL"]) + v(0, 0.10, 0)
    up["footR"] = np.asarray(up["footR"]) + v(0, 0.08, 0)
    k_up = ease((t - T_UP0) / (T_UP1 - T_UP0))
    mid = dict(up)
    mid["yaw"] = (math.pi - 1.25) * (1 - k_up)
    if t < T_UP1:
        return r3d.blend(p, mid, ease(k_up * 1.4))
    run = r3d.walk(s_M(t), X_M, TOP, lean=0.22, arm=0.40, run=1.0, stride=2)
    run["head"] -= 0.15
    return r3d.blend(up, run, ease((t - T_RUN) / 0.25))


# ================================================================ OBSESSION (cada vez mais frenética e mais lenta;
# cai de bruços a 3 degraus do topo, um braço esticado para o topo)
S_O0 = -0.9
V_O0, V_O1 = 2.10, 1.00
T_OA = 4.5
N_COL = 24                                    # degrau onde cai


def v_O(t):
    if t < T_OA:
        return V_O0
    return max(V_O1, V_O0 - (V_O0 - V_O1) * (t - T_OA) / 9.5)


_SO_T = np.arange(0, 30, 1 / 120)
_SO_S = S_O0 + np.concatenate([[0], np.cumsum([v_O(x + 1 / 240) / 120 for x in _SO_T[:-1]])])
T_COL = float(np.interp(N_COL + 0.2, _SO_S, _SO_T))     # ~14 s
T_DOWN = T_COL + 0.75                         # já deitado
T_PUSH0, T_PUSH1 = T_DOWN + 1.0, T_DOWN + 2.1  # tenta levantar-se e volta a cair


def s_O(t):
    return float(np.interp(min(t, T_COL), _SO_T, _SO_S))


def frenzy(t):
    return clamp((t - 6.0) / (T_COL - 6.0))


def prone(t, push=0.0):
    """De bruços nos degraus, cabeça para o topo, braço direito esticado para o topo."""
    us = r3d.norm(v(0, SH, SD))                # ao longo da escada (para cima)
    no = v(0, us[2], -us[1])                   # perpendicular, para fora dos degraus
    zp = (N_COL + 0.55) * SD
    base = v(X_O, SH * zp / SD + SH, zp)       # linha dos narizes
    pel = base + no * 0.12
    lean = math.atan2(us[2], us[1]) - 0.35 * push
    p = dict(pel=pel + no * 0.10 * push, yaw=0.0, lean=lean, roll=0.08, head=-0.25 - 0.35 * push)
    for side, sg in (("L", -1), ("R", 1)):
        hip = pel + v(sg * r3d.HIP_W, 0, 0)
        foot = hip - us * 0.86 + no * 0.02 + v(sg * 0.05, 0, 0)
        p["foot" + side] = foot
        p["knee_t" + side] = (hip + foot) / 2 - no * 0.12
        p["fdir" + side] = v(0, -0.6, -0.4)
    J = r3d.solve(dict(p, handL=pel, handR=pel))
    shR, shL = J["shR"], J["shL"]
    tremble = 0.012 * math.sin(2 * math.pi * 7.0 * t)
    reach = 0.56 - 0.12 * push
    p["handR"] = shR + us * reach + no * (0.03 + tremble) + v(0.04, 0, 0)
    p["handL"] = shL + us * 0.05 - no * 0.02 + v(-0.16, 0, 0) + no * 0.25 * push
    return p


def pose_O(t):
    if t < T_COL:
        fz = frenzy(t)
        s = s_O(t)
        p = r3d.walk(s, X_O, TOP, lean=0.14 + 0.12 * fz, arm=0.28 + 0.22 * fz, run=0.85 + 0.15 * fz)
        # frenética: cabeça a abanar, tronco a cambalear de lado
        p["head"] += -0.05 + 0.18 * fz * math.sin(2 * math.pi * 3.1 * t)
        p["roll"] = p.get("roll", 0.0) + 0.10 * fz * math.sin(2 * math.pi * 1.3 * t)
        return p
    pr = prone(t)
    if t < T_DOWN:
        # pernas cedem e cai para a frente, mãos à frente
        # pernas cedem: cai de joelhos e mãos (como a gatinhar) e depois estende-se de bruços
        p0 = r3d.walk(s_O(T_COL), X_O, TOP, lean=0.26, arm=0.5, run=1.0)
        k = (t - T_COL) / (T_DOWN - T_COL)
        buck = r3d.crawl(N_COL - 0.6, X_O, TOP)
        buck["head"] = 0.2
        mid = r3d.blend(p0, buck, ease(k * 2.4))
        return r3d.blend(mid, pr, ease((k - 0.45) / 0.55))
    push = 0.0
    if T_PUSH0 < t < T_PUSH1:
        u = (t - T_PUSH0) / (T_PUSH1 - T_PUSH0)
        push = math.sin(math.pi * min(1.0, u * 1.25)) ** 2 * (1 if u < 0.8 else 1 - (u - 0.8) / 0.2 * 0.0)
        push *= 1 - ease((u - 0.65) / 0.2)                  # as forças falham: cai de repente
    p = prone(t, push)
    # ofegante
    pant = math.sin(2 * math.pi * 1.6 * t)
    p["pel"] = np.asarray(p["pel"]) + v(0, 0.008 * pant, 0)
    p["head"] += 0.05 * pant
    # no fim levanta a cabeça para a luz
    k_l = ease((t - (T_TOP + 0.3)) / 0.6)
    p["head"] -= 0.35 * k_l
    return p


# ================================================================ câmara (como no #020)
CAM_OFF = v(12.4, 6.6, -14.0)
FOV = 31.0


def anchors(t):
    return {key: np.asarray(fn(t)["pel"]) + v(0, 0.3, 0) for key, fn in (("M", pose_M), ("O", pose_O),
                                                                          ("D", pose_D))}


def build_camera():
    n = int(DUR * FPS) + 1
    ts = np.arange(n) / FPS
    tg = np.zeros((n, 3))
    sp = np.zeros(n)
    for i, t in enumerate(ts):
        a = anchors(t)
        pts = np.array(list(a.values()))
        tg[i] = pts.mean(0)
        sp[i] = float(np.linalg.norm(pts.max(0) - pts.min(0)))
    sig = 0.6 * FPS
    rad = int(3 * sig)
    ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sig) ** 2)
    ker /= ker.sum()
    sm = lambda a: np.convolve(np.pad(a, rad, mode="edge"), ker, "valid")  # noqa: E731
    out = np.stack([sm(tg[:, j]) for j in range(3)], 1)
    return ts, out, sm(sp)


CAM = None


def cam_at(t):
    global CAM
    if CAM is None:
        CAM = build_camera()
    ts, tg, sp = CAM
    i = min(len(ts) - 1, max(0, int(round(t * FPS))))
    tgt = tg[i] + v(-0.3, -0.2, 0.4)
    zoom = 0.92 + 0.42 * ease((sp[i] - 2.4) / 4.6)        # recua quando se separam (os três sempre no quadro)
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


def step_glow(ctx, cam, x, smax, k=1.0, r=1.1):
    n = max(0, int(math.floor(smax + 0.3)))
    r3d.glow(ctx, cam, v(x, tread_y(n, TOP), (min(n, TOP + 3) + 0.5) * SD), r, clamp(smax + 1.0) * k)


def render(t, grain=True):
    global CURTAIN
    if CURTAIN is None:
        CURTAIN = flights.curtain_tile()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    cam = cam_at(t)
    flights.draw_curtains(ctx, CURTAIN, cam.pos[2] * 18.0 - cam.pos[0] * 10.0, W, H)
    r3d.floor(ctx, cam)
    pM, pO, pD = pose_M(t), pose_O(t), pose_D(t)
    # MOTIVATION
    smax_M = s_M(t)
    STAIRS_M.draw(ctx, cam, lit=lit_from(smax_M))
    k_rest = 1.0 - 0.55 * ease((t - T_MS) / 1.5) + 0.55 * ease((t - T_RUN) / 0.4)
    step_glow(ctx, cam, X_M, smax_M, k_rest)
    JM = draw_char(ctx, cam, pM)
    # OBSESSION
    smax_O = s_O(t)
    STAIRS_O.draw(ctx, cam, lit=lit_from(smax_O))
    step_glow(ctx, cam, X_O, smax_O, 1.0 - 0.5 * ease((t - T_COL) / 1.5))
    JO = draw_char(ctx, cam, pO)
    # DISCIPLINE
    smax_D = s_D(t)
    STAIRS_D.draw(ctx, cam, lit=lit_D(t), boost=boost_D(t))
    step_glow(ctx, cam, X_D, smax_D, 1.0, r=1.2)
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
    heads = label_layout(t, dict(M=JM, O=JO, D=JD), cam)
    for key in KEYS:
        sx, sy = heads[key]
        vis = clamp(min(sx - 20, 1060 - sx) / 60.0) * clamp((1560 - sy) / 80.0) * clamp((sy - 160) / 60.0)
        labels.tag(ctx, NAME[key], sx, sy - 20, COL[key], size=34, a=vis)
    if grain:
        add_grain(surf, 2.5, seed=int(t * FPS))
    return surf


_MC = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))


def _meas(txt):
    return labels.measure(_MC, txt, 34, 4.08)


def label_layout(t, Js, cam):
    """Nomes por cima das cabeças; os que se tocam afastam-se na vertical de forma contínua."""
    heads = {k: list(cam.px(r3d.head_top(J))) for k, J in Js.items()}
    for _ in range(3):
        for i in range(3):
            for j in range(i + 1, 3):
                a, b = KEYS[i], KEYS[j]
                ox = (_meas(NAME[a]) + _meas(NAME[b])) / 2 + 14 - abs(heads[a][0] - heads[b][0])
                dy = heads[a][1] - heads[b][1]
                oy = 42 - abs(dy)
                if ox > 0 and oy > 0:
                    k = min(1.0, ox / 30.0)
                    up = a if dy < 0 else b
                    heads[up][1] -= oy * k
    return heads


# ================================================================ som (efeitos mínimos, sem música)
def footfalls(sfun, t0, t1, every=1.0, off=0.3):
    """Instantes em que s(t) passa por k*every + off (um pé a pousar)."""
    ts = np.arange(t0, t1, 1 / 600)
    ss = np.array([sfun(x) for x in ts])
    ph = np.floor((ss - off) / every)
    idx = np.nonzero(np.diff(ph) > 0)[0]
    return [float(ts[i + 1]) for i in idx]


def build_audio(path):
    from lib import sfx
    SR = sfx.SR
    mix = sfx.Mix(DUR + 0.5)
    rng = np.random.default_rng(21)

    def tap(dur=0.07, lo=90, hi=1400, seed=0):
        m = int(dur * SR)
        nz = np.random.default_rng(seed).standard_normal(m).astype(np.float32)
        return sfx._band(nz, lo, hi, 2) * sfx._env(m, 0.001, 0.018)

    k = 0
    # DISCIPLINE: um passo leve por degrau, sempre igual, até parar no topo
    for tn in footfalls(s_D, 0.0, min(DUR, TD0 + TDD)):
        mix.add(tap(seed=k), tn, gain_db=-28 + rng.uniform(-1.5, 1.0))
        k += 1
    # MOTIVATION: passadas largas (dois degraus) e depois passos a abrandar
    for tn in footfalls(s_M, 0.0, T_MS, every=1.0, off=0.6):
        mix.add(tap(0.08, 70, 1800, seed=100 + k), tn, gain_db=-26 + rng.uniform(-2, 1.0))
        k += 1
    # senta-se (pancadinha surda)
    mix.add(sfx.thud(0.3, freq=120, seed=4), T_SIT0 + 0.35, gain_db=-30)
    # OBSESSION: a correr até cair
    for tn in footfalls(s_O, 0.0, T_COL - 0.05, every=1.0, off=0.6):
        mix.add(tap(0.08, 80, 2000, seed=300 + k), tn, gain_db=-27 + rng.uniform(-2, 1.0))
        k += 1
    # queda de bruços: joelhos e depois o peito
    mix.add(sfx.thud(0.4, freq=105, seed=7), T_COL + 0.30, gain_db=-22)
    mix.add(sfx.thud(0.5, freq=80, seed=8), T_COL + 0.62, gain_db=-19)
    # tenta levantar-se e volta a cair (pancada mais leve)
    mix.add(sfx.thud(0.35, freq=95, seed=9), T_PUSH0 + 0.86 * (T_PUSH1 - T_PUSH0), gain_db=-26)
    # luz dourada no topo: acorde quente que cresce devagar
    m = int((DUR - T_TOP) * SR) + 1
    tl = np.arange(m) / SR
    env_ = np.clip(tl / 0.9, 0, 1) ** 1.5
    chord = sum(a * np.sin(2 * np.pi * f * tl + i) for i, (f, a) in
                enumerate(((220.0, 1.0), (329.6, 0.7), (440.0, 0.55), (554.4, 0.35), (880.0, 0.12))))
    chord *= (1 + 0.15 * np.sin(2 * np.pi * 4.5 * tl)) * env_
    mix.add(chord.astype(np.float32) / 2.7, T_TOP + 0.1, gain_db=-23)
    # MOTIVATION recomeça a correr (passos rápidos e mais presentes)
    for tn in footfalls(s_M, T_RUN, DUR, every=1.0, off=0.6):
        mix.add(tap(0.08, 70, 1800, seed=500 + k), tn, gain_db=-24 + rng.uniform(-1.5, 1.0))
        k += 1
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
    ap.add_argument("--name", default="021_escadas2_v2")
    ap.add_argument("--audio", action="store_true", help="só refaz o som e a montagem")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    print(f"DUR {DUR}  T_MS {T_MS:.2f}  T_COL {T_COL:.2f}  T_TOP {T_TOP:.2f}  T_RUN {T_RUN:.2f}")
    if a.frames:
        ts = [float(x) for x in a.frames.split(",")]
        sheet(ts, os.path.join(OUT, f"{a.name}_check.png"), cols=min(4, len(ts)), scale=0.32)
        return
    if a.sheet:
        ts = [0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 8.8, 9.4, 10.0, 10.5, 11.0, 12.0,
              13.0, 14.0, 14.4, 15.0, 16.2, 17.3, 18.3, 19.2, 19.8, 20.4, 20.8, DUR - 1 / FPS]
        sheet(ts, os.path.join(OUT, f"{a.name}_folha.png"), cols=6, scale=0.25)
        return
    tmp = os.path.join(OUT, "_tmp021")
    os.makedirs(tmp, exist_ok=True)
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
