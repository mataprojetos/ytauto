"""#024 The Herd — plano de cima (quase zenital), um só plano contínuo.

Dois amigos (YOU branco; BRO branco com boné vermelho virado para trás) param no meio de uma manada cinzenta que
marcha em sincronia, batem os punhos e saem da estrada para a erva. Porta dos investidores a bater-lhes na cara,
noite a dormir à chuva à porta de uma garagem, garagem com um portátil, luzes apagam-se, YOU desiste, BRO puxa-o
para cima. No drop (14,69 s, X-COOL no 0) a garagem dispara para cima até ser um arranha-céus "OFFROAD" com eles no
telhado e a estrada da manada passa a acabar na porta deles. Fim: punho com punho no topo; corte seco.

    python3 videos/024_herd.py --keys            # frames-chave em out/024_keys/
    python3 videos/024_herd.py --frames 0.6,13.8 # frames soltos
    python3 videos/024_herd.py                   # vídeo final (4 processos) + muda + pré-visualização
"""
import argparse
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np
from scipy.interpolate import PchipInterpolator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib2 import r3d, topdown as td           # noqa: E402
from lib2.hands import draw_hand              # noqa: E402
from lib2.r3d import v                        # noqa: E402

W, H, FPS = 1080, 1920, 30
HW, HH = W // 2, H // 2
VER = "024_herd_v1"
OUT = os.path.join(ROOT, "out")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")

# batidas reais da X-COOL a começar no 0 (lib/beats.py: 83,35 BPM, drop 14,69 s)
B0, PER = 0.293, 60 / 83.35
DROP = 14.69
DUR = 21.89 + 1 / FPS            # corte seco na batida 30 (21,89 s)
NF = int(round(DUR * FPS))


def B(k):
    return B0 + k * PER


ease, ramp = td.ease, td.ramp


def lerp(a, b, k):
    return a + (b - a) * k


def pulse(t, t0, dec=0.12):
    return math.exp(-(t - t0) / dec) if t >= t0 else 0.0


def beat_pulse(t, dec=0.14):
    k = math.floor((t - B0) / PER)
    return math.exp(-(t - B(k)) / dec) if k >= 0 else 0.0


# ---------------------------------------------------------------- cores
WHITE = (0.975, 0.975, 0.97)
WHITE_FAR = (0.86, 0.86, 0.88)
LINE = (0.02, 0.02, 0.025)
GREY = (0.56, 0.57, 0.60)
GREY_FAR = (0.47, 0.48, 0.51)
GREY_LINE = (0.13, 0.13, 0.15)
RED_CAP = (0.88, 0.10, 0.12)
GOLD = (1.0, 0.66, 0.10)

# ---------------------------------------------------------------- mundo (m)
ROAD = (0.0, 9.0)
NC = 9
COLS = [0.75 + i * 0.94 for i in range(NC)]
ROW = 1.05
H_STRIDE = 0.70
V = H_STRIDE / PER               # 1 passo por batida (~0,97 m/s)

OFFICE = (-4.6, -2.2, 0.0, 3.8, 2.6, 6.6)          # x0 x1 y0 y1 z0 z1 (fachada leste com a porta)
DOOR_Z = (4.0, 4.9)                                # porta na fachada x = -2.2, dobradiça em z = 4.9
GAR = (-4.6, -0.4, 9.2, 14.0)                      # garagem: x0 x1 z0 z1 (frente a sul, z0)
GAR_OPEN = (-3.6, -1.2)
GAR_H = 2.6
SKY = (-7.4, -0.3, 9.2, 19.0)                      # arranha-céus (fachada sul fixa = frente da garagem)
HB = 30.0                                           # altura do telhado
SKY_DOOR = (-4.2, -1.6)
T_GROW = 0.95


def grow(t):
    u = (t - DROP) / T_GROW
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return 1 - (1 - u) ** 3 + 0.04 * math.sin(math.pi * u) * (1 - u)


def roof_y(t):
    return HB * grow(t)


# ---------------------------------------------------------------- trajetos dos dois
def zmarch(t):
    return V * (t - B0)


P_KEYS = [(-1.5, 2.63, zmarch(-1.5)), (0.0, 2.63, zmarch(0.0)), (0.18, 2.63, -0.075), (B0, 2.63, 0.0),
          (0.6, 2.63, 0.02), (2.0, 2.63, 0.02), (2.9, 2.60, 0.02), (3.6, 1.55, 0.30), (4.3, 0.25, 0.75),
          (5.0, -0.95, 1.55), (5.5, -1.30, 2.85), (6.0, -1.55, 4.35), (7.49, -1.55, 4.35), (7.62, -1.12, 4.25),
          (7.95, -1.05, 4.20), (8.10, -1.08, 4.30), (8.65, -1.30, 7.05), (9.95, -1.30, 7.05), (10.15, -1.30, 7.6), (10.35, -1.40, 8.1),
          (11.05, -2.70, 11.2), (11.25, -2.75, 11.45), (12.60, -2.75, 11.45), (12.95, -3.25, 10.95),
          (14.40, -3.25, 10.95), (14.69, -2.95, 10.95), (25.0, -2.95, 10.95)]
P_YAW = [(-1.5, 0.0), (2.0, 0.0), (2.40, 1.57), (2.75, 1.57), (3.05, -1.9), (4.6, -1.6), (5.1, -0.4),
         (5.6, 0.0), (5.75, -0.2), (6.05, -1.5708), (7.9, -1.5708), (8.25, 0.0), (10.1, 0.0), (10.3, -0.3),
         (11.05, 0.0), (12.6, 0.0), (12.95, 1.5708), (16.0, 1.5708), (16.5, math.pi), (20.45, math.pi),
         (20.85, 1.5708), (25.0, 1.5708)]
B_KEYS = [(-1.5, 3.57, zmarch(-1.5)), (0.0, 3.57, zmarch(0.0)), (0.18, 3.57, -0.075), (B0, 3.57, 0.0),
          (0.6, 3.57, -0.02), (2.0, 3.57, -0.02), (3.0, 3.55, -0.02), (3.7, 2.45, 0.05), (4.4, 1.05, 0.40),
          (5.1, -0.25, 1.05), (5.6, -0.55, 2.55), (6.05, -0.80, 3.95), (7.49, -0.80, 3.95), (7.62, -0.65, 3.95),
          (7.95, -0.62, 4.10), (8.15, -0.60, 4.25), (8.70, -0.55, 6.95), (9.95, -0.55, 6.95), (10.15, -0.55, 7.5),
          (10.35, -0.70, 8.0), (11.10, -1.85, 11.2), (11.28, -1.85, 11.45), (12.90, -1.85, 11.45),
          (13.10, -1.90, 11.25), (13.40, -1.85, 10.95), (14.40, -1.85, 10.95), (14.69, -1.82, 10.95),
          (25.0, -1.82, 10.95)]
B_YAW = [(-1.5, 0.0), (2.0, 0.0), (2.40, -1.57), (2.75, -1.57), (3.10, -1.9), (4.7, -1.5), (5.2, -0.3),
         (5.6, 0.0), (5.9, -0.5), (6.05, -1.2), (7.9, -1.2), (8.3, 0.0), (10.1, 0.0), (10.3, -0.35), (11.1, 0.0),
         (12.9, 0.0), (13.1, -0.8), (13.4, -1.5708), (16.05, -1.5708), (16.55, -math.pi), (20.45, -math.pi),
         (20.85, -1.5708), (25.0, -1.5708)]
TP = td.Track(P_KEYS, P_YAW, stride=0.70, s0=0.5, s_at=B0)
TB = td.Track(B_KEYS, B_YAW, stride=0.70, s0=0.5, s_at=B0)

# ---------------------------------------------------------------- manada: simulação de encontrões (pré-drop)
SIM_J = np.arange(-16, 4)
SIM_DT = 1 / 120
SIM_T = np.arange(0.0, 9.0 + SIM_DT, SIM_DT)


def _simulate():
    ii, jj = np.meshgrid(np.arange(NC), SIM_J)
    ii, jj = ii.ravel(), jj.ravel()
    n = len(ii)
    slot_x = np.array(COLS)[ii]
    off = np.zeros((n, 2))
    vel = np.zeros((n, 2))
    OFF = np.zeros((len(SIM_T), n, 2), np.float32)
    jost = np.zeros((len(SIM_T), 2, 2), np.float32)
    for k, t in enumerate(SIM_T):
        sx = slot_x
        sz = jj * ROW + V * t
        px = sx + off[:, 0]
        pz = sz + off[:, 1]
        F = -14.0 * off - 5.5 * vel
        for q, tr in enumerate((TP, TB)):
            x, z = tr.pos(t)
            dx, dz = px - x, pz - z
            d = np.hypot(dx, dz) + 1e-6
            R = 0.90
            push = np.clip(R - d, 0, None)
            F[:, 0] += 120 * push * dx / d
            F[:, 1] += 120 * push * dz / d
            jost[k, q, 0] = float(np.sum(-push * dx / d))
            jost[k, q, 1] = float(np.sum(-push * dz / d))
        # vizinhos (só os perto)
        D = np.hypot(px[:, None] - px[None, :], pz[:, None] - pz[None, :]) + np.eye(n) * 9
        near = np.clip(0.62 - D, 0, None)
        ux = (px[:, None] - px[None, :]) / D
        uz = (pz[:, None] - pz[None, :]) / D
        F[:, 0] += 60 * np.sum(near * ux, 1)
        F[:, 1] += 60 * np.sum(near * uz, 1)
        vel += F * SIM_DT
        off += vel * SIM_DT
        off = np.clip(off, -1.3, 1.3)
        OFF[k] = off
    return ii, jj, OFF, jost


