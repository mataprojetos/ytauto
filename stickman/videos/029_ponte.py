"""#029 A PONTE — EGO, FEAR e DISCIPLINE numa ponte de tábuas suspensa sobre um abismo; o outro lado iluminado.
Uma tábua solta-se logo no início (FEAR congela). O EGO corre sem olhar e espera no fim a gozar; o DISCIPLINE testa
cada tábua com o pé (uma passada por batida). Aos 7 s as tábuas atrás dele começam a cair (sem volta); o FEAR fica
sozinho na entrada. Na pausa da música o EGO salta para a última tábua (podre), que parte; fica pendurado.
No drop o DISCIPLINE dá o último passo testado e chega à luz; a ponte desaparece. Corte seco.
Bonecos chapados do r3d (#022/#027) com luvas, nomes por cima da cabeça (#020). Tudo por código.

    python3 videos/029_ponte.py --keys 0.6 9.0 14.9      # frames-chave (PNG)
    python3 videos/029_ponte.py --strip 13.2 14.2 1        # tira de frames seguidos
    python3 videos/029_ponte.py --check                   # saltos das articulações entre frames
    python3 videos/029_ponte.py                           # render (4 processos) + som + versões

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
from lib2 import labels  # noqa: E402
from lib2.anim import PoseTrack, Curve, norm_pose, pmix, shoulder  # noqa: E402
from lib2.hands import draw_hand  # noqa: E402
from lib2.r3d import v  # noqa: E402

W, H, FPS = 1080, 1920, 30
OUT = os.path.join(ROOT, "out")
TMP = os.environ.get("PO_TMP", "/tmp/po029")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")

BEAT = 60.0 / 83.35
DROP = 14.698


def B(k):
    return DROP + k * BEAT


DUR = round(B(7) * FPS) / FPS          # 19,73 s: corte seco numa batida
NF = int(round(DUR * FPS))
UP = v(0, 1, 0)
LINE = (0.02, 0.02, 0.025)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def nrm(a):
    n = float(np.linalg.norm(a))
    return a / n if n > 1e-9 else a


# ---------------------------------------------------------------- ponte
P = 0.28                     # passo das tábuas (tábua 0,22 + folga)
NPL = 36
LB = NPL * P                 # 10,08 m: a beira do outro lado
HALF_W = 0.52                # meia largura das tábuas
ZR = 0.57                    # cordas de baixo / corrimão (z = ±ZR)
SAG = 0.62
HOOK_PL = 1                  # tábua que cai no gancho
GAP_PL = 34                  # tábua que já falta desde o início
ROT_PL = 35                  # última tábua, podre (parte com o EGO)
CRACK_PL = 16                # tábua que estala no teste do DISCIPLINE
T_HOOK = 0.40
T_WAVE = 7.0                 # as tábuas atrás começam a cair
T_EGO_LAND = 13.70
T_SNAP = 13.82
T_SLIP = 15.10
T_ROPE = 16.85               # as cordas soltam-se dos postes da entrada


def xpl(i):
    return (i + 0.5) * P


def deck0(x):
    if x <= 0 or x >= LB:
        return 0.0
    return -SAG * math.sin(math.pi * x / LB)


def sway_amp(t):
    return 0.045 + 0.075 * ramp(t, 1.0, 2.2) * (1 - ramp(t, 5.0, 7.5)) + 0.02 * ramp(t, 7.0, 9.0)


def dz(x, t):
    if x <= 0 or x >= LB:
        return 0.0
    return sway_amp(t) * math.sin(2 * math.pi * (t + 0.35) / 2.88) * math.sin(math.pi * x / LB)


def ground(x, t=None):
    """Altura do apoio do pé (topo das tábuas na ponte, chão nas beiras)."""
    return deck0(x)


def offset(x, t):
    return v(0, 0, dz(x, t))


def hand_rope_y(x):
    return deck0(x) + 0.95 + 0.17 * (1 - math.sin(math.pi * clamp(x / LB)))


# ---------------------------------------------------------------- DISCIPLINE: uma passada testada por batida
# (batida, tábua de partida, tábua de chegada, tipo) — tipo "step" | "tap" (testa e recua) | "ground"
D_START = 2
D_EVENTS = [(-20, 2, 4, "step"), (-18, 4, 6, "step"), (-17, 6, 8, "step"), (-16, 8, 10, "step"),
            (-15, 10, 12, "step"), (-14, 12, 14, "step"), (-13, 14, CRACK_PL, "tap"), (-12, 14, 17, "step"),
            (-11, 17, 19, "step"), (-8, 19, 21, "step"), (-7, 21, 23, "step"), (-6, 23, 25, "step"),
            (-5, 25, 27, "step"), (-4, 27, 29, "step"), (-3, 29, 30, "step"), (-1, 30, 33, "step"),
            (0, 33, None, "ground")]
X_LAND = LB + 0.26            # primeiro passo em terra firme
X_LAND2 = LB + 0.62
FZ = 0.11                     # meia distância entre os pés


def _pl_x(n):
    return X_LAND if n is None else xpl(n)


def disc_feet(t):
    """(x do pé direito, x do pé esquerdo, x da bacia, elevação R, elevação L, fase de teste 0..1)."""
    xr = xl = xpl(D_START)
    xp = xr
    lr = ll = 0.0
    test = 0.0
    for kb, a, b, kind in D_EVENTS:
        tb = B(kb)
        xa, xb = _pl_x(a), _pl_x(b)
        if t < tb - 0.34:
            break
        if kind == "tap":
            u1 = ramp(t, tb - 0.34, tb - 0.10)
            u3 = ramp(t, tb + 0.06, tb + 0.34)
            k = u1 * (1 - u3)
            xr = xa + (xb - xa) * k
            xl = xa
            xp = xa + 0.40 * (xb - xa) * k
            lr = 0.10 * math.sin(math.pi * u1) * (1 - u3) + 0.10 * math.sin(math.pi * u3) * u1
            test = k
            continue
        u1 = ramp(t, tb - 0.34, tb - 0.10)       # pé direito à frente (alcança e toca)
        u3 = ramp(t, tb + 0.00, tb + 0.16)       # passa o peso
        u4 = ramp(t, tb + 0.14, tb + 0.36)       # pé esquerdo junta-se
        if kind == "ground":
            u1 = ramp(t, tb - 0.36, tb - 0.08)
        xr = xa + (xb - xa) * u1
        xl = xa + (xb - xa) * u4
        lift = 0.13 if (b is None or abs(xb - xa) > 0.6) else 0.09
        lr = lift * math.sin(math.pi * u1)
        ll = 0.09 * math.sin(math.pi * u4)
        xp = xa + (xb - xa) * (0.42 * u1 + 0.38 * u3 + 0.20 * u4)
        test = u1 * (1 - u3)
    # depois do drop: mais um passo em terra (batida 1) e vira-se para trás (16,0–16,9)
    t1 = B(1)
    if t > t1 - 0.30:
        u1 = ramp(t, t1 - 0.30, t1 - 0.02)
        u2 = ramp(t, t1 + 0.05, t1 + 0.32)
        xr = X_LAND + (X_LAND2 - X_LAND) * u1
        xl = X_LAND + (X_LAND2 - X_LAND) * u2
        lr = 0.09 * math.sin(math.pi * u1)
        ll = 0.09 * math.sin(math.pi * u2)
        xp = X_LAND + (X_LAND2 - X_LAND) * (0.5 * u1 + 0.5 * u2)
        test = 0.0
    return xr, xl, xp, lr, ll, test


T_TURN = (15.95, 16.75)


def disc_yaw(t):
    base = math.pi / 2
    # pausas a olhar para trás (corpo roda um pouco, a cabeça o resto)
    return base - math.pi * ramp(t, T_TURN[0], T_TURN[1])


def disc_look(t):
    """head_yaw: olha para trás nas pausas (gancho e quando as tábuas começam a cair)."""
    k = 0.0
    for a, b in ((0.55, 1.55), (7.15, 8.85)):
        k = max(k, ramp(t, a, a + 0.30) * (1 - ramp(t, b - 0.30, b)))
    return -1.15 * k


def disc_pose(t):
    xr, xl, xp, lr, ll, test = disc_feet(t)
    yaw = disc_yaw(t)
    f, r = r3d.basis(yaw)
    turn = ramp(t, T_TURN[0], T_TURN[1])
    # pés: direito do lado de -z (perto da câmara) ao andar para +x
    zR, zL = -FZ, FZ
    if turn > 0:
        # vira no sítio com dois passinhos: os pés trocam de lado
        a1 = ramp(t, T_TURN[0], T_TURN[0] + 0.40)
        a2 = ramp(t, T_TURN[0] + 0.35, T_TURN[1])
        zR = -FZ + 2 * FZ * a2
        zL = FZ - 2 * FZ * a1
        lr += 0.07 * math.sin(math.pi * a2)
        ll += 0.07 * math.sin(math.pi * a1)
        xl = xl + 0.06 * math.sin(math.pi * a1)
    fR = v(xr, ground(xr) + 0.07 + lr, zR)
    fL = v(xl, ground(xl) + 0.07 + ll, zL)
    gy = (ground(xr) + ground(xl)) / 2
    spread = abs(xr - xl)
    hip = 0.885 - 0.10 * clamp(spread / 0.6) ** 1.5
    pel = v(xp, gy + hip, 0.0)
    head = 0.42 * (1 - turn) + 0.15 * test
    if t > DROP:
        head = head * (1 - ramp(t, DROP, DROP + 0.6)) + 0.32 * ramp(t, 16.3, 17.2) * (1 - ramp(t, 18.6, 19.4))
    q = dict(pel=pel, yaw=yaw, lean=0.10 - 0.10 * test, roll=0.0, head=head, head_yaw=disc_look(t),
             footR=fR, footL=fL)
    # mãos: a deslizar pelos corrimãos até ao drop; depois soltas
    hold = 1 - ramp(t, DROP - 0.05, DROP + 0.35)
    for s_, sg in (("R", -1), ("L", 1)):
        xh = xp + 0.14
        rope = v(xh, hand_rope_y(min(xh, LB - 0.05)) - 0.02, sg * (ZR - 0.01))
        free = shoulder(q, s_) - UP * 0.56 + f * 0.05 + r * (0.06 if s_ == "R" else -0.06)
        q["hand" + s_] = rope * hold + free * (1 - hold)
    return q


# ---------------------------------------------------------------- EGO: corre, espera a gozar, salta e cai
EGO = {}
T_EGO_GO = B(-19)            # 1,02 arranca a correr
T_EGO_STOP = 4.95
EGO_PL = 33                  # onde espera (de frente para trás)


def build_ego():
    x0 = 1.95
    xs = xpl(EGO_PL) + 0.04

    def cad(t):
        if t < T_EGO_GO:
            return 1.55 if t > -0.5 else 0.0
        return float(np.interp(t, [T_EGO_GO, T_EGO_GO + 0.3, 3.9, T_EGO_STOP - 0.25, T_EGO_STOP + 0.15],
                               [1.6, 3.0, 3.2, 1.4, 0.0]))

    def stride(t):
        return float(np.interp(t, [0, T_EGO_GO, T_EGO_GO + 0.6, 3.9, T_EGO_STOP], [0.42, 0.45, 0.95, 1.0, 0.40]))

    def run(t):
        return float(np.interp(t, [0, T_EGO_GO, T_EGO_GO + 0.4, 4.2, T_EGO_STOP], [0.0, 0.0, 1.0, 1.0, 0.0]))

    def mk(kd, ks):
        return LK.Gait(lambda t: cad(t) * kd, lambda t: stride(t) * ks, run, x0=x0, s0=0.5, t1=DUR + 1,
                       ground=lambda x: ground(x), dt=1 / 600)
    # acerta a passada para parar em xs com os dois pés no chão (s = n + 0,5)
    G = mk(1.0, 1.0)
    want = math.floor(G.S(T_EGO_STOP + 0.4) - 0.5) + 0.5
    lo, hi = 0.6, 1.6
    for _ in range(40):
        mid = (lo + hi) / 2
        if mk(mid, 1.0).S(T_EGO_STOP + 0.4) > want:
            hi = mid
        else:
            lo = mid
    kd = (lo + hi) / 2
    lo, hi = 0.5, 2.0
    for _ in range(40):
        mid = (lo + hi) / 2
        Gm = mk(kd, mid)
        if Gm.X(T_EGO_STOP + 0.4) > xs:
            hi = mid
        else:
            lo = mid
    EGO["gait"] = mk(kd, (lo + hi) / 2)
    G = EGO["gait"]
    s = G.S(T_EGO_STOP + 0.4)
    fR, _ = G.foot(s, 0, 0.1)
    fL, _ = G.foot(s, 1, 0.1)
    EGO["stopR"], EGO["stopL"] = fR, fL
    EGO["xs"] = (fR[0] + fL[0]) / 2
    EGO["track"] = PoseTrack(ego_keys())


def ego_run_pose(t):
    G = EGO["gait"]
    q = G.pose(t, hip=0.86)
    q = dict(q)
    run = G.run(t)
    q["lean"] = q["lean"] - 0.20 * (1 - run) - 0.05      # peito para fora
    q["head"] = -0.18 + 0.05 * run
    q["head_yaw"] = 0.0
    # antes de arrancar olha para trás e ri-se da tábua que caiu
    k = ramp(t, 0.45, 0.65) * (1 - ramp(t, 0.85, 1.05))
    q["head_yaw"] = -0.9 * k
    # braços largos a balançar (peito para fora)
    f, r = r3d.basis(q["yaw"])
    for s_, sg in (("R", 1), ("L", -1)):
        q["hand" + s_] = q["hand" + s_] + r * (0.05 * sg * (1 - run))
    return q


def ego_stand(x, yaw, fR=None, fL=None, hip=0.88, lean=-0.14, head=-0.15):
    f, r = r3d.basis(yaw)
    gy = ground(x)
    pel = v(x, gy + hip, 0.0)
    q = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0)
    q["footR"] = fR if fR is not None else pel + r * 0.13 + v(0, -hip + 0.07, 0)
    q["footL"] = fL if fL is not None else pel - r * 0.13 + v(0, -hip + 0.07, 0)
    for s_, sg in (("R", 1), ("L", -1)):
        q["hand" + s_] = pel + v(0, r3d.TORSO - 0.62, 0) + r * ((r3d.SH_W + 0.07) * sg) + f * 0.03
    return q


def arm(q, side, fwd, up, out):
    f, r = r3d.basis(q["yaw"])
    sg = 1 if side == "R" else -1
    return shoulder(q, side) + f * fwd + UP * up + r * (out * sg)


def ego_keys():
    xs = EGO["xs"]
    fR0, fL0 = EGO["stopR"], EGO["stopL"]
    xg = ground(xs)
    K = []
    yb = -math.pi / 2                 # de frente para trás (para a câmara/FEAR)

    def st(yaw, **kw):
        fR = kw.pop("fR", None)
        fL = kw.pop("fL", None)
        return ego_stand(xs, yaw, fR=fR, fL=fL, **kw)
    # 1) acabou de parar (pés onde a corrida os deixou)
    q = st(math.pi / 2, fR=fR0, fL=fL0, lean=-0.10)
    q["pel"] = v((fR0[0] + fL0[0]) / 2, xg + 0.87, 0)
    K.append((T_EGO_STOP + 0.40, q))
    # 2) vira-se para trás em dois passinhos
    fA = v(xs + 0.02, xg + 0.07, 0.13)
    fB = v(xs - 0.02, xg + 0.07, -0.13)
    q = st(0.0, fR=v(xs + 0.10, xg + 0.11, fR0[2]), fL=fL0)
    K.append((5.62, q))
    q = st(-math.pi / 2, fR=fA, fL=fB)
    K.append((5.95, q))
    # 3) gozo ao ritmo: braços abertos, bíceps, aponta e ri, bate no peito, "anda cá"
    for kb in range(-12, -3):
        tb = B(kb)
        q = st(yb, fR=fA, fL=fB)
        if kb in (-12, -11):                      # bíceps (os dois braços)
            for s_ in ("R", "L"):
                q["hand" + s_] = arm(q, s_, 0.05, 0.18 + (0.04 if kb == -11 else 0.0), 0.30)
            q["lean"] = -0.20
        elif kb in (-10, -9, -8):                 # aponta para o FEAR e ri-se (ombros aos saltos)
            q["handR"] = arm(q, "R", 0.52, 0.10, 0.05)
            q["handL"] = arm(q, "L", 0.12, -0.38, 0.05) + v(0, 0, 0)
            q["lean"] = -0.26 if kb % 2 == 0 else -0.16
            q["head"] = -0.30 if kb % 2 == 0 else -0.10
        elif kb in (-7, -6):                      # bate no peito
            for s_ in ("R", "L"):
                q["hand" + s_] = arm(q, s_, 0.20, -0.18, -0.12 if (kb % 2 == 0) == (s_ == "R") else 0.12)
            q["lean"] = -0.22
        elif kb == -5:                            # braços abertos: "sou o primeiro"
            for s_ in ("R", "L"):
                q["hand" + s_] = arm(q, s_, 0.10, 0.30, 0.42)
            q["lean"] = -0.24
            q["head"] = -0.30
        else:                                     # "anda cá" ao DISCIPLINE (mão a chamar)
            q["handR"] = arm(q, "R", 0.40, 0.02 if kb % 2 else -0.08, 0.10)
            q["handL"] = arm(q, "L", 0.05, -0.50, 0.08)
            q["lean"] = -0.12
            q["head"] = -0.05
        K.append((tb + 0.08, q))
        # meio-tempo: relaxa um pouco (o gesto "bate" na batida)
        q2 = dict(q)
        q2 = {k: (np.array(vv, float) if not np.isscalar(vv) else vv) for k, vv in q2.items()}
        q2["lean"] = q["lean"] * 0.6
        for s_ in ("R", "L"):
            q2["hand" + s_] = q["hand" + s_] * 0.75 + st(yb, fR=fA, fL=fB)["hand" + s_] * 0.25
        K.append((tb + 0.44, q2))
    # 4) vê o DISCIPLINE mesmo atrás: vira-se para a frente e salta (pausa da música)
    q = st(0.0, fR=v(xs + 0.02, xg + 0.11, -0.13), fL=fB, lean=0.0, head=0.0)
    K.append((12.66, q))
    fC = v(xs + 0.05, xg + 0.07, -0.12)
    fD = v(xs - 0.05, xg + 0.07, 0.12)
    q = st(math.pi / 2, fR=fC, fL=fD, lean=0.05, head=0.10)
    K.append((12.98, q))
    q = st(math.pi / 2, fR=fC, fL=fD, hip=0.64, lean=0.55, head=-0.20)     # agacha (antecipação)
    for s_ in ("R", "L"):
        q["hand" + s_] = arm(q, s_, -0.35, -0.40, 0.10)
    K.append((13.36, q))
    return K


def ego_jump_pose(t):
    """13,40 sai; 13,70 aterra na tábua podre; 13,82 parte; 13,98 agarra a corda de baixo."""
    xs = EGO["xs"]
    x1 = xpl(ROT_PL) - 0.02
    t0, t1 = 13.40, T_EGO_LAND
    u = clamp((t - t0) / (t1 - t0))
    x = xs + (x1 - xs) * u
    ya = ground(xs) + 0.66
    yb = ground(x1) + 0.70
    y = ya + (yb - ya) * u + 0.55 * math.sin(math.pi * u)
    yaw = math.pi / 2
    f, r = r3d.basis(yaw)
    pel = v(x, y, 0.0)
    tuck = math.sin(math.pi * u)
    q = dict(pel=pel, yaw=yaw, lean=0.30 - 0.25 * tuck, roll=0.0, head=-0.10, head_yaw=0.0)
    q["footR"] = pel + f * (0.10 + 0.15 * tuck) + r * 0.11 + v(0, -0.60 + 0.20 * tuck, 0)
    q["footL"] = pel - f * (0.05 - 0.10 * tuck) - r * 0.11 + v(0, -0.62 + 0.20 * tuck, 0)
    for s_, sg in (("R", 1), ("L", -1)):
        q["hand" + s_] = shoulder(q, s_) + f * (0.20 + 0.15 * tuck) + UP * (0.25 * tuck - 0.05) + r * (0.20 * sg)
    if t < t0 + 0.26:
        qc = EGO["track"](13.36)
        kk = ease((t - t0) / 0.26)
        for s_ in ("R", "L"):
            q["hand" + s_] = qc["hand" + s_] + (q["hand" + s_] - qc["hand" + s_]) * kk
    if t >= t1:
        # aterra: joelhos dobram (a tábua estala)
        k = ramp(t, t1, t1 + 0.10)
        q["pel"] = v(x1, ground(x1) + 0.70 - 0.08 * k, 0.0)
        q["footR"] = v(x1 + 0.06, ground(x1) + 0.07, -0.12)
        q["footL"] = v(x1 - 0.06, ground(x1) + 0.07, 0.12)
        q["lean"] = 0.35
        for s_, sg in (("R", 1), ("L", -1)):
            q["hand" + s_] = shoulder(q, s_) + f * 0.25 + UP * 0.10 + r * (0.28 * sg)
    return q


GRIP = None


def ego_hang_pose(t):
    """Cai pelo buraco e agarra a corda de baixo (lado da câmara) com a mão direita; esperneia; escorrega."""
    xg = xpl(ROT_PL) - 0.04
    grip = v(xg, ground(xg) - 0.03, -ZR)
    tc = 14.22
    fall = clamp((t - T_SNAP) / (tc - T_SNAP)) ** 2
    yaw = math.pi / 2
    f, r = r3d.basis(yaw)
    land = ego_jump_pose(T_SNAP)
    # pendurado: ombro direito por baixo da mão, corpo a baloiçar
    sw = 0.12 * math.sin(2 * math.pi * (t - tc) / 1.4) * math.exp(-max(0.0, t - tc) * 0.6) if t > tc else 0.0
    kick = math.sin(2 * math.pi * (t - tc) * 2.4) if t > tc else 0.0
    pel_h = grip + v(-0.04 + sw * 0.3, -1.08, 0.10 + sw)
    q = dict(pel=pel_h, yaw=yaw, lean=-0.05, roll=-0.12, head=-0.35, head_yaw=0.0)
    q["handR"] = grip
    # a outra mão tenta chegar à corda e falha
    reach = 0.5 + 0.5 * math.sin(2 * math.pi * (t - tc) / 0.9)
    q["handL"] = shoulder(q, "L") + UP * (0.30 + 0.20 * reach) + f * 0.10 + r * (-0.10)
    q["footR"] = pel_h + v(0.10 * kick, -0.82, -0.10) + f * 0.10
    q["footL"] = pel_h + v(-0.10 * kick, -0.80 + 0.12 * abs(kick), 0.10)
    q["knee_tR"] = pel_h + f * 0.4 + v(0, -0.35, -0.08)
    q["knee_tL"] = pel_h + f * 0.4 + v(0, -0.35, 0.08)
    qh = pmix(land, q, fall)
    qh = dict(qh)
    if t < tc:
        # a mão direita vai à corda durante a queda
        qh["handR"] = land["handR"] + (grip - land["handR"]) * ramp(t, T_SNAP + 0.02, tc)
    return qh


def ego_fall(t):
    """Depois de escorregar: queda livre (posição da bacia e rotação)."""
    dt = t - T_SLIP
    q = ego_hang_pose(T_SLIP)
    p0 = np.asarray(q["pel"], float)
    return p0 + v(0.15 * dt, -0.5 * 9.8 * dt * dt - 0.3 * dt, -0.25 * dt), 2.4 * dt


def ego_pose(t):
    if t < T_EGO_STOP + 0.40:
        return ego_run_pose(t)
    if t < 13.40:
        return EGO["track"](t)
    if t < T_SNAP:
        if t < 13.40 + 1e-6:
            return EGO["track"](13.36)
        return ego_jump_pose(t)
    return ego_hang_pose(min(t, T_SLIP))


def ego_solve(t):
    q = ego_pose(t)
    if t >= T_SNAP:
        q = dict(q)
        q["roll"] = 0.0
    J = r3d.solve(q)
    if t > T_SLIP:
        pel, ang = ego_fall(t)
        J0 = r3d.solve(ego_hang_pose(T_SLIP))
        c = np.asarray(J0["pel"], float)
        ca, sa = math.cos(ang), math.sin(ang)
        out = {}
        for k, val in J0.items():
            if k in ("f", "r", "tu"):
                out[k] = val
                continue
            d = np.asarray(val, float) - c
            # roda no plano xy (cambalhota para trás) e os braços abrem
            d2 = v(d[0] * ca - d[1] * sa, d[0] * sa + d[1] * ca, d[2])
            out[k] = pel + d2
        J = out
    return J


# ---------------------------------------------------------------- FEAR: pára na primeira tábua
def fear_pose(t):
    yaw = math.pi / 2
    f, r = r3d.basis(yaw)
    # pés: esquerdo na terra, direito na tábua 0 -> recua para a terra quando a tábua cai
    back = ramp(t, 6.70, 7.05)
    xR = xpl(0) * (1 - back) + (-0.32) * back
    lift = 0.10 * math.sin(math.pi * back)
    fR = v(xR, ground(xR) + 0.07 + lift, -0.12)
    fL = v(-0.22 - 0.12 * back, 0.07, 0.12)
    crouch = 0.10 + 0.06 * ramp(t, 0.4, 0.8)
    # tremor
    tr = 0.010 * math.sin(t * 2 * math.pi * 9.0) + 0.006 * math.sin(t * 2 * math.pi * 13.3 + 1)
    tr *= ramp(t, 0.45, 0.9)
    xp = (fR[0] + fL[0]) / 2 - 0.05
    pel = v(xp + tr, 0.88 - crouch + 0.5 * tr, 0.0 + tr * 0.6)
    flinch = ramp(t, T_HOOK, T_HOOK + 0.12) * (1 - ramp(t, T_HOOK + 0.25, T_HOOK + 0.8))
    lean = 0.18 - 0.30 * flinch - 0.12 * ramp(t, 6.7, 7.0) * (1 - ramp(t, 7.3, 8.0))
    head = 0.62 * ramp(t, 0.5, 1.0) * (1 - ramp(t, 6.6, 7.0)) + 0.25 * ramp(t, 7.0, 7.6)
    # quando as cordas se soltam, encolhe-se (mãos à cabeça)
    cower = ramp(t, T_ROPE + 0.05, T_ROPE + 0.45)
    q = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0, footR=fR, footL=fL)
    for s_, sg in (("R", -1), ("L", 1)):
        rope = v(0.20, hand_rope_y(0.20) - 0.02, sg * (ZR - 0.01)) + offset(0.20, t)
        post = v(-0.12, 0.98, sg * 0.62)
        k_post = ramp(t, 6.85, 7.15)
        hnd = rope * (1 - k_post) + post * k_post
        # a soltar no gancho: as mãos agarram (vindas de baixo)
        k_grab = ramp(t, 0.0, 0.35)
        rest = shoulder(q, s_) - UP * 0.50 + f * 0.10
        hnd = rest * (1 - k_grab) + hnd * k_grab
        if cower > 0:
            hd = shoulder(q, s_) + UP * 0.16 + f * 0.10 + r * (0.02 * (-sg))
            hnd = hnd * (1 - cower) + hd * cower
        q["hand" + s_] = hnd
    if cower > 0:
        q["pel"] = q["pel"] - UP * (0.30 * cower) - f * (0.10 * cower)
        q["lean"] = lean + 0.45 * cower
        q["head"] = 0.55 * cower + head * (1 - cower)
        for s_, sg in (("R", -1), ("L", 1)):
            q["knee_t" + s_] = q["pel"] + f * 0.6 + v(0, 0.1, sg * 0.15)
    return q


# ---------------------------------------------------------------- tábuas
class Plank:
    def __init__(self, i, rng):
        self.i = i
        self.x = xpl(i)
        self.w = P - 0.06 - rng.uniform(0, 0.02)
        self.len = HALF_W * 2 - rng.uniform(0, 0.05)
        self.zc = rng.uniform(-0.02, 0.02)
        self.tone = rng.uniform(0.86, 1.08)
        self.yaw = rng.uniform(-0.04, 0.04)
        self.t_fall = None
        self.spin = (rng.uniform(-3, 3), rng.uniform(-5, 5), rng.uniform(-1.5, 1.5))
        self.vx = rng.uniform(-0.3, 0.3)
        self.rotten = (i == ROT_PL)
        self.cracked = 9e9


def build_planks():
    rng = np.random.default_rng(29)
    PL = [Plank(i, rng) for i in range(NPL)]
    PL[HOOK_PL].t_fall = T_HOOK
    PL[HOOK_PL].spin = (2.0, 4.5, 1.0)
    PL[GAP_PL].t_fall = -99.0
    PL[ROT_PL].t_fall = T_SNAP
    PL[CRACK_PL].cracked = B(-13) - 0.08
    # passagem do DISCIPLINE (ambos os pés para lá da tábua)
    ts = np.arange(0, DUR, 1 / 60)
    feet = [disc_feet(t) for t in ts]
    for p in PL:
        if p.t_fall is not None:
            continue
        passed = None
        for t, fe in zip(ts, feet):
            if min(fe[0], fe[1]) > p.x + 0.16:
                passed = t
                break
        tw = T_WAVE + 0.19 * p.i
        if p.i <= 2:
            tw = T_WAVE + 0.05 * p.i
        tf = max(tw, (passed if passed is not None else DUR + 5) + 0.25)
        if p.i == EGO_PL:
            tf = max(tf, 13.45)
        p.t_fall = tf
    return PL


PLANKS = []


def plank_state(p, t):
    """(centro, eixos (x, y, z) da tábua, cor) ou None se já não existe."""
    if p.t_fall is not None and p.t_fall < -50:
        return None
    x = p.x
    c = v(x, deck0(x) - 0.025, p.zc) + offset(x, t)
    ax = v(1, 0, 0)
    ay = v(0, 1, 0)
    az = v(0, 0, 1)
    # ligeira rotação pela inclinação da ponte
    sl = (deck0(x + 0.05) - deck0(x - 0.05)) / 0.1
    a = math.atan(sl)
    ax = v(math.cos(a), math.sin(a), 0)
    ay = v(-math.sin(a), math.cos(a), 0)
    cy, sy = math.cos(p.yaw), math.sin(p.yaw)
    ax, az = ax * cy + az * sy, az * cy - ax * sy
    tf = p.t_fall
    if tf is not None:
        # treme antes de cair
        if tf - 0.18 < t < tf:
            j = 0.012 * math.sin(t * 90 + p.i)
            c = c + v(0, j, 0)
        if t >= tf:
            dt = t - tf
            c = c + v(p.vx * dt, -0.5 * 9.8 * dt * dt - 0.2 * dt, 0.15 * dt * p.spin[2])
            rx, ry, rz = p.spin[0] * dt, p.spin[1] * dt * 0.3, p.spin[2] * dt
            for ang, (u1, u2) in ((rz, ("x", "y")), (rx, ("y", "z"))):
                cc, ss = math.cos(ang), math.sin(ang)
                d = dict(x=ax, y=ay, z=az)
                a1, a2 = d[u1], d[u2]
                d[u1], d[u2] = a1 * cc + a2 * ss, a2 * cc - a1 * ss
                ax, ay, az = d["x"], d["y"], d["z"]
            del ry
            if c[1] < -40:
                return None
    return c, (ax, ay, az)


WOOD = (0.58, 0.40, 0.24)
WOOD_ROT = (0.33, 0.31, 0.24)


def wood_col(p, t, light):
    base = WOOD_ROT if p.rotten else WOOD
    col = np.array(base) * p.tone
    return np.clip(col * light, 0, 1)


def draw_box(ctx, cam, c, axes, half, col, lw=0.010, fade=0.0, void=(0.03, 0.04, 0.07), detail=None):
    ax, ay, az = axes
    hx, hy, hz = half
    faces = []
    shade = {(0, 1): 0.82, (0, -1): 0.62, (1, 1): 1.0, (1, -1): 0.45, (2, 1): 0.70, (2, -1): 0.78}
    A = [(ax, hx), (ay, hy), (az, hz)]
    for i in range(3):
        for sg in (1, -1):
            n = A[i][0] * sg
            fc = c + n * A[i][1]
            if not cam.facing(fc, n):
                continue
            (a, ha), (b, hb) = [A[j] for j in range(3) if j != i]
            pts = [fc + a * ha * sa + b * hb * sb for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            faces.append((i, sg, pts))
    if cam.depth(c) < 0.15:
        return
    w = max(0.8, lw * cam.scale(c))
    for i, sg, pts in faces:
        ctx.new_path()
        for k, p in enumerate(pts):
            (ctx.move_to if k == 0 else ctx.line_to)(*cam.px(p))
        ctx.close_path()
        cc = np.clip(np.array(col) * shade[(i, sg)], 0, 1)
        cc = tuple(cc * (1 - fade) + np.array(void) * fade)
        ctx.set_source_rgb(*cc)
        ctx.fill_preserve()
        ctx.set_source_rgba(*LINE, 1 - fade * 0.9)
        ctx.set_line_width(w)
        ctx.stroke()
        if detail and i == 1 and sg == 1:
            detail(pts)


def draw_plank(ctx, cam, p, t, light):
    st = plank_state(p, t)
    if st is None:
        return
    c, axes = st
    fall = 0.0
    if p.t_fall is not None and t > p.t_fall:
        fall = clamp((-(c[1]) - 0.5) / 14.0) ** 0.7
    col = wood_col(p, t, light)
    if p.rotten and T_EGO_LAND <= t:
        # parte ao meio: duas metades
        halfL = p.len / 2
        dt = max(0.0, t - T_SNAP)
        for sg in (-1, 1):
            ax, ay, az = axes
            cc = c + az * (sg * halfL / 2)
            if t >= T_SNAP:
                ang = sg * min(1.6, 5.0 * dt + 1.5 * dt * dt)
                ca, sa = math.cos(ang), math.sin(ang)
                hinge = c + az * (sg * halfL)
                d = cc - hinge
                d2 = v(d[0], d[1] * ca - d[2] * sa * 0 - abs(d[2]) * sa, d[2] * ca)
                cc = hinge + d2 + v(0, -0.5 * 9.8 * max(0.0, dt - 0.25) ** 2, 0)
                az2 = nrm(hinge - cc) * (-sg)
                ay2 = nrm(np.cross(az2, ax))
                ax_, ay_, az_ = ax, ay2, az2
            else:
                ax_, ay_, az_ = ax, ay, az
            f2 = clamp((-(cc[1]) - 0.5) / 14.0) ** 0.7
            draw_box(ctx, cam, cc, (ax_, ay_, az_), (p.w / 2, 0.025, halfL / 2 - 0.01), col, fade=f2)
        return

    def detail(pts):
        # veios / fendas
        a, b, c2, d = [np.asarray(q) for q in pts]
        sc = cam.scale((a + c2) / 2)
        if sc * p.w < 6:
            return
        ctx.set_line_width(max(0.6, 0.006 * sc))
        ctx.set_source_rgba(0, 0, 0, 0.30 * (1 - fall))
        for kk in (0.33, 0.66):
            pa = a + (d - a) * kk + (b - a) * 0.08
            pb = b + (c2 - b) * kk - (b - a) * 0.08
            ctx.move_to(*cam.px(pa))
            ctx.line_to(*cam.px(pb))
        ctx.stroke()
        if t >= p.cracked or p.rotten:
            ctx.set_line_width(max(1.0, 0.012 * sc))
            ctx.set_source_rgba(0, 0, 0, 0.85)
            m0 = a + (d - a) * 0.5
            ctx.move_to(*cam.px(m0 + (b - a) * 0.1))
            for kk, off in ((0.3, 0.6), (0.5, 0.35), (0.7, 0.65), (0.9, 0.45)):
                pp = a + (b - a) * kk + (d - a) * off
                ctx.line_to(*cam.px(pp))
            ctx.stroke()
    draw_box(ctx, cam, c, axes, (p.w / 2, 0.025, p.len / 2), col, fade=fall, detail=detail)


# ---------------------------------------------------------------- cordas
ROPE_C = (0.72, 0.60, 0.42)


def rope_points(kind, side, t, n=40):
    """Pontos da corda (kind 'base' | 'hand', side -1 | +1). Depois de T_ROPE soltam-se dos postes da entrada
    e caem a baloiçar presas aos postes do outro lado (ficam penduradas na parede)."""
    xs = np.linspace(-0.12, LB + 0.12, n)
    pts = []
    for x in xs:
        if kind == "base":
            y = deck0(x) - 0.03
        else:
            y = hand_rope_y(x)
        pts.append(v(x, y, side * ZR) + offset(x, t))
    if t < T_ROPE:
        return pts
    A = v(LB + 0.12, hand_rope_y(LB) if kind == "hand" else -0.03, side * ZR)
    out = []
    for p in pts:
        d = p - A
        L = float(np.hypot(d[0], d[1]))
        dt = t - T_ROPE - (LB - p[0]) * 0.012
        if dt <= 0:
            out.append(p)
            continue
        # pêndulo amortecido de 0 a 90 graus (pendura-se ao longo da parede)
        ph = clamp(dt / 0.95)
        ang = (math.pi / 2) * (1 - math.cos(math.pi * ph)) / 2 * 1.0
        ang += 0.18 * math.sin(2 * math.pi * max(0.0, dt - 0.95) / 1.1) * math.exp(-max(0.0, dt - 0.95) * 1.2) \
            if dt > 0.95 else 0.0
        a0 = math.atan2(d[1], d[0])
        a1 = a0 + ang
        q = A + v(L * math.cos(a1), L * math.sin(a1), d[2])
        # pendurada: encosta à parede (x <= LB)
        if q[0] > LB - 0.02:
            q[0] = LB - 0.02 - 0.02 * (A[1] - q[1])
        # folga: enrola um pouco (ondulação)
        q = q + v(-0.06 * math.sin(L * 2.0 + t * 3), 0, 0.05 * math.sin(L * 1.3 + t * 2.0)) * ph
        out.append(q)
    return out


def draw_polyline(ctx, cam, pts, width, col, outline=True):
    pr = []
    for p in pts:
        if cam.depth(p) < 0.2:
            pr.append(None)
        else:
            pr.append((cam.px(p), cam.scale(p)))
    segs = []
    cur = []
    for it in pr:
        if it is None:
            if len(cur) > 1:
                segs.append(cur)
            cur = []
        else:
            cur.append(it)
    if len(cur) > 1:
        segs.append(cur)
    for seg in segs:
        sc = sum(s for _, s in seg) / len(seg)
        w = max(1.0, width * sc)
        ctx.new_path()
        for k, (pp, _) in enumerate(seg):
            (ctx.move_to if k == 0 else ctx.line_to)(*pp)
        if outline:
            ctx.set_source_rgb(*LINE)
            ctx.set_line_width(w + max(1.2, 0.012 * sc))
            ctx.stroke_preserve()
        ctx.set_source_rgb(*col)
        ctx.set_line_width(w)
        ctx.stroke()


def draw_ropes(ctx, cam, t, side, light):
    col = tuple(np.clip(np.array(ROPE_C) * light, 0, 1))
    base = rope_points("base", side, t)
    hand = rope_points("hand", side, t)
    # suspensores verticais
    for k in range(0, len(base), 3):
        if 0 < k < len(base) - 1:
            draw_polyline(ctx, cam, [base[k], hand[k]], 0.012, col)
    draw_polyline(ctx, cam, base, 0.026, col)
    draw_polyline(ctx, cam, hand, 0.030, col)


def draw_posts(ctx, cam, t, light, side):
    col = tuple(np.clip(np.array((0.42, 0.28, 0.17)) * light, 0, 1))
    for x0 in (-0.12, LB + 0.12):
        a = v(x0, -0.05, side * (ZR + 0.04))
        b = v(x0, 1.28 if x0 < 0 else 1.28, side * (ZR + 0.04))
        if cam.depth(a) < 0.2 or cam.depth(b) < 0.2:
            continue
        pa, pb = cam.px(a), cam.px(b)
        sa = 0.065 * cam.scale(a)
        sb = 0.060 * cam.scale(b)
        ctx.new_path()
        r3d._capsule2d(ctx, pa, sa + max(1.2, 0.012 * cam.scale(a)), pb, sb + max(1.2, 0.012 * cam.scale(b)))
        ctx.set_source_rgb(*LINE)
        ctx.fill()
        ctx.new_path()
        r3d._capsule2d(ctx, pa, sa, pb, sb)
        ctx.set_source_rgb(*col)
        ctx.fill()
        # pontas soltas da corda no poste da entrada depois de partir
        if x0 < 0 and t >= T_ROPE:
            for hy in (hand_rope_y(0.0), -0.03):
                p0 = v(x0 + 0.04, hy, side * ZR)
                sw = 0.04 * math.sin(t * 5 + hy)
                draw_polyline(ctx, cam, [p0, p0 + v(0.10 + sw, -0.16, 0), p0 + v(0.06 + sw, -0.30, 0)], 0.022,
                              tuple(np.clip(np.array(ROPE_C) * light, 0, 1)))


# ---------------------------------------------------------------- cenário: céu, falésias, abismo
SUN = nrm(v(1.0, 0.07, 0.30))


def clip_poly(cam, pts, near=0.12):
    out = []
    n = len(pts)
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        da, db = cam.depth(a) - near, cam.depth(b) - near
        if da >= 0:
            out.append(a)
        if (da >= 0) != (db >= 0):
            u = da / (da - db)
            out.append(a + (b - a) * u)
    return out


def fill_poly(ctx, cam, pts, src):
    q = clip_poly(cam, pts)
    if len(q) < 3:
        return False
    ctx.new_path()
    for k, p in enumerate(q):
        (ctx.move_to if k == 0 else ctx.line_to)(*cam.px(p))
    ctx.close_path()
    if isinstance(src, tuple):
        ctx.set_source_rgb(*src)
    else:
        ctx.set_source(src)
    ctx.fill()
    return True


def pal_at(t):
    k = ramp(t, DROP - 0.15, DROP + 1.6)
    return dict(
        top=mix((0.09, 0.11, 0.20), (0.12, 0.13, 0.24), k),
        hor=mix((0.84, 0.52, 0.30), (1.0, 0.68, 0.36), k),
        void=(0.025, 0.03, 0.055),
        rock=(0.24, 0.22, 0.24),
        rock_far=mix((0.34, 0.26, 0.23), (0.42, 0.31, 0.25), k),
        top_near=(0.27, 0.25, 0.25),
        top_far=mix((0.52, 0.40, 0.27), (0.62, 0.47, 0.30), k),
        mesa=mix((0.42, 0.30, 0.30), (0.52, 0.36, 0.32), k),
        mesa2=(0.24, 0.19, 0.22),
        glow=0.55 + 0.45 * k,
        k=k)


class Scene:
    def __init__(self, seed=29):
        rng = np.random.default_rng(seed)
        self.mesas = []
        for R, hmin, hmax, n in ((210.0, 6, 22, 90), (120.0, 2, 10, 80)):
            ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
            hs = []
            h = rng.uniform(hmin, hmax)
            for _ in ang:
                if rng.random() < 0.22:
                    h = rng.uniform(hmin, hmax)
                hs.append(h + rng.uniform(-0.6, 0.6))
            self.mesas.append((R, ang, hs))
        self.strata = [(-rng.uniform(0.6, 1.2) - 1.7 * k, rng.uniform(0.3, 1.0)) for k in range(12)]
        self.cracks = [(rng.uniform(-25, 40), rng.uniform(1.5, 6.0), rng.uniform(-0.6, 0.6)) for _ in range(70)]
        self.stones = [(rng.uniform(0.3, 6.0) * s_, rng.uniform(-3.5, 3.5), rng.uniform(0.06, 0.22))
                       for s_ in (-1, 1) for _ in range(26)]
        self.tufts = [(rng.uniform(0.2, 5.0) * s_, rng.uniform(-3.0, 3.0), rng.uniform(0.08, 0.18))
                      for s_ in (-1, 1) for _ in range(40)]

    def sky(self, ctx, cam, pal, t):
        fwd = nrm(v(cam.f[0], 0, cam.f[2]))
        hy = cam.px(cam.pos + fwd * 2000 + v(0, 0, 0))[1]
        g0 = cairo.LinearGradient(0, hy - 1500, 0, hy + 40)
        g0.add_color_stop_rgb(0, *pal["top"])
        g0.add_color_stop_rgb(0.7, *mix(pal["top"], pal["hor"], 0.55))
        g0.add_color_stop_rgb(1, *pal["hor"])
        ctx.rectangle(0, 0, W, H)
        ctx.set_source(g0)
        ctx.fill()
        # abaixo do horizonte: o fundo do abismo / terra distante escura
        g1 = cairo.LinearGradient(0, hy, 0, hy + 500)
        g1.add_color_stop_rgb(0, *mix(pal["mesa2"], pal["void"], 0.3))
        g1.add_color_stop_rgb(1, *pal["void"])
        ctx.rectangle(0, hy, W, H + 2000)
        ctx.set_source(g1)
        ctx.fill()
        # sol baixo por trás do outro lado
        sp = cam.pos + SUN * 3000
        if cam.depth(sp) > 1:
            sx, sy = cam.px(sp)
            rr = 0.020 * cam.focal
            for rad, al in ((rr * 22, 0.32), (rr * 8, 0.40), (rr * 3, 0.55)):
                gl = cairo.RadialGradient(sx, sy, rr * 0.5, sx, sy, rad)
                gl.add_color_stop_rgba(0, 1.0, 0.86, 0.58, al * pal["glow"])
                gl.add_color_stop_rgba(1, 1.0, 0.70, 0.45, 0.0)
                ctx.rectangle(0, 0, W, H)
                ctx.set_source(gl)
                ctx.fill()
            ctx.arc(sx, sy, rr, 0, 2 * math.pi)
            ctx.set_source_rgba(1.0, 0.96, 0.84, 0.95)
            ctx.fill()
        # mesetas no horizonte (duas camadas)
        cx, cz = LB / 2, 4.0
        for (R, ang, hs), col in zip(self.mesas, (pal["mesa"], pal["mesa2"])):
            n = len(ang)
            for k in range(n):
                a0, a1 = ang[k], ang[(k + 1) % n]
                pa = v(cx + R * math.cos(a0), hs[k], cz + R * math.sin(a0))
                pb = v(cx + R * math.cos(a1), hs[k], cz + R * math.sin(a1))
                quad = [pa, pb, pb + v(0, -hs[k] - 12, 0), pa + v(0, -hs[k] - 12, 0)]
                if min(cam.depth(q_) for q_ in quad) < 5.0:
                    continue
                # mais claras do lado do sol (névoa quente)
                ds = float(np.dot(nrm(v(math.cos(a0), 0, math.sin(a0))), nrm(v(SUN[0], 0, SUN[2]))))
                cc = mix(col, pal["hor"], 0.35 * clamp(ds) ** 2)
                fill_poly(ctx, cam, quad, cc)

    def abyss(self, ctx, cam, pal, t):
        """Faces das falésias a descer para o escuro (a da entrada x = 0 e a do outro lado x = LB)."""
        Z0, Z1 = -60.0, 90.0
        for xf, nx, col in ((LB, -1.0, pal["rock_far"]), (0.0, 1.0, pal["rock"])):
            n = v(nx, 0, 0)
            if not cam.facing(v(xf, -2, cam.pos[2]), n):
                continue
            ys = [0.0, -0.6, -1.3, -2.1, -3.0, -4.1, -5.4, -7.0, -9.0, -12.0, -16.0, -70.0]
            for k in range(len(ys) - 1):
                kk = clamp(-ys[k] / 11.0) ** 0.8
                quad = [v(xf, ys[k] + 0.01, Z0), v(xf, ys[k] + 0.01, Z1), v(xf, ys[k + 1], Z1), v(xf, ys[k + 1], Z0)]
                fill_poly(ctx, cam, quad, mix(col, pal["void"], kk))
            # estratos e fendas (ilustração plana)
            for yy, al in self.strata:
                if yy < -14:
                    continue
                k = clamp(1 + yy / 14)
                pts = [v(xf - nx * 0.01, yy + 0.15 * math.sin(z * 0.4), z) for z in np.linspace(Z0 + 40, Z1 - 40, 40)]
                ctx.save()
                draw_polyline(ctx, cam, pts, 0.03, tuple(np.array(mix(col, pal["void"], 0.6)) * 0.85), outline=False)
                ctx.restore()
                del k, al
            for zc, hh, sk in self.cracks:
                p0 = v(xf - nx * 0.01, -0.05, zc)
                pts = [p0, p0 + v(0, -hh * 0.4, sk * 0.5), p0 + v(0, -hh, sk)]
                draw_polyline(ctx, cam, pts, 0.03, tuple(np.array(col) * 0.55), outline=False)
        # névoa do abismo
        hy = cam.px(cam.pos + nrm(v(cam.f[0], 0, cam.f[2])) * 2000)[1]
        quad = [v(-1, -5.5, -60), v(LB + 1, -5.5, -60), v(LB + 1, -5.5, 90), v(-1, -5.5, 90)]
        q = clip_poly(cam, quad)
        if len(q) >= 3:
            ctx.new_path()
            for k, p in enumerate(q):
                (ctx.move_to if k == 0 else ctx.line_to)(*cam.px(p))
            ctx.close_path()
            ctx.set_source_rgba(0.10, 0.11, 0.18, 0.28)
            ctx.fill()
        del hy

    def tops(self, ctx, cam, pal, t, light_far):
        """Tampos das duas beiras (terra), com pedras e tufos perto dos postes."""
        Z0, Z1 = -60.0, 90.0
        near = [v(-120, 0, Z0), v(0, 0, Z0), v(0, 0, Z1), v(-120, 0, Z1)]
        far = [v(LB, 0, Z0), v(LB + 120, 0, Z0), v(LB + 120, 0, Z1), v(LB, 0, Z1)]
        if cam.pos[1] > 0:
            fill_poly(ctx, cam, near, pal["top_near"])
            # beira do outro lado: luz quente perto da ponte
            pc = v(LB + 1.5, 0, 0)
            if cam.depth(pc) > 0.3:
                sx, sy = cam.px(pc)
                rad = 7.0 * cam.scale(pc)
                gr = cairo.RadialGradient(sx, sy, 0, sx, sy, max(10, rad))
                gr.add_color_stop_rgb(0, *mix(pal["top_far"], (1.0, 0.86, 0.55), 0.15 * light_far))
                gr.add_color_stop_rgb(1, *mix(pal["top_far"], (0.30, 0.22, 0.18), 0.55))
                fill_poly(ctx, cam, far, gr)
            else:
                fill_poly(ctx, cam, far, pal["top_far"])
        # aresta da beira (lábio escuro)
        for xe, col in ((0.0, pal["top_near"]), (LB, pal["top_far"])):
            pts = [v(xe, 0.0, z) for z in np.linspace(-14, 18, 30)]
            draw_polyline(ctx, cam, pts, 0.035, tuple(np.array(col) * 0.6), outline=False)
        # pedras e tufos
        for sx_, sz, rr in self.stones:
            x = sx_ if sx_ < 0 else LB - sx_ * -1 + 0.0
            x = sx_ if sx_ < 0 else LB + sx_
            p = v(x, rr * 0.35, sz)
            if cam.depth(p) < 0.3:
                continue
            px_, py_ = cam.px(p)
            s = cam.scale(p) * rr
            if s < 1.5 or px_ < -50 or px_ > W + 50:
                continue
            base = pal["top_near"] if x < 0 else pal["top_far"]
            ctx.save()
            ctx.translate(px_, py_)
            ctx.scale(1.3, 0.75)
            ctx.arc(0, 0, s, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgb(*tuple(np.array(base) * 0.75))
            ctx.fill_preserve()
            ctx.set_source_rgb(*LINE)
            ctx.set_line_width(max(0.8, 0.010 * cam.scale(p)))
            ctx.stroke()
        for sx_, sz, hh in self.tufts:
            x = sx_ if sx_ < 0 else LB + sx_
            p = v(x, 0, sz)
            if cam.depth(p) < 0.3:
                continue
            bx, by = cam.px(p)
            sc = cam.scale(p)
            if hh * sc < 2:
                continue
            sw = 0.03 * math.sin(t * 2.3 + x * 3)
            ctx.new_path()
            for kk in (-1, -0.4, 0.3, 1):
                ctx.move_to(bx + kk * 0.03 * sc, by)
                ctx.line_to(bx + (kk * 0.06 + sw) * sc, by - hh * sc * (1 - 0.25 * abs(kk)))
            base = (0.35, 0.36, 0.26) if x < 0 else (0.62, 0.55, 0.30)
            ctx.set_source_rgb(*base)
            ctx.set_line_width(max(1.0, 0.014 * sc))
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()


SCENE = None


# ---------------------------------------------------------------- câmara (planos)
CAMS = []


def build_cameras():
    """Planos: A gancho a pique -> segue a travessia de trás/cima; B por cima do ombro do FEAR; C de lado no fim
    (salto do EGO e chegada); D do outro lado, por trás do DISCIPLINE, a olhar para baixo para o abismo."""
    global CAMS
    dx = lambda t: disc_feet(t)[2]  # noqa: E731
    A = []
    # gancho: a pique por cima da entrada, vê-se a tábua a cair até ao escuro
    A.append((0.0, v(0.2, 5.0, -4.3), v(1.4, -2.7, 0.6), 54.0))
    A.append((1.5, v(0.0, 4.8, -4.4), v(1.8, -2.5, 0.6), 52.0))
    # sobe e endireita para seguir o EGO e o DISCIPLINE
    A.append((3.0, v(-2.2, 3.5, -2.4), v(3.6, -0.8, 0.3), 48.0))
    for t in np.arange(3.6, 7.6, 0.5):
        x = dx(t)
        A.append((t, v(x - 4.6, 3.5, -2.5), v(x + 2.6, -0.7, 0.25), 46.0))
    B_ = []
    for t in np.arange(7.40, 10.81, 0.4):
        k = ramp(t, 7.4, 10.8)
        B_.append((t, v(-4.6 + 0.6 * k, 2.9, 0.75), v(4.6 + 1.2 * k, -0.9, -0.2), 44.0 - 2 * k))
    C = []
    for t in np.arange(10.70, 16.61, 0.4):
        x = min(dx(t), LB + 0.3)
        xc = 8.55 + 0.25 * ramp(t, 10.7, 13.0) + 1.05 * ramp(t, 13.3, 15.6)
        yc = -0.35 - 0.20 * ramp(t, 13.5, 14.2) * (1 - ramp(t, 14.4, 15.0)) + 0.45 * ramp(t, 14.4, 15.3)
        C.append((t, v(xc - 0.1, 1.45, -6.6 + 0.3 * ramp(t, 13.4, 15.5)), v(xc + 0.15, yc - 0.5 * ramp(t, 15.1, 16.0), 0.0), 46.0 + 6.0 * ramp(t, 14.6, 15.6)))
        del x
    D = []
    for t in np.arange(16.20, DUR + 0.5, 0.4):
        k = ramp(t, 16.2, DUR)
        D.append((t, v(LB + 5.6 + 0.6 * k, 4.3 + 0.4 * k, 1.5 + 0.2 * k), v(3.6 - 0.4 * k, -2.6 + 0.5 * k, -0.2),
                  50.0))
    CAMS = [(0.0, 7.40, A), (7.40, 10.70, B_), (10.70, 16.20, C), (16.20, DUR + 1, D)]
    CAMS = [(a, b, (Curve([(k[0], k[1]) for k in K]), Curve([(k[0], k[2]) for k in K]),
                    Curve([(k[0], k[3]) for k in K]))) for a, b, K in CAMS]


def camera_at(t, shake=0.0):
    for a, b, (cp, cg, cf) in CAMS:
        if a <= t < b:
            p, g, fv = cp(t), cg(t), cf(t)
            break
    if shake > 0:
        p = p + v(shake * math.sin(t * 83), shake * math.sin(t * 71 + 1), 0)
    return r3d.Camera(p, g, fov_deg=fv, W=W, Hs=H)


def shake_at(t):
    s = 0.0
    for t0, a in ((T_SNAP, 0.030), (T_EGO_LAND, 0.012), (T_ROPE, 0.020), (DROP, 0.010)):
        if t0 <= t < t0 + 0.35:
            s += a * (1 - (t - t0) / 0.35)
    return s


# ---------------------------------------------------------------- bonecos
EGO_C = (0.94, 0.36, 0.19)
FEAR_C = (0.40, 0.31, 0.68)
DISC_C = (0.96, 0.96, 0.95)
EGO_T = (1.0, 0.42, 0.22)
FEAR_T = (0.68, 0.56, 1.0)
DISC_T = (0.98, 0.98, 0.96)


def draw_parts(ctx, cam, J, keep, fc, farc, far_side, lw=0.020):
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


def hand_spec(who, t, J, side):
    fa = nrm(J["hand" + side] - J["elb" + side])
    if who == "disc":
        return fa, (0.9 if t < DROP + 0.2 else 0.35)
    if who == "fear":
        return fa, (0.95 if t < T_ROPE else 0.5)
    # ego
    if T_SNAP <= t < T_SLIP and side == "R":
        return nrm(fa + v(0, 0.3, 0)), 0.95
    if T_SLIP <= t:
        return fa, 0.2
    if t < T_EGO_STOP:
        return fa, 0.85
    return fa, 0.9


def draw_person(ctx, cam, J, t, fc, who):
    if cam.depth(J["chest"]) < 0.3:
        return
    far_side = "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"
    farc = tuple(np.array(fc) * 0.80)
    dch = cam.depth(J["chest"])
    arm_behind = {}
    for s in ("L", "R"):
        dm = (cam.depth(J["sh" + s]) + cam.depth(J["elb" + s]) + cam.depth(J["hand" + s])) / 3
        arm_behind[s] = dm > dch + 0.04

    def hand(s):
        fw, cu = hand_spec(who, t, J, s)
        draw_hand(ctx, cam, J, s, fw, cu, col=farc if s == far_side else tuple(fc), lw=0.020)
    for s in ("L", "R"):
        if arm_behind[s]:
            draw_parts(ctx, cam, J, lambda i, sd, s=s: sd == s and (i % 5 in (3, 4)) and i < 10, fc, farc, far_side)
            hand(s)
    draw_parts(ctx, cam, J, lambda i, sd: not (i < 10 and i % 5 in (3, 4) and arm_behind[sd]), fc, farc, far_side)
    for s in ("L", "R"):
        if not arm_behind[s]:
            hand(s)


def apply_offset(q, t):
    q = dict(q)
    for k in ("pel", "footL", "footR", "handL", "handR", "knee_tL", "knee_tR"):
        if q.get(k) is not None:
            p = np.asarray(q[k], float)
            q[k] = p + offset(p[0], t)
    return q


def lit_col(base, x, t, pal):
    """A luz quente do outro lado aquece os bonecos perto da beira."""
    k = clamp((x - 6.5) / 4.5) * (0.35 + 0.65 * pal["k"])
    warm = (1.0, 0.86, 0.66)
    return tuple(np.clip(np.array(base) * (1 - 0.25 * k) + np.array(warm) * np.array(base) * 0.32 * k, 0, 1))


# ---------------------------------------------------------------- frame
CHECK = {}


def figures(t):
    qd = apply_offset(disc_pose(t), t)
    Jd = r3d.solve(qd)
    qf = apply_offset(fear_pose(t), t)
    Jf = r3d.solve(qf)
    if t < T_SNAP:
        Je = r3d.solve(apply_offset(ego_pose(t), t))
    else:
        Je = ego_solve(t)
    return Jd, Je, Jf


def draw_light(ctx, cam, pal, t):
    """Luz do outro lado: brilho suave sobre a beira; abre no drop."""
    p = v(LB + 2.2, 1.2, 0.0)
    if cam.depth(p) < 0.5:
        return
    sx, sy = cam.px(p)
    k = pal["k"]
    rad = (7.5 + 4.0 * k) * cam.scale(p)
    flash = 0.18 * math.exp(-max(0.0, t - DROP) * 3.0) if t >= DROP else 0.0
    gr = cairo.RadialGradient(sx, sy, 0, sx, sy, max(20.0, rad))
    gr.add_color_stop_rgba(0, 1.0, 0.88, 0.60, 0.16 + 0.10 * k + flash)
    gr.add_color_stop_rgba(0.45, 1.0, 0.78, 0.50, 0.06 + 0.05 * k)
    gr.add_color_stop_rgba(1, 1.0, 0.70, 0.45, 0.0)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(gr)
    ctx.fill()


def name_tags(ctx, cam, t, Jd, Je, Jf):
    items = []
    for J, name, col, who in ((Jf, "FEAR", FEAR_T, "fear"), (Jd, "DISCIPLINE", DISC_T, "disc"),
                              (Je, "EGO", EGO_T, "ego")):
        top = r3d.head_top(J) + v(0, 0.10, 0)
        if cam.depth(top) < 0.5:
            continue
        x, y = cam.px(top)
        a = 1.0
        if who == "ego" and t > T_SLIP:
            a = clamp(1 - (t - T_SLIP) / 0.9)
        if y < 200 or y > H * 0.80 or x < -40 or x > W + 40:
            a *= 0.0
        sc = cam.scale(top)
        size = float(np.clip(0.30 * sc, 30, 46))
        items.append([x, y - 14, name, col, a, size])
    # nomes que se tocam afastam-se na vertical
    items.sort(key=lambda it: it[1])
    for i in range(len(items)):
        for j in range(i):
            a_, b_ = items[j], items[i]
            if abs(a_[0] - b_[0]) < 230 and abs(a_[1] - b_[1]) < 46:
                b_[1] = a_[1] + 46
    for x, y, name, col, a, size in items:
        if a > 0.01:
            labels.tag(ctx, name, x, y, col, size=size, a=a)


def render_frame(t):
    pal = pal_at(t)
    cam = camera_at(t, shake_at(t))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source_rgb(*pal["void"])
    ctx.fill()
    SCENE.sky(ctx, cam, pal, t)
    # tudo o que está abaixo do horizonte por trás das falésias: chão distante escuro
    SCENE.abyss(ctx, cam, pal, t)
    light = 0.95 + 0.10 * pal["k"]
    Jd, Je, Jf = figures(t)
    CHECK.update(disc=Jd, ego=Je, fear=Jf)
    # tábuas a cair já fundas (atrás das beiras)
    deep, deck = [], []
    for p in PLANKS:
        st = plank_state(p, t)
        if st is None:
            continue
        if st[0][1] < -0.6:
            deep.append((cam.depth(st[0]), p))
        else:
            deck.append((cam.depth(st[0]), p))
    deep.sort(key=lambda it: -it[0])
    ego_below = t >= T_SNAP + 0.08
    # EGO a cair: atrás das tábuas fundas se estiver mais longe
    if ego_below and T_SLIP < t < 16.2:
        dE = cam.depth(Je["chest"])
        for d, p in deep:
            if d > dE:
                draw_plank(ctx, cam, p, t, light)
        draw_person(ctx, cam, Je, t, lit_col(EGO_C, 6.0, t, pal), "ego")
        for d, p in deep:
            if d <= dE:
                draw_plank(ctx, cam, p, t, light)
    else:
        for _, p in deep:
            draw_plank(ctx, cam, p, t, light)
    SCENE.tops(ctx, cam, pal, t, pal["k"])
    draw_light(ctx, cam, pal, t)
    # lado de lá (cordas, postes), tábuas, bonecos, lado de cá
    near = -1 if cam.pos[2] < 0 else 1
    far = -near
    draw_posts(ctx, cam, t, light, far)
    draw_ropes(ctx, cam, t, far, light)
    if ego_below and t <= T_SLIP:
        draw_person(ctx, cam, Je, t, lit_col(EGO_C, 9.5, t, pal), "ego")
    deck.sort(key=lambda it: -it[0])
    for _, p in deck:
        draw_plank(ctx, cam, p, t, light)
    figs = [(cam.depth(Jd["chest"]), Jd, lit_col(DISC_C, Jd["pel"][0], t, pal), "disc"),
            (cam.depth(Jf["chest"]), Jf, FEAR_C, "fear")]
    if not ego_below:
        figs.append((cam.depth(Je["chest"]), Je, lit_col(EGO_C, Je["pel"][0], t, pal), "ego"))
    figs.sort(key=lambda it: -it[0])
    for _, J, col, who in figs:
        sh_p = v(J["pel"][0], ground(J["pel"][0]) + 0.005, J["pel"][2])
        if who != "ego" or t < 13.40 or t > T_EGO_LAND:
            r3d.shadow(ctx, cam, sh_p, r=0.30, a=0.28)
        draw_person(ctx, cam, J, t, col, who)
    draw_ropes(ctx, cam, t, near, light)
    draw_posts(ctx, cam, t, light, near)
    # pó/lascas: tábua que estala no teste e a podre
    for t0, x0, n in ((B(-13) - 0.08, xpl(CRACK_PL), 6), (T_EGO_LAND, xpl(ROT_PL), 10), (T_SNAP, xpl(ROT_PL), 14)):
        if t0 <= t < t0 + 0.9:
            u = (t - t0) / 0.9
            rng = np.random.default_rng(int(x0 * 100 + n))
            for i in range(n):
                d = v(rng.uniform(-0.4, 0.4), rng.uniform(0.3, 1.0), rng.uniform(-0.5, 0.5))
                pp = v(x0, deck0(x0), 0) + d * u * 0.6 + v(0, -2.2 * u * u, 0)
                if cam.depth(pp) < 0.3:
                    continue
                sx, sy = cam.px(pp)
                rr = cam.scale(pp) * 0.018
                ctx.rectangle(sx - rr, sy - rr * 0.6, rr * 2, rr * 1.2)
                ctx.set_source_rgba(*WOOD, 1 - u)
                ctx.fill()
    name_tags(ctx, cam, t, Jd, Je, Jf)
    # vinheta
    vg = cairo.RadialGradient(W / 2, H * 0.46, H * 0.30, W / 2, H * 0.46, H * 0.78)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(1, 0, 0, 0, 0.34)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(vg)
    ctx.fill()
    surf.flush()
    return surf


# ---------------------------------------------------------------- setup
def setup():
    global SCENE, PLANKS
    build_ego()
    PLANKS = build_planks()
    build_cameras()
    SCENE = Scene()


# ---------------------------------------------------------------- som
def build_sfx(path):
    from lib import sfx
    SR = sfx.SR
    m = sfx.Mix(DUR)
    rng = np.random.default_rng(29)
    n = int(DUR * SR)
    tt = np.arange(n) / SR
    # vento do abismo: um só som contínuo e baixo
    wind = sfx._band(rng.standard_normal(n).astype(np.float32), 120, 900, 2)
    lvl = 0.6 + 0.25 * np.sin(2 * np.pi * 0.13 * tt) + 0.15 * np.sin(2 * np.pi * 0.31 * tt + 1)
    lvl *= 1 - 0.55 * np.clip((tt - 13.38) / 0.06, 0, 1) * np.clip((14.45 - tt) / 0.06, 0, 1)
    wind = wind * lvl
    wind /= np.abs(wind).max() + 1e-6
    m.add(wind.astype(np.float32), 0.0, gain_db=-25)

    def creak(dur=0.7, f0=170, f1=230, seed=0):
        k = int(dur * SR)
        t = np.arange(k) / SR
        r = np.random.default_rng(seed)
        f = f0 + (f1 - f0) * (t / dur) + 12 * np.sin(2 * np.pi * 3.1 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        sig = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.3
        pulses = (np.sin(2 * np.pi * (45 + 10 * r.random()) * t) > 0.2).astype(np.float32)
        sig = sig * (0.4 + 0.6 * pulses)
        sig = sfx._band(sig.astype(np.float32), 200, 2400, 2)
        env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
        return (sig * env / (np.abs(sig).max() + 1e-6)).astype(np.float32)

    def crack(dur=0.25, seed=0, bright=1.0):
        k = int(dur * SR)
        r = np.random.default_rng(seed)
        out = np.zeros(k, np.float32)
        for _ in range(int(5 + 6 * bright)):
            i = int(r.uniform(0, 0.08) * SR)
            L = int(r.uniform(0.004, 0.02) * SR)
            if i + L < k:
                out[i:i + L] += r.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (L / 4))
        out = sfx._band(out, 900, 7000, 2) + 0.5 * sfx._band(out, 150, 900, 2)
        out += 0.4 * sfx._sweep(k, 160, 70, 8) * sfx._env(k, 0.001, 0.05)
        return out / (np.abs(out).max() + 1e-6)

    for tc, sd in ((0.05, 1), (2.6, 2), (5.3, 3), (9.6, 4), (12.2, 5)):
        m.add(creak(0.8, 160 + 20 * sd, 210 + 15 * sd, seed=sd), tc, gain_db=-29, pan=-0.2)
    # gancho: estalo + tábua a cair (um só sopro a afastar-se)
    m.add(crack(0.3, seed=11), T_HOOK - 0.02, gain_db=-17)
    k = int(1.6 * SR)
    wh = sfx._band(rng.standard_normal(k).astype(np.float32), 300, 1800, 2) * sfx._env(k, 0.15, 0.45)
    m.add(wh / (np.abs(wh).max() + 1e-6), T_HOOK + 0.05, gain_db=-30)
    # teste do DISCIPLINE: tábua a estalar (baixo)
    m.add(crack(0.2, seed=12, bright=0.5), B(-13) - 0.08, gain_db=-24)
    # tábuas a cair atrás dele: um só ruído contínuo (madeira a soltar-se ao longe)
    t0, t1 = T_WAVE - 0.05, 15.6
    k = int((t1 - t0) * SR)
    rr = np.random.default_rng(5)
    rat = np.zeros(k, np.float32)
    for p in PLANKS:
        if p.t_fall and t0 <= p.t_fall < t1 and p.i not in (ROT_PL, HOOK_PL):
            i = int((p.t_fall - t0) * SR)
            L = int(0.05 * SR)
            if i + L < k:
                rat[i:i + L] += rr.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (L / 5)) * 0.6
    rat = sfx._band(rat, 500, 4000, 2) + sfx._band(rr.standard_normal(k).astype(np.float32) * 0.08, 200, 900, 2)
    tk = np.arange(k) / SR
    rat *= np.clip(tk / 0.5, 0, 1) * np.clip((t1 - t0 - tk) / 0.8, 0, 1)
    rat *= 1 - 0.7 * ((tk + t0 > 13.38) & (tk + t0 < 14.45))
    m.add(rat / (np.abs(rat).max() + 1e-6), t0, gain_db=-27, pan=-0.3)
    # EGO: aterra (estalo) e a tábua parte (o único estalo forte, na pausa)
    m.add(sfx.thud(0.3, 110, seed=3), T_EGO_LAND, gain_db=-19)
    m.add(crack(0.2, seed=13, bright=0.7), T_EGO_LAND + 0.01, gain_db=-20)
    m.add(crack(0.45, seed=14, bright=1.6), T_SNAP, gain_db=-11)
    m.add(sfx.thud(0.5, 75, seed=4), T_SNAP + 0.02, gain_db=-17)
    # drop: acorde quente quando ele chega à luz
    n2 = int(2.6 * SR)
    t2 = np.arange(n2) / SR
    tone = (np.sin(2 * np.pi * 196 * t2) + 0.6 * np.sin(2 * np.pi * 293.7 * t2) + 0.4 * np.sin(2 * np.pi * 392 * t2))
    tone *= np.clip(t2 / 0.12, 0, 1) * np.exp(-t2 / 1.2)
    m.add(tone.astype(np.float32) / 2, DROP, gain_db=-27)
    # EGO escorrega e cai (sopro a afastar-se)
    k = int(1.8 * SR)
    wh = sfx._band(rng.standard_normal(k).astype(np.float32), 250, 1500, 2) * sfx._env(k, 0.08, 0.55)
    m.add(wh / (np.abs(wh).max() + 1e-6), T_SLIP, gain_db=-28)
    # cordas a partir (estalo seco + corda a vibrar) e a baterem na parede
    k = int(1.2 * SR)
    t3 = np.arange(k) / SR
    tw = np.sin(2 * np.pi * 95 * t3 + 2 * np.sin(2 * np.pi * 6 * t3)) * np.exp(-t3 / 0.35)
    m.add(crack(0.3, seed=15, bright=1.0), T_ROPE, gain_db=-17)
    m.add(tw.astype(np.float32), T_ROPE + 0.01, gain_db=-24)
    m.add(sfx.thud(0.6, 70, seed=6), T_ROPE + 0.95, gain_db=-21)
    sfx.write_wav(path, m.render(peak_db=-3.0))


# ---------------------------------------------------------------- saída
def keys_sheet(ts, path):
    from PIL import Image
    ims = []
    for t in ts:
        p = os.path.join(TMP, f"key_{t:.2f}.png")
        render_frame(t).write_to_png(p)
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
    b = DUR if b is None else b
    prev = None
    worst = []
    for f in range(int(a * FPS), int(b * FPS)):
        t = f / FPS
        Jd, Je, Jf = figures(t)
        cur = dict(disc=Jd, ego=Je, fear=Jf)
        if prev is not None:
            for who in cur:
                if who == "ego" and t > T_SLIP:
                    continue
                for k in ("pel", "head", "handL", "handR", "elbL", "elbR", "kneeL", "kneeR", "ankL", "ankR"):
                    worst.append((float(np.linalg.norm(cur[who][k] - prev[who][k])), t, who + ":" + k))
        prev = cur
    worst.sort(reverse=True)
    print("maiores saltos (m/frame):")
    seen = set()
    for d, t, k in worst:
        if (round(t, 1), k) in seen:
            continue
        seen.add((round(t, 1), k))
        print(f"  {d:.3f}  t={t:6.2f}  {k}")
        if len(seen) > 30:
            break
    # pés fora das tábuas (DISCIPLINE)
    bad = []
    for f in range(int(a * FPS), int(b * FPS)):
        t = f / FPS
        xr, xl, xp, lr, ll, _ = disc_feet(t)
        for x, lf in ((xr, lr), (xl, ll)):
            if lf > 0.005 or x >= LB:
                continue
            i = int(x // P)
            p = PLANKS[min(max(i, 0), NPL - 1)]
            if p.t_fall is not None and p.t_fall <= t:
                bad.append((t, x, i))
    print("pés do DISCIPLINE em tábuas que já caíram:", bad[:10])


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
    if "--sfx" in args:
        wav = os.path.join(TMP, "sfx.wav")
        build_sfx(wav)
        print(wav)
        return
    procs = 4
    chunks = [(k * NF // procs, (k + 1) * NF // procs) for k in range(procs)]
    with Pool(procs) as p:
        p.map(_render_range, chunks)
    wav = os.path.join(TMP, "sfx.wav")
    build_sfx(wav)
    ver = os.environ.get("PO_VER", "v1")
    print(encode(f"029_ponte_{ver}.mp4", audio=wav))
    print(encode(f"029_ponte_{ver}_mudo.mp4"))
    print(encode(f"029_ponte_{ver}_preview_musica.mp4", audio=wav, music=True))


if __name__ == "__main__":
    main()
