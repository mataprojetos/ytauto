"""#027 A MOCHILA — ele sobe uma encosta íngreme com uma mochila enorme cheia de pedras, quase sem conseguir andar.
Cai de joelhos, tira a mochila, ajoelha-se ao lado dela e tira as pedras uma a uma (uma por batida), cada uma com uma
palavra gravada, e atira-as encosta abaixo. A última e maior (REGRET) sai no drop; levanta-se, mochila vazia ao ombro,
e corre até ao cume ao nascer do sol. Corte seco.
Bonecos como no #022 (chapados, brancos com contorno preto, luvas de cartoon), tudo por código (lib2/r3d + hands).

    python3 videos/027_mochila.py --keys 0.9 11.2 20.6     # frames-chave (PNG)
    python3 videos/027_mochila.py --strip 7.3 9.0 2          # tira de frames seguidos
    python3 videos/027_mochila.py --check                   # saltos das articulações entre frames
    python3 videos/027_mochila.py                           # render completo (4 processos) + som + versões

Música só para a pré-visualização: X-COOL a começar no 0 (pausa 13,4–14,4 s, drop 14,698 s).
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
from lib2.anim import PoseTrack, Curve, norm_pose, pmix, shoulder  # noqa: E402
from lib2.hands import draw_hand  # noqa: E402
from lib2.r3d import v  # noqa: E402

W, H, FPS = 1080, 1920, 30
OUT = os.path.join(ROOT, "out")
TMP = os.environ.get("MO_TMP", "/tmp/mo027")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")

BEAT = 60.0 / 83.35
DROP = 14.698


def B(k):
    return DROP + k * BEAT


DUR = round(B(9) * FPS) / FPS          # 21,17 s: corte seco numa batida
NF = int(round(DUR * FPS))
UP = v(0, 1, 0)
TH = math.radians(30.0)
SL = math.tan(TH)
Z_EDGE = -0.95                         # aresta da frente do trilho
Z_BACK = 1.35                          # aresta de trás (crista)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return ease((t - a) / (b - a))


def mix(a, b, k):
    return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))


def nrm(a):
    a = np.asarray(a, float)
    return a / (np.linalg.norm(a) + 1e-9)


# ---------------------------------------------------------------- encosta
X_TOP = 19.0                           # acertado em setup() (fim da corrida)
TOP_R = 1.6                            # arredondar do cume


def g(x):
    """Perfil do trilho (z = 0): rampa a 30°, cume arredondado em X_TOP, plano curto e a descer depois."""
    xa = X_TOP - TOP_R
    if x <= xa:
        return SL * x
    if x <= X_TOP + TOP_R:
        u = (x - xa) / (2 * TOP_R)
        # de declive SL para 0 (meia parábola) e depois para -0.5 SL
        if u <= 0.5:
            uu = u / 0.5
            return SL * xa + SL * TOP_R * (uu - 0.5 * uu * uu)
        uu = (u - 0.5) / 0.5
        return SL * xa + SL * TOP_R * 0.5 - 0.35 * SL * TOP_R * uu * uu
    return g(X_TOP + TOP_R) - 0.7 * SL * (x - X_TOP - TOP_R)


def slope_n(x):
    d = (g(x + 0.05) - g(x - 0.05)) / 0.1
    return nrm(v(-d, 1, 0))


# ---------------------------------------------------------------- tempos
T_BUCKLE = B(-19)       # 1,02 cai sobre um joelho
T_UP = B(-17)           # 2,46 já de pé (curvado)
STEPS = [B(-16), B(-15), B(-14), B(-13), B(-12), B(-11)]     # passos pesados nas batidas
T_KNEES = B(-10)        # 7,50 cai de joelhos
T_PACK_OFF = B(-9)      # 8,22 a mochila bate no chão
T_TURNED = 8.95
T_OPEN = 9.25
STONE_T = [B(-7), B(-6), B(-5), B(-4), B(-3), B(-2)]        # 9,66 … 13,26 (uma por batida)
WORDS = [("WHAT THEY", "THINK"), ("PAST", "MISTAKES"), ("SELF-DOUBT",), ("OTHERS'", "EXPECTATIONS"), ("FEAR",),
         ("COMPARISON",)]
STONE_R = [0.23, 0.225, 0.22, 0.30, 0.20, 0.23]
T_REL = 0.24            # largar a pedra (depois da batida)
T_REGRET = DROP         # REGRET largada no drop
REGRET_R = 0.34
T_STAND = 15.40         # de pé, começa a correr

PACE = 0.26
HIP_B = 0.72            # altura da bacia curvado


# ---------------------------------------------------------------- poses
def feet_pose(x, z, side, yaw=math.pi / 2):
    f, r = r3d.basis(yaw)
    sg = 1 if side == "R" else -1
    p = v(x, 0, z) + r * (0.10 * sg)
    p[1] = g(p[0]) + 0.07
    return p


def bent(xp, fL, fR, sink=0.0, lean=0.70, head=0.38, yaw=math.pi / 2, roll=0.0):
    """Curvado sob a mochila, mãos nas alças à frente do peito."""
    f, r = r3d.basis(yaw)
    pel = v(xp, g(xp) + HIP_B - sink, 0.0)
    lean = lean + 0.22
    q = dict(pel=pel, yaw=yaw, lean=lean, roll=roll, head=head, head_yaw=0.0, footL=fL, footR=fR)
    sh = {s: shoulder(q, s) for s in ("L", "R")}
    tu = nrm(UP * math.cos(lean) + f * math.sin(lean))
    for s, sg in (("L", -1), ("R", 1)):
        q["hand" + s] = sh[s] + f * 0.16 - tu * 0.20 + r * (0.02 * sg) - UP * 0.04
    return q


def kneel_side(xk, lean, head, yaw=math.pi / 2, hands=None, up=0.0):
    """De joelhos (os dois), canelas deitadas para trás; xk = x dos joelhos (centro)."""
    f, r = r3d.basis(yaw)
    q = dict(yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0)
    ks = {}
    for s, sg in (("L", -1), ("R", 1)):
        k = v(xk, 0, 0.0) + r * (0.11 * sg) + f * 0.0
        k[1] = g(k[0]) + 0.075
        a = k - f * 0.40
        a[1] = g(a[0]) + 0.085
        ks[s] = k
        q["foot" + s] = a
        q["knee_t" + s] = k + f * 0.3 + UP * 0.05
    kc = (ks["L"] + ks["R"]) / 2
    q["pel"] = kc - f * 0.06 + UP * (0.425 + up)
    for s, sg in (("L", -1), ("R", 1)):
        q["hand" + s] = q["pel"] + f * 0.28 + r * (0.13 * sg) + UP * 0.03
    return q


def build_hero():
    """Poses-chave do herói até ficar de pé (T_STAND)."""
    K = []
    yaw = math.pi / 2
    # gancho: R a meio do passo (de -0.39 para 0.13), L assente em -0.13
    xL, xR = -0.13, -0.39
    fL0 = feet_pose(xL, 0, "L")
    fR_a, fR_b = feet_pose(-0.39, 0, "R"), feet_pose(0.13, 0, "R")
    mid = (fR_a + fR_b) / 2 + UP * 0.10
    K.append((-0.30, bent(-0.20, fL0, fR_a, sink=0.03)))
    K.append((0.0, bent(-0.10, fL0, (fR_a + mid) / 2 + UP * 0.03, sink=0.0)))
    K.append((0.14, bent(-0.04, fL0, mid, sink=-0.01)))
    K.append((B(-20), bent(0.0, fL0, fR_b, sink=0.05, lean=0.74)))
    # joelhos cedem: L (trás) desce ao chão, mão R apoia no chão
    K.append((0.62, bent(0.0, fL0, fR_b, sink=0.10, lean=0.80, head=0.35)))
    kL = v(-0.12, 0, -0.0) + v(0, 0, 0.10)
    kL[1] = g(kL[0]) + 0.075
    aL = kL - v(0.40, 0, 0)
    aL[1] = g(aL[0]) + 0.09
    pel_k = v(-0.10, kL[1] + 0.43, 0.0)
    qk = dict(pel=pel_k, yaw=yaw, lean=0.95, roll=0.0, head=0.45, head_yaw=0.0, footL=aL, footR=fR_b,
              knee_tL=kL + v(0, -0.1, 0), knee_tR=fR_b + v(0.35, 0.45, 0))
    hgR = v(0.30, 0, -0.17)
    hgR[1] = g(hgR[0]) + 0.05
    qk["handR"] = hgR
    qk["handL"] = fR_b + v(-0.04, 0.42, 0.06)
    K.append((T_BUCKLE - 0.10, pmix(K[-1][1], qk, 0.75)))
    K.append((T_BUCKLE, qk))
    qk2 = dict(qk)
    qk2["pel"] = pel_k + v(0, -0.02, 0)
    qk2["lean"] = 1.0
    K.append((T_BUCKLE + 0.18, qk2))
    K.append((B(-18) - 0.05, qk))
    # empurra e levanta-se; L dá o passo para a frente (aterra em -0.13 na batida T_UP)
    q_up1 = dict(qk)
    q_up1["pel"] = pel_k + v(0.06, 0.12, 0)
    q_up1["lean"] = 0.9
    K.append((B(-18) + 0.25, q_up1))
    st = bent(0.0, feet_pose(-0.13, 0, "L"), fR_b, sink=0.05, lean=0.76)
    mid_L = (aL + feet_pose(-0.13, 0, "L")) / 2 + UP * 0.12
    q_up2 = bent(-0.02, mid_L, fR_b, sink=0.10, lean=0.84)
    K.append((T_UP - 0.25, q_up2))
    K.append((T_UP, st))
    # passos pesados nas batidas: pé de trás vai para a frente (+2*PACE)
    feet = {"L": -0.13, "R": 0.13}
    order = ["L", "R"] * 4
    for i, tl in enumerate(STEPS):
        s = order[i]
        o = "R" if s == "L" else "L"
        xa, xb = feet[s], feet[s] + 2 * PACE
        fo = feet_pose(feet[o], 0, o)
        fa, fb = feet_pose(xa, 0, s), feet_pose(xb, 0, s)
        fm = (fa + fb) / 2 + UP * 0.09
        pa = (xa + feet[o]) / 2 + 0.13
        pb = (xb + feet[o]) / 2 + 0.13
        k_on = {"L": "footL", "R": "footR"}

        def mk(px, fs, sink, lean=0.72):
            d = {"L": None, "R": None}
            d[s], d[o] = fs, fo
            return bent(px, d["L"], d["R"], sink=sink, lean=lean)
        K.append((tl - 0.46, mk(pa, fa, 0.03)))
        K.append((tl - 0.22, mk((pa + pb) / 2, fm, -0.005, 0.70)))
        K.append((tl, mk(pb - 0.02, fb, 0.06, 0.76)))
        K.append((tl + 0.18, mk(pb, fb, 0.04, 0.74)))
        feet[s] = xb
        del k_on
    # cai de joelhos (7,50)
    xs = (feet["L"] + feet["R"]) / 2 + 0.06
    last = K[-1][1]
    q_s = dict(last)
    q_s["pel"] = last["pel"] + v(0.0, -0.10, 0)
    q_s["lean"] = 0.82
    K.append((T_KNEES - 0.32, q_s))
    qn = kneel_side(xs + 0.05, lean=0.62, head=0.45)
    f, r = r3d.basis(yaw)
    for s, sg in (("L", -1), ("R", 1)):
        qn["hand" + s] = qn["pel"] + f * 0.30 + r * (0.12 * sg) + UP * 0.02
    K.append((T_KNEES, qn))
    qn2 = dict(qn)
    qn2["pel"] = qn["pel"] + v(0, -0.03, 0)
    qn2["lean"] = 0.68
    K.append((T_KNEES + 0.15, qn2))
    # tira a mochila: endireita-se, ombros para trás, braços saem das alças
    qo = kneel_side(xs + 0.05, lean=-0.08, head=-0.05, up=0.03)
    qo_t = dict(qo)
    for s, sg in (("L", -1), ("R", 1)):
        sh = shoulder(qo, s)
        qo_t["hand" + s] = sh + f * 0.10 + UP * 0.06 + r * (0.06 * sg)
    K.append((7.95, qo_t))
    qo2 = dict(qo)
    for s, sg in (("L", -1), ("R", 1)):
        sh = shoulder(qo, s)
        qo2["hand" + s] = sh - f * 0.12 - UP * 0.30 + r * (0.26 * sg)
    K.append((T_PACK_OFF, qo2))
    # vira-se de joelhos para a câmara (rumo pi -> pi + 0.25), com a mochila à direita (encosta abaixo)
    X_K = xs + 0.05
    yaw_f = math.pi - 0.12
    for i, k in enumerate((0.33, 0.66, 1.0)):
        yy = yaw + (yaw_f - yaw) * k
        qq = kneel_side(X_K, lean=0.25 + 0.20 * k, head=0.15 + 0.2 * k, yaw=yy)
        ff, rr = r3d.basis(yy)
        for s, sg in (("L", -1), ("R", 1)):
            qq["hand" + s] = qq["pel"] + ff * 0.28 + rr * (0.13 * sg) + UP * 0.03
        K.append((T_PACK_OFF + 0.15 + (T_TURNED - T_PACK_OFF - 0.15) * k, qq))
    HERO["X_K"] = X_K
    HERO["yaw_f"] = yaw_f
    return K


HERO = {}
STONES = []          # dicionários por pedra (palavras, tempos, trajetória)


def straight_k(t):
    """0 = curvado (mochila cheia) .. 1 = direito, a crescer com cada pedra largada."""
    n = sum(1 for tb in STONE_T if t >= tb + T_REL)
    k = n / 7.0
    for tb in STONE_T:
        if tb + T_REL <= t < tb + T_REL + 0.25:
            k -= (1 / 7.0) * (1 - ease((t - tb - T_REL) / 0.25))
    if t >= T_REGRET:
        k = 6 / 7 + (1 / 7) * ease((t - T_REGRET) / 0.25)
    return max(0.0, k)


def kneel_front(t):
    yaw = HERO["yaw_f"]
    sk = straight_k(t)
    lean = 0.45 * (1 - sk) + 0.03
    head = 0.35 * (1 - sk) + 0.0
    q = kneel_side(HERO["X_K"], lean=lean, head=head, yaw=yaw, up=0.03 * sk)
    q["pel"] = q["pel"] + v(0, 0.012 * math.sin(2 * math.pi * t / 1.4) * (1 - sk), 0)   # respiração
    return q


def stone_arm(t, q):
    """Mão direita no ciclo das pedras: (mão, pedra ativa ou None)."""
    f, r = r3d.basis(q["yaw"])
    sh = shoulder(q, "R")
    rest = q["pel"] + f * 0.26 + r * 0.13 + UP * 0.04
    mouth = PACK_G["mouth"](t) + r * -0.02
    show = sh + f * 0.30 + r * 0.12 + UP * 0.02
    rel = sh + r * 0.42 + f * 0.22 + UP * 0.22
    fol = sh + r * 0.40 + f * 0.30 - UP * 0.22
    keys = [(T_OPEN - 0.30, rest)]
    keys.append((T_OPEN, mouth + UP * 0.10))      # abre a aba
    for tb in STONE_T:
        keys += [(tb - 0.25, mouth), (tb - 0.11, (mouth + show) / 2 + UP * 0.12), (tb, show),
                 (tb + 0.08, show + UP * 0.03 - r * 0.02), (tb + 0.15, sh + UP * 0.20 + f * 0.05),
                 (tb + T_REL, rel), (tb + T_REL + 0.07, fol)]
    return keys


PACK_G = {}


def hero_pose(t):
    if t < T_TURNED:
        q = HERO["track"](t)
    elif t < T_STAND:
        q = norm_pose(kneel_front(t))
        q = dict(q)
        hands_front(t, q)
        if t > T_REGRET + 0.05:
            qs = HERO["rise"](t)
            q = pmix(q, qs, ramp(t, T_REGRET + 0.05, T_REGRET + 0.30))
    else:
        q = run_pose(t)
    return q


def hands_front(t, q):
    f, r = r3d.basis(q["yaw"])
    restR = q["pel"] + f * 0.28 + r * 0.13 + UP * 0.03
    restL = q["pel"] + f * 0.28 - r * 0.13 + UP * 0.03
    q["handL"] = restL
    hk = HERO["armR"](t)
    q["handR"] = restR if t < T_OPEN - 0.30 else hk
    if t < T_OPEN - 0.30:
        q["handR"] = restR + (hk - restR) * 0
    # REGRET: as duas mãos entram na mochila, puxam a tremer na pausa, sobem por cima da cabeça e atiram no drop
    if t >= STONE_T[-1] + T_REL + 0.05:
        hl, hr = regret_hands(t, q)
        k = ramp(t, STONE_T[-1] + T_REL + 0.05, STONE_T[-1] + T_REL + 0.30)
        q["handL"] = q["handL"] + (hl - q["handL"]) * k
        q["handR"] = q["handR"] + (hr - q["handR"]) * k
        q["roll"] = 0.30 * k * (1 - ramp(t, 14.05, 14.45))
        q["lean"] = q["lean"] + 0.18 * k * (1 - ramp(t, 14.05, 14.45))


def regret_hands(t, q):
    f, r = r3d.basis(q["yaw"])
    m = PACK_G["mouth"](t)
    shL, shR = shoulder(q, "L"), shoulder(q, "R")
    c0 = m + UP * 0.0 - r * 0.05
    head = (shL + shR) / 2
    c1 = head + f * 0.30 + r * 0.22 + UP * 0.05          # puxada até ao peito, ao lado
    c2 = head + UP * 0.42 - f * 0.02 + r * 0.06          # por cima da cabeça
    c3 = head + r * 0.50 + f * 0.30 + UP * 0.30          # largada para a encosta abaixo
    keys = [(13.62, c0), (13.95, c0 + UP * 0.03), (14.40, c1), (14.56, c2), (T_REGRET, c3), (T_REGRET + 0.15,
                                                                                            c3 - UP * 0.25)]
    ts = [k[0] for k in keys]
    i = int(np.clip(np.searchsorted(ts, t) - 1, 0, len(keys) - 2))
    a, b = keys[i], keys[i + 1]
    u = ease((t - a[0]) / (b[0] - a[0]))
    c = a[1] + (b[1] - a[1]) * u
    if t < keys[0][0]:
        c = keys[0][1]
    if t > keys[-1][0]:
        c = keys[-1][1]
    # tremor de esforço na pausa
    if 13.95 < t < 14.50:
        amp = 0.010 * math.sin(math.pi * (t - 13.95) / 0.55)
        c = c + v(amp * math.sin(t * 91), amp * math.sin(t * 77), 0)
    side = r * (REGRET_R * 0.95)
    return c - side + UP * 0.0, c + side


def regret_center(t):
    q = hero_pose(t)
    J = r3d.solve(q)
    return (J["handL"] + J["handR"]) / 2 + UP * (REGRET_R * 0.55), J


# ---------------------------------------------------------------- de pé e a correr
GAIT = None


def build_run():
    """Corrida depois de se levantar: Gait na encosta, pára no cume com os dois pés no chão."""
    global GAIT, X_TOP
    x0 = HERO["X_K"] + 0.10
    t_go, t_stop = T_STAND, 20.25

    def cad(t):
        if t < t_go:
            return 0.0
        return float(np.interp(t, [t_go, t_go + 0.35, 16.6, 18.0, 19.6, t_stop - 0.05, t_stop + 0.25],
                               [0.0, 2.2, 3.0, 3.25, 3.25, 1.4, 0.0]))

    def stride(t):
        return float(np.interp(t, [t_go, 16.6, 18.0, 19.6, t_stop + 0.1], [0.55, 0.95, 1.05, 1.0, 0.45]))

    def run(t):
        return float(np.interp(t, [t_go, 16.0, 19.7, t_stop], [0.3, 1.0, 1.0, 0.0]))
    def mk(kk):
        c2 = lambda t: cad(t) * (kk if t > t_stop - 0.05 else 1.0)  # noqa: E731
        return LK.Gait(c2, stride, run, x0=x0, s0=0.5, t1=DUR + 1, ground=g, dt=1 / 600)
    G = mk(1.0)
    sa = G.S(t_stop - 0.05)
    want = math.floor(G.S(DUR) - 0.5) + 0.5
    if want < sa + 0.25:
        want += 1.0
    lo, hi = 0.2, 4.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if mk(mid).S(DUR) > want:
            hi = mid
        else:
            lo = mid
    G = mk((lo + hi) / 2)
    GAIT = G
    X_TOP = G.X(DUR) + 0.35
    HERO["x_go"] = x0


def stand_pose_from_gait(t):
    s = GAIT.S(t)
    fR, _ = GAIT.foot(s, 0, 0.1)
    fL, _ = GAIT.foot(s, 1, 0.1)
    x = (fR[0] + fL[0]) / 2
    q = dict(pel=v(x, g(x) + 0.88, 0.0), yaw=math.pi / 2, lean=0.10, roll=0.0, head=0.0, head_yaw=0.0,
             footL=fL, footR=fR)
    f, r = r3d.basis(math.pi / 2)
    for s_, sg in (("L", -1), ("R", 1)):
        q["hand" + s_] = shoulder(q, s_) - UP * 0.55 + f * 0.04 + r * (0.05 * sg)
    return q


def strap_hand(q):
    f, r = r3d.basis(q["yaw"])
    return shoulder(q, "R") + f * 0.13 - UP * 0.10 + r * 0.03


def run_pose(t):
    q = GAIT.pose(t, hip=0.86)
    q = dict(q)
    q["head_yaw"] = 0.0
    q["handR"] = strap_hand(q)
    if t > 20.1:
        st = stand_pose_from_gait(t)
        k = ramp(t, 20.1, 20.45)
        q = pmix(q, st, k)
        q = dict(q)
        q["handR"] = strap_hand(q)
        # punho erguido para o céu na batida
        shL = shoulder(q, "L")
        f, r = r3d.basis(q["yaw"])
        up_h = shL + UP * 0.55 + f * 0.10 - r * 0.06
        q["handL"] = q["handL"] + (up_h - q["handL"]) * ramp(t, B(8) - 0.22, B(8))
        q["lean"] = q["lean"] * (1 - ramp(t, 20.2, 20.6)) - 0.06 * ramp(t, 20.3, 20.7)
        q["head"] = -0.15 * ramp(t, 20.3, 20.7)
    if t < T_STAND + 0.30:
        q0 = HERO["rise"](T_STAND)
        q = pmix(q0, q, ramp(t, T_STAND, T_STAND + 0.30))
        q = dict(q)
    return q


def build_rise():
    """Ajoelhado (de frente) -> de pé virado encosta acima, a apanhar a mochila vazia pela alça (mão R)."""
    q0 = norm_pose(kneel_front(T_REGRET + 0.05))
    hands_front(T_REGRET + 0.05, q0)
    yaw0, yaw1 = HERO["yaw_f"], math.pi / 2
    st = stand_pose_from_gait(T_STAND)
    K = [(T_REGRET + 0.05, q0)]
    # pé R à frente (lunge) a virar
    ym = yaw0 + (yaw1 - yaw0) * 0.45
    f, r = r3d.basis(ym)
    qa = kneel_side(HERO["X_K"], lean=0.35, head=0.2, yaw=ym, up=0.06)
    fr = qa["pel"] + f * 0.42 + r * 0.12
    fr[1] = g(fr[0]) + 0.07
    qa["footR"] = fr
    qa["knee_tR"] = fr + UP * 0.45 + f * 0.1
    qa["handL"] = qa["pel"] + f * 0.30 - r * 0.15 + UP * 0.1
    qa["handR"] = PACK_G["top_at"](15.0) + UP * 0.02
    K.append((14.98, qa))
    qb = dict(st)
    qb["pel"] = st["pel"] + v(-0.05, -0.12, 0)
    qb["lean"] = 0.35
    qb["yaw"] = yaw0 + (yaw1 - yaw0) * 0.85
    qb["handR"] = PACK_G["top_at"](15.22)
    K.append((15.20, qb))
    for qq in (qa, qb):                      # alvo ao alcance do braço (senão o IK estica e salta)
        sh = shoulder(qq, "R")
        d = qq["handR"] - sh
        qq["handR"] = sh + nrm(d) * min(0.54, float(np.linalg.norm(d)))
    st2 = dict(st)
    st2["handR"] = strap_hand(st)
    K.append((T_STAND, st2))
    return PoseTrack(K)


# ---------------------------------------------------------------- mochila
def fullness(t):
    F = 1.0
    for tb in STONE_T:
        F -= 0.115 * ease((t - tb + 0.25) / 0.30)
    F -= (1.0 - 6 * 0.115) * ease((t - 14.10) / 0.40)
    return max(0.0, F)


def pack_dims(F):
    return 0.55 + 1.00 * F, 0.20 + 0.30 * F, 0.44 + 0.16 * F      # altura, fundo, largura


def frame_back(J, F):
    hp, d, w = pack_dims(F)
    f, r, tu = J["f"], J["r"], J["tu"]
    a = nrm(tu * 0.45 + UP * 0.55)
    b = nrm(-f - a * float(np.dot(-f, a)))
    c = nrm(np.cross(a, b))
    O = J["pel"] - f * (0.10 + d / 2) - a * 0.12
    return O, a, b, c


XP_OFF = -0.60
ZP = 0.05


def frame_ground(t, F):
    xp = HERO["X_K"] + XP_OFF
    n = slope_n(xp)
    a = nrm(UP * 0.75 + n * 0.25)
    b = nrm(v(0, 0, 1) - a * a[2])
    c = nrm(np.cross(a, b))
    O = v(xp, g(xp) - 0.02, ZP)
    sq = 0.0
    if T_PACK_OFF <= t < T_PACK_OFF + 0.35:      # bate no chão e assenta
        u = (t - T_PACK_OFF) / 0.35
        sq = 0.10 * math.sin(math.pi * u) * (1 - u)
    return O, a, b, c, sq


def blend_frame(A, Bf, k):
    O = A[0] + (Bf[0] - A[0]) * k
    a = nrm(A[1] + (Bf[1] - A[1]) * k)
    b = A[2] + (Bf[2] - A[2]) * k
    b = nrm(b - a * float(np.dot(b, a)))
    c = nrm(np.cross(a, b))
    return O, a, b, c


def frame_shoulder(J, F):
    hp, d, w = pack_dims(F)
    f, r = J["f"], J["r"]
    a = nrm(UP + f * 0.10)
    b = nrm(-f - a * float(np.dot(-f, a)))
    c = nrm(np.cross(a, b))
    top = J["shR"] - f * 0.12 - r * 0.10 + UP * 0.05
    O = top - a * hp
    return O, a, b, c


def frame_hand(J, F):
    hp, d, w = pack_dims(F)
    a = UP
    b = nrm(v(0.2, 0, 1))
    c = nrm(np.cross(a, b))
    O = J["handR"] - UP * (hp + 0.03)
    return O, a, b, c


def pack_frame(t, J):
    F = fullness(t)
    if t < 7.95:
        fr = frame_back(J, F)
        sq = 0.0
        if t < T_KNEES + 0.3:         # balanço nos passos
            sq = 0.0
        return fr + (0.0,), F
    if t < T_PACK_OFF:
        J_ = HERO["J_off"]
        A = frame_back(J_, F)
        Bf = frame_ground(t, F)
        k = ease((t - 7.95) / (T_PACK_OFF - 7.95))
        k2 = k * k
        O, a, b, c = blend_frame(A, Bf[:4], k2)
        O = O + UP * 0.12 * math.sin(math.pi * k)
        return (O, a, b, c, 0.0), F
    if t < 15.0:
        return frame_ground(t, F), F
    if t < 15.30:
        A = frame_ground(t, F)[:4]
        Bf = frame_hand(J, F)
        k = ease((t - 15.0) / 0.12)
        return blend_frame(A, Bf, k) + (0.0,), F
    A = frame_hand(J, F)
    Bf = frame_shoulder(J, F)
    k = ease((t - 15.30) / 0.22)
    fr = blend_frame(A, Bf, k)
    # baloiço na corrida
    if t > 15.6 and GAIT is not None:
        s = GAIT.S(t)
        sw = 0.025 * math.sin(2 * math.pi * s) * ease((t - 15.6) / 0.4) * (1 - ramp(t, 20.1, 20.6))
        fr = (fr[0] + fr[2] * sw, fr[1], fr[2], fr[3])
    return fr + (0.0,), F


def pack_geom(fr, F):
    O, a, b, c, sq = fr
    hp, d, w = pack_dims(F)
    hp = hp * (1 - sq)
    w = w * (1 + sq * 0.5)
    return O, a, b, c, hp, d, w


def pack_mouth_world(t):
    """Boca da mochila (no chão), do lado de quem está ajoelhado, um pouco para dentro."""
    F = fullness(t)
    O, a, b, c, sq = frame_ground(t, F)
    hp, d, w = pack_dims(F)
    return O + a * (hp - 0.04) + c * (w * 0.22) - b * (d * 0.1)


def pack_top_world(t):
    F = fullness(t)
    O, a, b, c, sq = frame_ground(t, F)
    hp, d, w = pack_dims(F)
    return O + a * (hp + 0.02) + c * (w * 0.15)


PACK_G["mouth"] = pack_mouth_world
PACK_G["top_at"] = pack_top_world

CANVAS = (0.62, 0.43, 0.25)
CANVAS_D = (0.45, 0.30, 0.17)
LINE = (0.02, 0.02, 0.025)


def proj_poly(ctx, cam, pts):
    ctx.new_path()
    for i, p in enumerate(pts):
        x, y = cam.px(p)
        (ctx.move_to if i == 0 else ctx.line_to)(x, y)
    ctx.close_path()


def draw_pack(ctx, cam, fr, F, t, light):
    O, a, b, c, hp, d, w = pack_geom(fr, F)
    sc = cam.scale(O + a * hp * 0.5)
    lw = 0.018 * sc
    # corpo: prisma com cantos arredondados (bojo no meio)
    RAD = 0.07
    def P(u, vv, ww):
        bulge = 1.0 + 0.10 * math.sin(math.pi * min(1, max(0, u)))
        return O + a * (RAD + (hp - 2 * RAD) * u) + b * ((d * 0.5 - RAD) * vv * bulge) + \
            c * ((w * 0.5 - RAD) * ww * bulge)
    corners = {(i, j, k): P(i, j, k) for i in (0, 1) for j in (-1, 1) for k in (-1, 1)}
    faces = [
        ("side+", [(0, -1, 1), (0, 1, 1), (1, 1, 1), (1, -1, 1)], c),
        ("side-", [(0, -1, -1), (1, -1, -1), (1, 1, -1), (0, 1, -1)], -c),
        ("back+", [(0, 1, -1), (1, 1, -1), (1, 1, 1), (0, 1, 1)], b),
        ("back-", [(0, -1, -1), (0, -1, 1), (1, -1, 1), (1, -1, -1)], -b),
        ("top", [(1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1)], a),
    ]
    vis = []
    for name, ids, n in faces:
        ctr = sum(corners[i] for i in ids) / 4
        if float(np.dot(cam.pos - ctr, n)) > 0:
            vis.append((name, ids, n))
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # contorno (todas as faces visíveis engordadas a preto)
    for name, ids, n in vis:
        proj_poly(ctx, cam, [corners[i] for i in ids])
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(lw * 2 + 2 * RAD * sc)
        ctx.stroke_preserve()
        ctx.fill()
    for name, ids, n in vis:
        k = 0.78 + 0.22 * max(0.0, float(np.dot(n, nrm(v(-0.3, 1.0, -0.5)))))
        col = mix(CANVAS_D, CANVAS, k)
        col = tuple(np.clip(np.array(col) * light, 0, 1))
        proj_poly(ctx, cam, [corners[i] for i in ids])
        ctx.set_source_rgb(*col)
        ctx.set_line_width(2 * RAD * sc)
        ctx.stroke_preserve()
        ctx.fill()
    # costuras / bolso na face lateral visível
    for name, ids, n in vis:
        if name.startswith("side") or name.startswith("back"):
            sgn = 1 if name.endswith("+") else -1
            if name.startswith("side"):
                pk = [O + a * (hp * u) + c * (w * 0.5 * sgn * 1.04) + b * (d * 0.5 * vv * 0.6)
                      for u, vv in ((0.12, -1), (0.12, 1), (0.42, 1), (0.42, -1))]
            else:
                pk = [O + a * (hp * u) + b * (d * 0.5 * sgn * 1.05) + c * (w * 0.5 * ww * 0.62)
                      for u, ww in ((0.10, -1), (0.10, 1), (0.40, 1), (0.40, -1))]
            proj_poly(ctx, cam, pk)
            ctx.set_source_rgb(*tuple(np.clip(np.array(CANVAS_D) * light * 0.95, 0, 1)))
            ctx.fill_preserve()
            ctx.set_source_rgb(*LINE)
            ctx.set_line_width(lw * 0.8)
            ctx.stroke()
    # fitas de compressão à volta do corpo
    for u in (0.52, 0.80):
        ring = [O + a * (hp * u) + b * ((d * 0.5 + 0.005) * vv) + c * ((w * 0.5 + 0.005) * ww)
                for vv, ww in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        for i in range(4):
            p0, p1 = ring[i], ring[(i + 1) % 4]
            mid_ = (p0 + p1) / 2
            nrm_ = nrm(mid_ - (O + a * (hp * u)))
            if float(np.dot(cam.pos - mid_, nrm_)) <= 0:
                continue
            ctx.move_to(*cam.px(p0))
            ctx.line_to(*cam.px(p1))
            ctx.set_source_rgb(*LINE)
            ctx.set_line_width(0.05 * sc)
            ctx.stroke()
            ctx.move_to(*cam.px(p0))
            ctx.line_to(*cam.px(p1))
            ctx.set_source_rgb(*tuple(np.clip(np.array((0.20, 0.17, 0.15)) * light, 0, 1)))
            ctx.set_line_width(0.028 * sc)
            ctx.stroke()
    # aba de cima: fechada até abrir (T_OPEN), depois cai para trás
    k_open = ramp(t, T_OPEN - 0.25, T_OPEN + 0.05)
    ang = math.pi * 0.95 * k_open
    hinge_b = d * 0.5
    def FP(vv, ww):
        # aba: de b=+d/2 (dobradiça) para b=-d/2, roda à volta da dobradiça
        L = d * (1 - vv) * 0.5 * 1.08
        dirv = -b * math.cos(ang) + a * math.sin(ang)
        return O + a * hp + b * hinge_b + dirv * L + c * (w * 0.5 * ww * 1.04) + a * 0.03
    flap = [FP(1, -1), FP(1, 1), FP(-1, 1), FP(-1, -1)]
    ctx.restore()
    return flap, (O, a, b, c, hp, d, w)


def draw_flap(ctx, cam, flap, sc, light):
    proj_poly(ctx, cam, flap)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(0.018 * sc * 2 + 0.03 * sc)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*tuple(np.clip(np.array(CANVAS) * light * 0.92, 0, 1)))
    ctx.fill()


STONE_COL = (0.58, 0.58, 0.60)


def stone_shape(seed, n=11):
    rng = np.random.default_rng(seed)
    ang = np.sort(rng.uniform(0, 2 * math.pi, n))
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.uniform(-0.15, 0.15, n)
    rad = 1.0 + rng.uniform(-0.08, 0.08, n)
    return [(math.cos(a_) * r_, math.sin(a_) * r_) for a_, r_ in zip(ang, rad)]


def draw_stone_2d(ctx, cx, cy, rx, ry, rot, seed, light, lw, col=STONE_COL):
    shp = stone_shape(seed)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    ctx.new_path()
    pts = [(x * rx, y * ry) for x, y in shp]
    n = len(pts)
    for i in range(n):
        p0 = pts[i - 1]
        p1 = pts[i]
        m = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        if i == 0:
            ctx.move_to(*m)
        p2 = pts[(i + 1) % n]
        m2 = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
        ctx.curve_to(p1[0], p1[1], p1[0], p1[1], *m2)
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(lw * 2)
    ctx.stroke_preserve()
    base = np.clip(np.array(col) * light, 0, 1)
    gr = cairo.LinearGradient(0, -ry, 0, ry)
    gr.add_color_stop_rgb(0, *np.clip(base * 1.18, 0, 1))
    gr.add_color_stop_rgb(1, *(base * 0.78))
    ctx.restore()
    ctx.save()
    ctx.translate(cx, cy)
    ctx.new_path()
    ctx.append_path(path)
    ctx.set_source(gr)
    ctx.fill()
    ctx.restore()


FONT = "Inter Display Black"


def engrave(ctx, cx, cy, lines, rx, rot, light, alpha=1.0):
    """Palavras gravadas na pedra: maiúsculas grossas e espaçadas, escuras com aresta clara por baixo."""
    if rx < 6:
        return
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    longest = max(lines, key=len)
    size = rx * 0.44
    for _ in range(3):
        ctx.set_font_size(size)
        sp = size * 0.10
        wl = sum(ctx.text_extents(ch).x_advance + sp for ch in longest) - sp
        if wl > rx * 1.72:
            size *= rx * 1.72 / wl
    size = min(size, rx * (0.56 if len(lines) == 1 else 0.44))
    ctx.set_font_size(size)
    sp = size * 0.10
    lh = size * 1.08
    y0 = -(len(lines) - 1) * lh / 2 + size * 0.36
    for li, s in enumerate(lines):
        wl = sum(ctx.text_extents(ch).x_advance + sp for ch in s) - sp
        for dy, col in ((size * 0.07, (1, 1, 1, 0.35 * alpha)), (0.0, (0.13, 0.13, 0.15, 0.95 * alpha))):
            xx = -wl / 2
            ctx.new_path()
            for ch in s:
                ctx.move_to(xx, y0 + li * lh + dy)
                ctx.text_path(ch)
                xx += ctx.text_extents(ch).x_advance + sp
            ctx.set_source_rgba(*col)
            ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- física das pedras
def simulate(p0, v0, w0, r, t0, t1=DUR + 0.5, dt=1 / 240):
    """Pedra atirada: ressalta no trilho (rampa a 30°) e rola encosta abaixo; fora do trilho cai."""
    p = np.array(p0, float)
    vel = np.array(v0, float)
    ang, w = 0.0, w0
    out = []
    t = t0
    while t < t1:
        out.append((t, p.copy(), ang))
        vel[1] -= 9.8 * dt
        p += vel * dt
        ang += w * dt
        on = Z_EDGE + 0.05 < p[2] < Z_BACK - 0.05
        gy = g(p[0])
        if on and p[1] - r < gy:
            n = slope_n(p[0])
            vn = float(np.dot(vel, n))
            if vn < 0:
                vt = vel - n * vn
                vel = vt * 0.88 - n * vn * 0.38
                tang = nrm(v(1, SL, 0))
                w = -float(np.dot(vel, tang)) / r
            p[1] = gy + r
            vel[2] -= 0.4 * dt * 4       # deriva para a aresta (cai pela face)
        t += dt
    ts = np.array([o[0] for o in out])
    P = np.array([o[1] for o in out])
    A = np.array([o[2] for o in out])
    return ts, P, A


def stone_state(st, t):
    """(centro 3D, rotação no ecrã, visível)."""
    if t < st["t_grab"]:
        return None
    if t < st["t_rel"]:
        q = hero_pose(t)
        J = r3d.solve(q)
        if st.get("big"):
            c = (J["handL"] + J["handR"]) / 2 + UP * (st["r"] * 0.30) + J["f"] * (st["r"] * 0.55)
        else:
            c = J["handR"] + UP * (st["r"] * 0.25) + J["f"] * (st["r"] * 0.75)
        return c, 0.0
    ts, P, A = st["traj"]
    i = int(np.searchsorted(ts, t))
    i = min(i, len(ts) - 1)
    return P[i], -A[i]


def build_stones():
    STONES.clear()
    for i, tb in enumerate(STONE_T):
        STONES.append(dict(words=WORDS[i], r=STONE_R[i], t_grab=tb - 0.25, t_rel=tb + T_REL, seed=40 + i))
    STONES.append(dict(words=("REGRET",), r=REGRET_R, t_grab=13.62, t_rel=T_REGRET, seed=77, big=True))
    for st in STONES:
        tr = st["t_rel"]
        c0, _ = stone_state(dict(st, traj=None), tr - 1e-3)
        c1, _ = stone_state(dict(st, traj=None), tr - 1 / 30)
        q = hero_pose(tr)
        f, r = r3d.basis(q["yaw"])
        if st.get("big"):
            v0 = r * 3.2 + UP * 1.6 + f * 0.5
            w0 = 2.0
        else:
            v0 = r * 4.2 + UP * 2.2 + f * 0.6 + (c0 - c1) * 30 * 0.25
            w0 = 5.0
        st["traj"] = simulate(c0, v0, w0, st["r"], tr)
        st["t_land"] = None
        ts, P, _ = st["traj"]
        for k in range(1, len(ts)):
            if P[k][1] - st["r"] <= g(P[k][0]) + 1e-3 and Z_EDGE < P[k][2] < Z_BACK:
                st["t_land"] = ts[k]
                break


# ---------------------------------------------------------------- corredor (leve, sem mochila)
RUNNER = None
Z_RUN = -0.55


def build_runner():
    global RUNNER
    xm = HERO["track"](4.8)["pel"][0]
    sp = 2.6 * 0.75
    RUNNER = LK.Gait(lambda t: 2.6, lambda t: 0.75, lambda t: 0.8, x0=xm - sp * 4.8, s0=0.3, t1=DUR + 1, ground=g)


def runner_pose(t):
    q = dict(RUNNER.pose(t, hip=0.88))
    q["lean"] = 0.22
    for k in ("pel", "footL", "footR", "handL", "handR"):
        q[k] = np.asarray(q[k], float) + v(0, 0, Z_RUN)
    return q


# ---------------------------------------------------------------- céu e cenário
def sky_pal(t):
    k = ramp(t, DROP - 0.1, 17.8)
    grey = dict(top=(0.30, 0.32, 0.36), mid=(0.47, 0.49, 0.52), hor=(0.62, 0.63, 0.64), cloud=(0.55, 0.56, 0.59),
                cloud_d=(0.40, 0.41, 0.45), far=(0.36, 0.38, 0.42), mid_r=(0.29, 0.30, 0.34), near_r=(0.23, 0.24, 0.27),
                mist=(0.60, 0.61, 0.63), earth=(0.43, 0.40, 0.37), earth_d=(0.32, 0.30, 0.28),
                rock=(0.33, 0.32, 0.33), rock_d=(0.22, 0.21, 0.22), grass=(0.36, 0.40, 0.33), light=0.92,
                fig=(0.94, 0.95, 0.96), sun_a=0.0)
    dawn = dict(top=(0.20, 0.30, 0.55), mid=(0.93, 0.56, 0.42), hor=(1.0, 0.80, 0.50), cloud=(1.0, 0.70, 0.55),
                cloud_d=(0.78, 0.46, 0.46), far=(0.62, 0.45, 0.52), mid_r=(0.44, 0.32, 0.42), near_r=(0.30, 0.22, 0.30),
                mist=(1.0, 0.78, 0.62), earth=(0.62, 0.47, 0.36), earth_d=(0.42, 0.30, 0.25),
                rock=(0.45, 0.35, 0.34), rock_d=(0.28, 0.21, 0.23), grass=(0.50, 0.50, 0.30), light=1.05,
                fig=(1.0, 0.97, 0.92), sun_a=1.0)
    out = {}
    for kk in grey:
        if isinstance(grey[kk], tuple):
            out[kk] = mix(grey[kk], dawn[kk], k)
        else:
            out[kk] = grey[kk] + (dawn[kk] - grey[kk]) * k
    out["k"] = k
    return out


class Scene:
    def __init__(self, seed=27):
        rng = np.random.default_rng(seed)
        self.ranges = []
        for zi, (z, base, amp, n) in enumerate(((260, -40, 40, 70), (150, -30, 26, 60), (80, -22, 15, 55))):
            xs = np.linspace(-220, 260, n)
            hs = [base + amp * (0.55 + 0.45 * math.sin(x * 0.021 + zi) * math.cos(x * 0.007 + 2 * zi)) +
                  amp * 0.25 * rng.random() for x in xs]
            self.ranges.append((z, list(zip(xs, hs))))
        self.clouds = [(rng.uniform(-260, 300), rng.uniform(10, 60), rng.uniform(30, 70), rng.uniform(5, 10))
                       for _ in range(26)]
        self.rocks = []
        x = -12.0
        while x < 40:
            z = rng.choice([rng.uniform(Z_EDGE - 0.05, Z_EDGE + 0.35), rng.uniform(Z_BACK - 0.35, Z_BACK + 0.1)])
            self.rocks.append((x, z, rng.uniform(0.08, 0.26), int(rng.integers(0, 999))))
            x += rng.uniform(0.5, 1.6)
        self.pebbles = [(rng.uniform(-12, 40), rng.uniform(Z_EDGE + 0.2, Z_BACK - 0.2), rng.uniform(0.02, 0.05))
                        for _ in range(420)]
        self.tufts = []
        x = -12.0
        while x < 40:
            self.tufts.append((x, rng.choice([Z_EDGE + 0.04, Z_BACK - 0.04]), rng.uniform(0.08, 0.18)))
            x += rng.uniform(0.15, 0.6)
        self.facets = []        # lajes da face da frente
        x = -14.0
        while x < 42:
            wdt = rng.uniform(0.8, 2.2)
            self.facets.append((x, wdt, rng.uniform(0.6, 1.0), rng.uniform(-0.3, 0.3)))
            x += wdt * rng.uniform(0.6, 0.9)
        self.stars = None

    def sky(self, ctx, cam, pal, t):
        g0 = cairo.LinearGradient(0, 0, 0, H)
        g0.add_color_stop_rgb(0, *pal["top"])
        g0.add_color_stop_rgb(0.55, *pal["mid"])
        g0.add_color_stop_rgb(1, *pal["hor"])
        ctx.rectangle(0, 0, W, H)
        ctx.set_source(g0)
        ctx.fill()
        # nuvens em faixas
        for cxw, cy, cw, ch in self.clouds:
            p = v(cxw + t * 0.6, cy + g(cam.pos[0] * 0 + 0) * 0, 320)
            sx, sy = cam.px(p)
            sc = cam.scale(p)
            if not (-cw * sc < sx < W + cw * sc):
                continue
            ctx.save()
            ctx.translate(sx, sy)
            ctx.scale(cw * sc, ch * sc)
            gr = cairo.LinearGradient(0, -1, 0, 1)
            gr.add_color_stop_rgba(0, *pal["cloud"], 0.9)
            gr.add_color_stop_rgba(1, *pal["cloud_d"], 0.9)
            ctx.set_source(gr)
            for dx, dy, rr in ((-0.5, 0.15, 0.45), (0.0, 0.0, 0.6), (0.5, 0.2, 0.42), (0.2, -0.25, 0.4)):
                ctx.new_path()
                ctx.arc(dx, dy, rr, 0, 2 * math.pi)
                ctx.fill()
            ctx.restore()

    def sun(self, ctx, cam, pal, t):
        # sol a nascer por trás do cume
        if pal["sun_a"] > 0.01:
            rise = ramp(t, DROP, 19.5)
            d = SUN_DIR + v(0, -0.16 * (1 - rise), 0)
            sp = cam.pos + d * 200.0
            sx, sy = cam.px(sp)
            rr = 0.022 * cam.focal
            for rad, al in ((rr * 14, 0.30), (rr * 6, 0.40), (rr * 2.6, 0.55)):
                gl = cairo.RadialGradient(sx, sy, rr * 0.6, sx, sy, rad)
                gl.add_color_stop_rgba(0, 1.0, 0.86, 0.55, al * pal["sun_a"])
                gl.add_color_stop_rgba(1, 1.0, 0.70, 0.45, 0.0)
                ctx.rectangle(0, 0, W, H)
                ctx.set_source(gl)
                ctx.fill()
            ctx.arc(sx, sy, rr, 0, 2 * math.pi)
            ctx.set_source_rgba(1.0, 0.97, 0.85, pal["sun_a"])
            ctx.fill()

    def ranges_draw(self, ctx, cam, pal):
        cols = [pal["far"], pal["mid_r"], pal["near_r"]]
        for (z, pts), col in zip(self.ranges, cols):
            ctx.new_path()
            for i, (x, h) in enumerate(pts):
                sx, sy = cam.px(v(x, h, z))
                (ctx.move_to if i == 0 else ctx.line_to)(sx, sy)
            ctx.line_to(W + 400, H + 400)
            ctx.line_to(-400, H + 400)
            ctx.close_path()
            ctx.set_source_rgb(*col)
            ctx.fill()
        # névoa do vale
        hy = cam.px(cam.pos + v(0, 0, 200))[1]
        gm = cairo.LinearGradient(0, hy - 250, 0, H)
        gm.add_color_stop_rgba(0, *pal["mist"], 0.0)
        gm.add_color_stop_rgba(0.5, *pal["mist"], 0.35)
        gm.add_color_stop_rgba(1, *pal["mist"], 0.55)
        ctx.rectangle(0, hy - 250, W, H)
        ctx.set_source(gm)
        ctx.fill()

    def ridge(self, ctx, cam, pal, t):
        x0, x1 = cam.pos[0] - 16, cam.pos[0] + 16
        xs = np.linspace(x0, x1, 160)
        # encosta de trás (cai da crista)
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x) - 0.05, Z_BACK)))
        for x in xs[::-1]:
            ctx.line_to(*cam.px(v(x, g(x) - 5.0, Z_BACK + 3.5)))
        ctx.close_path()
        ctx.set_source_rgb(*mix(pal["earth_d"], pal["near_r"], 0.4))
        ctx.fill()
        # tampo do trilho
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x), Z_BACK)))
        for x in xs[::-1]:
            ctx.line_to(*cam.px(v(x, g(x), Z_EDGE)))
        ctx.close_path()
        p_a = cam.px(v(cam.pos[0], g(cam.pos[0]), Z_BACK))
        p_b = cam.px(v(cam.pos[0], g(cam.pos[0]), Z_EDGE))
        gr = cairo.LinearGradient(p_a[0], p_a[1], p_b[0], p_b[1])
        gr.add_color_stop_rgb(0, *pal["earth_d"])
        gr.add_color_stop_rgb(1, *pal["earth"])
        ctx.set_source(gr)
        ctx.fill()
        # pedrinhas
        for x, z, rr in self.pebbles:
            if not (x0 + 2 < x < x1 - 2):
                continue
            p = v(x, g(x) + rr * 0.3, z)
            sx, sy = cam.px(p)
            s = cam.scale(p) * rr
            if s < 1.2:
                continue
            ctx.save()
            ctx.translate(sx, sy)
            ctx.scale(1.0, 0.55)
            ctx.arc(0, 0, s, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgba(*pal["earth_d"], 0.8)
            ctx.fill()
        # crista: pedras e tufos de trás
        self._rocks(ctx, cam, pal, back=True)
        self._tufts(ctx, cam, pal, Z_BACK - 0.04, t)

    def front(self, ctx, cam, pal, t):
        x0, x1 = cam.pos[0] - 16, cam.pos[0] + 16
        xs = np.linspace(x0, x1, 160)
        # face da frente: rocha a cair a pique
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x), Z_EDGE)))
        for x in xs[::-1]:
            ctx.line_to(*cam.px(v(x, g(x) - 9.0, Z_EDGE - 3.2)))
        ctx.close_path()
        pa = cam.px(v(cam.pos[0], g(cam.pos[0]), Z_EDGE))
        pb = cam.px(v(cam.pos[0], g(cam.pos[0]) - 9.0, Z_EDGE - 3.2))
        gr = cairo.LinearGradient(pa[0], pa[1], pb[0], pb[1])
        gr.add_color_stop_rgb(0, *pal["rock"])
        gr.add_color_stop_rgb(1, *pal["rock_d"])
        ctx.set_source(gr)
        ctx.fill()
        # lajes (ilustração plana): faixas inclinadas mais claras/escuras
        for xf, wdt, k, sk in self.facets:
            if not (x0 < xf < x1):
                continue
            q = [v(xf, g(xf) - 0.12, Z_EDGE - 0.03), v(xf + wdt, g(xf + wdt) - 0.12, Z_EDGE - 0.03),
                 v(xf + wdt + sk, g(xf + wdt + sk) - 6.0 * k, Z_EDGE - 2.1 * k),
                 v(xf + sk, g(xf + sk) - 6.5 * k, Z_EDGE - 2.3 * k)]
            proj_poly(ctx, cam, q)
            ctx.set_source_rgba(*mix(pal["rock"], pal["rock_d"], 0.5 + 0.4 * (k - 0.8)), 0.7)
            ctx.fill()
            # fenda
            ctx.move_to(*cam.px(q[1]))
            ctx.line_to(*cam.px((q[1] + q[2]) / 2 + v(0.15, 0, 0)))
            ctx.line_to(*cam.px(q[2]))
            ctx.set_source_rgba(*pal["rock_d"], 0.9)
            ctx.set_line_width(max(1.0, 0.025 * cam.scale(q[1])))
            ctx.stroke()
        # névoa a subir do vale por cima da face (profundidade)
        hy = pb[1]
        gm = cairo.LinearGradient(0, pa[1], 0, max(pa[1] + 10, hy))
        gm.add_color_stop_rgba(0, *pal["mist"], 0.0)
        gm.add_color_stop_rgba(1, *pal["mist"], 0.30)
        ctx.rectangle(0, 0, W, H)
        ctx.set_source(gm)
        # só por baixo da aresta: recortar pela face
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x), Z_EDGE)))
        ctx.line_to(W + 500, H + 500)
        ctx.line_to(-500, H + 500)
        ctx.close_path()
        ctx.set_source(gm)
        ctx.fill()
        # aresta: erva e pedras da frente
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x), Z_EDGE)))
        ctx.set_source_rgb(*pal["grass"])
        ctx.set_line_width(max(1.5, 0.04 * cam.scale(v(cam.pos[0], g(cam.pos[0]), Z_EDGE))))
        ctx.stroke()
        self._rocks(ctx, cam, pal, back=False)
        self._tufts(ctx, cam, pal, Z_EDGE + 0.04, t)

    def _rocks(self, ctx, cam, pal, back):
        for x, z, rr, sd in self.rocks:
            if (z > 0) != back:
                continue
            if abs(x - cam.pos[0]) > 9 or (not back and abs(x - X_TOP) < 1.6):
                continue
            if not back:
                rr = rr * 0.55
            p = v(x, g(x) + rr * 0.45, z)
            sx, sy = cam.px(p)
            s = cam.scale(p) * rr
            if s < 2:
                continue
            draw_stone_2d(ctx, sx, sy, s * 1.3, s * 0.85, 0.0, sd, np.array(pal["rock"]) / 0.58 * 1.15,
                          max(1.0, 0.012 * cam.scale(p)), col=(0.58, 0.58, 0.60))

    def _tufts(self, ctx, cam, pal, z, t):
        for x, zz, h in self.tufts:
            if abs(zz - z) > 0.01 or abs(x - cam.pos[0]) > 9:
                continue
            p = v(x, g(x), z)
            bx, by = cam.px(p)
            sc = cam.scale(p)
            if h * sc < 2:
                continue
            sw = 0.02 * math.sin(t * 2.1 + x * 3)
            ctx.new_path()
            for kk in (-1, -0.4, 0.3, 1):
                ctx.move_to(bx + kk * 0.03 * sc, by)
                ctx.line_to(bx + (kk * 0.06 + sw) * sc, by - h * sc * (1 - 0.25 * abs(kk)))
            ctx.set_source_rgb(*pal["grass"])
            ctx.set_line_width(max(1.0, 0.014 * sc))
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()


SCENE = None
SUN_DIR = v(0, 0, 1)


# ---------------------------------------------------------------- câmara
CAM = None


def build_camera():
    global CAM
    keys = []
    hx = lambda t: hero_pose(t)["pel"][0]  # noqa: E731
    # subida curvada: plano lateral (¾ ligeiro de frente e encosta acima)
    for t in np.arange(0.0, 7.3, 0.5):
        x = hx(t)
        xc = x + 0.25
        fov = 40.0 + 6.0 * ramp(t, 2.6, 3.6) * (1 - ramp(t, 5.8, 6.8))
        keys.append((t, v(xc + 1.6, g(xc) + 0.95, -7.0), v(xc + 0.15, g(xc) + 0.85, 0.0), fov))
    xk = HERO["X_K"]
    gk = g(xk)
    keys.append((7.8, v(xk + 1.3, gk + 1.0, -6.4), v(xk + 0.05, gk + 0.80, 0.0), 40.0))
    # vira-se: câmara vai para a frente dele, um pouco de cima (vêem-se os joelhos no chão)
    keys.append((9.0, v(xk + 0.75, gk + 1.65, -3.5), v(xk - 0.30, gk + 0.80, 0.0), 40.0))
    # plano mais apertado nas mãos/pedras (pedras 1 e 2)
    keys.append((9.6, v(xk + 0.30, gk + 1.52, -2.75), v(xk - 0.22, gk + 0.98, 0.0), 40.0))
    keys.append((10.5, v(xk + 0.25, gk + 1.50, -2.65), v(xk - 0.24, gk + 0.96, 0.0), 40.0))
    # recua para se verem as pedras a rolar encosta abaixo
    keys.append((11.3, v(xk + 0.45, gk + 1.62, -3.05), v(xk - 0.40, gk + 0.92, 0.0), 41.0))
    keys.append((13.2, v(xk + 0.45, gk + 1.62, -3.15), v(xk - 0.40, gk + 0.92, 0.0), 41.0))
    # pausa: aproxima devagar (tensão)
    keys.append((14.45, v(xk + 0.45, gk + 1.60, -3.0), v(xk - 0.35, gk + 1.00, 0.0), 40.0))
    # drop: recua e vai para o lado (vai correr)
    keys.append((15.1, v(xk + 0.8, gk + 1.20, -5.6), v(xk + 0.3, gk + 1.0, 0.0), 42.0))
    for t in np.arange(15.6, DUR + 0.6, 0.4):
        x = hx(min(t, DUR))
        lag = 0.45 * ramp(t, 15.6, 17.0) * (1 - ramp(t, 19.6, 20.6))
        xc = x - lag
        dd = 7.6 - 2.4 * ramp(t, 19.4, 21.0)
        yy = 1.0 - 0.55 * ramp(t, 19.4, 21.0)
        keys.append((t, v(xc + 1.4, g(xc) + yy, -dd), v(xc + 0.2, g(xc) + 1.05 + 0.25 * ramp(t, 19.4, 21.0), 0.0),
                     44.0 - 2 * ramp(t, 19.4, 21.0)))
    CAM = (Curve([(k[0], k[1]) for k in keys]), Curve([(k[0], k[2]) for k in keys]),
           Curve([(k[0], k[3]) for k in keys]))


def camera_at(t, shake=0.0):
    p, gq, fv = CAM[0](t), CAM[1](t), CAM[2](t)
    if shake > 0:
        p = p + v(shake * math.sin(t * 83), shake * math.sin(t * 71 + 1), 0)
    return r3d.Camera(p, gq, fov_deg=fv, W=W, Hs=H)


def shake_at(t):
    s = 0.0
    for t0, a in ((T_BUCKLE, 0.025), (T_KNEES, 0.03), (T_PACK_OFF, 0.02)):
        if t0 <= t < t0 + 0.35:
            s += a * (1 - (t - t0) / 0.35)
    st = STONES[-1] if STONES else None
    if st and st.get("t_land") and st["t_land"] <= t < st["t_land"] + 0.4:
        s += 0.035 * (1 - (t - st["t_land"]) / 0.4)
    return s


# ---------------------------------------------------------------- setup
def setup():
    global SCENE
    K = build_hero()
    HERO["track"] = PoseTrack(K)
    HERO["J_off"] = r3d.solve(HERO["track"](7.95))
    HERO["armR"] = None
    q = kneel_front(T_OPEN)
    keys = stone_arm(0, q)
    # mão: posições-chave relativas fixas no mundo (o tronco endireita-se devagar: chega)
    HERO["armR"] = Curve([(tk, p) for tk, p in keys])
    build_run()
    HERO["rise"] = build_rise()
    build_stones()
    build_runner()
    build_camera()
    SCENE = Scene()
    global SUN_DIR
    c = camera_at(20.9)
    J = r3d.solve(hero_pose(20.9))
    SUN_DIR = nrm(J["chest"] + v(-0.55, 0.30, 0) - c.pos)


# ---------------------------------------------------------------- desenho do boneco
def hand_spec(t, J, side, who="hero"):
    fa = nrm(J["hand" + side] - J["elb" + side])
    if who == "runner":
        return fa, 1.0
    if t < T_KNEES - 0.3 and not (T_BUCKLE - 0.1 < t < B(-18) + 0.2):
        return fa, 0.95                          # agarrado às alças
    if T_BUCKLE - 0.1 < t < B(-18) + 0.2 and side == "R":
        return nrm(fa + v(0.3, -0.6, 0)), 0.15  # mão espalmada no chão
    if t >= T_STAND - 0.15 and side == "R":
        return fa, 0.9                           # alça da mochila
    if t > B(8) - 0.25 and side == "L":
        return fa, 1.0                           # punho erguido
    if T_STAND <= t and side == "L":
        return fa, 0.95
    if side == "R" and T_OPEN - 0.35 < t < T_REGRET + 0.1:
        for st in STONES[:6]:
            if st["t_grab"] - 0.02 <= t < st["t_rel"]:
                return fa, 0.55
        return fa, 0.25
    if 13.6 < t < T_REGRET + 0.05:
        return fa, 0.5
    return fa, 0.2


def draw_parts(ctx, cam, J, keep, fc, farc, far_side, lw=0.020):
    """Como r3d.draw_figure mas só com as partes escolhidas (keep(idx, side) -> bool)."""
    items = []
    for i, prt in enumerate(r3d.parts(J)):
        side, kind = prt[0], prt[1]
        if not keep(i, side):
            continue
        if kind == "cap":
            a, ra, b, rb = prt[2], prt[3], prt[4], prt[5]
            items.append(((cam.depth(a) + cam.depth(b)) / 2, side, kind, a, ra, b, rb))
        else:
            items.append((cam.depth(prt[2]) - 0.5, side, kind, prt[2], prt[3]))
    items.sort(key=lambda it: -it[0])
    w = lw * cam.scale(J["chest"])
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    for it in items:
        col = farc if it[1] == far_side else fc
        ctx.new_path()
        if it[2] == "cap":
            a, ra, b, rb = it[3], it[4], it[5], it[6]
            pa, pb = cam.px(a), cam.px(b)
            sa, sb = ra * cam.scale(a), rb * cam.scale(b)
            r3d._capsule2d(ctx, pa, sa + w, pb, sb + w)
            ctx.set_source_rgb(*LINE)
            ctx.fill()
            r3d._capsule2d(ctx, pa, sa, pb, sb)
        else:
            pc = cam.px(it[3])
            sr = it[4] * cam.scale(it[3])
            ctx.arc(pc[0], pc[1], sr + w, 0, 2 * math.pi)
            ctx.set_source_rgb(*LINE)
            ctx.fill()
            ctx.arc(pc[0], pc[1], sr, 0, 2 * math.pi)
        ctx.set_source_rgb(*col)
        ctx.fill()
    ctx.restore()


# índices das partes em r3d.parts: por lado 5 (coxa, canela, pé, braço, antebraço), depois tronco e cabeça
ARM_IDX = {3, 4, 8, 9}


def draw_person(ctx, cam, J, t, fc, who="hero", mid=None):
    """Braço de trás + mão -> mid() (mochila) -> pernas/tronco/cabeça + braço da frente -> mãos da frente."""
    far_side = "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"
    farc = tuple(np.array(fc) * 0.86)
    dch = cam.depth(J["chest"])
    arm_behind = {}
    for s in ("L", "R"):
        dm = (cam.depth(J["sh" + s]) + cam.depth(J["elb" + s]) + cam.depth(J["hand" + s])) / 3
        arm_behind[s] = dm > dch + 0.04
    side_of = lambda i, sd: sd  # noqa: E731

    def hand(s):
        fw, cu = hand_spec(t, J, s, who)
        draw_hand(ctx, cam, J, s, fw, cu, col=farc if s == far_side else tuple(fc), lw=0.020)
    for s in ("L", "R"):
        if arm_behind[s]:
            draw_parts(ctx, cam, J, lambda i, sd, s=s: sd == s and (i % 5 in (3, 4)) and i < 10, fc, farc, far_side)
            hand(s)
    if mid:
        mid()
    draw_parts(ctx, cam, J, lambda i, sd: not (i < 10 and i % 5 in (3, 4) and arm_behind[sd]), fc, farc, far_side)
    for s in ("L", "R"):
        if not arm_behind[s]:
            hand(s)
    del side_of


def draw_straps(ctx, cam, J, F, light):
    """Alças por cima dos ombros (só com a mochila às costas)."""
    f, r, tu = J["f"], J["r"], J["tu"]
    sc = cam.scale(J["chest"])
    for s, sg in (("L", -1), ("R", 1)):
        sh = J["sh" + s]
        a = sh - f * 0.10 + tu * 0.06
        b = sh + f * 0.07 + tu * 0.03
        c = J["pel"] + f * 0.09 + r * (0.10 * sg) + tu * 0.12
        d = J["pel"] - f * 0.10 + r * (0.12 * sg)
        if cam.depth(sh) > cam.depth(J["chest"]) + 0.05:
            continue
        ctx.new_path()
        ctx.move_to(*cam.px(a))
        ctx.curve_to(*cam.px(b), *cam.px(c), *cam.px(d))
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(0.075 * sc)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*tuple(np.clip(np.array(CANVAS_D) * light, 0, 1)))
        ctx.set_line_width(0.045 * sc)
        ctx.stroke()


def pack_stones(ctx, cam, geo, F, light, t):
    """Pedras a transbordar da boca da mochila (menos quanto mais vazia)."""
    O, a, b, c, hp, d, w = geo
    n = int(round(2 + 7 * F)) if F > 0.12 else (1 if F > 0.04 else 0)
    rng = np.random.default_rng(5)
    pts = []
    for i in range(9):
        u = rng.uniform(-0.75, 0.75)
        vv = rng.uniform(-0.7, 0.7)
        h = rng.uniform(0.02, 0.18) * (0.4 + 0.6 * F)
        rr = rng.uniform(0.09, 0.14)
        pts.append((O + a * (hp + h) + c * (w * 0.5 * u) + b * (d * 0.5 * vv), rr, 100 + i))
    pts = pts[:n]
    pts.sort(key=lambda it: -cam.depth(it[0]))
    for p, rr, sd in pts:
        sx, sy = cam.px(p)
        s = cam.scale(p) * rr
        draw_stone_2d(ctx, sx, sy, s * 1.2, s * 0.9, 0.3 * (sd % 5 - 2), sd, light, max(1.0, 0.016 * cam.scale(p)))


def draw_stone(ctx, cam, st, t, light):
    s = stone_state(st, t)
    if s is None:
        return
    c, rot = s
    if cam.depth(c) < 0.3:
        return
    sx, sy = cam.px(c)
    sc = cam.scale(c)
    rx, ry = st["r"] * sc * 1.30, st["r"] * sc * 0.92
    if sx < -rx * 2 or sx > W + rx * 2 or sy > H + ry * 2:
        return
    shadow_p = v(c[0], g(c[0]), c[2])
    if Z_EDGE < c[2] < Z_BACK and c[1] - g(c[0]) < 1.5:
        r3d.shadow(ctx, cam, shadow_p, r=st["r"] * 1.1, a=0.35 * (1 - (c[1] - g(c[0])) / 1.5))
    lw = max(1.0, 0.018 * sc)
    draw_stone_2d(ctx, sx, sy, rx, ry, rot, st["seed"], light, lw)
    al = 1.0
    engrave(ctx, sx, sy, st["words"], rx, rot, light, al)


# ---------------------------------------------------------------- frame
def render_frame(t):
    pal = sky_pal(t)
    cam = camera_at(t, shake_at(t))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    SCENE.sky(ctx, cam, pal, t)
    SCENE.sun(ctx, cam, pal, t)
    SCENE.ranges_draw(ctx, cam, pal)
    SCENE.ridge(ctx, cam, pal, t)
    light = pal["light"]
    fc = pal["fig"]
    # corredor (atrás)
    if 2.8 < t < 7.5:
        qr = runner_pose(t)
        if abs(qr["pel"][0] - cam.pos[0]) < 8:
            Jr = r3d.solve(qr)
            r3d.shadow(ctx, cam, v(qr["pel"][0], g(qr["pel"][0]) + 0.01, Z_RUN), r=0.3, a=0.30)
            draw_person(ctx, cam, Jr, t, fc, who="runner")
    q = hero_pose(t)
    J = r3d.solve(q)
    CHECK["hero"] = J
    fr, F = pack_frame(t, J)
    geo = pack_geom(fr, F)
    pk_depth = cam.depth(geo[0] + geo[1] * geo[4] * 0.5)
    r3d.shadow(ctx, cam, v(J["pel"][0], g(J["pel"][0]) + 0.01, 0.0), r=0.42, a=0.32)
    if T_PACK_OFF <= t < 15.1:
        r3d.shadow(ctx, cam, v(geo[0][0], g(geo[0][0]) + 0.01, ZP), r=0.40, a=0.35)
    pack_store = {}

    def mid():
        flap, gg = draw_pack(ctx, cam, fr, F, t, light)
        pack_store["flap"] = flap
        k_open = ramp(t, T_OPEN - 0.25, T_OPEN + 0.05)
        pack_stones(ctx, cam, gg, F, light, t)
        del k_open
    on_back = t < 7.95
    pack_first = on_back or pk_depth > cam.depth(J["chest"]) - 0.05
    # pedras atrás do boneco (encosta abaixo, mais longe)
    dch = cam.depth(J["chest"])
    later = []
    for st in STONES:
        ss = stone_state(st, t)
        if ss is None:
            continue
        if t >= st["t_rel"] and cam.depth(ss[0]) > dch + 0.2:
            draw_stone(ctx, cam, st, t, light)
        else:
            later.append(st)
    if pack_first:
        draw_person(ctx, cam, J, t, fc, mid=mid)
    else:
        draw_person(ctx, cam, J, t, fc)
        mid()
    if on_back:
        draw_straps(ctx, cam, J, F, light)
        # mãos por cima das alças
        for s in ("L", "R"):
            fw, cu = hand_spec(t, J, s)
            far_side = "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"
            if s != far_side:
                draw_hand(ctx, cam, J, s, fw, cu, col=tuple(fc), lw=0.020)
    for st in later:
        draw_stone(ctx, cam, st, t, light)
    SCENE.front(ctx, cam, pal, t)
    # pó do impacto da REGRET
    st = STONES[-1]
    if st.get("t_land") and st["t_land"] <= t < st["t_land"] + 1.0:
        u = (t - st["t_land"]) / 1.0
        P = st["traj"][1][int(np.searchsorted(st["traj"][0], st["t_land"]))]
        for i in range(10):
            ang = i / 10 * math.pi
            pp = v(P[0] + math.cos(ang) * 0.6 * u ** 0.5, g(P[0]) + 0.1 + math.sin(ang) * 0.35 * u ** 0.5, P[2])
            sx, sy = cam.px(pp)
            rr = cam.scale(pp) * (0.10 + 0.15 * u)
            ctx.arc(sx, sy, rr, 0, 2 * math.pi)
            ctx.set_source_rgba(*pal["earth"], 0.45 * (1 - u))
            ctx.fill()
    # vinheta suave
    vg = cairo.RadialGradient(W / 2, H * 0.48, H * 0.30, W / 2, H * 0.48, H * 0.75)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, 0, 0, 0, 0.28)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(vg)
    ctx.fill()
    surf.flush()
    return surf


CHECK = {}


# ---------------------------------------------------------------- som
def build_sfx(path):
    from lib import sfx
    SR = sfx.SR
    m = sfx.Mix(DUR)
    rng = np.random.default_rng(27)
    # vento contínuo baixo (um só som), abre um pouco no drop
    n = int(DUR * SR)
    tt = np.arange(n) / SR
    wind = sfx._band(rng.standard_normal(n).astype(np.float32), 150, 1200, 2)
    lvl = 0.55 + 0.25 * np.sin(2 * np.pi * 0.17 * tt) + 0.35 * np.clip((tt - DROP) / 1.0, 0, 1)
    wind = wind * lvl
    wind /= np.abs(wind).max() + 1e-6
    m.add(wind.astype(np.float32), 0.0, gain_db=-26)
    # passos pesados (cascalho) nas batidas da subida
    def crunch(seed, dur=0.14):
        r = np.random.default_rng(seed)
        k = int(dur * SR)
        gg = r.standard_normal(k).astype(np.float32)
        out = sfx._band(gg, 500, 4500, 2) * sfx._env(k, 0.002, 0.05)
        out += 0.6 * sfx._sweep(k, 120, 70, 6) * sfx._env(k, 0.002, 0.04)
        return out / (np.abs(out).max() + 1e-6)
    for i, tl in enumerate([B(-20)] + STEPS):
        m.add(crunch(i), tl - 0.01, gain_db=-24)
    # joelho no chão, joelhos, mochila a bater
    m.add(sfx.thud(0.4, 90, seed=1), T_BUCKLE, gain_db=-16)
    m.add(sfx.thud(0.5, 80, seed=2), T_KNEES, gain_db=-15)
    m.add(sfx.thud(0.6, 65, seed=3), T_PACK_OFF, gain_db=-12)
    # pedras: ressalto na encosta (só o primeiro toque, baixo)
    for st in STONES[:6]:
        if st.get("t_land"):
            m.add(sfx.thud(0.25, 150, seed=int(st["seed"])), st["t_land"], gain_db=-22, pan=-0.4)
    # REGRET: impacto forte (o único)
    st = STONES[-1]
    if st.get("t_land"):
        m.add(sfx.boom(1.6, seed=7, pitch=0.8), st["t_land"], gain_db=-11, pan=-0.3)
        m.add(sfx.thud(0.7, 55, seed=8), st["t_land"], gain_db=-13)
    # passos da corrida (leves), um som por passo até ao cume
    if GAIT is not None:
        s0 = GAIT.S(T_STAND)
        ts = np.arange(T_STAND, 20.35, 1 / 600)
        ss = np.array([GAIT.S(x) for x in ts])
        for k in range(int(math.ceil(s0)), int(ss[-1]) + 1):
            i = int(np.searchsorted(ss, k + 0.5))
            if i < len(ts):
                m.add(crunch(100 + k, 0.09), ts[i], gain_db=-30)
    # acorde quente no cume
    n2 = int(2.0 * SR)
    t2 = np.arange(n2) / SR
    tone = (np.sin(2 * np.pi * 196 * t2) + 0.6 * np.sin(2 * np.pi * 293.7 * t2) + 0.4 * np.sin(2 * np.pi * 392 * t2))
    tone *= np.clip(t2 / 0.25, 0, 1) * np.exp(-t2 / 1.0)
    m.add(tone.astype(np.float32) / 2, B(8) - 0.05, gain_db=-28)
    sfx.write_wav(path, m.render(peak_db=-3.0))


# ---------------------------------------------------------------- saída
def _png(surf, path):
    surf.write_to_png(path)


def keys_sheet(ts, path):
    from PIL import Image
    ims = []
    for t in ts:
        p = os.path.join(TMP, f"key_{t:.2f}.png")
        _png(render_frame(t), p)
        ims.append(Image.open(p).convert("RGB"))
    tw = 540
    th = int(tw * H / W)
    Sh = Image.new("RGB", (len(ims) * (tw + 8) + 8, th + 16), (20, 20, 20))
    for i, im in enumerate(ims):
        Sh.paste(im.resize((tw, th), Image.LANCZOS), (8 + i * (tw + 8), 8))
    Sh.save(path)
    return path


def strip(t0, t1, path, step=1, cols=10, tw=216):
    from PIL import Image, ImageDraw
    fr = list(range(int(round(t0 * FPS)), int(round(t1 * FPS)) + 1, step))
    th = int(tw * H / W)
    rows = math.ceil(len(fr) / cols)
    Sh = Image.new("RGB", (cols * (tw + 4) + 4, rows * (th + 18) + 4), (18, 18, 18))
    d = ImageDraw.Draw(Sh)
    for i, f in enumerate(fr):
        a = np.ndarray((H, W, 4), np.uint8, render_frame(f / FPS).get_data())[..., [2, 1, 0]].copy()
        im = Image.fromarray(a).resize((tw, th), Image.LANCZOS)
        x, y = 4 + (i % cols) * (tw + 4), 4 + (i // cols) * (th + 18)
        Sh.paste(im, (x, y + 16))
        d.text((x, y + 2), f"{f / FPS:.2f}", fill=(230, 230, 230))
    Sh.save(path)
    return path


def check(a=0.0, b=None):
    """Mede saltos das articulações do herói entre frames seguidos (sem desenhar)."""
    b = DUR if b is None else b
    prev = None
    worst = []
    for f in range(int(a * FPS), int(b * FPS)):
        t = f / FPS
        J = r3d.solve(hero_pose(t))
        if prev is not None:
            for k in ("pel", "head", "handL", "handR", "elbL", "elbR", "kneeL", "kneeR", "ankL", "ankR"):
                worst.append((float(np.linalg.norm(J[k] - prev[k])), t, k))
        prev = J
    worst.sort(reverse=True)
    print("maiores saltos (m/frame):")
    seen = set()
    for d, t, k in worst:
        if (round(t, 1), k) in seen:
            continue
        seen.add((round(t, 1), k))
        print(f"  {d:.3f}  t={t:6.2f}  {k}")
        if len(seen) > 25:
            break


def _render_range(ab):
    a, b = ab
    setup()
    for f in range(a, b):
        render_frame(f / FPS).write_to_png(os.path.join(TMP, f"f{f:04d}.png"))


def encode(name, audio=None, music=False):
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, name)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(TMP, "f%04d.png")]
    if music:
        cmd += ["-i", MUSIC]
        if audio:
            cmd += ["-i", audio, "-filter_complex",
                    f"[1:a]volume=0.9,atrim=0:{DUR},afade=t=out:st={DUR - 0.08}:d=0.08[m];[2:a]volume=0.7[s];"
                    "[m][s]amix=inputs=2:normalize=0[a]", "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a", "-af", f"atrim=0:{DUR},afade=t=out:st={DUR - 0.08}:d=0.08"]
    elif audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if audio or music:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [out]
    subprocess.run(cmd, check=True)
    return out


def main():
    args = sys.argv[1:]
    os.makedirs(TMP, exist_ok=True)
    setup()
    if "--keys" in args:
        ts = [float(a) for a in args[args.index("--keys") + 1:]]
        print(keys_sheet(ts, os.path.join(TMP, "keys.png")))
        return
    if "--strip" in args:
        i = args.index("--strip")
        a, b = float(args[i + 1]), float(args[i + 2])
        st = int(args[i + 3]) if len(args) > i + 3 else 1
        print(strip(a, b, os.path.join(TMP, f"strip_{a:.1f}_{b:.1f}.png"), st))
        return
    if "--check" in args:
        check()
        return
    procs = 4
    chunks = [(k * NF // procs, (k + 1) * NF // procs) for k in range(procs)]
    with Pool(procs) as p:
        p.map(_render_range, chunks)
    wav = os.path.join(TMP, "sfx.wav")
    build_sfx(wav)
    ver = os.environ.get("MO_VER", "v1")
    print(encode(f"027_mochila_{ver}.mp4", audio=wav))
    print(encode(f"027_mochila_{ver}_mudo.mp4"))
    print(encode(f"027_mochila_{ver}_preview_musica.mp4", audio=wav, music=True))


if __name__ == "__main__":
    main()