SIM_I, SIM_JJ, SIM_OFF, SIM_JOST = _simulate()
SIM_INDEX = {(int(i), int(j)): k for k, (i, j) in enumerate(zip(SIM_I, SIM_JJ))}
# encontrões nos dois, suavizados
_k = np.exp(-np.arange(0, 40) / 10.0)
_k /= _k.sum()
JOST = np.stack([np.stack([np.convolve(SIM_JOST[:, q, a], _k)[:len(SIM_T)] for a in range(2)], 1)
                 for q in range(2)], 1)


def sim_off(i, j, t):
    k = SIM_INDEX.get((i, j))
    if k is None or t < 0:
        return 0.0, 0.0
    if t >= SIM_T[-1]:
        return 0.0, 0.0
    f = t / SIM_DT
    a = int(f)
    w = f - a
    o = SIM_OFF[a, k] * (1 - w) + SIM_OFF[min(a + 1, len(SIM_T) - 1), k] * w
    return float(o[0]), float(o[1])


def jostle(q, t):
    if t < 0 or t >= SIM_T[-1]:
        return 0.0, 0.0
    a = int(t / SIM_DT)
    j = JOST[a, q]
    return float(j[0]), float(j[1])


# membros da manada que apontam/riem quando os dois saem
def _mockers():
    out = []
    t = 4.5
    px, pz = TP.pos(t)
    cand = []
    for (i, j), k in SIM_INDEX.items():
        if i > 2:
            continue
        z = j * ROW + V * t
        d = math.hypot(COLS[i] - px, z - pz)
        if 1.0 < d < 3.6:
            cand.append((d, i, j))
    cand.sort()
    kinds = ["point", "laugh", "point", "laugh", "point"]
    for n, (d, i, j) in enumerate(cand[:5]):
        out.append(((i, j), kinds[n], 3.55 + 0.22 * n))
    return {m[0]: (m[1], m[2]) for m in out}


MOCK = _mockers()

# ---------------------------------------------------------------- manada pós-drop: estrada a acabar na porta
TURN_Z = 4.0
DOOR_X = (SKY_DOOR[0] + SKY_DOOR[1]) / 2


def _bez(p0, p1, p2, p3, u):
    a = (1 - u) ** 3
    b = 3 * (1 - u) ** 2 * u
    c = 3 * (1 - u) * u * u
    d = u ** 3
    return a * p0 + b * p1 + c * p2 + d * p3


def _bez_tab(i):
    xc = COLS[i]
    lat = (xc - 4.5) * 0.26
    p0 = np.array([xc, TURN_Z])
    p1 = np.array([xc, TURN_Z + 3.0])
    p3 = np.array([DOOR_X + lat, SKY[2] + 0.2])
    p2 = np.array([DOOR_X + lat, SKY[2] - 2.6])
    us = np.linspace(0, 1, 200)
    P = np.array([_bez(p0, p1, p2, p3, u) for u in us])
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    return P, L


BEZ = [_bez_tab(i) for i in range(NC)]


def herd_pos_post(i, u):
    """Posição e rumo de um membro com u m de caminho (u = z na estrada reta). None = já entrou."""
    if u <= TURN_Z:
        return COLS[i], u, 0.0
    P, L = BEZ[i]
    s = u - TURN_Z
    if s >= L[-1]:
        return None
    x = float(np.interp(s, L, P[:, 0]))
    z = float(np.interp(s, L, P[:, 1]))
    x2 = float(np.interp(s + 0.2, L, P[:, 0]))
    z2 = float(np.interp(s + 0.2, L, P[:, 1]))
    return x, z, math.atan2(x2 - x, z2 - z)


# ---------------------------------------------------------------- câmara
CAM_KEYS = [  # t, alvo (x, y, z), posição relativa ao alvo (dx, dy, dz)
    (0.0, (3.05, 0.6, 0.85), (0.55, 7.4, -4.0)),
    (2.4, (3.05, 0.6, 0.95), (0.55, 7.1, -3.8)),
    (3.4, (2.05, 0.6, 1.30), (0.70, 7.3, -3.9)),
    (5.0, (-0.35, 0.6, 2.70), (0.95, 7.6, -4.0)),
    (6.1, (-2.75, 0.7, 4.55), (0.95, 7.9, -3.9)),
    (7.6, (-2.70, 0.7, 4.70), (0.95, 7.8, -3.8)),
    (8.6, (-0.95, 0.5, 7.50), (0.95, 7.5, -3.7)),
    (9.9, (-1.10, 0.5, 7.85), (0.95, 7.5, -3.7)),
    (11.2, (-2.05, 0.6, 11.35), (0.95, 7.7, -3.8)),
    (12.6, (-2.20, 0.6, 11.30), (0.90, 7.5, -3.7)),
    (14.45, (-2.40, 0.6, 11.15), (0.80, 7.0, -3.5)),
]
CAM_POST = [  # depois do drop: (t, posição absoluta, alvo absoluto, fov); a altura do telhado soma-se no início
    (DROP, None, None, 62),
    (15.55, (-1.8, HB + 8.6, 6.4), (-2.7, HB + 0.4, 11.6), 60),
    (17.30, (-2.0, HB + 14.0, -5.0), (-3.2, 21.0, 12.0), 54),
    (20.35, (-1.9, HB + 13.4, -4.2), (-3.2, 21.4, 12.0), 54),
    (21.25, (-2.3, HB + 7.0, 5.0), (-2.8, HB - 6.0, 12.0), 58),
    (22.50, (-2.35, HB + 6.8, 5.2), (-2.8, HB - 5.8, 12.0), 58),
]


def _pre_cam(t):
    ks = CAM_KEYS
    ts = [k[0] for k in ks]
    tt = min(max(t, ts[0]), ts[-1])
    T = np.array([np.interp(tt, ts, [k[1][a] for k in ks]) for a in range(3)])
    O = np.array([np.interp(tt, ts, [k[2][a] for k in ks]) for a in range(3)])
    return T, O, 62.0


_PRE_T = np.linspace(-0.5, DROP + 0.5, 800)


def _smooth_pre():
    Ts = np.array([_pre_cam(t)[0] for t in _PRE_T])  # noqa
    Os = np.array([_pre_cam(t)[1] for t in _PRE_T])
    from scipy.ndimage import gaussian_filter1d
    sg = 0.45 / (_PRE_T[1] - _PRE_T[0])
    return gaussian_filter1d(Ts, sg, axis=0, mode="nearest"), gaussian_filter1d(Os, sg, axis=0, mode="nearest")


_PRE_TS, _PRE_OS = _smooth_pre()


def camera(t):
    if t < DROP:
        T = np.array([np.interp(t, _PRE_T, _PRE_TS[:, a]) for a in range(3)])
        O = np.array([np.interp(t, _PRE_T, _PRE_OS[:, a]) for a in range(3)])
        pos, tgt, fov = T + O, T, 62.0
    else:
        T = np.array([np.interp(DROP, _PRE_T, _PRE_TS[:, a]) for a in range(3)])
        O = np.array([np.interp(DROP, _PRE_T, _PRE_OS[:, a]) for a in range(3)])
        p0, g0 = T + O, T
        ks = CAM_POST
        ts = np.array([k[0] for k in ks])
        P = np.array([p0] + [k[1] for k in ks[1:]], float)
        G = np.array([g0] + [k[2] for k in ks[1:]], float)
        F = np.array([k[3] for k in ks], float)
        # início: a câmara sobe com o telhado (o mundo cai por baixo), depois recua e revela
        tt = min(t, ts[-1])
        pos = np.array([PchipInterpolator(ts, P[:, a])(tt) for a in range(3)])
        tgt = np.array([PchipInterpolator(ts, G[:, a])(tt) for a in range(3)])
        fov = float(PchipInterpolator(ts, F)(tt))
        k = 1 - ramp(t, DROP + 0.3, 15.55)
        ry = roof_y(t)
        pos[1] = max(pos[1], ry + 6.0)
        tgt[1] = lerp(tgt[1], ry + 0.6, k * (t < 15.55))
        # empurrão do drop e pulsação curta nas batidas
    cam = td.TopCam.look(pos, tgt, fov)
    if t >= DROP:
        z = 1 + 0.012 * beat_pulse(t, 0.12) + 0.03 * pulse(t, DROP, 0.25)
        cam.focal *= z
    return cam


# ---------------------------------------------------------------- textura do chão
def _noise(n, seed, sigma):
    rng = np.random.default_rng(seed)
    a = rng.standard_normal((n, n))
    F = np.fft.fft2(a)
    fx = np.fft.fftfreq(n)[:, None]
    fy = np.fft.fftfreq(n)[None, :]
    g = np.exp(-(fx ** 2 + fy ** 2) * (sigma ** 2) * 20)
    b = np.real(np.fft.ifft2(F * g))
    b = (b - b.mean()) / (b.std() + 1e-9)
    return b.astype(np.float32)


NZ_FINE = _noise(256, 11, 2.0)
NZ_MID = _noise(256, 12, 9.0)
NZ_BIG = _noise(256, 13, 30.0)


def _samp(tex, x, z, scale):
    n = tex.shape[0]
    i = np.mod((x / scale * n).astype(np.int64), n)
    j = np.mod((z / scale * n).astype(np.int64), n)
    return tex[j, i]


