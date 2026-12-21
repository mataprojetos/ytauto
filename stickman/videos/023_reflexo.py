"""#023 O REFLEXO — o boneco caminha à beira de um lago calmo; o ecrã divide-se pela linha da água: em cima o mundo
real, em baixo o reflexo dele. Ao início é uma cópia perfeita; depois o reflexo faz o CONTRÁRIO (sofá, snooze,
telemóvel) enquanto ele corre, levanta peso, lê e sobe a encosta. Na pausa da música olham um para o outro e a mão
do reflexo sai da água para lhe agarrar o tornozelo; no drop ele dá o passo, a mão falha e o reflexo volta a
copiá-lo, forte e ao sol. Um só plano lateral com travelling. 20 s, último frame ~ primeiro (loop).
Tudo por código (lib2/lake.py + lib2/r3d.py + lib2/hands.py).

    python3 videos/023_reflexo.py --keys 0.5 9.5 14.8     # frames-chave (PNG) para rever
    python3 videos/023_reflexo.py --sheet                 # folha de contacto
    python3 videos/023_reflexo.py                         # render completo (4 processos) + som + versões

Música só para a pré-visualização: X-COOL a começar no 0 (pausa 13,4–14,4 s, drop 14,70 s).
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib2 import r3d  # noqa: E402
from lib2 import lake as LK  # noqa: E402
from lib2.hands import draw_hand  # noqa: E402
from lib2.climb import spring_track  # noqa: E402
from lib2.lake import ease, mix  # noqa: E402
from lib2.r3d import v  # noqa: E402

W, H, FPS, DUR = 1080, 1920, 30, 20.0
NF = int(round(DUR * FPS))
OUT = os.path.join(ROOT, "out")
TMP = os.environ.get("RF_TMP", "/tmp/rf023")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")
MUSIC_START = 0.0

BEAT = 60.0 / 83.35
DROP = 14.70


def beat(k):
    return DROP + k * BEAT


# câmara: lateral, sem inclinação, à altura dos joelhos, do outro lado do lago
CAM_D = 7.4                 # distância ao caminho (z = 0)
CAM_H = 0.50
FOV = 47.4
FOCAL = (H / 2) / math.tan(math.radians(FOV) / 2)
HILL = 0.42                 # altura da encosta (limitada: o reflexo dele lá em cima tem de caber acima dos 18%)
Z_EDGE = -0.25              # aresta da margem / linha da água
YW0 = 900.0                 # linha da água no ecrã ao início
SHIFT0 = YW0 - (H / 2) - FOCAL * CAM_H / (CAM_D + Z_EDGE)
OFF = 320                   # o mundo de baixo desenha-se deslocado OFF px (para o reflexo ter linhas "acima" do 0)

CW = 3 / (2 * BEAT)         # marcha: 3 passos por 2 batidas
CR = 2 / BEAT               # corrida: 2 passos por batida
YAW_R = math.pi / 2         # virado para a direita
YAW_SOFA = 0.78 * math.pi   # sofá e reflexo sentado: 3/4 para a câmara


def interp(keys):
    ts = np.array([k[0] for k in keys], float)
    vs = np.array([k[1] for k in keys], float)
    return lambda t: float(np.interp(t, ts, vs))


# ---------------------------------------------------------------- marcha de cima
T_STOP1 = 3.80              # pára ao pé do peso
T_GO1 = 5.45                # volta a andar (a ler)
T_CLIMB = 7.55              # começa a subir
T_STOP2 = 11.95             # pára na beira, no alto
C_END = CW                  # cadência depois do drop (acertada para o loop em setup())

GT = None
GB = None
GROUND = None
X = {}


C_CLIMB = 1.95


def _cad_top(c_end, c_climb=None):
    cc = C_CLIMB if c_climb is None else c_climb
    return interp([(-5, CW), (2.45, CW), (2.75, CR), (3.30, CR), (T_STOP1, 0.0), (T_GO1, 0.0), (T_GO1 + 0.3, 1.75),
                   (7.40, 1.75), (T_CLIMB + 0.1, cc), (11.55, cc), (T_STOP2, 0.0), (DROP - 0.02, 0.0),
                   (DROP + 0.08, c_end), (30, c_end)])


STRIDE_TOP = interp([(-5, 0.62), (2.45, 0.62), (2.75, 1.0), (3.30, 1.0), (T_STOP1, 0.55), (T_GO1, 0.52),
                     (7.40, 0.52), (T_CLIMB + 0.1, 0.50), (11.55, 0.50), (T_STOP2, 0.45), (DROP, 0.62), (30, 0.62)])
RUN_TOP = interp([(-5, 0), (2.45, 0), (2.75, 1), (3.30, 1), (3.70, 0), (30, 0)])

# o reflexo: igual até 1,0 s, atrasa-se (tempo próprio = t - LAG), abranda e pára
LAG = 0.30
T_HOOK = beat(-19)          # 1,02 s: o reflexo fica meio passo atrasado


def lag(t):
    return LAG * ease((t - T_HOOK) / 0.22)


def _cad_bot():
    return interp([(-5, CW), (2.15, CW), (2.62, 0.0), (30, 0.0)])


def ground_fn(xa, xb, xc, xd, h=HILL):
    def g(x):
        if x <= xa or x >= xd:
            return 0.0
        if x < xb:
            return h * ease((x - xa) / (xb - xa))
        if x <= xc:
            return h
        return h * (1 - ease((x - xc) / (xd - xc)))
    return g


def setup():
    """Integra as marchas, acerta a cadência final para o loop e põe a encosta onde ele sobe."""
    global GT, GB, GROUND, C_END, C_CLIMB
    flat = lambda x: 0.0  # noqa: E731
    # pára na beira com os dois pés no chão (s = n + 0,5): acerta a cadência da subida
    for _ in range(6):
        gq = LK.Gait(_cad_top(CW), STRIDE_TOP, RUN_TOP, t1=DROP, ground=flat)
        sv = gq.S(T_STOP2)
        want = math.floor(sv - 0.5 + 0.5) + 0.5
        C_CLIMB += (want - sv) / (11.55 - T_CLIMB)
    g0 = LK.Gait(_cad_top(CW), STRIDE_TOP, RUN_TOP, t1=DUR + 1, ground=flat)
    # loop: s(DUR) - s(0) tem de ser par (mesma fase da marcha no fim e no início)
    s_a, s_0 = g0.S(DROP + 0.08), g0.S(0.0)
    rest = DUR - (DROP + 0.08) + 0.05          # aprox. (rampa de 0,10 s a meia cadência)
    n_end = s_a + CW * rest
    target = s_0 + 2 * round((n_end - s_0) / 2)
    C_END = CW * (target - s_a) / (CW * rest)
    for _ in range(4):
        gt = LK.Gait(_cad_top(C_END), STRIDE_TOP, RUN_TOP, t1=DUR + 1, ground=flat)
        err = (gt.S(DUR) - gt.S(0)) - (target - s_0)
        C_END -= err / (DUR - DROP - 0.03)
    GT = LK.Gait(_cad_top(C_END), STRIDE_TOP, RUN_TOP, t1=DUR + 1, ground=flat)
    X["stop1"] = GT.X(T_STOP1)
    X["climb"] = GT.X(T_CLIMB)
    X["top"] = GT.X(11.55)
    X["edge"] = GT.X(T_STOP2)
    X["end"] = GT.X(DUR)
    xa = X["climb"] - 0.2
    xb = X["top"] + 0.1
    xc = GT.X(15.35)
    xd = GT.X(16.9)
    GROUND = ground_fn(xa, xb, xc, xd)
    GT.ground = GROUND
    GB = LK.Gait(_cad_bot(), lambda t: 0.62, lambda t: 0.0, t1=DUR + 1, ground=GROUND)
    X["bstop"] = GB.X(2.7)
    X["bar"] = X["stop1"] + 0.42


# ---------------------------------------------------------------- poses de cima
def hand_to(pose, side, p):
    pose["hand" + side] = np.asarray(p, float)


def bar_state(t):
    """(posição do centro da barra, alfa). Barra ao longo de z, discos de frente para a câmara."""
    xb = X["bar"]
    r = 0.22
    if t < 3.80:
        return v(xb, r, 0.0)
    keys = [(3.80, xb, r), (3.89, xb, r), (4.20, xb - 0.12, 1.36), (4.45, xb - 0.14, 1.30), (4.61, xb - 0.18, 2.05),
            (5.20, xb - 0.18, 2.06)]
    if t <= 5.20:
        ts = [k[0] for k in keys]
        i = max(0, min(len(keys) - 2, int(np.searchsorted(ts, t) - 1)))
        a, b = keys[i], keys[i + 1]
        u = ease((t - a[0]) / (b[0] - a[0]))
        return v(a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, 0.0)
    # larga a barra: cai à frente e salta duas vezes
    t0 = 5.20
    dt = t - t0
    x = xb - 0.18 - min(dt, 0.9) * 0.55
    y0 = 2.06
    gq = 9.8
    tf = math.sqrt(2 * (y0 - r) / gq)
    if dt < tf:
        y = y0 - 0.5 * gq * dt * dt
    else:
        d2 = dt - tf
        vb = gq * tf * 0.28
        tb = 2 * vb / gq
        y = r + max(0.0, vb * (d2 % tb) - 0.5 * gq * (d2 % tb) ** 2) * (1 if d2 < 2 * tb else 0)
    return v(x, y, 0.0)


T_BAR_LAND = 5.20 + math.sqrt(2 * (2.06 - 0.22) / 9.8)


def lift_pose(t):
    xs = X["stop1"]
    p = LK.stand(xs, GROUND, stance=0.32)
    b = bar_state(t)
    # agachar para agarrar, erguer, mergulhar e empurrar
    sq = ease((t - 3.70) / 0.19) * (1 - ease((t - 3.92) / 0.25))
    dip = math.exp(-((t - 4.48) / 0.07) ** 2)
    p["pel"] = p["pel"] + v(-0.12 * sq, -0.36 * sq - 0.10 * dip, 0)
    p["lean"] = 0.02 + 0.65 * sq - 0.05 * ease((t - 4.5) / 0.15)
    p["head"] = -0.10 - 0.25 * ease((t - 4.55) / 0.2)
    for sd, z in (("R", -0.22), ("L", 0.22)):
        hand_to(p, sd, b + v(-0.0, 0.0, z))
        p["knee_t" + sd] = None
    return p


def book_hands(p, k=1.0):
    f, r = r3d.basis(p["yaw"])
    nb = p["pel"] + v(0, r3d.TORSO, 0)
    for sd, sg in (("R", 1), ("L", -1)):
        tgt = nb + f * 0.34 + v(0, -0.30, 0) + r * (0.09 * sg)
        p["hand" + sd] = p["hand" + sd] + (tgt - p["hand" + sd]) * k
    p["head"] = p["head"] + 0.42 * k
    return p


def look_down_pose(t):
    """Na beira do alto: vira-se para a água e olha para baixo (12,0–14,6)."""
    p = LK.stand(X["edge"], GROUND, stance=0.18)
    p0 = GT.pose(T_STOP2)
    k = ease((t - 12.0) / 0.45) * (1 - ease((t - 14.42) / 0.26))
    yaw = YAW_R + (0.30 * math.pi) * k
    f, r = r3d.basis(yaw)
    q = dict(p0)
    q["yaw"] = yaw
    q["head"] = 0.05 + 0.55 * ease((t - 12.15) / 0.4) * (1 - ease((t - 14.40) / 0.25))
    q["lean"] = 0.04 + 0.10 * k
    nb = q["pel"] + v(0, r3d.TORSO, 0)
    for sd, sg in (("R", 1), ("L", -1)):
        q["hand" + sd] = r3d.lerp(q["hand" + sd], nb - v(0, 0.58, 0) + r * ((r3d.SH_W + 0.05) * sg) + f * 0.04, k)
    # pés: rodam com o corpo (pés no sítio, só o direito recua um pouco)
    for sd, sg in (("R", 1), ("L", -1)):
        q["fdir" + sd] = f
    return q


def pose_top(t):
    p = GT.pose(t)
    if 3.62 < t < T_GO1 + 0.3:
        k = ease((t - 3.62) / 0.20) * (1 - ease((t - T_GO1) / 0.25))
        p = r3d.blend(p, lift_pose(t), k)
    if 5.75 < t < 7.65:
        k = ease((t - 5.80) / 0.2) * (1 - ease((t - 7.35) / 0.25))
        p = book_hands(p, k)
    if T_STOP2 - 0.05 < t < DROP + 0.35:
        k = ease((t - 11.95) / 0.10) * (1 - ease((t - DROP + 0.02) / 0.30))
        q = look_down_pose(t)
        q["footR"], q["footL"] = p["footR"], p["footL"]
        p = r3d.blend(p, q, k)
    if t > DROP:                                # depois do drop: de peito aberto, passada firme
        k = ease((t - DROP) / 0.4)
        p["lean"] = p["lean"] - 0.04 * k
        p["head"] = p["head"] - 0.10 * k
    return p


def book_state(t):
    """(alfa, abertura) do livro nas mãos."""
    a = ease((t - 5.85) / 0.18) * (1 - ease((t - 7.30) / 0.18))
    o = ease((t - beat(-12)) / 0.16) * (1 - ease((t - 7.15) / 0.15))
    return a, o


# ---------------------------------------------------------------- poses do reflexo
T_SOFA = beat(-16)          # 3,18: o sofá aparece na água
T_SIT = (T_SOFA + 0.02, T_SOFA + 0.40)
T_ALARM = beat(-14)         # 4,62 toca o despertador
T_SNOOZE = beat(-13)        # 5,34 carrega no snooze
T_PHONE = beat(-12)         # 6,06 telemóvel na mão
T_GLOW = beat(-11)          # 6,78 o ecrã acende-lhe a cara
T_LOOKUP = beat(-3)         # 12,54 baixa o telemóvel e levanta os olhos
T_REACH = (13.45, 14.32)    # a mão sai da água e estica-se para o tornozelo


def seat_pt():
    f, r = r3d.basis(YAW_SOFA)
    return v(X["bstop"], 0.0, 0.0) - f * 0.30


def slouch(t):
    s = 0.15 * ease((t - T_SIT[1]) / 0.6)
    for k in range(-10, -3):                     # afunda-se um pouco mais em cada batida
        s += 0.12 * ease((t - beat(k)) / 0.22)
    return min(1.0, s) * (1 - 0.25 * ease((t - T_LOOKUP) / 0.4))


def pose_bot(t):
    if t >= DROP:
        return pose_top(t)
    if t < T_HOOK:
        return pose_top(t)
    tb = t - lag(t)
    if tb < 2.10:
        p = GT.pose(tb)
    else:
        p = GB.pose(tb)
    # gancho: depois de se atrasar, vira a cabeça para cima, para ele (no mundo dele: para baixo/para a câmara)
    hk = ease((t - beat(-18)) / 0.18) * (1 - ease((t - 2.30) / 0.25))
    p["head"] = p["head"] + 0.55 * hk
    p["head_yaw"] = -0.55 * hk
    if t > 2.75:                                 # pára, vira-se para o sofá que vai aparecer
        st = GB.pose(2.70)
        k = ease((t - 2.80) / 0.30)
        yaw = YAW_R + (YAW_SOFA - YAW_R) * k
        st["yaw"] = yaw
        st["head"] = 0.05
        p = st
    if t > T_SIT[0]:
        k = ease((t - T_SIT[0]) / (T_SIT[1] - T_SIT[0]))
        s = LK.sit(seat_pt(), YAW_SOFA, slouch(t))
        p = r3d.blend(p, s, k)
        p["knee_tR"] = s["knee_tR"] if k > 0.5 else None
        p["knee_tL"] = s["knee_tL"] if k > 0.5 else None
        f, r = r3d.basis(YAW_SOFA)
        nb = p["pel"] + r3d.norm(v(0, 1, 0) * math.cos(p["lean"]) + f * math.sin(p["lean"])) * r3d.TORSO
        # snooze: a mão direita bate no despertador em cima do braço do sofá
        sn = math.exp(-((t - T_SNOOZE + 0.02) / 0.10) ** 2) if t < T_SNOOZE + 0.4 else 0.0
        sn = max(sn, ease((t - T_SNOOZE + 0.18) / 0.12) * (1 - ease((t - T_SNOOZE - 0.06) / 0.2)))
        if sn > 0:
            p["handR"] = r3d.lerp(p["handR"], clock_pos() + v(0, 0.09, 0), sn)
        # telemóvel nas duas mãos à frente do peito
        ph = ease((t - T_PHONE + 0.12) / 0.2) * (1 - ease((t - T_LOOKUP) / 0.35))
        if ph > 0:
            flick = 0.025 * math.exp(-((t - beat(round((t - DROP) / BEAT))) / 0.06) ** 2) if t > T_GLOW else 0
            for sd, sg in (("R", 1), ("L", -1)):
                tgt = nb + f * 0.30 + v(0, -0.26 + (flick if sd == "R" else 0), 0) + r * (0.05 * sg)
                p["hand" + sd] = r3d.lerp(p["hand" + sd], tgt, ph)
            p["head"] = p["head"] + 0.30 * ph
        # levanta os olhos para ele (no mundo dele: cara para a câmara e para baixo)
        lk = ease((t - T_LOOKUP) / 0.35)
        p["head_yaw"] = p.get("head_yaw", 0.0) + (math.pi - YAW_SOFA) * lk
        p["head"] = p["head"] + 0.10 * lk
        # estica o braço direito para o chão à frente (= para a superfície da água)
        rk = ease((t - T_REACH[0] + 0.15) / 0.5)
        if rk > 0:
            p["handR"] = r3d.lerp(p["handR"], reach_point(), rk)
            p["lean"] = p["lean"] + 0.35 * rk
    return p


def reach_point():
    return seat_pt() + v(-0.05, 0.10, -0.62)


def clock_pos():
    f, r = r3d.basis(YAW_SOFA)
    return seat_pt() + r * 0.58 + v(0, 0.62, 0) - f * 0.05


# ---------------------------------------------------------------- luz
NIGHT = dict(top=(0.015, 0.02, 0.05), mid=(0.03, 0.04, 0.09), hor=(0.06, 0.07, 0.13), stars=0.85,
             mount=(0.045, 0.05, 0.10), hill=(0.035, 0.045, 0.08), tree=(0.015, 0.02, 0.04), meadow=(0.04, 0.055, 0.07),
             bank=(0.08, 0.09, 0.11), bank_face=(0.055, 0.055, 0.075), grass=(0.07, 0.10, 0.10), sun=(1, 0.8, 0.5),
             sun_y=-10.0, sun_a=0.0, haze=0.3, fig=(0.60, 0.64, 0.76))
DAWN0 = dict(top=(0.05, 0.08, 0.18), mid=(0.17, 0.22, 0.36), hor=(0.40, 0.44, 0.56), stars=0.30,
             mount=(0.16, 0.19, 0.30), hill=(0.11, 0.14, 0.22), tree=(0.05, 0.07, 0.11), meadow=(0.12, 0.16, 0.19),
             bank=(0.24, 0.25, 0.28), bank_face=(0.15, 0.14, 0.17), grass=(0.19, 0.27, 0.26), sun=(1.0, 0.70, 0.50),
             sun_y=-12.0, sun_a=0.0, haze=0.5, fig=(0.86, 0.89, 0.96))
DAWN1 = dict(top=(0.16, 0.22, 0.42), mid=(0.60, 0.48, 0.55), hor=(0.98, 0.66, 0.46), stars=0.0,
             mount=(0.38, 0.31, 0.41), hill=(0.24, 0.22, 0.29), tree=(0.09, 0.09, 0.13), meadow=(0.24, 0.26, 0.23),
             bank=(0.40, 0.34, 0.30), bank_face=(0.25, 0.19, 0.18), grass=(0.33, 0.41, 0.27), sun=(1.0, 0.70, 0.42),
             sun_y=4.0, sun_a=0.9, haze=0.6, fig=(0.97, 0.93, 0.90))
SUNRISE = dict(top=(0.28, 0.47, 0.76), mid=(0.86, 0.72, 0.58), hor=(1.0, 0.84, 0.58), stars=0.0,
               mount=(0.55, 0.48, 0.53), hill=(0.40, 0.38, 0.37), tree=(0.15, 0.17, 0.17), meadow=(0.40, 0.46, 0.30),
               bank=(0.56, 0.47, 0.35), bank_face=(0.36, 0.27, 0.20), grass=(0.44, 0.58, 0.30), sun=(1.0, 0.86, 0.52),
               sun_y=26.0, sun_a=1.0, haze=0.45, fig=(1.0, 0.985, 0.95))


def pal_mix(a, b, k):
    out = {}
    for key in a:
        if isinstance(a[key], tuple):
            out[key] = mix(a[key], b[key], k)
        else:
            out[key] = a[key] + (b[key] - a[key]) * k
    return out


def pal_top(t):
    if t < 2.4:
        return dict(DAWN0)
    if t < 8.6:
        return pal_mix(DAWN0, DAWN1, ease((t - 2.4) / 6.2))
    p = pal_mix(DAWN1, SUNRISE, ease((t - 8.6) / 5.8))
    return p


def pal_bot(t):
    if t >= DROP or t < 2.45:
        return pal_top(t)
    k = ease((t - 2.45) / 6.5)
    return pal_mix(pal_top(t), NIGHT, k)


# ---------------------------------------------------------------- câmara
CAMX_T = None
CAMX_B = None


def _cam_tracks():
    """Câmara criticamente amortecida a seguir a bacia; o alvo avança velocidade x 2/omega para que, a velocidade
    constante, ele fique exatamente ao centro (e parado, sem avanço: a câmara não se mexe antes dele)."""
    global CAMX_T, CAMX_B
    om = 3.2
    ts = np.arange(-3.0, DUR + 1.0, 1 / 120)
    xt = np.array([GT.X(t) for t in ts])
    vt = np.gradient(xt, ts)
    CAMX_T = (ts, spring_track(ts, xt + vt * 2 / om, omega=om))
    xb = np.array([pose_bot(t)["pel"][0] if 0 <= t < DROP else GT.X(t) for t in ts])
    vb = np.gradient(xb, ts)
    CAMX_B = (ts, spring_track(ts, xb + vb * 2 / om, omega=om))


def shift_y(t, xc):
    return SHIFT0 + 15.0 * ease(GROUND(xc) / HILL)


def make_cam(xc, sy):
    return r3d.Camera(v(xc, CAM_H, -CAM_D), v(xc, CAM_H, 0.0), fov_deg=FOV, W=W, Hs=H, shift=(0.0, sy))


def cams(t):
    xt = float(np.interp(t, *CAMX_T))
    # o enquadramento vertical segue o chão por baixo dele (suavizado pela câmara)
    sy = shift_y(t, xt)
    ct = make_cam(xt, sy)
    xb = float(np.interp(t, *CAMX_B)) if t < DROP else xt
    cb = make_cam(xb, sy + OFF)
    yw = ct.cy + FOCAL * CAM_H / (CAM_D + Z_EDGE)
    return ct, cb, yw


# ---------------------------------------------------------------- desenho
WORLD = None
SYNC = None
PADS = None


def init():
    global WORLD, SYNC
    setup()
    _cam_tracks()
    WORLD = LK.World(GROUND, x0=-25, x1=X["end"] + 25)
    global PADS
    PADS = LK.Pads(-10, X["end"] + 10)
    from lib.beats import BeatSync
    SYNC = BeatSync.grid(83.35, drop_at=DROP, duration=DUR + 1)


def hand_spec(J, side, mode):
    h, e = J["hand" + side], J["elb" + side]
    fa = r3d.norm(h - e)
    if mode == "grip":
        return r3d.norm(fa + v(0, 0, 0)), 0.75
    if mode == "phone":
        return r3d.norm(fa + v(0, 0.4, 0)), 0.55
    if mode == "open":
        return fa, 0.05
    if mode == "book":
        return r3d.norm(fa + v(0, 0.5, 0)), 0.35
    return fa, 0.45


def draw_person(ctx, cam, J, fc, modes=("walk", "walk"), eyes=True):
    far_side = "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"
    dch = cam.depth(J["chest"])
    fc = np.asarray(fc, float)
    hands = []
    for sd, md in zip(("L", "R"), modes):
        fw, cu = hand_spec(J, sd, md)
        col = tuple(fc * 0.88) if sd == far_side else tuple(fc)
        hands.append((cam.depth(J["hand" + sd]) > dch + 0.06, sd, fw, cu, col))
    for behind, sd, fw, cu, col in hands:
        if behind:
            draw_hand(ctx, cam, J, sd, fw, cu, col=col)
    r3d.draw_figure(ctx, cam, J, white=tuple(fc), far=tuple(fc * 0.88), lw=0.020, far_side=far_side)
    for behind, sd, fw, cu, col in hands:
        if not behind:
            draw_hand(ctx, cam, J, sd, fw, cu, col=col)
    if eyes:
        LK.eyes(ctx, cam, J)


def draw_barbell(ctx, cam, t, fc, which):
    """which = 'far' (disco de lá, antes do boneco) ou 'near' (barra + disco de cá, depois)."""
    b = bar_state(t)
    if t > 9.0 and cam.px(b)[0] < -200:
        return
    sc = cam.scale(b)
    line = (0.03, 0.03, 0.035)
    zs = (0.30,) if which == "far" else (-0.30,)
    if which == "near":
        pa, pb = cam.px(b + v(0, 0, 0.42)), cam.px(b + v(0, 0, -0.42))
        ctx.move_to(*pa)
        ctx.line_to(*pb)
        ctx.set_line_width(0.05 * sc)
        ctx.set_source_rgb(*line)
        ctx.stroke()
        ctx.move_to(*pa)
        ctx.line_to(*pb)
        ctx.set_line_width(0.026 * sc)
        ctx.set_source_rgb(0.62, 0.64, 0.68)
        ctx.stroke()
    for z in zs:
        c = b + v(0, 0, z)
        x, y = cam.px(c)
        s = cam.scale(c)
        for rr, col in ((0.22, (0.10, 0.10, 0.12)), (0.17, (0.17, 0.17, 0.20)), (0.035, (0.55, 0.57, 0.6))):
            ctx.arc(x, y, rr * s, 0, 2 * math.pi)
            ctx.set_source_rgb(*col)
            ctx.fill_preserve()
            ctx.set_source_rgb(*line)
            ctx.set_line_width(0.012 * s)
            ctx.stroke()


def draw_book(ctx, cam, J, t):
    """Livro aberto nas mãos (3D): lombada vertical do lado de lá, capas vermelhas abertas para ele."""
    a, o = book_state(t)
    if a < 0.02:
        return
    f, r = J["f"], J["r"]
    k = (0.4 + 0.6 * a) * 1.35
    spine = (J["handR"] + J["handL"]) / 2 + f * 0.05 + v(0, 0.08, 0)
    phi = math.radians(8 + 52 * o)
    hw, hh = 0.17 * k, 0.12 * k
    up = v(0, 1, 0)
    quads = []
    for sg in (1, -1):
        d = r3d.norm(r * (sg * math.sin(phi)) - f * math.cos(phi))
        cov = [spine - up * hh, spine + up * hh, spine + up * hh + d * hw, spine - up * hh + d * hw]
        dp = r3d.norm(r * (sg * math.sin(phi * 0.85)) - f * math.cos(phi * 0.85))
        pg = [spine - up * hh * 0.92, spine + up * hh * 0.92, spine + up * hh * 0.92 + dp * hw * 0.95,
              spine - up * hh * 0.92 + dp * hw * 0.95]
        dep = cam.depth(spine + d * hw * 0.5)
        nrm = np.cross(up, d)
        inner = np.sign(np.dot(J["head"] - spine, nrm)) == np.sign(np.dot(cam.pos - spine, nrm))
        quads.append((dep + (0.0 if inner else -0.002), cov, (0.74, 0.17, 0.15)))
        quads.append((dep - (0.001 if inner else -0.0), pg, (0.97, 0.95, 0.88)))
    quads.sort(key=lambda q: -q[0])
    sc = cam.scale(spine)
    for _, pts, col in quads:
        ctx.new_path()
        for i, p in enumerate(pts):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(p))
        ctx.close_path()
        ctx.set_source_rgba(*col, a)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.03, 0.03, 0.035, a)
        ctx.set_line_width(0.010 * sc)
        ctx.stroke()


def sofa_items(t):
    """Caixas do sofá (no mundo do reflexo). Aparece a crescer com ressalto em T_SOFA."""
    k = (t - T_SOFA + 0.06) / 0.30
    if k <= 0:
        return []
    s = LK.ease(min(1.0, k)) * (1 + 0.12 * math.sin(math.pi * min(1.0, k)))
    f, r = r3d.basis(YAW_SOFA)
    base = seat_pt()
    col = (0.62, 0.42, 0.30)
    cush = (0.70, 0.50, 0.36)
    sink = 0.05 * slouch(t)
    items = []

    def add(off_r, off_y, off_f, size, c):
        p = base + r * off_r * s + v(0, off_y * s, 0) + f * off_f * s
        items.append((p, tuple(np.array(size) * s), YAW_SOFA, c))
    add(0, 0.22, 0.0, (1.55, 0.30, 0.80), col)                  # base
    add(0, 0.42 - sink, 0.05, (1.15, 0.12, 0.66), cush)         # almofada do assento
    add(0, 0.72, -0.33, (1.55, 0.70, 0.18), col)                # costas
    add(0, 0.66 - sink * 0.5, -0.20, (1.10, 0.36, 0.12), cush)  # almofada das costas
    add(0.70, 0.45, 0.0, (0.18, 0.46, 0.80), col)               # braços
    add(-0.70, 0.45, 0.0, (0.18, 0.46, 0.80), col)
    for sr in (-0.65, 0.65):
        for sf in (-0.32, 0.32):
            add(sr, 0.04, sf, (0.07, 0.08, 0.07), (0.15, 0.10, 0.08))
    return items


def draw_clock(ctx, cam, t):
    k = ease((t - T_ALARM + 0.1) / 0.15)
    if k <= 0.01:
        return
    c = clock_pos()
    sc = cam.scale(c)
    x, y = cam.px(c)
    ring_on = T_ALARM <= t < T_SNOOZE
    shake = 0.010 * sc * math.sin(t * 90) if ring_on else 0.0
    squash = 1.0 - 0.25 * math.exp(-((t - T_SNOOZE) / 0.08) ** 2)
    ctx.save()
    ctx.translate(x + shake, y)
    ctx.scale(k, k * squash)
    R = 0.075 * sc
    line = (0.03, 0.03, 0.035)
    for sg in (-1, 1):                               # campainhas
        ctx.arc(sg * R * 0.62, -R * 0.95, R * 0.38, math.pi, 2 * math.pi)
        ctx.close_path()
        ctx.set_source_rgb(0.80, 0.70, 0.30)
        ctx.fill_preserve()
        ctx.set_source_rgb(*line)
        ctx.set_line_width(0.010 * sc)
        ctx.stroke()
    for sg in (-1, 1):                               # pés
        ctx.move_to(sg * R * 0.5, R * 0.8)
        ctx.line_to(sg * R * 0.75, R * 1.2)
        ctx.set_line_width(0.016 * sc)
        ctx.stroke()
    ctx.arc(0, 0, R, 0, 2 * math.pi)
    ctx.set_source_rgb(0.78, 0.18, 0.16)
    ctx.fill_preserve()
    ctx.set_source_rgb(*line)
    ctx.stroke()
    ctx.arc(0, 0, R * 0.74, 0, 2 * math.pi)
    ctx.set_source_rgb(0.97, 0.95, 0.90)
    ctx.fill()
    ctx.move_to(0, 0)
    ctx.line_to(0, -R * 0.55)
    ctx.move_to(0, 0)
    ctx.line_to(R * 0.38, R * 0.1)
    ctx.set_source_rgb(*line)
    ctx.set_line_width(0.012 * sc)
    ctx.stroke()
    if ring_on:                                      # riscos de vibração
        for sg in (-1, 1):
            for j in range(2):
                rr = R * (1.35 + 0.35 * j)
                ctx.arc(0, -R * 0.2, rr, -math.pi / 2 + sg * 0.5 - 0.35, -math.pi / 2 + sg * 0.5 + 0.35) if sg > 0 \
                    else ctx.arc(0, -R * 0.2, rr, -math.pi / 2 - 0.5 - 0.35, -math.pi / 2 - 0.5 + 0.35)
                ctx.set_line_width(0.012 * sc)
                ctx.set_source_rgb(0.97, 0.95, 0.90)
                ctx.stroke()
    ctx.restore()


def phone_state(t):
    a = ease((t - T_PHONE + 0.12) / 0.2) * (1 - ease((t - T_LOOKUP) / 0.35))
    g = ease((t - T_GLOW) / 0.12) * (1 - ease((t - T_LOOKUP) / 0.3))
    return a, g


def draw_phone(ctx, cam, J, t):
    a, g = phone_state(t)
    if a < 0.02:
        return
    c = (J["handR"] + J["handL"]) / 2 + v(0, 0.04, 0)
    sc = cam.scale(c)
    x, y = cam.px(c)
    # luz do ecrã na cara
    if g > 0.01:
        hx, hy = cam.px(J["head"])
        gl = cairo.RadialGradient(hx, hy, 0, hx, hy, 0.5 * sc)
        gl.add_color_stop_rgba(0, 0.55, 0.78, 1.0, 0.55 * g)
        gl.add_color_stop_rgba(1, 0.55, 0.78, 1.0, 0.0)
        ctx.set_source(gl)
        ctx.arc(hx, hy, 0.5 * sc, 0, 2 * math.pi)
        ctx.fill()
        gl = cairo.RadialGradient(x, y, 0, x, y, 0.35 * sc)
        gl.add_color_stop_rgba(0, 0.6, 0.82, 1.0, 0.45 * g)
        gl.add_color_stop_rgba(1, 0.6, 0.82, 1.0, 0.0)
        ctx.set_source(gl)
        ctx.arc(x, y, 0.35 * sc, 0, 2 * math.pi)
        ctx.fill()
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.5)
    w, h = 0.065 * sc * a, 0.12 * sc * a
    ctx.rectangle(-w / 2, -h / 2, w, h)
    ctx.set_source_rgb(0.06, 0.06, 0.08)
    ctx.fill_preserve()
    ctx.set_source_rgb(0.02, 0.02, 0.025)
    ctx.set_line_width(0.008 * sc)
    ctx.stroke()
    ctx.rectangle(-w / 2 + 0.008 * sc, -h / 2 + 0.010 * sc, w - 0.016 * sc, h - 0.02 * sc)
    ctx.set_source_rgb(*mix((0.12, 0.14, 0.18), (0.75, 0.90, 1.0), g))
    ctx.fill()
    ctx.restore()


def emerge_state(t):
    """(ponta 0..1 do caminho base->tornozelo, curl, afundar 0..1)."""
    if t < T_REACH[0] or t > 15.6:
        return None
    up = ease((t - T_REACH[0]) / (T_REACH[1] - T_REACH[0]))
    grab = ease((t - DROP) / 0.10)
    sink = ease((t - DROP - 0.18) / 0.5)
    return up, grab, sink


def draw_emerging_arm(ctx, ct, yw, t, J, bx):
    st = emerge_state(t)
    if st is None:
        return
    up, grab, sink = st
    dw = CAM_D + Z_EDGE
    c0 = cams(T_REACH[0])[0]
    xw = c0.pos[0] + (bx - c0.cx) * dw / FOCAL
    base = v(xw, -0.02, Z_EDGE)
    ank = AnkleMem.get(t, J)
    tgt = ank + v(-0.10, -0.06, -0.02)
    tr = 0.008 * math.sin(t * 38) * (1 - grab)        # treme quando está quase
    tip_full = base + (tgt - base) * (0.92 + 0.08 * grab) + v(tr, 0, 0)
    tip = base + (tip_full - base) * up
    tip = tip + (base + v(0, -0.35, 0) - tip) * sink
    if tip[1] < -0.05:
        return
    col = (0.42, 0.54, 0.86)
    line = (0.02, 0.02, 0.04)
    d = tip - base
    L = float(np.linalg.norm(d))
    if L < 0.02:
        return
    # braço: curva suave da água até ao pulso, mais grosso em baixo
    side = r3d.norm(np.cross(d, v(0, 0, 1)))
    mid = base + d * 0.5 + side * 0.06 * L
    pts = [base + (1 - u) ** 2 * 0 + (2 * (1 - u) * u) * (mid - base) + u * u * (tip - base) for u in np.linspace(0, 1, 7)]
    from lib2.rig import capsule
    sc = ct.scale(base)
    ctx.save()
    # recorte: só acima da linha da água
    ctx.rectangle(0, 0, W, yw + 1)
    ctx.clip()
    for pass_ in (0, 1):
        ctx.new_path()
        for i in range(len(pts) - 1):
            ra = 0.055 - 0.018 * i / 6
            rb = 0.055 - 0.018 * (i + 1) / 6
            extra = 0.020 * sc if pass_ == 0 else 0
            capsule(ctx, ct.px(pts[i]), ra * sc + extra, ct.px(pts[i + 1]), rb * sc + extra)
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        ctx.set_source_rgb(*(line if pass_ == 0 else col))
        ctx.fill()
    # brilho de água ao longo do braço
    ctx.new_path()
    for i, p in enumerate(pts[1:-1]):
        x, y = ct.px(p + v(-0.025, 0, 0))
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    ctx.set_source_rgba(0.80, 0.90, 1.0, 0.6)
    ctx.set_line_width(0.012 * sc)
    ctx.stroke()
    Jd = dict(chest=tip)
    fw = r3d.norm(tip - pts[-2])
    draw_hand(ctx, ct, Jd, "R", fw, 0.08 + 0.92 * grab, col=col, wrist=tip, line=line)
    ctx.restore()
    # gotas a escorrer
    for k in range(5):
        u = ((t * 0.9 + k * 0.21) % 1.0)
        p = pts[min(5, int((1 - u) * 6))]
        x, y = ct.px(p)
        ctx.arc(x + 0.03 * sc * math.sin(k * 7), y + u * 0.05 * sc, 0.008 * sc, 0, 2 * math.pi)
        ctx.set_source_rgba(0.55, 0.70, 0.95, 0.7 * (1 - u))
        ctx.fill()


class AnkleMem:
    """Tornozelo de cá dele no instante do drop (a mão fecha onde ele ESTAVA)."""
    cache = None

    @classmethod
    def get(cls, t, J):
        if t < DROP - 0.02:
            return J["ankR"]
        if cls.cache is None:
            cls.cache = r3d.solve(pose_top(DROP - 0.02))["ankR"]
        return cls.cache


def splash(ctx, cx, cy, u, sc, n=14, seed=3):
    if not (0 <= u < 1):
        return
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = rng.uniform(-2.6, -0.5)
        sp = rng.uniform(0.6, 1.6)
        x = cx + math.cos(a) * sp * u * 0.5 * sc
        y = cy + math.sin(a) * sp * u * 0.6 * sc + 2.2 * (u ** 2) * 0.5 * sc
        if y > cy + 2:
            continue
        ctx.arc(x, y, (0.016 + 0.01 * rng.random()) * sc * (1 - 0.5 * u), 0, 2 * math.pi)
        ctx.set_source_rgba(0.80, 0.90, 1.0, 0.85 * (1 - u))
        ctx.fill()


def render_world(cam, pal, pose, t, who, H_s):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H_s)
    ctx = cairo.Context(surf)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    WORLD.draw(ctx, cam, pal, W=W, H=H_s)
    WORLD.bank(ctx, cam, pal, W=W)
    J = r3d.solve(pose)
    fc = pal["fig"]
    if who == "top":
        lifting = 3.62 < t < 5.22
        modes = ("grip", "grip") if lifting and 3.80 < t < 5.2 else (("book", "book") if book_state(t)[0] > 0.3
                                                                    else ("walk", "walk"))
        draw_barbell(ctx, cam, t, fc, "far")
        draw_person(ctx, cam, J, fc, modes)
        draw_barbell(ctx, cam, t, fc, "near")
        draw_book(ctx, cam, J, t)
    else:
        items = sofa_items(t) if t < DROP else []
        dp = cam.depth(J["pel"])
        isf = [cam.depth(it[0]) < dp - 0.05 and it[0][1] > 0.3 and abs(it[1][0] - 0.18 * (it[1][1] / 0.46)) < 0.02
               for it in items]
        front = [it for it, fl in zip(items, isf) if fl]
        back = [it for it, fl in zip(items, isf) if not fl]
        if back:
            LK.boxes(ctx, cam, back)
        ph = phone_state(t)[0] > 0.3 and t < DROP
        reach = t > T_REACH[0] - 0.2 and t < DROP
        modes = ("phone", "open" if reach else "phone") if ph else ("walk", "open" if reach else "walk")
        draw_person(ctx, cam, J, fc, modes)
        if front:
            LK.boxes(ctx, cam, front)
        if t < DROP:
            draw_clock(ctx, cam, t)
            draw_phone(ctx, cam, J, t)
    WORLD.reeds_draw(ctx, cam, pal, t)
    return surf, J


def vignette(ctx, a=0.5):
    g = cairo.RadialGradient(W / 2, H * 0.45, H * 0.35, W / 2, H * 0.45, H * 0.85)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, a)
    ctx.set_source(g)
    ctx.paint()


def render_frame(t):
    t = t % DUR
    ct, cb, yw = cams(t)
    pt, pb = pose_top(t), pose_bot(t)
    palt, palb = pal_top(t), pal_bot(t)
    s_top, Jt = render_world(ct, palt, pt, t, "top", H)
    s_bot, Jb = render_world(cb, palb, pb, t, "bot", int(yw + OFF + 8))
    A = LK.to_np(s_top)
    B = LK.to_np(s_bot)
    after = ease((t - DROP) / 0.25)
    tint = mix((0.50, 0.60, 0.80), (0.78, 0.78, 0.80), after)
    water = mix((0.03, 0.05, 0.10), (0.10, 0.12, 0.16), after)
    pul = SYNC.pulse(t, decay=0.22) if t > 2.4 else 0.0
    amp = 1.0 + 0.6 * pul * (0.5 + after)
    calm = 1 - ease((t - (DUR - 0.6)) / 0.5) * 0  # (mantém igual ao início)
    out = LK.reflect(A, B, yw, t, off=OFF, amp=amp * calm, tint=tint, water=water,
                     gloss=palt["hor"], gloss_a=0.10 + 0.10 * after)
    surf = cairo.ImageSurface.create_for_data(out, cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    # linha da água: fio de luz fino
    ctx.rectangle(0, yw - 1, W, 2.5)
    ctx.set_source_rgba(*palt["hor"], 0.35)
    ctx.fill()
    PADS.draw(ctx, ct, dict(pad=mix(palt["grass"], (0.02, 0.04, 0.05), 0.55)), t)
    # anéis na água: um em cada batida (depois do gancho), por baixo do reflexo
    bxr = cb.px(Jb["pel"])[0] if t < DROP else ct.px(Jt["pel"])[0]
    for k in range(-21, 9):
        tb = beat(k)
        u = (t - tb) / 1.3
        if 0 <= u < 1 and tb > 2.3 and not (13.4 < tb < 14.5):
            strong = 1.0 if tb >= DROP else 0.55
            LK.ring(ctx, bxr + 40 * math.sin(k * 2.1), yw + 70 + 25 * math.sin(k * 1.3), 40 + 300 * u ** 0.7,
                    0.45 * strong * (1 - u) ** 1.5, col=palt["hor"], lw=2.2)
    # gancho: o reflexo atrasa-se -> pequeno anel na linha da água por baixo dele
    u = (t - T_HOOK) / 1.0
    if 0 <= u < 1:
        LK.ring(ctx, bxr, yw + 12, 20 + 160 * u ** 0.7, 0.5 * (1 - u), col=palt["hor"], lw=2.0)
    # sofá aparece: anel
    u = (t - T_SOFA) / 1.2
    if 0 <= u < 1:
        LK.ring(ctx, bxr, yw + 120, 60 + 380 * u ** 0.7, 0.55 * (1 - u), col=palt["hor"], lw=2.5)
    # a mão que sai da água
    bx_hand = W / 2 - 10
    if T_REACH[0] - 0.2 < t < 15.7:
        bx_hand = cams(T_REACH[0])[1].px(reach_point())[0]
        draw_emerging_arm(ctx, ct, yw, t, Jt, bx_hand)
        u = (t - T_REACH[0]) / 0.9
        if 0 <= u < 1:
            LK.ring(ctx, bx_hand, yw + 6, 15 + 120 * u ** 0.7, 0.7 * (1 - u), col=(0.9, 0.95, 1.0), lw=2.2)
            splash(ctx, bx_hand, yw, u * 1.6, ct.scale(v(0, 0, Z_EDGE)), seed=4)
        u = (t - DROP - 0.55) / 0.9
        if 0 <= u < 1:
            LK.ring(ctx, bx_hand, yw + 8, 20 + 220 * u ** 0.7, 0.8 * (1 - u), col=(0.95, 0.97, 1.0), lw=2.6)
            splash(ctx, bx_hand, yw, u * 1.4, ct.scale(v(0, 0, Z_EDGE)), n=18, seed=7)
    # drop: clarão quente na água e onda de anéis
    u = (t - DROP) / 0.45
    if 0 <= u < 1:
        ctx.rectangle(0, yw, W, H - yw)
        ctx.set_source_rgba(1.0, 0.93, 0.75, 0.30 * (1 - u) ** 2)
        ctx.fill()
        for j in range(3):
            LK.ring(ctx, W / 2, yw + 5, 60 + (500 + 200 * j) * u ** 0.6, 0.6 * (1 - u), col=(1, 0.95, 0.8), lw=3)
    vignette(ctx, 0.45 if t < DROP else 0.35)
    return surf


# ---------------------------------------------------------------- render
def _render_range(args):
    i0, i1 = args
    init()
    os.makedirs(TMP, exist_ok=True)
    for i in range(i0, i1):
        render_frame(i / FPS).write_to_png(os.path.join(TMP, f"f{i:04d}.png"))
    return i1 - i0


def keys(times, path, cols=6):
    init()
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    ims = []
    for t in times:
        p = os.path.join(TMP, f"key_{t:05.2f}.png")
        render_frame(t).write_to_png(p)
        ims.append(Image.open(p).convert("RGB"))
    w, h = 360, 640
    cols = min(len(ims), cols)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 30)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for k, (t, im) in enumerate(zip(times, ims)):
        x, y = (k % cols) * w, (k // cols) * (h + 30)
        sheet.paste(im.resize((w, h)), (x, y + 30))
        d.text((x + 8, y + 8), f"{t:.2f}s", fill=(255, 255, 255))
        d.line([(x + w // 2, y + 30), (x + w // 2, y + 30 + h)], fill=(255, 0, 0))
        d.line([(x, y + 30 + int(h * 0.82)), (x + w, y + 30 + int(h * 0.82))], fill=(255, 255, 0))
        d.line([(x + int(w * 0.84), y + 30), (x + int(w * 0.84), y + 30 + h)], fill=(255, 128, 0))
    sheet.save(path)
    return path


# ---------------------------------------------------------------- som
def build_sfx(path):
    from lib import sfx
    SR = sfx.SR
    mix_ = sfx.Mix(DUR)
    rng = np.random.default_rng(23)
    n = int(DUR * SR)
    tt = np.arange(n) / SR
    # água: marulho contínuo (ruído grave/médio com ondulação lenta), igual no início e no fim (loop)
    w1 = sfx._band(rng.standard_normal(n).astype(np.float32), 150, 900, 2)
    w2 = sfx._band(rng.standard_normal(n).astype(np.float32), 900, 3500, 2) * 0.25
    lap = (0.65 + 0.35 * np.sin(2 * np.pi * tt / DUR * 9) * np.sin(2 * np.pi * tt / DUR * 4 + 1)).astype(np.float32)
    water = (w1 + w2) * lap
    water /= np.abs(water).max() + 1e-6
    fade = int(0.3 * SR)                     # junta o fim ao início sem salto
    water[-fade:] = water[-fade:] * np.linspace(1, 0, fade) + water[:fade] * np.linspace(0, 1, fade)
    mix_.add(water, 0.0, gain_db=-27)
    # passos leves (só os dele): cada pouso de pé
    steps = []
    s_prev = GT.S(0.0)
    for i in range(1, NF + 1):
        t = i / FPS
        s = GT.S(t)
        for m in range(math.floor(s_prev - 0.5) + 1, math.floor(s - 0.5) + 1):
            steps.append(t)
        s_prev = s
    for k, ts in enumerate(steps):
        g = rng.standard_normal(int(0.07 * SR)).astype(np.float32)
        st = sfx._band(g, 200, 1800, 2) * sfx._env(len(g), 0.002, 0.020)
        st += 0.5 * sfx._band(g, 2500, 6000, 2) * sfx._env(len(g), 0.001, 0.010)
        mix_.add(st / (np.abs(st).max() + 1e-6), ts, gain_db=-33 + (2 if RUN_TOP(ts) > 0.5 else 0),
                 pan=0.1 * math.sin(k))
    # barra no chão (pancada abafada)
    mix_.add(sfx.thud(0.4, 90, seed=3), T_BAR_LAND, gain_db=-24)
    # plop quando a mão sai da água e salpico quando volta a cair
    mix_.add(plop(seed=1), T_REACH[0], gain_db=-17)
    mix_.add(splash_sfx(seed=2), DROP + 0.55, gain_db=-20)
    # acorde quente no drop
    n4 = int(3.5 * SR)
    t4 = np.arange(n4) / SR
    ch = sum(a * np.sin(2 * np.pi * f * t4) for f, a in ((146.8, 1.0), (220.0, 0.7), (293.7, 0.5), (370.0, 0.35),
                                                          (440.0, 0.25)))
    ch *= np.clip(t4 / 0.03, 0, 1) * np.exp(-t4 / 1.6)
    mix_.add((ch / 2.2).astype(np.float32), DROP, gain_db=-21)
    sfx.write_wav(path, mix_.render(peak_db=-3.0))


def plop(seed=0):
    from lib import sfx
    SR = sfx.SR
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 420 + 900 * np.exp(-t / 0.03)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) * np.exp(-t / 0.07)
    rng = np.random.default_rng(seed)
    g = sfx._band(rng.standard_normal(n).astype(np.float32), 800, 5000, 2) * sfx._env(n, 0.001, 0.05) * 0.4
    out = tone + g
    return (out / (np.abs(out).max() + 1e-6)).astype(np.float32)


def splash_sfx(seed=0):
    from lib import sfx
    SR = sfx.SR
    n = int(0.9 * SR)
    rng = np.random.default_rng(seed)
    g = sfx._band(rng.standard_normal(n).astype(np.float32), 500, 6000, 2) * sfx._env(n, 0.003, 0.16)
    for k in range(10):
        i = int(rng.uniform(0.08, 0.7) * SR)
        p = plop(seed=seed + k)[: int(0.15 * SR)] * rng.uniform(0.1, 0.3)
        g[i:i + len(p)] += p[: max(0, min(len(p), n - i))]
    return g / (np.abs(g).max() + 1e-6)


def encode(name, audio=None, music=False):
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, name)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(TMP, "f%04d.png")]
    if music:
        cmd += ["-ss", f"{MUSIC_START:.3f}", "-i", MUSIC]
        if audio:
            cmd += ["-i", audio, "-filter_complex",
                    f"[1:a]volume=0.9,atrim=0:{DUR},afade=t=out:st={DUR - 0.1}:d=0.1[m];[2:a]volume=0.8[s];"
                    "[m][s]amix=inputs=2:normalize=0[a]", "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a", "-af", f"atrim=0:{DUR},afade=t=out:st={DUR - 0.1}:d=0.1"]
    elif audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if audio or music:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [out]
    subprocess.run(cmd, check=True)
    return out


def main():
    args = sys.argv[1:]
    if "--keys" in args:
        ts = [float(a) for a in args[args.index("--keys") + 1:]] or [0.5, 9.8, 14.85]
        print(keys(ts, os.path.join(TMP, "keys.png")))
        return
    if "--sheet" in args:
        ts = [0.0, 1.3, 2.0, 2.9, 3.5, 4.3, 4.8, 5.5, 6.4, 7.2, 8.4, 9.6, 10.8, 12.2, 13.0, 13.8, 14.3, 14.8,
              15.3, 16.2, 17.4, 18.6, 19.5, 19.97]
        print(keys(ts, os.path.join(TMP, "sheet.png")))
        return
    procs = 4
    chunks = [(k * NF // procs, (k + 1) * NF // procs) for k in range(procs)]
    with Pool(procs) as p:
        p.map(_render_range, chunks)
    init()
    wav = os.path.join(TMP, "sfx.wav")
    build_sfx(wav)
    ver = os.environ.get("RF_VER", "v1")
    print(encode(f"023_reflexo_{ver}.mp4", audio=wav))
    print(encode(f"023_reflexo_{ver}_mudo.mp4"))
    print(encode(f"023_reflexo_{ver}_preview_musica.mp4", audio=wav, music=True))


if __name__ == "__main__":
    main()
