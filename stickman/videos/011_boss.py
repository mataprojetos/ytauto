"""#011 "WHO DEFEATS THE FINAL BOSS?" — estilo das 4 FAIXAS (como o #004 run), cada personagem contra o
seu próprio FAILURE (monstro néon de `lib/boss.py`, pequeno: ~1,5x a altura do boneco).

Faixas (de cima para baixo): EGO (azul elétrico), OBSESSION (dourado-laranja), DISCIPLINE (dourado calmo),
MOTIVATION (azul). Cidade + candeeiros + pista; nome no canto e barra de vida "FAILURE ███ 100%" por baixo
do chão de cada faixa. Margens laterais de segurança (o YouTube corta as laterais em alguns ecrãs):
nada importante fora de x 60..880.

História: Motivation carrega e é varrida para fora (1–9 s); Ego exibe-se e é esmagado (9–13 s); Obsession
bate sem parar, tira muito dano e cai de joelhos (13–16,8 s). DROP 17,00 s (Stakillaz a começar aos 3,97 s):
Discipline (sempre à espera, a observar) bloqueia o golpe e bate sempre no mesmo ponto, um golpe por batida;
Obsession levanta-se e bate em contratempo; Ego levanta-se depois. Golpe final em DUPLA (Discipline +
Obsession) em câmara lenta -> 0 % -> os dois monstros explodem em luz. Na faixa da Obsession surge um
monstro maior "MORE": "FINALLY." e ela carrega sozinha. Título troca para "WHAT'S YOUR FINAL BOSS?" e
corte seco a meio do salto dela.

    python3 stickman/videos/011_boss.py               # render (4 processos) + pré-visualização com música
    python3 stickman/videos/011_boss.py --sheet       # folha de controlo
    python3 stickman/videos/011_boss.py --check 3,17  # frames soltos -> out/_check.png
"""
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib import boss as B          # noqa: E402
from lib import fx, neon, ring     # noqa: E402
from lib import stick as S         # noqa: E402
from lib.beats import BeatSync     # noqa: E402
from lib.core import FPS, H, W, clamp, draw_text, ensure_font, lerp, ramp, smooth, text_width  # noqa: E402
from lib.ui import GOLD, RED, draw_thoughts, make_title  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
OUT = os.path.join(ROOT, "out")
NAME = "boss_v2"
DUR = 30.0
DROP = 17.0
HANDLE = "@ThePsychArena"

S.set_scale(1.25)
K = S.K

# ---------- layout (4 faixas) ----------
LANE_TOP = 400
LANE_BOTTOM = 1590
LH = (LANE_BOTTOM - LANE_TOP) / 4
GY = 0.80 * LH
SAFE_L = 70                       # margem lateral de segurança
BAR_R = 880                       # limite direito do texto (fora da coluna dos botões e do corte lateral)

NAMES = ["EGO", "OBSESSION", "DISCIPLINE", "MOTIVATION"]
COL = {"EGO": (0.12, 0.92, 1.0), "OBSESSION": (1.0, 0.55, 0.06),
       "DISCIPLINE": (1.0, 0.86, 0.50), "MOTIVATION": (0.25, 0.50, 1.0)}
BOSS = (0.66, 0.30, 1.0)
EYE = (1.0, 0.35, 0.6)
BOSS2 = (1.0, 0.18, 0.42)
EYE2 = (1.0, 0.8, 0.3)
LIGHT = (1.0, 0.92, 0.74)

BX, BS = 735.0, 0.20              # monstro: x e escala dentro da faixa
B2X, B2S = 790.0, 0.27            # segundo monstro (maior)

SYNC = BeatSync.from_audio(MUSIC, drop_at=DROP, duration=DUR + 1, music_drop=20.97)
PER = 60.0 / SYNC.bpm
BEATS = [float(b) for b in SYNC.beats]


def beats_in(a, b):
    return [x for x in BEATS if a <= x < b]


def L(dx, dy, x=BX, s=BS):
    """Ponto do ecrã (coords da faixa) a partir de um deslocamento no tamanho original do monstro."""
    return (x + dx * s, GY + dy * s)


# ---------- coreografia ----------
T_SWAT = 5.44
T_SMASH_E = 12.5
T_SMASH_O = DROP                 # o punho cai junto à Obsession (ela esquiva-se no drop)
T_BLOCK = DROP
T_LEAP = 23.95
T_FINAL = [b for b in BEATS if b > 24.7][0]
T_BOOM = [b for b in BEATS if b > T_FINAL + 0.3][0]
T_B2 = 26.0
T_CHARGE = 27.45
T_JUMP = 29.35
T_TITLE2 = 28.0

M_HITS = [2.3, 2.9, 3.5]
E_HITS = [9.85, 10.3, 10.75, 11.2]
O_FAST = [13.45 + i / 12 for i in range(20)]
O_SLOW = [15.25, 15.48, 15.72]
D_HITS = beats_in(17.4, 23.9)
O_HITS2 = [b + PER / 2 for b in beats_in(17.9, 23.5)]
E_HITS2 = beats_in(22.5, 24.0)

# geometria de referência (monstro de pé)
G0 = B.geometry(GY, x=BX, scale=BS)
CHEST = G0["CR"]
SHIN = ((G0["kF"][0] + G0["fF"][0]) / 2 - 6 * BS / 0.2, (G0["kF"][1] + G0["fF"][1]) / 2)
HX = SHIN[0] - 44 * K / 1.25      # onde o boneco fica a bater
X0 = 250.0                        # posição de espera


def _hp_list():
    hp = {n: [] for n in NAMES}
    hp["MOTIVATION"] = [(t, 100 - (i + 1)) for i, t in enumerate(M_HITS)]
    hp["EGO"] = [(t, v) for t, v in zip(E_HITS, (95, 90, 85, 80))]
    hp["EGO"] += [(t, 80 - 6 * (i + 1)) for i, t in enumerate(E_HITS2)]
    hp["OBSESSION"] = [(t, 100 - (i + 1) * 48 / len(O_FAST)) for i, t in enumerate(O_FAST)]
    hp["OBSESSION"] += [(t, v) for t, v in zip(O_SLOW, (50, 47, 45))]
    hp["OBSESSION"] += [(t, 45 - 39 * (i + 1) / len(O_HITS2)) for i, t in enumerate(O_HITS2)]
    hp["OBSESSION"].append((T_FINAL, 0))
    hp["DISCIPLINE"] = [(t, 100 - 94 * (i + 1) / len(D_HITS)) for i, t in enumerate(D_HITS)]
    hp["DISCIPLINE"].append((T_FINAL, 0))
    return hp


HP = _hp_list()


def hp_at(name, t):
    if t < 1.0:
        return 100 * smooth(clamp((t - 0.15) / 0.85))
    v = 100.0
    for tt, vv in HP[name]:
        if tt <= t:
            v = vv
    return v