def ground_image(cam, t):
    gx, gz, dist = td.ground_coords(cam, HW, HH)
    ok = np.isfinite(gx)
    X = np.where(ok, gx, 0)
    Z = np.where(ok, gz, 0)
    fp = np.where(ok, dist, 1e3) / (cam.focal / 2)          # metros por píxel (meia resolução)
    wd = np.clip(1 - fp / 0.05, 0, 1)
    wm = np.clip(1 - fp / 0.25, 0, 1)
    nf = _samp(NZ_FINE, X, Z, 6.0) * wd
    nm = _samp(NZ_MID, X, Z, 14.0) * wm
    nb = _samp(NZ_BIG, X, Z, 60.0)
    post = t >= DROP
    # erva escura
    g = np.array([0.105, 0.20, 0.095], np.float32)
    img = g[None, None, :] * (1 + 0.09 * nf[..., None] + 0.06 * nm[..., None] + 0.10 * nb[..., None])
    tuft = np.clip(nf * 0.8 + nm * 0.5 - 0.9, 0, 1)[..., None]
    img = img * (1 - 0.18 * tuft) + np.array([0.16, 0.27, 0.12], np.float32) * 0.0
    # estrada
    z_end = 9.4 if post else 1e9
    road = (X >= ROAD[0]) & (X <= ROAD[1]) & (Z <= z_end)
    asph = np.array([0.255, 0.258, 0.27], np.float32) * (1 + 0.05 * nf + 0.04 * nm)[..., None]
    img = np.where(road[..., None], asph, img)
    curb = road & ((np.abs(X - ROAD[0]) < 0.14) | (np.abs(X - ROAD[1]) < 0.14))
    img = np.where(curb[..., None], np.array([0.58, 0.58, 0.56], np.float32) * (1 + 0.05 * nf)[..., None], img)
    dash = road & (np.abs(X - 4.5) < 0.06) & (np.mod(Z, 3.0) < 1.6)
    img = np.where(dash[..., None], np.array([0.50, 0.49, 0.42], np.float32), img)
    # passeio de terra batida onde os dois andam (erva gasta)
    trail = (~road) & (X > -2.15) & (X < -0.2) & (Z > 1.2) & (Z < 9.3)
    soil = np.array([0.20, 0.18, 0.13], np.float32) * (1 + 0.14 * nf + 0.10 * nm)[..., None]
    k = np.clip(np.minimum(X + 2.15, -0.2 - X) / 0.35, 0, 1) * np.clip(np.minimum(Z - 1.2, 9.3 - Z) / 0.6, 0, 1)
    img = np.where(trail[..., None], img * (1 - 0.8 * k[..., None]) + soil * (0.8 * k[..., None]), img)
    if post:
        plaza = (X > -12.5) & (X < 1.2) & (Z > 7.2) & (Z < 23.0)
        conn = (X >= ROAD[0] - 0.01) & (X <= ROAD[1]) & (Z > 3.0) & (Z <= 9.4)
        conn2 = (X > -4.6) & (X < ROAD[0] + 0.3) & (Z > 6.9) & (Z < 9.4)
        pv = plaza | conn2
        tile = (np.mod(X, 1.2) < 0.05) | (np.mod(Z, 1.2) < 0.05)
        pav = np.array([0.56, 0.54, 0.50], np.float32) * (1 + 0.05 * nf + 0.05 * nm)[..., None]
        pav = np.where(tile[..., None], pav * 0.82, pav)
        img = np.where(pv[..., None], pav, img)
        img = np.where((conn & ~pv)[..., None], asph, img)
    img = np.where(ok[..., None], img, np.array([0.08, 0.10, 0.14], np.float32))
    return img, gx, gz


# ---------------------------------------------------------------- árvores e candeeiros
def _trees():
    rng = np.random.default_rng(5)
    T = []
    for _ in range(400):
        x = rng.uniform(-30, 30)
        z = rng.uniform(-30, 60)
        if -7.6 < x < 11.0 and z < 9.0:
            continue
        if -11.5 < x < 1.5 and 7.0 < z < 23.5:
            continue
        if -1.0 < x < 10.0:
            continue
        if any(math.hypot(x - a, z - b) < 2.4 for a, b, _, _ in T):
            continue
        T.append((x, z, rng.uniform(1.3, 2.1), rng.uniform(3.2, 5.0)))
    return T


TREES = _trees()
LAMPS = [(9.35, z) for z in np.arange(-40, 60, 10.0)]


def draw_tree(ctx, cam, x, z, r, h, seed):
    rng = np.random.default_rng(seed)
    base = cam.px(v(x, 0, z))
    top = v(x, h, z)
    tp = cam.px(top)
    sc = cam.scale(top)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*base)
    ctx.line_to(*tp)
    ctx.set_line_width(max(2, 0.22 * cam.scale(v(x, h * 0.5, z))))
    ctx.set_source_rgb(0.10, 0.07, 0.05)
    ctx.stroke()
    blobs = [(0, 0, 1.0)] + [(rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55), rng.uniform(0.45, 0.7))
                             for _ in range(5)]
    for pad, col in ((0.05 * sc + 2, (0.02, 0.04, 0.02)), (0, None)):
        for bx, bz, br in blobs:
            p = cam.px(v(x + bx * r, h + 0.2 * br, z + bz * r))
            rr = br * r * 0.85 * sc
            if col is None:
                g = cairo.RadialGradient(p[0] - rr * 0.35, p[1] - rr * 0.4, rr * 0.1, p[0], p[1], rr)
                g.add_color_stop_rgb(0, 0.20, 0.36, 0.15)
                g.add_color_stop_rgb(1, 0.09, 0.19, 0.08)
                ctx.set_source(g)
            else:
                ctx.set_source_rgb(*col)
            ctx.arc(p[0], p[1], rr + pad, 0, 2 * math.pi)
            ctx.fill()


def draw_lamp(ctx, cam, x, z, on):
    a = v(x, 0, z)
    b = v(x, 4.2, z)
    c = v(x - 1.3, 4.3, z)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*cam.px(a))
    ctx.line_to(*cam.px(b))
    ctx.line_to(*cam.px(c))
    ctx.set_line_width(max(1.5, 0.12 * cam.scale(b)))
    ctx.set_source_rgb(0.08, 0.08, 0.09)
    ctx.stroke()
    p = cam.px(c)
    rr = 0.22 * cam.scale(c)
    ctx.save()
    ctx.translate(*p)
    ctx.scale(1.0, 0.6)
    ctx.arc(0, 0, rr, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgb(*(lerp(np.array((0.25, 0.25, 0.27)), np.array((1.0, 0.92, 0.7)), on)))
    ctx.fill()


# ---------------------------------------------------------------- caixas do cenário
def _office_deco(t):
    def deco(ctx, cam, box, name, pts):
        x0, x1, y0, y1, z0, z1 = box.b
        if name == "east":
            # janelas
            for zz in (2.95, 5.4, 5.95):
                for yy in (1.0, 2.5):
                    if 3.9 < zz < 5.0:
                        continue
                    q = [v(x1, yy, zz), v(x1, yy, zz + 0.45), v(x1, yy + 0.8, zz + 0.45), v(x1, yy + 0.8, zz)]
                    ctx.new_path()
                    td.poly(ctx, cam, q)
                    ctx.set_source_rgb(0.16, 0.19, 0.24)
                    ctx.fill()
            # porta: vão (escuro ou com luz quando aberta) + folha
            ang = door_angle(t)
            za, zb = DOOR_Z
            q = [v(x1, 0, za), v(x1, 0, zb), v(x1, 2.15, zb), v(x1, 2.15, za)]
            ctx.new_path()
            td.poly(ctx, cam, q)
            k = min(1.0, ang / 0.5)
            ctx.set_source_rgb(*lerp(np.array((0.10, 0.08, 0.07)), np.array((1.0, 0.82, 0.52)), k))
            ctx.fill()
        if name == "top":
            td.plane_text(ctx, cam, "INVESTORS", v((x0 + x1) / 2, y1 + 0.01, 3.3), v(1, 0, 0), v(0, 0, -1),
                          0.27, (0.92, 0.90, 0.84, 1.0))
            ctx.new_path()
            td.poly(ctx, cam, [v(x0 + 0.25, y1 + 0.01, z0 + 0.25), v(x1 - 0.25, y1 + 0.01, z0 + 0.25),
                               v(x1 - 0.25, y1 + 0.01, z1 - 0.25), v(x0 + 0.25, y1 + 0.01, z1 - 0.25)])
            ctx.set_source_rgba(0, 0, 0, 0.25)
            ctx.set_line_width(2)
            ctx.stroke()
    return deco


def door_angle(t):
    """Ângulo da porta (rad, 0 = fechada; abre para fora, para leste)."""
    if t < 6.77:
        return 0.0
    if t < 7.49:
        return 1.45 * td.ease((t - 6.77) / 0.28)
    u = (t - 7.49) / 0.075
    if u < 1:
        return 1.45 * (1 - u * u)
    w = t - 7.49 - 0.075
    return abs(0.10 * math.exp(-w * 9) * math.sin(w * 30))


def door_panel(t):
    ang = door_angle(t)
    x1 = OFFICE[1]
    za, zb = DOOR_Z
    hx, hz = x1, zb
    w = zb - za
    ex, ez = math.sin(ang) * w, -math.cos(ang) * w
    th = 0.06
    nx, nz = math.cos(ang) * th, math.sin(ang) * th
    pts = [v(hx, 0, hz), v(hx + ex, 0, hz + ez), v(hx + ex, 2.15, hz + ez), v(hx, 2.15, hz)]
    return pts, ang


def garage_door_y(t):
    """Altura da parte de baixo da porta de enrolar (0 = fechada, 2,2 = aberta)."""
    return 2.2 * td.ease((t - 9.6) / 0.5)


def scene_boxes(t):
    boxes = []
    post = t >= DROP
    off = td.Box(*OFFICE, col=(0.44, 0.47, 0.52), top=(0.30, 0.32, 0.36), deco=_office_deco(t))
    boxes.append(off)
    if not post:
        x0, x1, z0, z1 = GAR
        wc, wt = (0.56, 0.55, 0.53), (0.66, 0.65, 0.62)
        th = 0.18
        boxes += [td.Box(x0, x1, 0, 0.05, z0, z1, (0.34, 0.33, 0.31)),
                  td.Box(x0, x0 + th, 0, GAR_H, z0, z1, wc, wt),
                  td.Box(x1 - th, x1, 0, GAR_H, z0, z1, wc, wt),
                  td.Box(x0, x1, 0, GAR_H, z1 - th, z1, wc, wt),
                  td.Box(x0, GAR_OPEN[0], 0, GAR_H, z0, z0 + th, wc, wt),
                  td.Box(GAR_OPEN[1], x1, 0, GAR_H, z0, z0 + th, wc, wt),
                  td.Box(GAR_OPEN[0], GAR_OPEN[1], 2.2, GAR_H, z0, z0 + th, wc, wt)]
        gy = garage_door_y(t)
        if gy < 2.18:
            boxes.append(td.Box(GAR_OPEN[0], GAR_OPEN[1], gy, 2.2, z0 + 0.02, z0 + 0.10, (0.62, 0.62, 0.64),
                                deco=_rib_deco))
        # interior: bancada, prateleira, pneus, caixotes, portátil
        boxes += [td.Box(x0 + th, x0 + 0.75, 0, 0.9, 11.4, 13.6, (0.36, 0.26, 0.17), (0.46, 0.34, 0.22)),
                  td.Box(x1 - 0.65, x1 - th, 0, 1.6, 12.2, 13.7, (0.30, 0.30, 0.33), (0.40, 0.40, 0.44)),
                  td.Box(-3.05, -2.45, 0, 0.42, 11.3, 11.75, (0.55, 0.40, 0.24), (0.66, 0.50, 0.30)),   # YOU
                  td.Box(-2.15, -1.55, 0, 0.42, 11.3, 11.75, (0.55, 0.40, 0.24), (0.66, 0.50, 0.30)),   # BRO
                  td.Box(-2.65, -1.95, 0, 0.55, 12.05, 12.55, (0.55, 0.40, 0.24), (0.66, 0.50, 0.30))]  # mesa
    else:
        g = grow(t)
        x0 = lerp(GAR[0], SKY[0], ease(g * 1.15))
        x1 = lerp(GAR[1], SKY[1], ease(g * 1.15))
        z1 = lerp(GAR[3], SKY[3], ease(g * 1.15))
        ry = roof_y(t)
        sky = td.Box(x0, x1, 0, ry, SKY[2], z1, (0.30, 0.36, 0.44), (0.40, 0.40, 0.42), deco=_sky_deco(t),
                     lw=0.012)
        boxes.append(sky)
        boxes += roof_props(t, x0, x1, z1, ry)
    return boxes


def _rib_deco(ctx, cam, box, name, pts):
    if name != "south":
        return
    x0, x1, y0, y1, z0, z1 = box.b
    ctx.set_line_width(max(1, 0.02 * cam.scale(box.center())))
    ctx.set_source_rgba(0.2, 0.2, 0.22, 0.6)
    y = y1 - 0.18
    while y > y0 + 0.05:
        ctx.move_to(*cam.px(v(x0, y, z0)))
        ctx.line_to(*cam.px(v(x1, y, z0)))
        y -= 0.18
    ctx.stroke()


def roof_props(t, x0, x1, z1, ry):
    k = ramp(t, DROP + 0.5, DROP + 0.85)
    if k <= 0:
        return []
    out = []
    pc, pt = (0.55, 0.56, 0.58), (0.68, 0.69, 0.70)
    th = 0.35
    hpar = 0.9 * k
    z0 = SKY[2]
    out += [td.Box(x0, x1, ry, ry + hpar, z0, z0 + th, pc, pt),
            td.Box(x0, x1, ry, ry + hpar, z1 - th, z1, pc, pt),
            td.Box(x0, x0 + th, ry, ry + hpar, z0, z1, pc, pt),
            td.Box(x1 - th, x1, ry, ry + hpar, z0, z1, pc, pt)]
    ac = (0.62, 0.63, 0.66)
    out += [td.Box(-6.8, -5.4, ry, ry + 1.1 * k, 16.6, 18.0, ac, (0.74, 0.75, 0.78)),
            td.Box(-4.9, -3.5, ry, ry + 1.1 * k, 16.6, 18.0, ac, (0.74, 0.75, 0.78)),
            td.Box(-1.8, -1.0, ry, ry + 2.2 * k, 16.8, 18.2, (0.50, 0.42, 0.36), (0.60, 0.50, 0.42))]
    return out


def _sky_deco(t):
    pul = beat_pulse(t, 0.2)

    def deco(ctx, cam, box, name, pts):
        x0, x1, y0, y1, z0, z1 = box.b
        sc = cam.scale(box.center())
        if name in ("south", "east") and y1 > 1.0:
            nfl = max(1, int(y1 / 3.4))
            fh = y1 / nfl
            if name == "south":
                a0, a1 = x0, x1
                P = lambda a, y: v(a, y, z0)               # noqa: E731
            else:
                a0, a1 = z0, z1
                P = lambda a, y: v(x1, y, a)               # noqa: E731
            ncol = max(2, int((a1 - a0) / 1.55))
            cw = (a1 - a0) / ncol
            rng = np.random.default_rng(7 if name == "south" else 8)
            for fl in range(nfl):
                for c in range(ncol):
                    ya, yb = fl * fh + 0.35, (fl + 1) * fh - 0.25
                    aa, ab = a0 + c * cw + 0.12, a0 + (c + 1) * cw - 0.12
                    if name == "south" and fl == 0 and SKY_DOOR[0] - 0.3 < (aa + ab) / 2 < SKY_DOOR[1] + 0.3:
                        continue
                    q = [P(aa, ya), P(ab, ya), P(ab, yb), P(aa, yb)]
                    ctx.new_path()
                    if not td.poly(ctx, cam, q):
                        continue
                    lit = rng.random() < 0.42
                    if lit:
                        a = 0.72 + 0.28 * pul * ((fl + c) % 2)
                        ctx.set_source_rgb(1.0 * a, 0.80 * a, 0.45 * a)
                    else:
                        ctx.set_source_rgb(0.12, 0.17, 0.25)
                    ctx.fill()
            if name == "south":
                # porta principal com luz e pala por cima
                q = [v(SKY_DOOR[0], 0, z0), v(SKY_DOOR[1], 0, z0), v(SKY_DOOR[1], 3.0, z0), v(SKY_DOOR[0], 3.0, z0)]
                ctx.new_path()
                td.poly(ctx, cam, q)
                ctx.set_source_rgb(1.0, 0.86, 0.56)
                ctx.fill()
                if y1 > 8:
                    td.plane_text(ctx, cam, "OFFROAD", v((x0 + x1) / 2, y1 - 1.5, z0 - 0.02), v(1, 0, 0),
                                  v(0, -1, 0), 1.05, (*GOLD, 1.0), stroke=((0.05, 0.04, 0.02, 1), 0.06))
        if name == "top":
            g = ramp(t, DROP + 0.25, DROP + 0.8)
            if g > 0:
                cx, cz = (x0 + x1) / 2 - 0.4, (z0 + z1) / 2 + 2.4
                logo(ctx, cam, cx, y1 + 0.01, cz, 1.0 * g, 1 + 0.06 * pul)
    return deco


def logo(ctx, cam, cx, y, cz, a, s=1.0):
    """Logótipo OFFROAD pintado no telhado: estrada reta com uma seta a sair para a esquerda + palavra."""
    ctx.save()
    pts = [v(cx - 4.1 * s, y, cz - 2.0 * s), v(cx + 4.1 * s, y, cz - 2.0 * s), v(cx + 4.1 * s, y, cz + 2.0 * s),
           v(cx - 4.1 * s, y, cz + 2.0 * s)]
    ctx.new_path()
    td.poly(ctx, cam, pts)
    ctx.set_source_rgba(0.10, 0.10, 0.12, 0.9 * a)
    ctx.fill()
    td.plane_text(ctx, cam, "OFFROAD", v(cx, y + 0.005, cz - 0.9 * s), v(1, 0, 0), v(0, 0, -1), 1.15 * s,
                  (*GOLD, a))
    # ícone: linha reta (a manada) e seta que sai dela
    sc = cam.scale(v(cx, y, cz))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(0.16 * s * sc)
    ctx.set_source_rgba(0.75, 0.75, 0.78, a)
    ctx.move_to(*cam.px(v(cx + 0.9 * s, y, cz + 0.2 * s)))
    ctx.line_to(*cam.px(v(cx + 0.9 * s, y, cz + 1.75 * s)))
    ctx.stroke()
    ctx.set_source_rgba(*GOLD, a)
    ctx.move_to(*cam.px(v(cx + 0.9 * s, y, cz + 0.35 * s)))
    ctx.curve_to(*cam.px(v(cx + 0.9 * s, y, cz + 1.0 * s)), *cam.px(v(cx - 0.2 * s, y, cz + 0.9 * s)),
                 *cam.px(v(cx - 0.6 * s, y, cz + 1.6 * s)))
    ctx.stroke()
    tip = v(cx - 0.6 * s, y, cz + 1.6 * s)
    for d in (v(0.45, 0, -0.05), v(-0.1, 0, -0.45)):
        ctx.move_to(*cam.px(tip))
        ctx.line_to(*cam.px(tip + d * s))
    ctx.stroke()
    ctx.restore()


# ---------------------------------------------------------------- poses dos dois
def lying(x, z, yaw, breath, s=0.0):
    """Deitado de costas (cabeça para -f do rumo yaw), um pouco encolhido."""
    f, r = r3d.basis(yaw)
    pel = v(x, 0.16, z)
    pose = dict(pel=pel, yaw=yaw, lean=-1.48, roll=0.0, head=-0.1)
    for side, sg in (("R", 1), ("L", -1)):
        pose["foot" + side] = pel + f * 0.78 + r * (0.13 * sg) + v(0, -0.08, 0)
        pose["knee_t" + side] = pel + f * 0.42 + r * (0.16 * sg) + v(0, 0.35, 0)
        pose["hand" + side] = pel - f * 0.30 + r * (0.05 * sg) + v(0, 0.12 + 0.01 * breath, 0)
    return pose


def sit_crate(x, z, yaw, seat=0.42, lean=0.25):
    f, r = r3d.basis(yaw)
    pel = v(x, seat + 0.09, z)
    pose = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=0.25)
    for side, sg in (("R", 1), ("L", -1)):
        pose["foot" + side] = pel + f * 0.48 + r * (0.14 * sg) + v(0, -seat + 0.0 - 0.02, 0)
        pose["foot" + side][1] = 0.07
        pose["knee_t" + side] = pel + f * 0.45 + r * (0.15 * sg) + v(0, 0.2, 0)
    return pose