def hits_of(name):
    """(t, ponto, força) dos golpes no monstro da faixa."""
    if name == "MOTIVATION":
        return [(t, SHIN, 0.4) for t in M_HITS]
    if name == "EGO":
        return [(t, (SHIN[0], SHIN[1] - 8), 0.7) for t in E_HITS] + [(t, CHEST, 0.6) for t in E_HITS2]
    if name == "OBSESSION":
        return ([(t, (SHIN[0], SHIN[1] - (i * 13 % 22)), 0.4) for i, t in enumerate(O_FAST + O_SLOW)] +
                [(t, CHEST, 0.8) for t in O_HITS2] + [(T_FINAL, CHEST, 3.0)])
    return [(t, CHEST, 0.9) for t in D_HITS] + [(T_FINAL, CHEST, 3.0)]


HITS = {n: hits_of(n) for n in NAMES}


# ---------- monstros ----------
def _idle_hand(t, ph=0.0):
    return L(-290 + 14 * math.sin(t * 1.7 + ph), -350 + 12 * math.sin(t * 2.4 + ph))


def _path(t, keys):
    """keys: [(t, ponto)] -> ponto interpolado (suave)."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t0 <= t < t1:
            u = smooth((t - t0) / (t1 - t0))
            return (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u))
    return keys[-1][1]


def boss_params(name, t):
    ph = NAMES.index(name) * 1.3
    rise = 1.0
    if t < 1.0:
        u = clamp((t + 0.25 - 0.06 * NAMES.index(name)) / 1.0)
        rise = 1 - (1 - u) ** 3 * (1 - 2.2 * u * (1 - u))
    hand = _idle_hand(t, ph)
    back = None
    if 0.45 < t < 1.6:                                      # rugido
        k = ramp(t, 0.45, 0.75) * (1 - ramp(t, 1.15, 1.6))
        top = L(60, -980)
        hand = (lerp(hand[0], top[0], k), lerp(hand[1], top[1], k))
        bt = L(380, -900)
        back = (lerp(L(260, -150)[0], bt[0], k), lerp(L(260, -150)[1], bt[1], k))
    if name == "MOTIVATION" and 4.6 < t < 6.4:
        if t < 5.3:
            hand = _path(t, [(4.6, hand), (5.3, L(140, -300))])
        elif t < 5.58:
            k = (t - 5.3) / 0.28
            a, b = L(140, -300), L(-820, -160)
            hand = (lerp(a[0], b[0], k), lerp(a[1], b[1], k) - 18 * math.sin(math.pi * k))
        else:
            hand = _path(t, [(5.58, L(-820, -160)), (6.4, _idle_hand(t, ph))])
    if name == "EGO" and 11.9 < t < 13.7:
        top, low = L(60, -990), L(-560, -70)
        if t < 12.35:
            hand = _path(t, [(11.9, _idle_hand(11.9, ph)), (12.35, top)])
        elif t < T_SMASH_E:
            k = ((t - 12.35) / (T_SMASH_E - 12.35)) ** 2
            hand = (lerp(top[0], low[0], k), lerp(top[1], low[1], k))
        elif t < 12.95:
            hand = low
        else:
            hand = _path(t, [(12.95, low), (13.7, _idle_hand(13.7, ph))])
    if name in ("OBSESSION", "DISCIPLINE") and 15.85 < t < DROP + 0.8:
        top = L(60, -990)
        low = L(-560, -70) if name == "OBSESSION" else L(-520, -330)   # na DISCIPLINE pára no bloqueio
        if t < 16.75:
            hand = _path(t, [(15.85, _idle_hand(15.85, ph)), (16.75, top)])
            hand = (hand[0], hand[1] + 1.2 * math.sin(t * 40) * smooth((t - 15.85) / 0.9))
        elif t < DROP:
            k = ((t - 16.75) / (DROP - 16.75)) ** 2
            hand = (lerp(top[0], low[0], k), lerp(top[1], low[1], k))
        else:                                               # ricochete / volta
            hand = _path(t, [(DROP, low), (DROP + 0.25, L(120, -780)), (DROP + 0.8, L(150, -560))])
    if name in ("OBSESSION", "DISCIPLINE") and t >= DROP + 0.8:
        hand = L(150 + 15 * math.sin(t * 2 + ph), -560 + 10 * math.sin(t * 3))    # atordoado, braço atrás
    rear = 0.0
    if name in ("OBSESSION", "DISCIPLINE") and t >= T_FINAL:
        rear = 0.9 * smooth((t - T_FINAL) / 0.35)
        hand = _path(t, [(T_FINAL, hand), (T_FINAL + 0.4, L(-120, -1000))])
        back = L(380, -950)
    fl = 0.0
    for th, _, s in HITS[name]:
        if 0 <= t - th < 0.5:
            fl += s * math.exp(-(t - th) / 0.1)
    if name == "DISCIPLINE" and 0 <= t - T_BLOCK < 0.6:
        fl += 2.0 * math.exp(-(t - T_BLOCK) / 0.15)
    return dict(rise=rise, crouch=0.0, rear=rear, hand=hand, back_hand=back, flinch=min(fl, 3.0),
                breath=math.sin(t * 2.4 + ph), x=BX, scale=BS)


def crack_level(name, t):
    if name == "DISCIPLINE":
        n = sum(1 for b in D_HITS if b <= t)
        return clamp(n / len(D_HITS)) * 0.9 + (0.1 if t >= T_FINAL else 0)
    if name == "OBSESSION":
        n = sum(1 for b in O_HITS2 if b <= t)
        return clamp(n / len(O_HITS2)) * 0.75 + (0.1 if t >= T_FINAL else 0) if t >= DROP else 0.0
    if name == "EGO":
        return 0.25 * clamp(sum(1 for b in E_HITS2 if b <= t) / max(1, len(E_HITS2)))
    return 0.0


def boss2_params(t):
    u = clamp((t - T_B2) / 1.1)
    rise = 1 - (1 - u) ** 3 if t >= T_B2 else 0.0
    br = math.sin(t * 2.0)
    return dict(rise=rise, crouch=0.0, breath=br, x=B2X, scale=B2S, flinch=0.0,
                hand=L(-300 + 20 * math.sin(t * 1.3), -380 + 12 * br, B2X, B2S))


# ---------- bonecos ----------
def rot_pose(p, c, a):
    ca, sa = math.cos(a), math.sin(a)
    return {k: (c[0] + (v[0] - c[0]) * ca - (v[1] - c[1]) * sa, c[1] + (v[0] - c[0]) * sa + (v[1] - c[1]) * ca)
            for k, v in p.items()}


def guard_pose(x, t, tense=0.0):
    p = S.stand_pose(lambda _: GY, x)
    b = 1.5 * K * math.sin(t * 3.1 + x)
    n = p["neck"]
    for s, dx, dy in (("L", 16, 10), ("R", 24, 2)):
        e, h = S.ik2(n, (n[0] + dx * K, n[1] + (dy + b - 4 * tense) * K), S.UPPER, S.FORE, bend=1)
        p["elb" + s], p["hand" + s] = e, h
    return p


def strike_pose(x, lift, target, e, side="R", lean=18, both=False, tuck=0.6):
    hip = (x, GY - 44 * K - lift)
    neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
    head = S.v_add(neck, S.v_mul(S.dirv(lean - 8), S.HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    air = clamp(lift / 30)
    for s, fx_ in (("L", -14), ("R", 12)):
        foot = (x + fx_ * K + 10 * K * air * tuck, GY - lift - 18 * K * air * tuck)
        kn, ft = S.ik2(hip, foot, S.THIGH, S.SHIN, bend=-1)
        p["knee" + s], p["foot" + s] = kn, ft
    pulled = (neck[0] + 8 * K, neck[1] + 12 * K)
    for s in ("L", "R"):
        if s == side or both:
            hnd = (lerp(pulled[0], target[0], e), lerp(pulled[1], target[1], e))
        else:
            hnd = (neck[0] + 4 * K, neck[1] + 16 * K)
        el, hd = S.ik2(neck, hnd, S.UPPER, S.FORE, bend=1)
        p["elb" + s], p["hand" + s] = el, hd
    return p


def block_pose(x, squat):
    hip = (x, GY - (44 - 12 * squat) * K)
    neck = (x + 4 * K, hip[1] - S.TORSO)
    head = (x + 7 * K, neck[1] - S.HEAD_R - 3 * K)
    p = {"hip": hip, "neck": neck, "head": head}
    for s, ft in (("L", (x - 24 * K, GY)), ("R", (x + 22 * K, GY))):
        p["knee" + s], p["foot" + s] = neon._outer_joint(hip, ft, S.THIGH, S.SHIN, x)
    for s, hd in (("L", (x + 14 * K, neck[1] - 34 * K)), ("R", (x - 2 * K, neck[1] - 36 * K))):
        p["elb" + s], p["hand" + s] = neon._outer_joint(neck, hd, S.UPPER, S.FORE, x)
    return p


def hop(t, beat_list, height, ground=0.36):
    if not beat_list:
        return 0.0, 0.0
    b = min(beat_list, key=lambda x: abs(x - t))
    d = t - b
    u = d / (PER * (1 - ground) / 2)
    lift = height * max(0.0, 1 - u * u)
    e = math.exp(-abs(d) / 0.06) if d >= 0 else max(math.exp(d / 0.06), clamp(1 + d / 0.12))
    return lift, e


def punch(x, t, t_first, period, target, lean=20, jump=0.0):
    ph = (t - t_first) / period + 0.5
    return S.punch_pose(GY - jump, x, ph, target, lean=lean)


def pose_of(name, t):
    """(pose ou None, alpha, glow, 'frozen')."""
    if name == "MOTIVATION":
        if t < 1.0:
            return guard_pose(X0, t), 1, 0.9, False
        if t < 1.9:
            x = lerp(X0, HX, smooth((t - 1.0) / 0.9))
            return S.run_pose(GY, x, t * 2 * math.pi * 2.6, lean=16), 1, 0.9, False
        if t < 3.7:
            return punch(HX, t, M_HITS[0], 1.2, SHIN, lean=16), 1, 0.9, False
        if t < T_SWAT:
            q = S.hands_on_knees_pose(GY, HX, t, breath=1.4)
            return S.blend(punch(HX, 3.7, M_HITS[0], 1.2, SHIN), q, smooth((t - 3.7) / 0.4)), 1, 0.7, False
        if t < 6.2:
            u = (t - T_SWAT) / (6.2 - T_SWAT)
            x = lerp(HX, SAFE_L + 20, u)
            y = GY - 120 * math.sin(math.pi * min(1, u * 1.05))
            q = S.offset(S.sit_pose(lambda _: GY, 0), x, y - GY)
            return rot_pose(q, (x, y - 20), -u * 2 * math.pi), 1, 0.8, False
        if t < 8.7:
            return S.sit_pose(lambda _: GY, SAFE_L + 20), 1, 0.6, True
        if t < 9.9:
            u = (t - 8.7) / 1.2
            x = lerp(SAFE_L + 20, -70, u)
            return S.mirror(S.walk_pose(GY, x, u * 9, slump=0.8), x), 1, 0.5, True
        if t < 25.6:
            return None, 0, 0, True
        if t < 26.7:
            x = lerp(-60, X0 + 40, (t - 25.6) / 1.1)
            return S.run_pose(GY, x, t * 2 * math.pi * 2.8, lean=16), 1, 0.9, False
        return S.hands_on_knees_pose(GY, X0 + 40, t, breath=1.2), 1, 0.85, False

    if name == "EGO":
        if t < 9.0:                                         # braços cruzados, peito para fora
            p = S.stand_pose(lambda _: GY, X0)
            n = p["neck"]
            for sd, dx in (("L", 14), ("R", 18)):
                e, h = S.ik2(n, (n[0] + dx * K, n[1] + 14 * K), S.UPPER, S.FORE, bend=1)
                p["elb" + sd], p["hand" + sd] = e, h
            return S.offset(p, 0, 0.8 * math.sin(t * 2)), 1, 0.9, False
        if t < 9.55:
            x = lerp(X0, HX, smooth((t - 9.0) / 0.55))
            return S.run_pose(GY, x, t * 2 * math.pi * 2.4, lean=2), 1, 0.9, False
        if t < 11.45:
            return punch(HX, t, E_HITS[0], 0.9, SHIN, lean=20), 1, 0.9, False
        if t < 12.25:                                       # vira-se para "a plateia"
            q = S.mirror(S.arms_up(S.stand_pose(lambda _: GY, HX), t, spread=1.2), HX)
            return S.blend(punch(HX, 11.45, E_HITS[0], 0.9, SHIN), q, smooth((t - 11.45) / 0.25)), 1, 1.0, False
        if t < T_SMASH_E:
            q = S.mirror(S.arms_up(S.stand_pose(lambda _: GY, HX), t, spread=1.2), HX)
            return S.blend(q, S.stand_pose(lambda _: GY, HX), smooth((t - 12.25) / 0.2)), 1, 1.0, False
        if t < 22.0:
            q = S.prone_pose(GY, HX - 20)
            sq = 1 - 0.25 * math.exp(-max(0, t - T_SMASH_E) / 0.15)
            return {k: (v[0], GY - (GY - v[1]) * sq) for k, v in q.items()}, 1, 0.55, True
        if t < 22.45:
            u = smooth((t - 22.0) / 0.45)
            return S.blend(S.prone_pose(GY, HX - 20), guard_pose(HX - 15, t), u), 1, 0.8, False
        if t < 24.1:
            lift, e = hop(t, E_HITS2, 45)
            return strike_pose(HX - 15, lift, CHEST, e, side="L", lean=20), 1, 0.9, False
        return guard_pose(HX - 15, t), 1, 0.85, False

    if name == "OBSESSION":
        if t < 13.0:
            return guard_pose(X0, t), 1, 0.9, False
        if t < 13.35:
            x = lerp(X0, HX, smooth((t - 13.0) / 0.35))
            return S.run_pose(GY, x, t * 2 * math.pi * 4, lean=26), 1, 1.0, False
        if t < 15.1:
            tg = (SHIN[0], SHIN[1] - 10 + 10 * math.sin(t * 13))
            return punch(HX, t, 13.45, 1 / 6, tg, lean=26), 1, 1.1, False
        if t < 15.8:
            a = 0.45 + 0.55 * (random.Random(int(t * FPS)).random() > 0.35)
            return punch(HX, t, 15.1, 0.45, (SHIN[0] + 6, SHIN[1] - 20), lean=34), a, 0.8, False
        if t < DROP:
            u = smooth((t - 15.8) / 0.4)
            a = 0.35 + 0.65 * (random.Random(int(t * FPS) + 3).random() > 0.4)
            p = S.blend(punch(HX, 15.8, 15.1, 0.45, (SHIN[0] + 6, SHIN[1] - 20), lean=34), S.kneel_pose(GY, HX), u)
            return p, a, 0.6, False
        if t < DROP + 0.4:                                  # esquiva-se no drop (rola para trás)
            u = (t - DROP) / 0.4
            x = lerp(HX, HX - 70, smooth(u))
            q = S.offset(S.kneel_pose(GY, 0), x, -40 * math.sin(math.pi * u))
            return rot_pose(q, (x, GY - 25), -2 * math.pi * smooth(u)), 1, 1.0, False
        if t < 17.75:
            return S.blend(S.kneel_pose(GY, HX - 70), guard_pose(HX - 30, t), smooth((t - DROP - 0.4) / 0.35)), 1, 1, False
        if t < T_LEAP:
            lift, e = hop(t, O_HITS2, 50)
            return strike_pose(HX - 30, lift, CHEST, e, side="R", lean=20), 1, 1.0, False
        if t < T_FINAL + 0.05:
            u = (t - T_LEAP) / (T_FINAL - T_LEAP)
            lift = 50 + 75 * math.sin(math.pi * 0.5 * smooth(u) ** 0.8) - 40 * smooth((u - 0.8) / 0.2)
            return strike_pose(HX - 30, max(0, lift), CHEST, smooth((u - 0.55) / 0.45), both=True,
                               lean=lerp(-10, 25, u), tuck=1.0), 1, 1.2, False
        if t < T_FINAL + 0.6:
            u = (t - T_FINAL - 0.05) / 0.55
            p = strike_pose(HX - 30, max(0.0, 85 * (1 - u)) * (1 - u), CHEST, 1 - u, lean=18)
            if u > 0.75:
                p = S.blend(p, S.hands_on_knees_pose(GY, HX - 25, t), smooth((u - 0.75) / 0.25))
            return p, 1, 1.0, False
        if t < 26.6:
            return S.hands_on_knees_pose(GY, HX - 25, t, breath=1.3), 1, 0.9, False
        if t < T_CHARGE:
            return S.blend(S.hands_on_knees_pose(GY, HX - 25, t), guard_pose(HX - 25, t, 1),
                           smooth((t - 26.6) / 0.35)), 1, 1.0, False
        if t < T_JUMP:
            u = (t - T_CHARGE) / (T_JUMP - T_CHARGE)
            x = lerp(HX - 25, B2X - 210, u ** 1.1)
            return S.run_pose(GY, x, t * 2 * math.pi * 3.4, lean=26), 1, 1.2, False
        u = (t - T_JUMP) / 0.9
        x = lerp(B2X - 210, B2X - 120, u)
        lift = 120 * math.sin(math.pi * min(1.0, u * 0.9))
        return strike_pose(x, lift, (x + 60, GY - 100 - lift), smooth(u * 2), lean=30, tuck=1.0), 1, 1.3, False

    # DISCIPLINE
    if t < 16.72:                                           # à espera, a observar (calma)
        p = S.offset(S.stand_pose(lambda _: GY, X0), 0, 0.6 * math.sin(t * 2.0))
        return p, 1, 0.75, False
    if t < T_BLOCK - 0.02:
        u = (t - 16.72) / (T_BLOCK - 0.02 - 16.72)
        return S.run_pose(GY, lerp(X0, HX, u ** 0.7), t * 2 * math.pi * 5, lean=30), 1, 1.0, False
    if t < T_BLOCK + 0.42:
        return block_pose(HX, math.exp(-(t - T_BLOCK) / 0.12)), 1, 1.2, False
    if t < D_HITS[0] - PER * 0.4:
        return S.blend(block_pose(HX, 0), guard_pose(HX - 15, t), smooth((t - T_BLOCK - 0.42) / 0.1)), 1, 1, False
    if t < T_LEAP:
        lift, e = hop(t, D_HITS, 50)
        return strike_pose(HX - 15, lift, CHEST, e, lean=18), 1, 1.0, False
    if t < T_FINAL + 0.05:
        u = (t - T_LEAP) / (T_FINAL - T_LEAP)
        lift = 50 + 75 * math.sin(math.pi * 0.5 * smooth(u) ** 0.8) - 40 * smooth((u - 0.8) / 0.2)
        return strike_pose(HX - 15, max(0, lift), CHEST, smooth((u - 0.55) / 0.45), both=True,
                           lean=lerp(-10, 25, u), tuck=1.0), 1, 1.2, False
    if t < T_FINAL + 0.6:
        u = (t - T_FINAL - 0.05) / 0.55
        p = strike_pose(HX - 10, max(0.0, 85 * (1 - u)) * (1 - u), CHEST, 1 - u, lean=18)
        if u > 0.75:
            p = S.blend(p, S.kneel_pose(GY, HX - 10), smooth((u - 0.75) / 0.25))
        return p, 1, 1.0, False
    p = S.blend(S.kneel_pose(GY, HX - 10), S.stand_pose(lambda _: GY, HX - 10), smooth((t - T_FINAL - 0.6) / 0.6))
    if t > T_FINAL + 1.6:
        p = S.arms_up(p, t, spread=0.9)
    return p, 1, 1.0, False


THOUGHTS = {
    "EGO": [(3.2, "TOO EASY."), (9.05, "WATCH THIS.", "R"), (11.5, "I DON'T NEED YOU.")],
    "OBSESSION": [(5.0, "MORE."), (13.4, "AGAIN. AGAIN.", "R"), (26.95, "FINALLY.", "R")],
    "DISCIPLINE": [(4.0, "WATCH."), (10.5, "LEARN."), (19.5, "SAME SPOT.")],
    "MOTIVATION": [(1.0, "LET'S GO!"), (6.5, "...NEXT TIME.")],
}

_HEADS = {}


def heads_of(name):
    """Posição da cabeça por frame (para os pensamentos). Sem pose: fica no último sítio."""
    if name not in _HEADS:
        out, last = [], (X0, GY - 120)
        for f in range(int(DUR * FPS) + 2):
            p = pose_of(name, f / FPS)[0]
            if p is not None:
                last = p["head"]
            out.append(last)
        _HEADS[name] = out
    return _HEADS[name]


# ---------- cenário (como o #004) ----------
SKY_TW = 1500
_SKY = {}


def skyline(seed, near):
    key = (seed, near)
    if key in _SKY:
        return _SKY[key]
    r = random.Random(seed)
    h = int(GY) + 2
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, SKY_TW, h)
    c = cairo.Context(surf)
    x = 0
    while x < SKY_TW:
        w = r.uniform(70, 150) if near else r.uniform(40, 110)
        bh = r.uniform(20, 0.30 * LH) if near else r.uniform(40, 0.50 * LH)
        if near and r.random() < 0.3:
            x += r.uniform(30, 90)
        c.set_source_rgba(*((0.095, 0.105, 0.14) if near else (0.05, 0.055, 0.08)), 1)
        c.rectangle(x, GY - bh, w - 4, bh)
        c.fill()
        for _ in range(int(w * bh / 900)):
            if r.random() < 0.5:
                c.set_source_rgba(0.9, 0.8, 0.55, r.uniform(0.10, 0.26) if near else r.uniform(0.06, 0.16))
                ww = 5 if near else 3
                c.rectangle(x + r.uniform(4, w - 10), GY - r.uniform(8, bh - 6), ww, ww + 1)
                c.fill()
        x += w
    _SKY[key] = surf
    return surf


def draw_scene(ctx, gctx, i, col, pulse, t, beat_i):
    lg = cairo.LinearGradient(0, 0, 0, GY)
    lg.add_color_stop_rgba(0, 0, 0, 0, 1)
    lg.add_color_stop_rgba(1, col[0] * 0.10, col[1] * 0.10, col[2] * 0.10, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, 0, W, GY)
    ctx.fill()
    bg = 14 * t                                             # cidade a deslizar devagar
    for layer, fac in ((skyline(70 + i, False), 0.5), (skyline(170 + i, True), 1.0)):
        ox = -((bg * fac + 300 * i) % SKY_TW)
        for k in range(2):
            ctx.set_source_surface(layer, ox + k * SKY_TW, 0)
            ctx.paint()
    sp = 330
    ox = -((bg * 1.6 + 90 * i) % sp)
    for k in range(-1, int(W / sp) + 2):
        x = ox + k * sp
        top = GY - 0.55 * LH
        on = 1.0 if (t < DROP or (beat_i + k) % 2 == 0) else 0.55
        lk = (0.6 + 0.8 * pulse) * on
        ctx.set_source_rgba(0.17, 0.17, 0.2, 1)
        ctx.set_line_width(3)
        ctx.move_to(x, GY)
        ctx.line_to(x, top)
        ctx.line_to(x + 18, top)
        ctx.stroke()
        rg = cairo.RadialGradient(x + 18, top + 4, 0, x + 18, top + 4, 70)
        rg.add_color_stop_rgba(0, 1.0, 0.9, 0.7, 0.16 * lk)
        rg.add_color_stop_rgba(1, 1.0, 0.9, 0.7, 0)
        ctx.set_source(rg)
        ctx.arc(x + 18, top + 4, 70, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(1.0, 0.88, 0.65, 0.55 * lk)
        gctx.arc(x + 18, top + 5, 5, 0, 2 * math.pi)
        gctx.fill()
        ctx.set_source_rgba(1.0, 0.95, 0.85, 0.9)
        ctx.arc(x + 18, top + 5, 2.6, 0, 2 * math.pi)
        ctx.fill()
    lg = cairo.LinearGradient(0, GY, 0, LH)
    lg.add_color_stop_rgba(0, 0.07, 0.07, 0.08, 1)
    lg.add_color_stop_rgba(1, 0.02, 0.02, 0.02, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, GY, W, LH - GY)
    ctx.fill()
    ox = -((bg * 2) % 80)
    ctx.set_source_rgba(0.85, 0.85, 0.85, 0.22)
    for k in range(-1, int(W / 80) + 2):
        ctx.rectangle(ox + k * 80, GY + 14, 30, 3)
    ctx.fill()
    ctx.set_source_rgba(0.85, 0.85, 0.88, 0.55 + 0.3 * pulse)
    ctx.set_line_width(2)
    ctx.move_to(0, GY)
    ctx.line_to(W, GY)
    ctx.stroke()
    gctx.set_source_rgba(*col, 0.25 + 0.45 * pulse)
    gctx.set_line_width(6)
    gctx.move_to(0, GY)
    gctx.line_to(W, GY)
    gctx.stroke()


def draw_label(ctx, name):
    x = SAFE_L
    ctx.move_to(x - 16, 25)
    ctx.line_to(x - 8, 30)
    ctx.line_to(x - 16, 35)
    ctx.close_path()
    ctx.set_source_rgba(*RED, 0.9)
    ctx.fill()
    draw_text(ctx, name, x + 2, 40, 25, (0, 0, 0, 0.7), 2.4)
    draw_text(ctx, name, x, 38, 25, (*RED, 1.0), 2.4)


def hp_bar(ctx, gctx, hp, t, pulse, label="FAILURE", col=BOSS, alpha=1.0, flash=0.0):
    """Barra de vida por baixo do chão (onde o #004 tinha as milhas), alinhada à direita em BAR_R."""
    if alpha <= 0:
        return
    y = LH - 16
    pct = f"{int(math.ceil(hp - 1e-6))}%"
    wp = text_width(ctx, pct, 34, 1.2)
    x1 = BAR_R - wp - 14
    x0 = x1 - 250
    wl = text_width(ctx, label, 22, 1.8)
    lx = x0 - 14 - wl
    c = col if hp >= 20 or label != "FAILURE" else (1.0, 0.3, 0.55)
    blink = 0.55 + 0.45 * math.cos(t * 18) if (hp < 20 and hp > 0 and label == "FAILURE") else 1.0
    draw_text(ctx, label, lx + 2, y + 2, 22, (0, 0, 0, 0.7 * alpha), 1.8)
    draw_text(ctx, label, lx, y, 22, (*c, alpha), 1.8)
    n, gap, bh = 10, 3, 18
    sw = (x1 - x0 - gap * (n - 1)) / n
    by = y - bh + 1
    for k in range(n):
        sx = x0 + k * (sw + gap)
        f = clamp(hp / 100 * n - k)
        ctx.set_source_rgba(*c, 0.13 * alpha)
        ctx.rectangle(sx, by, sw, bh)
        ctx.fill()
        if f > 0:
            lite = tuple(v + (1 - v) * (0.25 + 0.3 * pulse + 0.5 * flash) for v in c)
            ctx.set_source_rgba(*lite, alpha * blink)
            ctx.rectangle(sx, by, sw * f, bh)
            ctx.fill()
            gctx.set_source_rgba(*c, (0.45 + 0.45 * pulse) * alpha * blink)
            gctx.rectangle(sx - 2, by - 2, sw * f + 4, bh + 4)
            gctx.fill()
    draw_text(ctx, pct, BAR_R - wp + 2, y + 3, 34, (0, 0, 0, 0.7 * alpha), 1.2)
    draw_text(gctx, pct, BAR_R - wp, y, 34, (*c, (0.6 + 0.3 * pulse) * alpha), 1.2)
    draw_text(ctx, pct, BAR_R - wp, y, 34, (*(c if hp > 0 else (1, 1, 1)), alpha), 1.2)


def dust(ctx, gctx, t, x0, x1, t0, seed, col, n=30, life=1.0, power=1.0):
    age = t - t0
    if not 0 <= age < life:
        return
    r = random.Random(seed)
    for _ in range(n):
        x = r.uniform(x0, x1)
        vx, vy = r.uniform(-120, 120) * power, -r.uniform(40, 220) * power
        lf = life * r.uniform(0.5, 1)
        if age > lf:
            continue
        dr = (1 - math.exp(-2.5 * age)) / 2.5
        px, py = x + vx * dr, GY + vy * dr + 120 * age * age
        if py > GY:
            continue
        a = (1 - age / lf) * 0.8
        s = r.uniform(1.5, 3.5)
        ctx.set_source_rgba(*col, a * 0.7)
        ctx.arc(px, py, s, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(*col, a)
        gctx.arc(px, py, s * 2.5, 0, 2 * math.pi)
        gctx.fill()


def embers(ctx, gctx, t, col, pulse, seed, k=1.0):
    r = random.Random(seed)
    for _ in range(14):
        x0 = r.uniform(0, W)
        sp = r.uniform(15, 45)
        y = GY - ((t * sp + r.uniform(0, 400)) % (GY + 10))
        x = x0 + 12 * math.sin(t * r.uniform(0.5, 1.4) + x0)
        a = (0.2 + 0.5 * pulse) * k * (1 - (GY - y) / (GY + 10))
        s = r.uniform(1.2, 2.4) * (1 + 0.5 * pulse)
        ctx.set_source_rgba(*col, a)
        ctx.arc(x, y, s, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(*col, a)
        gctx.arc(x, y, s * 3, 0, 2 * math.pi)
        gctx.fill()


def impacts(ctx, gctx, name, t, col):
    for th, pt, s in HITS[name]:
        age = t - th
        if 0 <= age < 0.45:
            ring.burst(ctx, gctx, pt[0], pt[1], age, int(th * 997) + len(name), [col, (1, 1, 1)],
                       n=int(6 + 10 * min(s, 1.5)), speed=(120, 330 * (0.6 + min(s, 1.5))), life=0.4, grav=300,
                       size=(1.2, 3))
            if age < 0.12:
                rad = 8 + 30 * min(s, 2) * (age / 0.12)
                for c, wd in ((gctx, 7), (ctx, 2.2)):
                    c.set_source_rgba(*col, 1 - age / 0.12)
                    c.set_line_width(wd)
                    c.arc(pt[0], pt[1], rad, 0, 2 * math.pi)
                    c.stroke()


# ---------- título ----------
_TITLES = {}


def titles():
    if not _TITLES:
        grey = (0.80, 0.80, 0.80)
        _TITLES["a"] = make_title([("WHO DEFEATS THE", grey, False)], LANE_TOP, size=78, base=150)
        _TITLES["b"] = make_title([("FINAL BOSS", GOLD, True), ("?", grey, False)], LANE_TOP, size=86, base=240)
        _TITLES["c"] = make_title([("WHAT'S YOUR", grey, False)], LANE_TOP, size=78, base=150)
        _TITLES["d"] = make_title([("FINAL BOSS", GOLD, True), ("?", grey, False)], LANE_TOP, size=92, base=244)
    return _TITLES


def marker(t):
    if t >= DROP:
        return "FINAL ROUND", DROP
    return "ROUND 1", 0.0


# ---------- frame ----------
_SURF = {}


def surfaces():
    if not _SURF:
        for k in ("s", "g", "f"):
            _SURF[k] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    return _SURF["s"], _SURF["g"], _SURF["f"]


def lane_shake(t, name, active, rnd):
    k = 0.0
    if 0 <= t < 0.9:
        k += 6 * (1 - t / 0.9)
    ev = {"MOTIVATION": [(T_SWAT, 5)], "EGO": [(T_SMASH_E, 10)], "OBSESSION": [(T_SMASH_O, 9), (T_FINAL, 9), (T_BOOM, 12), (T_B2, 4)],
          "DISCIPLINE": [(T_BLOCK, 12), (T_FINAL, 9), (T_BOOM, 12)]}[name]
    for tt, s in ev:
        if 0 <= t - tt < 0.5:
            k += s * math.exp(-(t - tt) / 0.12)
    if name == "OBSESSION" and T_B2 <= t < T_B2 + 1.1:
        k += 3
    if t >= DROP and active:
        k += 2.2 * SYNC.pulse(t)
    return (rnd.uniform(-k, k), rnd.uniform(-k * 0.7, k * 0.7)) if k else (0.0, 0.0)


def render(t, fi=0):
    surf, gsurf, final = surfaces()
    ctx, gctx = cairo.Context(surf), cairo.Context(gsurf)
    gctx.set_operator(cairo.OPERATOR_CLEAR)
    gctx.paint()
    gctx.set_operator(cairo.OPERATOR_OVER)
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    tense = ramp(t, 15.9, 16.3) * (1 - ramp(t, DROP - 0.03, DROP))
    pulse = SYNC.pulse(t) * (1 - 0.85 * tense) * (0.55 if t < DROP else 1.0)
    bi = SYNC.beat_index(t)
    rnd = random.Random(fi * 13 + 1)

    # título (troca para a frase final aos 28 s)
    T = titles()
    sw = ramp(t, T_TITLE2, T_TITLE2 + 0.2)
    if sw < 1:
        for k in ("a", "b"):
            ctx.set_source_surface(T[k], 0, 0)
            ctx.paint_with_alpha(1 - sw)
    if sw > 0:
        for k, t0 in (("c", T_TITLE2), ("d", T_TITLE2 + 0.4)):
            a = clamp((t - t0) / 0.15)
            if a <= 0:
                continue
            pop = 1 + 0.08 * (1 - ramp(t, t0, t0 + 0.35)) + 0.03 * (t - T_TITLE2) / 2
            ctx.save()
            ctx.translate(W / 2, 200)
            ctx.scale(pop, pop)
            ctx.translate(-W / 2, -200)
            ctx.set_source_surface(T[k], 0, 0)
            ctx.paint_with_alpha(a)
            ctx.restore()
    # marcador ROUND 1 / FINAL ROUND
    lab, t_st = marker(t)
    if t < T_TITLE2:
        age = t - t_st
        big = t >= DROP
        pop = 1 + (0.35 if big else 0.2) * math.exp(-age / 0.1)
        size = 46 * pop
        col = GOLD if big else (0.97, 0.97, 0.97)
        jit = (lambda i: (rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4))) if tense > 0 else None
        draw_text(gctx, lab, W / 2, 330 + size * 0.35, size, (*(GOLD if big else (0.75, 0.85, 1.0)), 0.5 + 0.5 * pulse), 4, "center")
        draw_text(ctx, lab, W / 2 + 3, 334 + size * 0.35, size, (0, 0, 0, 0.6), 4, "center")
        draw_text(ctx, lab, W / 2, 330 + size * 0.35, size, (*col, 1), 4, "center", jitter=jit)
    draw_text(ctx, HANDLE, SAFE_L, 386, 20, (0.88, 0.88, 0.9, 0.55), 1.5)

    for i, name in enumerate(NAMES):
        col = COL[name]
        top = LANE_TOP + i * LH
        p, pa, pg, frozen = pose_of(name, t)
        active = not frozen and p is not None
        lp = pulse if (t < DROP or active) else 0.25 * pulse
        for c in (ctx, gctx):
            c.save()
            c.translate(0, top)
            c.rectangle(0, 0, W, LH)
            c.clip()
        sh = lane_shake(t, name, active, rnd)
        lz = 1 + (0.025 if t < DROP else 0.05) * lp
        for c in (ctx, gctx):
            c.save()
            c.translate(*sh)
            c.translate(W * 0.5, LH * 0.6)
            c.scale(lz, lz)
            c.translate(-W * 0.5, -LH * 0.6)
        draw_scene(ctx, gctx, i, col, lp, t, bi)
        embers(ctx, gctx, t, col, lp, 40 + i, k=0.2 if tense > 0 else 1.0)

        # monstro(s)
        light = 0.0
        if name == "OBSESSION" and t >= T_B2:
            g2 = B.geometry(GY, **boss2_params(t))
            e2 = 0.0 if t < T_B2 + 0.8 else 1.5 * math.exp(-(t - T_B2 - 0.8) / 0.25) + 0.9 + 0.3 * lp
            B.draw(ctx, gctx, g2, BOSS2, glow=0.7 + 0.6 * lp, eyes=e2, eye_col=EYE2, seed=3)
            dust(ctx, gctx, t, B2X - 120, B2X + 150, T_B2, 6 + i, BOSS2, n=40, life=1.2)
        exploded = name in ("OBSESSION", "DISCIPLINE") and t >= T_BOOM
        if not exploded:
            bp = boss_params(name, t)
            g = B.geometry(GY, **bp)
            eyes = 0.0 if t < 0.5 else 1.6 * math.exp(-(t - 0.5) / 0.25) + 0.9 + 0.35 * lp
            if tense > 0:
                eyes = 1.4
            spread = smooth((t - T_FINAL) / (T_BOOM - T_FINAL)) if (name in ("OBSESSION", "DISCIPLINE") and t >= T_FINAL) else 0
            B.draw(ctx, gctx, g, BOSS, glow=(0.75 + 0.6 * lp) * (1 + 0.6 * spread), eyes=eyes, eye_col=EYE,
                   crack=crack_level(name, t), crack_col=COL["DISCIPLINE"] if name != "OBSESSION" else COL["OBSESSION"],
                   spread=spread, crack_top=True, seed=7 + i)
        else:
            gb = B.geometry(GY, **boss_params(name, T_BOOM - 0.01))
            B.fragments(ctx, gctx, gb, t - T_BOOM, 11 + i, [BOSS, LIGHT, col, (0.8, 0.6, 1.0)], n=90, life=1.4)
            light = smooth((t - T_BOOM) / 0.5)
            if name == "OBSESSION":
                light *= 1 - 0.85 * smooth((t - T_B2) / 0.8)
            if light > 0.01:
                cx, cy = CHEST[0] + 20, GY - 90
                rad = 80 + 900 * light
                rg = cairo.RadialGradient(cx, cy, 0, cx, cy, rad)
                rg.add_color_stop_rgba(0, *LIGHT, 0.9 * light)
                rg.add_color_stop_rgba(0.35, *col, 0.45 * light)
                rg.add_color_stop_rgba(1, *col, 0)
                ctx.set_source(rg)
                ctx.paint()
                neon.god_rays(ctx, gctx, cx, cy, 0.7 * light, t, col=LIGHT, n=16, length=900, seed=4 + i)
        if 0 <= t < 0.7:                                    # racha no chão de onde saem
            a = 1 - t / 0.7
            for c, wd in ((gctx, 10), (ctx, 3)):
                c.set_source_rgba(*BOSS, a)
                c.set_line_width(wd)
                c.move_to(BX - 140, GY)
                c.line_to(BX + 140, GY)
                c.stroke()
        dust(ctx, gctx, t, BX - 120, BX + 120, 0.0, 1 + i, BOSS, n=36, life=1.1)
        if name == "EGO":
            dust(ctx, gctx, t, HX - 80, HX + 40, T_SMASH_E, 20, BOSS, n=30, life=0.8)
            neon.shockwave(ctx, gctx, HX - 10, GY, (t - T_SMASH_E) / 0.5, BOSS, 0.25)
        if name == "OBSESSION":
            neon.shockwave(ctx, gctx, HX - 20, GY, (t - T_SMASH_O) / 0.5, BOSS, 0.25)
            dust(ctx, gctx, t, HX - 80, HX + 40, T_SMASH_O, 21, BOSS, n=30, life=0.8)
        if name == "DISCIPLINE":
            neon.shockwave(ctx, gctx, HX, GY, (t - T_BLOCK) / 0.6, col, 0.4)
            neon.speed_lines(ctx, gctx, HX + 10, GY - 110, (t - T_BLOCK) / 0.4, col, 17, n=22)
            dust(ctx, gctx, t, HX - 60, HX + 60, T_BLOCK, 22, col, n=34, life=0.8, power=1.2)
        if name in ("OBSESSION", "DISCIPLINE"):
            neon.speed_lines(ctx, gctx, CHEST[0], CHEST[1], (t - T_FINAL) / 0.5, LIGHT, 23 + i, n=24)
            neon.shockwave(ctx, gctx, BX, GY, (t - T_BOOM) / 0.8, LIGHT, 0.6)
        if t >= DROP and active:                            # partículas em cada batida
            for b in BEATS:
                if 0 <= t - b < 0.6 and DROP <= b:
                    rr = random.Random(int(b * 1000) + i)
                    ring.burst(ctx, gctx, rr.uniform(SAFE_L, BAR_R), GY, t - b, int(b * 1000) + i, [col, LIGHT],
                               n=8, speed=(80, 220), life=0.6, grav=-60, size=(1.2, 2.4), alpha=0.8)

        # rastos de sprint
        def streak(x0, x1, a):
            if a <= 0:
                return
            for c, wd, k in ((gctx, 26, 0.8), (ctx, 8, 0.55)):
                lg = cairo.LinearGradient(x0, 0, x1, 0)
                lg.add_color_stop_rgba(0, *col, 0)
                lg.add_color_stop_rgba(1, *col, a * k)
                c.set_source(lg)
                c.set_line_width(wd)
                c.move_to(x0, GY - 45)
                c.line_to(x1, GY - 45)
                c.stroke()
        if name == "DISCIPLINE" and 16.72 <= t < T_BLOCK + 0.25:
            u = clamp((t - 16.72) / (T_BLOCK - 16.74))
            streak(X0 - 30, lerp(X0, HX, u ** 0.7), 1 - clamp((t - T_BLOCK) / 0.25))
        if name == "OBSESSION" and (13.0 <= t < 13.6):
            streak(X0 - 30, lerp(X0, HX, smooth(clamp((t - 13.0) / 0.35))), 0.7 * (1 - clamp((t - 13.35) / 0.25)))
        if name == "OBSESSION" and T_CHARGE <= t < T_JUMP + 0.6:
            x = pose_of(name, t)[0]["hip"][0]
            streak(x - 200, x - 10, 0.8)

        if p is not None:
            S.draw_figure(ctx, p, color=col, glow=(*col, pg * (1 + 0.6 * lp)), gctx=gctx, alpha=pa)
            if name == "MOTIVATION" and 3.8 < t < T_SWAT:
                for j in range(3):
                    age = (t * 1.6 + j / 3) % 1
                    hx, hy = p["head"]
                    ctx.set_source_rgba(0.7, 0.85, 1, 0.8 * (1 - age))
                    ctx.arc(hx + 6 + 12 * age * (1 if j % 2 else -0.5), hy - 8 + 34 * age * age, 2.4, 0, 2 * math.pi)
                    ctx.fill()
        impacts(ctx, gctx, name, t, col)
        f = int(round(t * FPS))
        draw_thoughts(ctx, gctx, THOUGHTS[name], t, f, heads_of(name), lambda x: GY, rnd, FPS, col=col,
                      pulse=lp, back=90, rise=26)
        for c in (ctx, gctx):
            c.restore()

        # escurecer quem caiu / tensão
        dim = 0.42 if frozen else 0.0
        if tense > 0 and name != "OBSESSION":
            dim = max(dim, 0.45 * tense)
        if name in ("EGO", "MOTIVATION") and t >= T_B2:
            dim = max(dim, 0.25 * ramp(t, T_B2, T_B2 + 0.6))
        if dim > 0:
            ctx.set_source_rgba(0, 0, 0, dim)
            ctx.paint()
            gctx.set_operator(cairo.OPERATOR_DEST_OUT)
            gctx.set_source_rgba(0, 0, 0, dim)
            gctx.paint()
            gctx.set_operator(cairo.OPERATOR_OVER)
        fl = 0.0
        if name == "DISCIPLINE" and 0 <= t - T_BLOCK < 0.3:
            fl = 0.4 * math.exp(-(t - T_BLOCK) / 0.08)
        if name in ("OBSESSION", "DISCIPLINE"):
            for tt, s in ((T_FINAL, 0.3), (T_BOOM, 0.5)):
                if 0 <= t - tt < 0.3:
                    fl = max(fl, s * math.exp(-(t - tt) / 0.08))
        if fl > 0.01:
            ctx.set_source_rgba(1, 0.97, 0.9, fl)
            ctx.paint()
        if lp > 0:                                          # halo da cor em cada batida
            a = (0.06 if t < DROP else 0.14) * lp
            for c, al in ((ctx, a), (gctx, a * 2.2)):
                lg = cairo.LinearGradient(0, 0, 0, LH)
                lg.add_color_stop_rgba(0, *col, al)
                lg.add_color_stop_rgba(0.25, *col, 0)
                lg.add_color_stop_rgba(0.75, *col, 0)
                lg.add_color_stop_rgba(1, *col, al)
                c.set_source(lg)
                c.paint()
        draw_label(ctx, name)
        # barra de vida da faixa
        if name == "OBSESSION" and t >= T_B2 + 0.3:
            hp_bar(ctx, gctx, 100 * smooth((t - T_B2 - 0.4) / 0.9), t, lp, label="MORE", col=BOSS2,
                   alpha=clamp((t - T_B2 - 0.3) / 0.2))
        else:
            a = 1.0 if not (name in ("OBSESSION", "DISCIPLINE") and t >= T_BOOM) else 1 - clamp((t - T_BOOM - 0.6) / 0.4)
            if name == "DISCIPLINE" and t >= T_BOOM + 1.0:
                a = 0.0
            hit_fl = max([math.exp(-(t - th) / 0.08) for th, _, _ in HITS[name] if 0 <= t - th < 0.3] or [0])
            hp_bar(ctx, gctx, hp_at(name, t), t, lp, alpha=a, flash=hit_fl)
            if name == "DISCIPLINE" and t >= T_BOOM + 0.8:
                a2 = clamp((t - T_BOOM - 0.8) / 0.2)
                sc = neon.pop(t - T_BOOM - 0.8, 0.3)
                ctx.save()
                ctx.translate(BAR_R - 130, LH - 16)
                ctx.scale(sc, sc)
                draw_text(ctx, "DEFEATED", 2, 3, 34, (0, 0, 0, 0.7 * a2), 3, "center")
                draw_text(gctx, "DEFEATED", 0, 0, 34, (*col, a2), 3, "center")
                draw_text(ctx, "DEFEATED", 0, 0, 34, (*col, a2), 3, "center")
                ctx.restore()
        for c in (ctx, gctx):
            c.restore()

    fx.add_glow_hq(surf, gsurf, gain=1.0 + (0.4 if t < DROP else 0.35) * pulse, seed=fi)
    for i in range(5):                                      # divisórias vermelhas a pulsar
        y = LANE_TOP + i * LH
        ctx.set_source_rgba(min(1, 0.42 + 0.35 * pulse), 0.07 + 0.04 * pulse, 0.07, 0.95)
        ctx.set_line_width(2 + 1.5 * pulse)
        ctx.move_to(0, y)
        ctx.line_to(W, y)
        ctx.stroke()
    z = 1 + 0.008 * pulse
    fctx = cairo.Context(final)
    fctx.set_source_rgb(0, 0, 0)
    fctx.paint()
    fctx.translate(W / 2, H * 0.45)
    fctx.scale(z, z)
    fctx.translate(-W / 2, -H * 0.45)
    fctx.set_source_surface(surf, 0, 0)
    fctx.paint()
    fx.add_grain(final, 2.5, seed=fi)
    return final


# ---------- saída ----------
def _segment(args):
    i0, i1, path = args
    ensure_font()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(i0, i1):
        s = render(i / FPS, i)
        s.flush()
        p.stdin.write(bytes(s.get_data()))
    p.stdin.close()
    p.wait()
    return path


def sheet(times=(0, 3, 8, 12, 16, 17, 21, 25, 29), path=None):
    from PIL import Image, ImageDraw
    ensure_font()
    ims = []
    for t in times:
        s = render(t + (0.03 if t == 17 else 0), int(t * FPS))
        im = Image.frombuffer("RGBA", (W, H), bytes(s.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
        ims.append(im.resize((360, 640)))
    cols = 5
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (cols * 360, rows * 680), (20, 20, 24))
    d = ImageDraw.Draw(out)
    for k, (t, im) in enumerate(zip(times, ims)):
        x, y = (k % cols) * 360, (k // cols) * 680
        out.paste(im, (x, y + 40))
        d.text((x + 10, y + 10), f"{t:g} s", fill=(255, 255, 255))
    path = path or os.path.join(OUT, f"{NAME}_frames.png")
    out.save(path)
    return path


def main():
    ensure_font()
    os.makedirs(OUT, exist_ok=True)
    print("BPM", SYNC.bpm, "offset música", round(SYNC.offset, 3), "drop", DROP,
          "| final", round(T_FINAL, 2), "explosão", round(T_BOOM, 2))
    if "--sheet" in sys.argv:
        print(sheet())
        return
    if "--check" in sys.argv:
        ts = tuple(float(v) for v in sys.argv[sys.argv.index("--check") + 1].split(","))
        print(sheet(ts, os.path.join(OUT, "_check.png")))
        return
    n = int(DUR * FPS)
    procs = 4
    tmp = os.path.join(OUT, "_tmp_boss")
    os.makedirs(tmp, exist_ok=True)
    cuts = [round(n * k / procs) for k in range(procs + 1)]
    jobs = [(cuts[k], cuts[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    with Pool(procs) as pool:
        parts = pool.map(_segment, jobs)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    final = os.path.join(OUT, f"{NAME}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-tune", "grain", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", final], check=True)
    prev = os.path.join(OUT, f"{NAME}_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", final, "-ss", f"{SYNC.offset:.3f}", "-i", MUSIC,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-af", f"afade=t=out:st={DUR - 0.4}:d=0.4", "-t", f"{DUR}", "-movflags", "+faststart", prev],
                   check=True)
    for p in parts:
        os.remove(p)
    os.remove(lst)
    os.rmdir(tmp)
    print(final, prev, sheet())
    print(f"Música: começar aos {SYNC.offset:.2f} s na app -> drop aos {DROP:.2f} s do vídeo.")


if __name__ == "__main__":
    main()