def sit_floor(x, z, yaw, slump=1.0):
    f, r = r3d.basis(yaw)
    pel = v(x, 0.13, z)
    pose = dict(pel=pel, yaw=yaw, lean=0.35 + 0.30 * slump, roll=0.0, head=0.35 + 0.45 * slump)
    for side, sg in (("R", 1), ("L", -1)):
        pose["foot" + side] = pel + f * 0.52 + r * (0.16 * sg) + v(0, -0.06, 0)
        pose["knee_t" + side] = pel + f * 0.32 + r * (0.18 * sg) + v(0, 0.6, 0)
        pose["hand" + side] = pel + f * 0.42 + r * (0.12 * sg) + v(0, 0.52 - 0.1 * slump, 0)
    return pose


def set_hand(pose, side, p):
    pose["hand" + side] = np.asarray(p, float)


def shoulder(pose, side):
    f, r = r3d.basis(pose["yaw"])
    sg = 1 if side == "R" else -1
    up = r3d.norm(v(0, 1, 0) * math.cos(pose.get("lean", 0)) + f * math.sin(pose.get("lean", 0)))
    return np.asarray(pose["pel"], float) + up * (r3d.TORSO - 0.05) + r * (r3d.SH_W * sg)


def pose_you(t):
    p = TP.pose(t)
    hands = dict(L=("auto", 0.25), R=("auto", 0.25))
    jx, jz = jostle(0, t)
    if t < 3.2:
        p["pel"] = p["pel"] + v(jx * 0.10, 0, jz * 0.10)
        p["roll"] = p.get("roll", 0) + 0.25 * jx
        p["lean"] = p.get("lean", 0) + 0.15 * jz
    # olham um para o outro e batem os punhos (2,45)
    k = ramp(t, 2.18, 2.42) * (1 - ramp(t, 2.62, 2.85))
    if k > 0:
        mid = v(3.10, 1.18, 0.0)
        set_hand(p, "R", r3d.lerp(p["handR"], mid + v(-0.06, 0, 0), k))
        hands["R"] = ("fist", 1.0)
    if 6.0 <= t < 6.75:            # bate à porta (2 toques)
        u = (t - 6.0) / 0.75
        kk = ease(u * 4) * (1 - ease((u - 0.85) * 7))
        knock = 0.07 * abs(math.sin(math.pi * ((t - 6.05) / 0.18)))
        tgt = v(OFFICE[1] + 0.12 + knock, 1.45, 4.45)
        set_hand(p, "R", r3d.lerp(p["handR"], tgt, kk))
        hands["R"] = ("fist", 1.0)
    if 6.95 <= t < 7.55:           # porta aberta: mãos abertas, "deixa-me explicar"
        kk = ramp(t, 6.95, 7.15) * (1 - ramp(t, 7.45, 7.55))
        for side, sg in (("L", -1), ("R", 1)):
            sh = shoulder(p, side)
            f, r = r3d.basis(p["yaw"])
            set_hand(p, side, r3d.lerp(p["hand" + side], sh + f * 0.42 + r * (0.16 * sg) + v(0, -0.15, 0), kk))
        hands["L"] = hands["R"] = ("open", 0.1)
        p["lean"] += 0.18 * kk
    if 7.49 <= t < 8.3:            # porta na cara: cabeça para trás, encolhe
        kk = pulse(t, 7.49, 0.18)
        p["lean"] -= 0.45 * kk
        p["head"] = p.get("head", 0) - 0.6 * kk
        k2 = ramp(t, 7.6, 7.85) * (1 - ramp(t, 8.1, 8.3))
        p["head"] += 0.55 * k2
    # deitado à chuva
    kl = ramp(t, 8.62, 8.95) * (1 - ramp(t, 9.85, 10.15))
    if kl > 0:
        br = math.sin(t * 2.2)
        shiver = 0.012 * math.sin(t * 47)
        lp = lying(-1.32 + shiver, 7.05, math.pi * 0.5 * 0 + 1.5708 * 0 + math.pi, br)
        lp = lying(-1.30 + shiver, 7.75, math.pi, br)
        p = r3d.blend(p, lp, kl)
    # sentado no caixote ao portátil
    ks = ramp(t, 11.15, 11.4) * (1 - ramp(t, 12.6, 12.95))
    if ks > 0:
        sp = sit_crate(-2.75, 11.52, 0.0)
        typ = math.sin(t * 26) * 0.02 * (1 - ramp(t, 12.5, 12.7))
        sp["handL"] = v(-2.44, 0.60 + typ, 12.20)
        sp["handR"] = v(-2.20, 0.60 - typ, 12.20)
        sp["head"] = 0.35 + 0.06 * beat_pulse(t) * (t < 12.53)
        p = r3d.blend(p, sp, ks)
        if ks > 0.5:
            hands["L"] = hands["R"] = ("flat", 0.15)
    # desiste: no chão, de lado para a câmara, cabeça nos joelhos
    kf = ramp(t, 12.85, 13.25) * (1 - ramp(t, 14.40, 14.68))
    if kf > 0:
        lift = ramp(t, 13.85, 14.1)
        fp = sit_floor(-3.25, 10.95, math.pi / 2, slump=1.0 - 0.6 * lift)
        if t > 14.0:
            kk = ramp(t, 14.0, 14.38)
            set_hand(fp, "R", r3d.lerp(fp["handR"], bro_hand_point(t), kk))
            if kk > 0.95:
                hands["R"] = ("grip", 0.7)
        p = r3d.blend(p, fp, kf)
    if 14.40 <= t < 15.4:          # puxado: a mão continua presa à do BRO
        kk = 1 - ramp(t, 14.95, 15.35)
        set_hand(p, "R", r3d.lerp(p["handR"], bro_hand_point(t) + v(-0.03, 0, 0), kk))
        hands["R"] = ("grip", 0.7)
    # olhar lá para baixo no telhado
    if t >= 17.0:
        k = ramp(t, 17.0, 17.4) * (1 - ramp(t, 20.4, 20.7))
        p["head"] = p.get("head", 0) + 0.55 * k
        p["lean"] = p.get("lean", 0) + 0.10 * k
    # punho com punho final (21,17)
    if t >= 20.6:
        k = ramp(t, 20.85, 21.12)
        set_hand(p, "R", r3d.lerp(p["handR"], fist_point(t) + v(-0.07, 0, 0), k))
        hands["R"] = ("fist", 1.0)
        kl2 = ramp(t, 20.85, 21.2)
        set_hand(p, "L", r3d.lerp(p["handL"], shoulder(p, "L") + v(0, -0.25, 0.10), kl2 * 0.0))
    y = roof_y(t)
    return p, hands, y


def bro_hand_point(t):
    k = ramp(t, 14.40, 14.69)
    return lerp(v(-2.58, 0.86, 10.98), v(-2.40, 1.08, 10.98), ease(k))


def fist_point(t):
    return v(-2.38, 1.25, 10.95) + v(0, 0.02 * math.sin(max(0, t - 21.17) * 20) * pulse(t, 21.17, 0.15), 0)


def pose_bro(t):
    p = TB.pose(t)
    hands = dict(L=("auto", 0.25), R=("auto", 0.25))
    jx, jz = jostle(1, t)
    if t < 3.2:
        p["pel"] = p["pel"] + v(jx * 0.10, 0, jz * 0.10)
        p["roll"] = p.get("roll", 0) + 0.25 * jx
        p["lean"] = p.get("lean", 0) + 0.15 * jz
    k = ramp(t, 2.18, 2.42) * (1 - ramp(t, 2.62, 2.85))
    if k > 0:
        mid = v(3.10, 1.18, 0.0)
        set_hand(p, "R", r3d.lerp(p["handR"], mid + v(0.06, 0, 0), k))
        hands["R"] = ("fist", 1.0)
    if 7.52 <= t < 8.3:            # agarra o YOU pelo ombro
        kk = ramp(t, 7.52, 7.7) * (1 - ramp(t, 8.05, 8.3))
        jy = TP.pose(t)
        tgt = shoulder(jy, "R") + v(0.06, 0.02, -0.05)
        set_hand(p, "L", r3d.lerp(p["handL"], tgt, kk))
        hands["L"] = ("open", 0.35)
    kl = ramp(t, 8.68, 9.0) * (1 - ramp(t, 9.9, 10.2))
    if kl > 0:
        br = math.sin(t * 2.0 + 1)
        turn = ramp(t, 9.55, 9.85)
        lp = lying(-0.52, 7.70, math.pi + 0.10 * turn, br)
        p = r3d.blend(p, lp, kl)
    ks = ramp(t, 11.2, 11.45) * (1 - ramp(t, 12.9, 13.15))
    if ks > 0:
        sp = sit_crate(-1.85, 11.52, -0.25)
        point = ramp(t, 11.6, 11.8) * (1 - ramp(t, 12.4, 12.6))
        sp["handR"] = v(-1.78, 0.55, 11.82)
        sp["handL"] = r3d.lerp(v(-2.12, 0.55, 11.82), v(-2.20, 0.82, 12.22), point)
        sp["head"] = 0.32
        p = r3d.blend(p, sp, ks)
        if point > 0.5:
            hands["L"] = ("point", 0.3)
    # estende a mão (pausa 13,4–14,4) e puxa (14,4–14,69)
    if 13.3 <= t < 15.4:
        kk = ramp(t, 13.35, 13.72) * (1 - ramp(t, 14.95, 15.35))
        set_hand(p, "R", r3d.lerp(p["handR"], bro_hand_point(t) + v(0.03, 0, 0), kk))
        p["lean"] = p.get("lean", 0) + 0.28 * kk * (1 - ramp(t, 14.40, 14.69))
        p["head"] = p.get("head", 0) + 0.45 * kk
        hands["R"] = ("open", 0.2) if t < 14.38 else ("grip", 0.7)
        if t >= 14.40:
            p["pel"] = p["pel"] + v(0.08 * ease((t - 14.40) / 0.25), 0, 0) * (1 - ramp(t, 14.95, 15.3))
    if t >= 17.05:
        k = ramp(t, 17.05, 17.45) * (1 - ramp(t, 20.4, 20.7))
        p["head"] = p.get("head", 0) + 0.55 * k
        p["lean"] = p.get("lean", 0) + 0.10 * k
    if t >= 20.6:
        k = ramp(t, 20.85, 21.12)
        set_hand(p, "R", r3d.lerp(p["handR"], fist_point(t) + v(0.07, 0, 0), k))
        hands["R"] = ("fist", 1.0)
    return p, hands, roof_y(t)


# ---------------------------------------------------------------- desenho de bonecos
def hand_dir(J, side):
    return r3d.norm(J["hand" + side] - J["elb" + side])


def draw_person(ctx, cam, J, hands, capped=False, col=WHITE, far=WHITE_FAR):
    r3d.draw_figure(ctx, cam, J, white=col, far=far, line=LINE, far_side=td.far_side(cam, J))
    for side in ("L", "R"):
        kind, curl = hands[side]
        fwd = hand_dir(J, side)
        if kind == "auto":
            curl = 0.35
        elif kind == "fist":
            curl = 1.0
        elif kind == "grip":
            curl = 0.75
        elif kind == "flat":
            fwd = r3d.norm(fwd + v(0, -0.6, 0))
        draw_hand(ctx, cam, J, side, fwd, curl, col=(0.95, 0.96, 0.97))
    if capped:
        td.cap(ctx, cam, J, RED_CAP, LINE)


def mock_pose(base_local, kind, t, t0, i, j, z):
    """Pose local (antes de transformar) de um membro que aponta ou ri para os dois."""
    k = ramp(t, t0, t0 + 0.25) * (1 - ramp(t, t0 + 1.9, t0 + 2.3))
    if k <= 0:
        return None
    pose = dict(base_local)
    tx, tz = (TP.pos(t)[0] + TB.pos(t)[0]) / 2, (TP.pos(t)[1] + TB.pos(t)[1]) / 2
    x = COLS[i]
    dx, dz = tx - x, tz - z
    ang = math.atan2(dx, dz)
    pose["head_yaw"] = max(-1.5, min(1.5, ang)) * k
    sh = shoulder(dict(pel=pose["pel"], yaw=0.0, lean=pose["lean"]), "L")
    dirn = r3d.norm(v(dx, -0.25, dz))
    if kind == "point":
        tgt = sh + dirn * 0.58
        pose["handL"] = r3d.lerp(np.asarray(pose["handL"], float), tgt, k)
    else:
        sh_r = shoulder(dict(pel=pose["pel"], yaw=0.0, lean=pose["lean"]), "R")
        belly = np.asarray(pose["pel"], float) + v(0, 0.22, 0.16)
        pose["handR"] = r3d.lerp(np.asarray(pose["handR"], float), belly + v(0.05, 0, 0), k)
        pose["handL"] = r3d.lerp(np.asarray(pose["handL"], float), sh_r * 0 + sh + v(0.0, 0.05, 0.25) +
                                 dirn * 0.25, k)
        pose["lean"] = pose["lean"] - 0.25 * k + 0.08 * k * math.sin(t * 34)
        pose["head"] = pose.get("head", 0) - 0.45 * k
    return pose


# ---------------------------------------------------------------- frame
class Sprite:
    __slots__ = ("depth", "anchor", "bb", "fn")

    def __init__(self, depth, anchor, bb, fn):
        self.depth, self.anchor, self.bb, self.fn = depth, anchor, bb, fn


def bbox_pts(cam, pts, pad_m=0.35):
    P, D = cam.pxs(np.array(pts))
    pad = pad_m * cam.focal / max(1e-3, float(D.min()))
    return P[:, 0].min() - pad, P[:, 1].min() - pad, P[:, 0].max() + pad, P[:, 1].max() + pad


def overlap(a, b):
    return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])


def order_draw(ctx, cam, boxes, sprites):
    """Ordena caixas e bonecos: bonecos atrás de uma caixa (sobrepostos no ecrã) antes dela, à frente depois;
    caixas entre si por profundidade; o resto por profundidade (mais fundo primeiro)."""
    import heapq
    nodes = [("b", cam.depth(b.center()), b) for b in boxes] + [("s", s.depth, s) for s in sprites]
    n = len(nodes)
    nb = len(boxes)
    succ = [[] for _ in range(n)]
    indeg = [0] * n
    bbs = [b.bbox(cam) for b in boxes]
    for i in range(nb):
        for j in range(nb):
            if i != j and overlap(bbs[i], bbs[j]) and nodes[i][1] > nodes[j][1]:
                succ[i].append(j)
                indeg[j] += 1
    for si, s in enumerate(sprites):
        k = nb + si
        for i in range(nb):
            if not overlap(bbs[i], s.bb):
                continue
            if boxes[i].in_front(cam, s.anchor):
                succ[i].append(k)
                indeg[k] += 1
            else:
                succ[k].append(i)
                indeg[i] += 1
    heap = [(-nodes[i][1], i) for i in range(n) if indeg[i] == 0]
    heapq.heapify(heap)
    done = 0
    while heap:
        _, i = heapq.heappop(heap)
        done += 1
        kind, _, obj = nodes[i]
        if kind == "b":
            obj.draw(ctx, cam)
        else:
            obj.fn(ctx, cam)
        for j in succ[i]:
            indeg[j] -= 1
            if indeg[j] == 0:
                heapq.heappush(heap, (-nodes[j][1], j))
    if done < n:          # ciclo (raro): desenhar o que faltou por profundidade
        rest = [i for i in range(n) if indeg[i] > 0]
        for i in sorted(rest, key=lambda i: -nodes[i][1]):
            kind, _, obj = nodes[i]
            obj.draw(ctx, cam) if kind == "b" else obj.fn(ctx, cam)


def ambient(t):
    keys = [(0.0, (1.0, 1.0, 1.02)), (6.6, (1.0, 0.98, 0.98)), (8.0, (0.62, 0.60, 0.76)), (9.0, (0.42, 0.45, 0.64)),
            (12.5, (0.40, 0.43, 0.62)), (12.9, (0.38, 0.41, 0.60)), (14.66, (0.38, 0.41, 0.60)),
            (14.74, (1.25, 1.15, 0.98)), (15.6, (1.08, 1.01, 0.90)), (30, (1.08, 1.01, 0.90))]
    ts = [k[0] for k in keys]
    return tuple(float(np.interp(t, ts, [k[1][a] for k in keys])) for a in range(3))


def bulb_level(t):
    if t < 11.0:
        return 0.0
    on = ramp(t, 11.0, 11.08)
    if t < 12.53:
        return on
    # pisca e apaga
    u = t - 12.53
    if u < 0.30:
        return 0.15 + 0.85 * (math.sin(u * 70) > 0.2) * (1 - u / 0.3)
    return 0.0


def laptop_level(t):
    return ramp(t, 11.2, 11.4) * (1 - ramp(t, 12.72, 12.80))


def lights(t):
    L = []
    lamp = ramp(t, 7.3, 7.6) * (1 - ramp(t, DROP, DROP + 0.3))
    for (x, z) in LAMPS:
        L.append((x - 1.3, z, 4.6, (1.0, 0.78, 0.45), 0.85 * lamp))
    da = door_angle(t)
    L.append((OFFICE[1] + 0.9, 4.45, 2.2, (1.0, 0.75, 0.42), 1.1 * min(1, da / 0.5) * (t < 7.6)))
    b = bulb_level(t)
    L.append((-2.4, 11.8, 3.4, (1.0, 0.82, 0.52), 1.15 * b))
    L.append((-2.3, 12.0, 1.4, (0.45, 0.65, 1.0), 0.9 * laptop_level(t)))
    # porta do arranha-céus
    if t >= DROP:
        L.append((DOOR_X, SKY[2] - 0.6, 3.0, (1.0, 0.8, 0.5), 0.5))
    return L


def rain_amount(t):
    return ramp(t, 8.1, 8.7) * (1 - ramp(t, DROP - 0.02, DROP + 0.05))


def in_garage(X, Z):
    return (X > GAR[0]) & (X < GAR[1]) & (Z > GAR[2]) & (Z < GAR[3]) | \
           ((X > OFFICE[0]) & (X < OFFICE[1]) & (Z > OFFICE[4]) & (Z < OFFICE[5]))


RAIN = td.Rain(n=650, seed=4, speed=12.0, length=0.6, span=(10.0, 13.0), height=8.0)


def render_frame(t):
    cam = camera(t)
    # 1) chão em numpy (meia resolução) → cairo
    img, gx, gz = ground_image(cam, t)
    big = np.repeat(np.repeat(img, 2, 0), 2, 1)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    buf[..., 0] = np.clip(big[..., 2] * 255, 0, 255)
    buf[..., 1] = np.clip(big[..., 1] * 255, 0, 255)
    buf[..., 2] = np.clip(big[..., 0] * 255, 0, 255)
    buf[..., 3] = 255
    surf.mark_dirty()
    ctx = cairo.Context(surf)
    post = t >= DROP

    # 2) bonecos e objetos
    boxes = scene_boxes(t)
    sprites = []
    shadows = []

    # manada
    s_h = (t - B0) / PER + 0.5
    base_local = td.walk_local(s_h, H_STRIDE)
    J_loc = td.solve(base_local)
    zc = cam.pos[2]
    zlo, zhi = zc - 12, zc + 48
    j_lo = math.floor((zlo - V * t) / ROW)
    j_hi = math.ceil((zhi - V * t) / ROW)
    for j in range(j_lo, j_hi + 1):
        u = j * ROW + V * t
        for i in range(NC):
            if post:
                hp = herd_pos_post(i, u)
                if hp is None:
                    continue
                x, z, yaw = hp
                ox = oz = 0.0
            else:
                ox, oz = sim_off(i, j, t)
                x, z, yaw = COLS[i] + ox, u + oz, 0.0
            pp, dd = cam.pxs(np.array([[x, 1.0, z]]))
            if dd[0] < 0.8 or not (-120 < pp[0, 0] < W + 120 and -200 < pp[0, 1] < H + 160):
                continue
            m = MOCK.get((i, j)) if not post else None
            Jm = None
            if m is not None:
                lp = mock_pose(base_local, m[0], t, m[1], i, j, z)
                if lp is not None:
                    Jm = td.transform(td.solve(lp), yaw, v(x, 0, z))
            if Jm is None:
                Jm = td.transform(J_loc, yaw, v(x, 0, z))
            shadows.append((v(x, 0, z), 0.30))
            anchor = Jm["chest"]
            bb = bbox_pts(cam, [Jm["pel"], Jm["head"]], 0.4)

            def fn(ctx, cam, Jm=Jm, pt=m is not None and m[1] + 0.15 < t < m[1] + 2.2):
                td.draw_crowd_member(ctx, cam, Jm, GREY, GREY_FAR, GREY_LINE)
                if pt:
                    draw_hand(ctx, cam, Jm, "L", hand_dir(Jm, "L"), 0.1, col=GREY, line=GREY_LINE)
            sprites.append(Sprite(cam.depth(anchor), anchor, bb, fn))

    # os dois
    for who in ("you", "bro"):
        p, hands, yo = (pose_you if who == "you" else pose_bro)(t)
        J = td.solve(p, y_off=yo)
        anchor = J["chest"]
        shadows.append((v(p["pel"][0], yo, p["pel"][2]), 0.36))
        bb = bbox_pts(cam, [J["pel"], J["head"], J["handL"], J["handR"], J["ankL"], J["ankR"]], 0.3)

        def fn(ctx, cam, J=J, hands=hands, who=who):
            draw_person(ctx, cam, J, hands, capped=(who == "bro"))
        sprites.append(Sprite(cam.depth(anchor), anchor, bb, fn))

    # árvores, candeeiros, porta do escritório, objetos pequenos
    for n, (x, z, r, h) in enumerate(TREES):
        pp, dd = cam.pxs(np.array([[x, h, z]]))
        if dd[0] < 1 or not (-300 < pp[0, 0] < W + 300 and -300 < pp[0, 1] < H + 300):
            continue
        a = v(x, h, z)
        sprites.append(Sprite(cam.depth(a), a, bbox_pts(cam, [a, v(x, 0, z)], r),
                              lambda ctx, cam, x=x, z=z, r=r, h=h, n=n: draw_tree(ctx, cam, x, z, r, h, n)))
    lamp_on = ramp(t, 7.3, 7.6) * (1 - ramp(t, DROP, DROP + 0.3))
    for (x, z) in LAMPS:
        a = v(x - 0.6, 4.2, z)
        pp, dd = cam.pxs(np.array([a]))
        if dd[0] < 1 or not (-200 < pp[0, 0] < W + 200 and -200 < pp[0, 1] < H + 200):
            continue
        sprites.append(Sprite(cam.depth(a), a, bbox_pts(cam, [a, v(x, 0, z), v(x - 1.3, 4.3, z)], 0.3),
                              lambda ctx, cam, x=x, z=z: draw_lamp(ctx, cam, x, z, lamp_on)))
    if not post:
        pts, ang = door_panel(t)
        if ang > 0.02:
            a = (pts[0] + pts[2]) / 2

            def fd(ctx, cam, pts=pts):
                ctx.new_path()
                td.poly(ctx, cam, pts)
                ctx.set_source_rgb(0.36, 0.27, 0.20)
                ctx.fill_preserve()
                ctx.set_source_rgb(*LINE)
                ctx.set_line_width(2.5)
                ctx.stroke()
                td.poly(ctx, cam, [pts[2], pts[3], pts[3] + v(0, 0.04, 0), pts[2] + v(0, 0.04, 0)])
            sprites.append(Sprite(cam.depth(a), a + v(0.05, 0, 0), bbox_pts(cam, pts, 0.1), fd))
        # portátil (ecrã inclinado) e cartão OFFROAD na parede do fundo
        lap = v(-2.3, 0.56, 12.30)

        def flap(ctx, cam):
            lv = laptop_level(t)
            base = [v(-2.52, 0.56, 12.10), v(-2.08, 0.56, 12.10), v(-2.08, 0.56, 12.38), v(-2.52, 0.56, 12.38)]
            scr = [v(-2.52, 0.56, 12.38), v(-2.08, 0.56, 12.38), v(-2.08, 0.86, 12.46), v(-2.52, 0.86, 12.46)]
            ctx.new_path()
            td.poly(ctx, cam, base)
            ctx.set_source_rgb(0.62, 0.63, 0.66)
            ctx.fill_preserve()
            ctx.set_source_rgb(*LINE)
            ctx.set_line_width(2)
            ctx.stroke()
            ctx.new_path()
            td.poly(ctx, cam, scr)
            ctx.set_source_rgb(*lerp(np.array((0.10, 0.10, 0.12)), np.array((0.70, 0.85, 1.0)), lv))
            ctx.fill_preserve()
            ctx.set_source_rgb(*LINE)
            ctx.stroke()
        sprites.append(Sprite(cam.depth(lap), lap + v(0, 0.3, 0), bbox_pts(cam, [lap], 0.4), flap))
        sign = v(-1.6, 0.75, 13.70)

        def fsign(ctx, cam):
            q = [v(-2.45, 0.05, 13.78), v(-0.75, 0.05, 13.78), v(-0.75, 1.15, 13.55), v(-2.45, 1.15, 13.55)]
            ctx.new_path()
            td.poly(ctx, cam, q)
            ctx.set_source_rgb(0.62, 0.48, 0.30)
            ctx.fill_preserve()
            ctx.set_source_rgb(*LINE)
            ctx.set_line_width(2)
            ctx.stroke()
            td.plane_text(ctx, cam, "OFFROAD", v(-1.6, 0.68, 13.665), v(1, 0, 0),
                          r3d.norm(v(0, -1.1, 0.23)), 0.26, (0.08, 0.06, 0.05, 1.0), font="Inter Display Black")
        sprites.append(Sprite(cam.depth(sign), sign + v(0, 0, -0.3), bbox_pts(cam, [sign], 0.8), fsign))
        # cartão no chão onde dormem
        if t > 8.3:
            ka = ramp(t, 8.3, 8.6)
            ctx.new_path()
            td.poly(ctx, cam, [v(-1.95, 0.012, 6.85), v(-0.05, 0.012, 6.85), v(-0.05, 0.012, 8.55),
                               v(-1.95, 0.012, 8.55)])
            ctx.set_source_rgba(0.50, 0.38, 0.24, ka)
            ctx.fill_preserve()
            ctx.set_source_rgba(*LINE, ka)
            ctx.set_line_width(2)
            ctx.stroke()
        # lâmpada pendurada
        bl = bulb_level(t)
        bp = v(-2.4, 2.25, 11.8)
        q = cam.px(bp)
        rr = 0.09 * cam.scale(bp)

        def fbulb(ctx, cam, q=q, rr=rr, bl=bl):
            ctx.move_to(*cam.px(v(-2.4, GAR_H, 11.8)))
            ctx.line_to(*q)
            ctx.set_source_rgb(0.05, 0.05, 0.05)
            ctx.set_line_width(2)
            ctx.stroke()
            ctx.arc(q[0], q[1], rr, 0, 2 * math.pi)
            ctx.set_source_rgb(*lerp(np.array((0.35, 0.33, 0.30)), np.array((1.0, 0.95, 0.75)), bl))
            ctx.fill()
        sprites.append(Sprite(cam.depth(bp), bp, bbox_pts(cam, [bp], 0.2), fbulb))

    # sombras (no chão, antes de tudo) — o arranha-céus projeta a sua sombra depois do drop
    amb = ambient(t)
    sh_a = 0.45 if not (9 < t < DROP) else 0.25
    for p, r in shadows:
        td_shadow(ctx, cam, p, r, sh_a)
    ra = rain_amount(t)
    if ra > 0:
        RAIN.splashes(ctx, cam, t, (cam.pos[0], cam.pos[2] + 4.5), ra, skip=in_garage, alpha=0.8)
    order_draw(ctx, cam, boxes, sprites)

    # 3) luz
    surf.flush()
    A = np.ndarray((H, W, 4), np.uint8, surf.get_data()).astype(np.float32) / 255.0
    Lm = td.light_map(gx, gz, amb, lights(t))
    Lb = np.repeat(np.repeat(Lm, 2, 0), 2, 1)
    rgb = A[..., [2, 1, 0]] * Lb
    fl = 0.55 * pulse(t, DROP, 0.18)
    if fl > 0:
        rgb = rgb + fl * np.array([1.0, 0.92, 0.75], np.float32)
    # vinheta suave
    rgb *= VIGN[..., None]
    rgb = np.clip(rgb, 0, 1)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    buf[..., 0] = (rgb[..., 2] * 255).astype(np.uint8)
    buf[..., 1] = (rgb[..., 1] * 255).astype(np.uint8)
    buf[..., 2] = (rgb[..., 0] * 255).astype(np.uint8)
    surf.mark_dirty()
    ctx = cairo.Context(surf)
    # 4) por cima: chuva, riscos do impacto da porta, brilho do punho
    if ra > 0:
        RAIN.draw(ctx, cam, t, (cam.pos[0], cam.pos[2] + 4.5), ra, skip=in_garage)
    if 7.49 <= t < 7.85:
        impact_lines(ctx, cam, v(OFFICE[1] + 0.1, 1.5, 4.45), (t - 7.49) / 0.36, 0.9)
    if 2.45 <= t < 2.8:
        impact_lines(ctx, cam, v(3.10, 1.18, 0.0), (t - 2.45) / 0.35, 0.45)
    if 21.17 <= t:
        impact_lines(ctx, cam, fist_point(t) + v(0, roof_y(t), 0), (t - 21.17) / 0.4, 0.55, col=(1.0, 0.85, 0.4))
    surf.flush()
    return surf


def td_shadow(ctx, cam, p, r, a):
    r3d.shadow(ctx, cam, p, r=r, a=a)


def sky_shadow(ctx, cam, t):
    """Sombra do arranha-céus no chão (sol baixo de oeste-sudoeste → sombra para este, por cima da estrada)."""
    ry = roof_y(t)
    if ry < 1:
        return
    d = r3d.norm(v(0.95, 0, 0.35))
    x0, x1, z0, z1 = SKY[0], SKY[1], SKY[2], SKY[3]
    L = ry * 0.55
    pts = [v(x1, 0.01, z0), v(x1 + d[0] * L, 0.01, z0 + d[2] * L), v(x1 + d[0] * L, 0.01, z1 + d[2] * L),
           v(x1, 0.01, z1)]
    ctx.new_path()
    td.poly(ctx, cam, pts)
    ctx.set_source_rgba(0.0, 0.0, 0.02, 0.32)
    ctx.fill()


def impact_lines(ctx, cam, p, u, size, col=(1, 1, 1)):
    if u >= 1:
        return
    c = cam.px(p)
    sc = cam.scale(p)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for n in range(8):
        a = n / 8 * 2 * math.pi + 0.3
        r0 = (0.15 + 0.35 * u) * size * sc
        r1 = r0 + (0.25 * (1 - u) + 0.05) * size * sc
        ctx.move_to(c[0] + math.cos(a) * r0, c[1] + math.sin(a) * r0)
        ctx.line_to(c[0] + math.cos(a) * r1, c[1] + math.sin(a) * r1)
    ctx.set_source_rgba(*col, 0.9 * (1 - u))
    ctx.set_line_width(max(2, 0.035 * sc))
    ctx.stroke()
    ctx.restore()


def _vign():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((x - W / 2) / (W * 0.75)) ** 2 + ((y - H / 2) / (H * 0.72)) ** 2
    return (1 - 0.28 * np.clip(d, 0, 1.4) ** 1.5).astype(np.float32)


VIGN = _vign()


# ---------------------------------------------------------------- som
def make_sfx(path):
    from lib import sfx
    SR = sfx.SR
    mix = sfx.Mix(DUR + 0.5)
    rng = np.random.default_rng(9)
    n = int((DUR + 0.5) * SR)
    tt = np.arange(n) / SR
    # passos da manada: um só som contínuo (ruído grave de muitos passos) que respira com as batidas
    noise = rng.standard_normal(n).astype(np.float32)
    body = sfx._band(noise, 70, 420, 2) * 0.9 + sfx._band(noise, 900, 2400, 2) * 0.12
    ph = ((tt - B0) / PER) % 1.0
    am = 0.55 + 0.45 * np.exp(-ph * 5.5)
    lvl = np.interp(tt, [0, 2.5, 5.5, 8.0, 10.5, 12.5, 14.6, 14.7, 16.0, 22.5],
                    [1.0, 1.0, 0.75, 0.55, 0.35, 0.22, 0.20, 0.0, 0.0, 0.0])
    lvl2 = np.interp(tt, [14.69, 16.0, 17.5, 22.5], [0, 0.0, 0.25, 0.25])
    mix.add(body * am * (lvl + lvl2), 0.0, gain_db=-18)
    # bater à porta
    for k in (6.05, 6.23):
        mix.add(sfx.thud(0.25, 180, seed=int(k * 10)), k, gain_db=-24, pan=-0.2)
    # porta a bater
    mix.add(sfx.thud(0.8, 95, seed=3), 7.49, gain_db=-9, pan=-0.15)
    # chuva
    rain = sfx._band(rng.standard_normal(n).astype(np.float32), 1500, 9000, 2) * 0.7 + \
        sfx._band(rng.standard_normal(n).astype(np.float32), 300, 1400, 2) * 0.35
    rl = np.interp(tt, [8.0, 8.8, 10.4, 11.3, 14.62, 14.70], [0, 1.0, 1.0, 0.55, 0.55, 0.0])
    mix.add(rain * rl, 0.0, gain_db=-20)
    # porta de enrolar e interruptor (curtos)
    # acorde forte no drop: acorde maior com graves + impacto
    dur = 3.2
    m = int(dur * SR)
    t2 = np.arange(m) / SR
    chord = np.zeros(m, np.float32)
    for f0, a in ((65.41, 1.0), (130.81, 0.8), (196.0, 0.6), (261.63, 0.5), (329.63, 0.45), (392.0, 0.35)):
        for det in (-0.6, 0.0, 0.6):
            chord += a * np.sign(np.sin(2 * np.pi * (f0 + det) * t2)) * 0.25
    chord = sfx._band(chord, 40, 2200, 2)
    env = np.minimum(1, t2 / 0.01) * np.exp(-t2 / 1.3)
    chord *= env.astype(np.float32)
    chord /= np.abs(chord).max() + 1e-6
    mix.add(chord, DROP, gain_db=-8)
    mix.add(sfx.boom(2.2, seed=2), DROP, gain_db=-8)
    # punhos (toques muito leves)
    mix.add(sfx.thud(0.18, 260, seed=5), 2.45, gain_db=-26)
    mix.add(sfx.thud(0.25, 220, seed=6), 21.17, gain_db=-20)
    sfx.write_wav(path, mix.render(peak_db=-3.0))


# ---------------------------------------------------------------- render
def to_rgb(surf):
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    return a[..., [2, 1, 0]].copy()


def render_range(args):
    a, b, path = args
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "16", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b):
        s = render_frame(f / FPS)
        p.stdin.write(bytes(s.get_data()))
    p.stdin.close()
    p.wait()
    return path


def sheet(times, path, cols=4, tw=270):
    from PIL import Image, ImageDraw
    th = int(tw * H / W)
    rows = math.ceil(len(times) / cols)
    S = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * (th + 30) + 8), (18, 18, 18))
    d = ImageDraw.Draw(S)
    for n, t in enumerate(times):
        im = Image.fromarray(to_rgb(render_frame(t))).resize((tw, th), Image.LANCZOS)
        x = 8 + (n % cols) * (tw + 8)
        y = 8 + (n // cols) * (th + 30)
        S.paste(im, (x, y + 22))
        d.text((x, y + 4), f"{t:.2f}s", fill=(230, 230, 230))
        d.line([(x + tw // 2, y + 22), (x + tw // 2, y + 22 + th)], fill=(255, 0, 0), width=1)
    S.save(path)
    print("folha:", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames")
    ap.add_argument("--keys", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--procs", type=int, default=4)
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if args.frames or args.keys:
        ts = [float(s) for s in args.frames.split(",")] if args.frames else [1.0, 13.9, 17.8]
        d = os.path.join(OUT, "024_keys")
        os.makedirs(d, exist_ok=True)
        for t in ts:
            s = render_frame(t)
            s.write_to_png(os.path.join(d, f"t{t:05.2f}.png"))
            print("frame", t)
        return
    if args.sheet:
        sheet([0.0, 1.0, 2.45, 4.2, 5.4, 6.4, 7.0, 7.55, 9.3, 10.7, 11.8, 12.9, 13.8, 14.5, 14.9, 15.4, 16.2,
               17.4, 18.6, 19.8, 20.6, 21.2, 21.6, 21.88], os.path.join(OUT, f"{VER}_frames.png"))
        return
    tmpd = os.path.join(OUT, "_024_tmp")
    os.makedirs(tmpd, exist_ok=True)
    nproc = args.procs
    bounds = np.linspace(0, NF, nproc + 1).astype(int)
    jobs = [(int(bounds[k]), int(bounds[k + 1]), os.path.join(tmpd, f"seg{k}.mp4")) for k in range(nproc)]
    with Pool(nproc) as pool:
        segs = pool.map(render_range, jobs)
    lst = os.path.join(tmpd, "list.txt")
    with open(lst, "w") as fh:
        for s in segs:
            fh.write(f"file '{s}'\n")
    mute = os.path.join(OUT, f"{VER}_mudo.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264",
                    "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mute],
                   check=True)
    wav = os.path.join(tmpd, "sfx.wav")
    make_sfx(wav)
    final = os.path.join(OUT, f"{VER}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mute, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final], check=True)
    prev = os.path.join(OUT, f"{VER}_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mute, "-i", MUSIC, "-i", wav,
                    "-filter_complex", "[1:a]volume=1.0[m];[2:a]volume=0.55[s];[m][s]amix=inputs=2:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", prev],
                   check=True)
    print("final:", final)
    print("mudo:", mute)
    print("pré-visualização:", prev)


if __name__ == "__main__":
    main()
