"""#011 THE FINAL BOSS — estilo NÉON, câmara lateral ligeiramente de baixo (não é FPV).

MOTIVATION (azul), EGO (azul elétrico), OBSESSION (dourado-laranja) e DISCIPLINE (dourado calmo) contra
o boss gigante "FAILURE" (`lib/boss.py`). Barra de vida no topo. Drop aos 17,00 s (Stakillaz a começar
aos 3,97 s): a DISCIPLINE bloqueia o golpe e bate SEMPRE no mesmo ponto, um golpe por batida; a OBSESSION
junta-se em contratempo; golpe final em dupla. Depois surge um segundo monstro "MORE" só para a OBSESSION.

    python3 stickman/videos/011_boss.py            # render (4 processos) + pré-visualização com música
    python3 stickman/videos/011_boss.py --sheet    # só a folha de controlo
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
from lib.core import FONT, FPS, H, THIN, W, clamp, draw_text, ensure_font, lerp, pchip, ramp, smooth, text_width  # noqa

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
OUT = os.path.join(ROOT, "out")
NAME = "boss_v1"
DUR = 30.0
DROP = 17.0
FL = 1480                      # chão (horizonte baixo: câmara perto do chão)

S.set_scale(1.5)
K = S.K

MOT = (0.22, 0.48, 1.0)
ANG = (0.15, 0.92, 1.0)          # EGO: azul elétrico (variável ANG mantida por simplicidade)
BOSS2 = (1.0, 0.18, 0.42)
EYE2 = (1.0, 0.8, 0.3)
OBS = (1.0, 0.55, 0.06)
DIS = (1.0, 0.86, 0.50)
BOSS = (0.66, 0.30, 1.0)
EYE = (1.0, 0.35, 0.6)
LIGHT = (1.0, 0.92, 0.74)

SYNC = BeatSync.from_audio(MUSIC, drop_at=DROP, duration=DUR + 1, music_drop=20.97)
PER = 60.0 / SYNC.bpm
BEATS = [float(b) for b in SYNC.beats]


def beats_in(a, b):
    return [x for x in BEATS if a <= x < b]


# ---------------- coreografia ----------------
T_SWAT = 5.44            # patada apanha a MOTIVATION
T_SMASH_A = 12.5         # esmaga o EGO
T_BLOCK = DROP           # a DISCIPLINE bloqueia
D_HITS = beats_in(17.4, 23.9)                        # um golpe por batida no mesmo ponto
T_FINAL = [b for b in BEATS if b > 24.7][0]          # golpe final em dupla (câmara lenta) -> 0 %
T_BOOM = [b for b in BEATS if b > T_FINAL + 0.3][0]  # explosão
T_LEAP = 23.95                                       # início do salto final
O_HITS = [b + PER / 2 for b in beats_in(17.9, 23.5)]  # OBSESSION: contratempo (2 golpes por batida)
A_HITS = beats_in(22.5, 23.6)                         # EGO: já sem se exibir
M_HITS = [2.3, 2.9, 3.5]
ANG_HITS = [9.85, 10.3, 10.75, 11.2]
T_B2 = 26.0                                          # segundo monstro começa a surgir
T_CHARGE = 27.45                                     # a OBSESSION carrega sozinha
T_JUMP = 29.35                                       # salto (corte seco a meio)
OBS_FAST = [13.45 + i / 12 for i in range(20)]       # rajada louca
OBS_SLOW = [15.25, 15.48, 15.72]

# vida do boss: (t, %)
HP = [(t, 100 - (i + 1)) for i, t in enumerate(M_HITS)]
HP += [(t, v) for t, v in zip(ANG_HITS, (93, 89, 85, 80))]
for i, t in enumerate(OBS_FAST):
    HP.append((t, 80 - (i + 1) * 28 / len(OBS_FAST)))
HP += [(t, v) for t, v in zip(OBS_SLOW, (49, 47, 45))]
_late = sorted(D_HITS + O_HITS + A_HITS)
HP += [(t, 45 - 42 * (i + 1) / len(_late)) for i, t in enumerate(_late)]
HP.append((T_FINAL, 0))
HP.sort()


def hp_at(t):
    if t < 1.0:
        return 100 * smooth(clamp((t - 0.15) / 0.85))
    v = 100.0
    for tt, vv in HP:
        if tt <= t:
            v = vv
        else:
            break
    return v


# golpes no boss: (t, ponto, cor, força)
def _hits():
    out = []
    shin = (590, FL - 135)
    for t in M_HITS:
        out.append((t, shin, MOT, 0.35))
    for t in ANG_HITS:
        out.append((t, (shin[0] - 5, shin[1] - 40 + 30 * (ANG_HITS.index(t) % 2)), ANG, 0.9))
    for i, t in enumerate(OBS_FAST + OBS_SLOW):
        out.append((t, (shin[0] + (i % 3) * 6 - 6, shin[1] - 30 + (i * 37 % 60)), OBS, 0.45))
    return out


HITS = _hits()


# ---------------- boss ----------------
def boss_params(t):
    br = math.sin(t * 2.4)
    if t < 0.85:
        u = clamp((t + 0.25) / 1.1)
        rise = 1 - (1 - u) ** 3 * (1 - 2.2 * u * (1 - u))      # sai do chão com ligeiro ressalto
    else:
        rise = 1.0
    crouch = 0.0
    if t >= T_BLOCK:
        crouch = smooth((t - T_BLOCK) / 0.35)
    rear = 0.0
    if t >= T_FINAL:
        rear = smooth((t - T_FINAL) / 0.35) * 0.9
        crouch = 1 - 0.5 * smooth((t - T_FINAL) / 0.35)
    # braço da frente
    idle = (470 + 14 * math.sin(t * 1.7), 1090 + 12 * br)
    hand = idle
    if 0.45 < t < 1.6:                                      # rugido: braço para cima
        k = ramp(t, 0.45, 0.75) * (1 - ramp(t, 1.15, 1.6))
        hand = (lerp(idle[0], 840, k), lerp(idle[1], 280, k))
    elif 4.6 < t < 6.4:                                     # patada
        if t < 5.3:
            k = smooth((t - 4.6) / 0.7)
            hand = (lerp(idle[0], 960, k), lerp(idle[1], 1150, k))
        elif t < 5.58:
            k = (t - 5.3) / 0.28
            hand = (lerp(960, 180, k), lerp(1150, 1330, k) - 90 * math.sin(math.pi * k))
        else:
            k = smooth((t - 5.58) / 0.8)
            hand = (lerp(180, idle[0], k), lerp(1330, idle[1], k))
    elif 11.9 < t < 13.7:                                   # esmaga o EGO
        top = (690, 150)
        if t < 12.35:
            k = smooth((t - 11.9) / 0.45)
            hand = (lerp(idle[0], top[0], k), lerp(idle[1], top[1], k))
        elif t < T_SMASH_A:
            k = ((t - 12.35) / (T_SMASH_A - 12.35)) ** 2
            hand = (lerp(top[0], 545, k), lerp(top[1], FL - 70, k))
        elif t < 12.95:
            hand = (545, FL - 70)
        else:
            k = smooth((t - 12.95) / 0.7)
            hand = (lerp(545, idle[0], k), lerp(FL - 70, idle[1], k))
    elif 15.85 < t < T_BLOCK:                               # levanta a mão sobre a OBSESSION
        top = (860, 330)
        if t < 16.75:
            k = smooth((t - 15.85) / 0.9)
            hand = (lerp(idle[0], top[0], k), lerp(idle[1], top[1], k) + 6 * math.sin(t * 40) * k)
        else:
            k = ((t - 16.75) / (T_BLOCK - 16.75)) ** 2
            hand = (lerp(top[0], 600, k), lerp(top[1], 1130, k))
    elif t >= T_BLOCK:
        plant = (300, FL - 40)
        if t < T_BLOCK + 0.3:                               # ricochete do bloqueio
            k = smooth((t - T_BLOCK) / 0.3)
            hand = (lerp(600, 820, k), lerp(1130, 760, k))
        elif t < T_BLOCK + 0.75:
            k = smooth((t - T_BLOCK - 0.3) / 0.45)
            hand = (lerp(820, plant[0], k), lerp(760, plant[1], k))
        else:
            hand = (plant[0], plant[1] - 6 * abs(math.sin(t * 2)))
        if t >= T_FINAL:
            k = smooth((t - T_FINAL) / 0.4)
            hand = (lerp(hand[0], 420, k), lerp(hand[1], 520, k))
    back = None
    if 0.45 < t < 1.6:
        k = ramp(t, 0.45, 0.75) * (1 - ramp(t, 1.15, 1.6))
        back = (lerp(1130, 1180, k), lerp(1100, 400, k))
    elif t >= T_FINAL:
        k = smooth((t - T_FINAL) / 0.4)
        back = (lerp(1130, 1150, k), lerp(1150, 450, k))
    # recuo dos golpes
    fl = 0.0
    for th, _, _, s in HITS:
        if 0 <= t - th < 0.5:
            fl += s * math.exp(-(t - th) / 0.1)
    for th in D_HITS + O_HITS + A_HITS:
        if 0 <= t - th < 0.5:
            fl += 0.8 * math.exp(-(t - th) / 0.1)
    if 0 <= t - T_BLOCK < 0.6:
        fl += 2.5 * math.exp(-(t - T_BLOCK) / 0.15)
    if 0 <= t - T_FINAL < 0.8:
        fl += 3.0 * math.exp(-(t - T_FINAL) / 0.25)
    return dict(rise=rise, crouch=crouch, rear=rear, hand=hand, back_hand=back, flinch=min(fl, 3.2), breath=br)


def boss2_params(t):
    u = clamp((t - T_B2) / 1.2)
    rise = 1 - (1 - u) ** 3 if t >= T_B2 else 0.0
    br = math.sin(t * 2.0)
    return dict(rise=rise, crouch=0.45, breath=br, x=990.0, scale=1.36, flinch=0.0,
                hand=(560 + 20 * math.sin(t * 1.3), 1150 + 12 * br))


def boss_geo(t):
    return B.geometry(FL, **boss_params(t))


CR0 = B.geometry(FL, crouch=1.0)["CR"]       # ponto da racha (de joelho)


def crack_level(t):
    n = sum(1 for b in D_HITS if b <= t) + 0.5 * sum(1 for b in O_HITS + A_HITS if b <= t)
    return clamp(0.12 * (t >= T_BLOCK + 0.5) + n / (len(D_HITS) + 0.5 * len(O_HITS + A_HITS)) * 0.8) if t >= DROP else 0.0


# ---------------- bonecos ----------------
def rot_pose(p, c, a):
    ca, sa = math.cos(a), math.sin(a)
    return {k: (c[0] + (v[0] - c[0]) * ca - (v[1] - c[1]) * sa, c[1] + (v[0] - c[0]) * sa + (v[1] - c[1]) * ca)
            for k, v in p.items()}


def shake_pose(p, amt, seed):
    r = random.Random(seed)
    return {k: (v[0] + r.uniform(-amt, amt), v[1] + r.uniform(-amt, amt)) for k, v in p.items()}


def guard_pose(gy, x, t, tense=0.0):
    """De pé, de guarda (punhos à frente do peito), a respirar."""
    p = S.stand_pose(lambda _: gy, x)
    b = 1.5 * K * math.sin(t * 3.1 + x)
    p = S.offset(p, 0, 0)
    n = p["neck"]
    for s, dx, dy in (("L", 16, 10), ("R", 24, 2)):
        e, h = S.ik2(n, (n[0] + dx * K, n[1] + (dy + b - 4 * tense) * K), S.UPPER, S.FORE, bend=1)
        p["elb" + s], p["hand" + s] = e, h
    return p


def strike_pose(gy, x, lift, target, e, side="R", lean=18, both=False, tuck=0.6):
    """No ar (lift px acima do chão) a bater em target; e 0..1 = braço esticado."""
    hip = (x, gy - 66 - lift)
    neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
    head = S.v_add(neck, S.v_mul(S.dirv(lean - 8), S.HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    air = clamp(lift / 40)
    for s, fx_, fy in (("L", -14, 0), ("R", 12, 0)):
        foot = (x + fx_ * K + 10 * K * air * tuck, gy - lift + fy - 18 * K * air * tuck)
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


def block_pose(gy, x, squat):
    """Bloqueio: braços cruzados por cima da cabeça, pernas afastadas e dobradas."""
    hip = (x, gy - (62 - 18 * squat) * K / 1.5 * 1.5 / K * K)
    hip = (x, gy - (44 - 12 * squat) * K)
    neck = (x + 4 * K, hip[1] - S.TORSO)
    head = (x + 7 * K, neck[1] - S.HEAD_R - 3 * K)
    p = {"hip": hip, "neck": neck, "head": head}
    for s, ft in (("L", (x - 24 * K, gy)), ("R", (x + 22 * K, gy))):
        p["knee" + s], p["foot" + s] = neon._outer_joint(hip, ft, S.THIGH, S.SHIN, x)
    for s, hd in (("L", (x + 14 * K, neck[1] - 34 * K)), ("R", (x - 2 * K, neck[1] - 36 * K))):
        p["elb" + s], p["hand" + s] = neon._outer_joint(neck, hd, S.UPPER, S.FORE, x)
    return p


def hop(t, beat_list, height, ground=0.36, early=0.0):
    """Saltos ritmados: no ponto mais alto exatamente na batida. Devolve (lift, extensão do braço, batida)."""
    if not beat_list:
        return 0.0, 0.0, None
    b = min(beat_list, key=lambda x: abs(x - t))
    d = t - b
    u = d / (PER * (1 - ground) / 2)
    lift = height * max(0.0, 1 - u * u)
    e = math.exp(-abs(d) / 0.06) if d <= 0.12 else 0.0
    e = max(e, clamp(1 - (d + 0.12) / 0.12)) if d < 0 else e
    return lift, e, b


def heroes(t):
    """Lista de (nome, pose, cor, alpha, glow) e falas, tudo função de t."""
    out = []
    # ---- MOTIVATION ----
    if t < 1.0:
        p = guard_pose(FL, 490, t)
    elif t < 1.9:
        x = lerp(490, 520, smooth((t - 1.0) / 0.9))
        p = S.run_pose(FL, x, t * 2 * math.pi * 2.6, lean=16)
    elif t < 3.7:
        ph = (t - M_HITS[0]) / 1.2 + 0.5
        p = S.punch_pose(FL, 520, ph, (588, FL - 132), lean=18)
    elif t < T_SWAT:
        q = S.hands_on_knees_pose(FL, 520, t, breath=1.4)
        p = S.blend(S.punch_pose(FL, 520, 1.0, (588, FL - 132), lean=18), q, smooth((t - 3.7) / 0.4))
    elif t < 6.25:
        u = (t - T_SWAT) / (6.25 - T_SWAT)
        x = lerp(520, 70, u)
        y = FL - 300 * math.sin(math.pi * min(1, u * 1.05)) * (1 - u * 0.2)
        q = S.sit_pose(lambda _: FL, 0)
        q = S.offset(q, x, y - FL)
        p = rot_pose(q, (x, y - 30), -u * 2 * math.pi * 1.0)
    elif t < 8.7:
        p = S.sit_pose(lambda _: FL, 70)
    elif t < 9.9:
        u = (t - 8.7) / 1.2
        p = S.mirror(S.walk_pose(FL, 0, u * 9, slump=0.8), 0)
        p = S.offset(p, lerp(70, -90, u), 0)
    elif t < 25.5:
        p = None
    elif t < 26.6:
        x = lerp(-60, 220, smooth((t - 25.5) / 1.1) * 0.6 + (t - 25.5) / 1.1 * 0.4)
        p = S.run_pose(FL, x, t * 2 * math.pi * 2.8, lean=16)
    else:
        p = S.hands_on_knees_pose(FL, 220, t, breath=1.2) if t < 26.9 + 0 else S.stand_pose(lambda _: FL, 220)
    if p is not None:
        out.append(("MOTIVATION", p, MOT, 1.0, 0.9))

    # ---- EGO ----
    if t < 9.0:                                        # peito para fora, braços cruzados à frente
        p = S.stand_pose(lambda _: FL, 370)
        n = p["neck"]
        for sd, dx in (("L", 14), ("R", 18)):
            e, h = S.ik2(n, (n[0] + dx * K, n[1] + 14 * K), S.UPPER, S.FORE, bend=1)
            p["elb" + sd], p["hand" + sd] = e, h
        p = S.offset(p, 0, 0)
    elif t < 9.55:                                     # entra a passo de exibição
        x = lerp(370, 515, smooth((t - 9.0) / 0.55))
        p = S.run_pose(FL, x, t * 2 * math.pi * 2.6, lean=4)
    elif t < 11.45:
        ph = (t - ANG_HITS[0]) / 0.9 + 0.5
        p = S.punch_pose(FL, 515, ph, (588, FL - 140 + 25 * math.sin(t * 6)), lean=22)
    elif t < 12.25:                                    # vira-se para "a plateia" a meio do ataque
        u = smooth((t - 11.45) / 0.25)
        q = S.mirror(S.arms_up(S.stand_pose(lambda _: FL, 515), t, spread=1.2), 515)
        p = S.blend(S.punch_pose(FL, 515, 0.5, (588, FL - 140), lean=22), q, u)
    elif t < T_SMASH_A:
        q = S.mirror(S.arms_up(S.stand_pose(lambda _: FL, 515), t, spread=1.2), 515)
        p = S.blend(q, S.stand_pose(lambda _: FL, 515), smooth((t - 12.25) / 0.2))   # olha para cima, tarde
    elif t < 22.0:
        q = S.prone_pose(FL, 520)
        sq = 1 - 0.25 * math.exp(-max(0, t - T_SMASH_A) / 0.15)
        p = {k: (v[0], FL - (FL - v[1]) * sq) for k, v in q.items()}
    elif t < 22.45:
        u = smooth((t - 22.0) / 0.45)
        p = S.blend(S.prone_pose(FL, 520), guard_pose(FL, 420, t), u)
    elif t < 23.8:
        lift, e, _ = hop(t, A_HITS, 120)
        p = strike_pose(FL, 420, lift, CR0, e, side="L", lean=22)
    elif t < 25.4:
        p = guard_pose(FL, 420, t)
    elif t < 26.2:
        u = (t - 25.4) / 0.8
        x = lerp(420, 330, smooth(u))
        p = S.mirror(S.walk_pose(FL, x, u * 8), x)
    elif t < 26.9:
        p = S.hands_on_knees_pose(FL, 330, t, breath=1.0)
    else:
        p = S.stand_pose(lambda _: FL, 330)
    out.append(("EGO", p, ANG, 1.0, 0.9))

    # ---- OBSESSION ----
    a_obs = 1.0
    if t < 13.0:
        p = guard_pose(FL, 240, t)
    elif t < 13.35:
        x = lerp(240, 520, smooth((t - 13.0) / 0.35))
        p = S.run_pose(FL, x, t * 2 * math.pi * 4, lean=26)
    elif t < 15.1:
        ph = (t - 13.45) * 6 + 0.5
        p = S.punch_pose(FL, 520, ph, (588, FL - 150 + 30 * math.sin(t * 13)), lean=26)
    elif t < 15.8:
        ph = (t - 15.1) * 2.2 + 0.5
        p = S.punch_pose(FL, 520, ph, (600, FL - 190), lean=34)
        a_obs = 0.45 + 0.55 * (random.Random(int(t * FPS)).random() > 0.35)
    elif t < 17.45:
        u = smooth((t - 15.8) / 0.4)
        p = S.blend(S.punch_pose(FL, 520, 1.0, (600, FL - 190), lean=34), S.kneel_pose(FL, 525), u)
        a_obs = 0.35 + 0.65 * (random.Random(int(t * FPS) + 3).random() > 0.4)
    elif t < 17.75:                                    # levanta-se logo, fúria controlada
        p = S.blend(S.kneel_pose(FL, 525), guard_pose(FL, 455, t), smooth((t - 17.45) / 0.3))
    elif t < T_LEAP:
        lift, e, _ = hop(t, O_HITS, 150)
        p = strike_pose(FL, 455, lift, CR0, e, side="R", lean=20)
    elif t < T_FINAL + 0.05:                           # golpe final em dupla
        u = (t - T_LEAP) / (T_FINAL - T_LEAP)
        lift = 150 + 230 * math.sin(math.pi * 0.5 * smooth(u) ** 0.8) - 110 * smooth((u - 0.8) / 0.2)
        e = smooth((u - 0.55) / 0.45)
        p = strike_pose(FL, lerp(455, 460, u), max(0, lift), (CR0[0] - 10, CR0[1] + 20), e, side="R",
                        lean=lerp(-10, 25, u), both=True, tuck=1.0)
    elif t < T_FINAL + 0.6:
        u = (t - T_FINAL - 0.05) / 0.55
        lift = max(0.0, 270 * (1 - u)) * (1 - u)
        p = strike_pose(FL, lerp(460, 470, u), lift, (CR0[0] + 20, CR0[1] + 60), 1 - u, side="R", lean=18)
        if u > 0.75:
            p = S.blend(p, S.hands_on_knees_pose(FL, 470, t), smooth((u - 0.75) / 0.25))
    elif t < 26.6:
        p = S.hands_on_knees_pose(FL, 470, t, breath=1.3)
    elif t < T_CHARGE:                                 # endireita-se a olhar para o novo monstro
        p = S.blend(S.hands_on_knees_pose(FL, 470, t), guard_pose(FL, 470, t, tense=1),
                    smooth((t - 26.6) / 0.35))
    elif t < T_JUMP:
        u = (t - T_CHARGE) / (T_JUMP - T_CHARGE)
        x = lerp(470, 760, u ** 1.15)
        p = S.run_pose(FL, x, t * 2 * math.pi * 3.4, lean=26)
    else:                                              # salto (corte seco a meio)
        u = (t - T_JUMP) / 0.9
        x = lerp(760, 880, u)
        lift = 330 * math.sin(math.pi * min(1.0, u * 0.9))
        p = strike_pose(FL, x, lift, (x + 120, FL - 200 - lift), smooth(u * 2), side="R", lean=30, tuck=1.0)
    out.append(("OBSESSION", p, OBS, a_obs, 0.95))

    # ---- DISCIPLINE ----
    a_dis, g_dis = 1.0, 0.9
    if t < 16.72:
        p = S.stand_pose(lambda _: FL, 110)
        p = S.offset(p, 0, 0.8 * math.sin(t * 2.0))
        a_dis, g_dis = 0.8, 0.55
    elif t < T_BLOCK - 0.02:
        u = (t - 16.72) / (T_BLOCK - 0.02 - 16.72)
        x = lerp(110, 585, u ** 0.7)
        p = S.run_pose(FL, x, t * 2 * math.pi * 5, lean=30)
    elif t < T_BLOCK + 0.42:
        sq = math.exp(-(t - T_BLOCK) / 0.12)
        p = block_pose(FL, 585, sq)
    elif t < D_HITS[0] - PER * 0.4:
        u = smooth((t - T_BLOCK - 0.42) / 0.1)
        p = S.blend(block_pose(FL, 585, 0), guard_pose(FL, 500, t), u)
    elif t < T_LEAP:
        lift, e, _ = hop(t, D_HITS, 175)
        p = strike_pose(FL, 500, lift, CR0, e, side="R", lean=18)
    elif t < T_FINAL + 0.05:                      # salto final em câmara lenta
        u = (t - T_LEAP) / (T_FINAL - T_LEAP)
        lift = 175 + 260 * math.sin(math.pi * 0.5 * smooth(u) ** 0.8) - 120 * smooth((u - 0.8) / 0.2)
        x = lerp(500, 505, u)
        e = smooth((u - 0.55) / 0.45)
        tgt = (CR0[0] + 5, CR0[1] - 5)
        p = strike_pose(FL, x, max(0, lift), tgt, e, side="R", lean=lerp(-10, 25, u), both=True, tuck=1.0)
    elif t < T_FINAL + 0.6:
        u = (t - T_FINAL - 0.05) / 0.55
        lift = max(0.0, 300 * (1 - u) - 300 * u * u * 0.3) * (1 - u)
        p = strike_pose(FL, lerp(505, 530, u), lift, (CR0[0] + 40, CR0[1] + 60), 1 - u, side="R", lean=18)
        if u > 0.75:
            p = S.blend(p, S.kneel_pose(FL, 530), smooth((u - 0.75) / 0.25))
    else:
        p = S.blend(S.kneel_pose(FL, 530), S.stand_pose(lambda _: FL, 530), smooth((t - T_FINAL - 0.6) / 0.6))
    out.append(("DISCIPLINE", p, DIS, a_dis, g_dis))
    return out


def speech(t):
    """Falas: (texto, cor, x, y, alpha, escala, tremor)."""
    out = []

    def say(txt, col, t0, t1, x, y, shake=0.0, size=40):
        if t0 <= t < t1:
            a = min(1, (t - t0) / 0.1, (t1 - t) / 0.2)
            out.append((txt, col, x, y, a, neon.pop(t - t0, 0.28), shake, size))
    say("LET'S GO!", MOT, 1.05, 2.5, 470, FL - 250)
    say("...next time.", MOT, 6.5, 8.7, 215, FL - 250, size=38)
    say("WATCH THIS.", ANG, 9.05, 10.25, 430, FL - 260, size=44)
    say("I DON'T NEED YOU.", ANG, 10.3, 12.3, 420, FL - 270, size=42)
    say("FINALLY.", OBS, 26.95, 28.4, 470, FL - 260, size=48)
    for i, t0 in enumerate((13.4, 13.85, 14.3, 14.75)):
        say("AGAIN.", OBS, t0, 15.7, 300 + 170 * (i % 2), FL - 250 - 58 * (i // 2), shake=1.0 + i, size=40 + 4 * i)
    return out


# ---------------- câmara ----------------
_ZK = pchip([(0, 1.09), (1.0, 1.0), (12.9, 1.0), (14.2, 1.08), (16.0, 1.13), (16.78, 1.18), (16.84, 1.0),
             (23.9, 1.0), (24.7, 1.16), (T_FINAL, 1.18), (T_FINAL + 0.12, 1.0), (27.3, 1.0), (30.0, 1.12)])
_FX = pchip([(0, 600), (1.0, 540), (12.9, 540), (14.2, 520), (16.78, 500), (16.84, 540), (23.9, 540),
             (24.7, 520), (T_FINAL + 0.12, 540), (27.3, 540), (30, 680)])
_FY = pchip([(0, 1000), (1.0, 960), (12.9, 960), (14.2, 1060), (16.78, 1000), (16.84, 960), (23.9, 960),
             (24.7, 1120), (T_FINAL + 0.12, 960), (27.3, 960), (30, 1020)])


def pulse_k(t):
    if 16.2 <= t < DROP:
        return 0.05                                  # quase silêncio visual
    return 0.4 if t < DROP else 1.0


def camera(t):
    pv = SYNC.pulse(t) * pulse_k(t)
    z = _ZK(t) * (1 + (0.025 if t >= DROP else 0.008) * pv)
    sx = sy = 0.0
    r = random.Random(int(t * FPS) * 7)
    sh = 0.0
    if 0 <= t < 0.9:
        sh += 14 * (1 - t / 0.9)
    if T_B2 <= t < T_B2 + 1.2:
        sh += 9 * (1 - (t - T_B2) / 1.2)
    for tt, s in ((T_SWAT, 8), (T_SMASH_A, 22), (T_BLOCK, 26), (T_FINAL, 20), (T_BOOM, 30)):
        if 0 <= t - tt < 0.5:
            sh += s * math.exp(-(t - tt) / 0.12)
    if t >= DROP:
        sh += 5 * pv
    sx, sy = r.uniform(-sh, sh), r.uniform(-sh, sh)
    return z, _FX(t), _FY(t), sx, sy


def apply_cam(c, cam):
    z, fx_, fy_, sx, sy = cam
    c.translate(W / 2 + sx, H / 2 + sy)
    c.scale(z, z)
    c.translate(-fx_, -fy_)


def to_screen(cam, p):
    z, fx_, fy_, sx, sy = cam
    return (W / 2 + sx + (p[0] - fx_) * z, H / 2 + sy + (p[1] - fy_) * z)


# ---------------- cenário ----------------
PILLARS = [60, 250, 440, 630, 820, 1010]


def arena(ctx, gctx, t, pv, beat_i, light):
    """Arena escura: parede do fundo com pilares néon (2 grupos a piscar em batidas alternadas),
    holofotes do teto, chão com linhas em perspetiva a bater ao ritmo."""
    neon.background(ctx, FL, tint=(0.6, 0.4, 1.0), lift=0.03 + 0.04 * pv)
    wall_top, wall_bot = FL - 420, FL
    # holofotes (cones) do teto
    for i, x in enumerate((180, 540, 900)):
        on = 0.5 + 0.5 * ((beat_i + i) % 2 == 0) if t >= DROP else 0.6
        a = (0.05 + 0.07 * pv) * on * (0.25 if 16.2 <= t < DROP else 1)
        lg = cairo.LinearGradient(0, -100, 0, FL)
        lg.add_color_stop_rgba(0, 0.75, 0.6, 1.0, a)
        lg.add_color_stop_rgba(1, 0.75, 0.6, 1.0, 0)
        ctx.move_to(x - 30, -100)
        ctx.line_to(x + 30, -100)
        ctx.line_to(x + 230, FL)
        ctx.line_to(x - 230, FL)
        ctx.close_path()
        ctx.set_source(lg)
        ctx.fill()
    # parede do fundo (bancada distante)
    lg = cairo.LinearGradient(0, wall_top, 0, wall_bot)
    lg.add_color_stop_rgba(0, 0.06, 0.03, 0.10, 0)
    lg.add_color_stop_rgba(1, 0.06, 0.03, 0.10, 0.9)
    ctx.rectangle(0, wall_top, W, wall_bot - wall_top)
    ctx.set_source(lg)
    ctx.fill()
    for i, x in enumerate(PILLARS):
        grp = i % 2
        on = 1.0 if (beat_i % 2 == grp or t < DROP) else 0.35
        k = (0.25 + 0.55 * pv * on) * (0.3 if 16.2 <= t < DROP else 1)
        col = (0.55, 0.35, 1.0) if grp == 0 else (0.35, 0.55, 1.0)
        for c, wd, a in ((gctx, 10, k), (ctx, 2.5, 0.35 + 0.5 * k)):
            lg2 = cairo.LinearGradient(0, wall_top + 60, 0, wall_bot)
            lg2.add_color_stop_rgba(0, *col, 0)
            lg2.add_color_stop_rgba(1, *col, a)
            c.set_source(lg2)
            c.set_line_width(wd)
            c.move_to(x, wall_top + 60)
            c.line_to(x, wall_bot)
            c.stroke()
        # lâmpada no topo do pilar
        ctx.set_source_rgba(*col, 0.3 + 0.7 * k)
        ctx.arc(x, wall_top + 60, 4, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(*col, k)
        gctx.arc(x, wall_top + 60, 12, 0, 2 * math.pi)
        gctx.fill()
    # faixa de luz na base da parede
    ka = 0.18 + 0.35 * pv
    for c, wd, a in ((gctx, 8, ka), (ctx, 2, 0.4 + ka)):
        c.set_source_rgba(0.62, 0.4, 1.0, a)
        c.set_line_width(wd)
        c.move_to(0, FL - 70)
        c.line_to(W, FL - 70)
        c.stroke()
    # chão: linhas em perspetiva (ponto de fuga acima do chão: câmara baixa)
    vx, vy = 540, FL - 60
    kf = 0.10 + 0.30 * pv
    ctx.save()
    ctx.rectangle(0, FL, W, H - FL + 400)
    ctx.clip()
    for i in range(-9, 10):
        x1 = 540 + i * 260
        ctx.move_to(vx + (x1 - vx) * 0.0, vy)
        ctx.line_to(x1 * 3 - 2 * vx, FL + 3 * (FL - vy) * 3)
    ctx.set_source_rgba(0.6, 0.4, 1.0, kf * 0.6)
    ctx.set_line_width(1.5)
    ctx.stroke()
    for j in range(1, 9):
        y = FL + 8 * j ** 1.9
        ctx.move_to(-200, y)
        ctx.line_to(W + 200, y)
    ctx.set_source_rgba(0.6, 0.4, 1.0, kf * 0.5)
    ctx.stroke()
    ctx.restore()
    neon.floor(ctx, gctx, FL, alpha=1.0 + pv, x0=-300, x1=W + 300)


def ember_field(ctx, gctx, t, pv):
    """Partículas: brasas lentas sempre; rajada no chão em cada batida depois do drop."""
    r = random.Random(5)
    k = 0.15 if 16.2 <= t < DROP else 1.0
    for i in range(46):
        x0 = r.uniform(-50, W + 50)
        sp = r.uniform(30, 90)
        ph = r.uniform(0, 30)
        y = FL - ((t * sp + ph * 60) % 1300)
        x = x0 + 25 * math.sin(t * r.uniform(0.5, 1.4) + i)
        col = r.choice((BOSS, (0.5, 0.45, 1.0), DIS))
        a = (0.25 + 0.5 * pv) * k * (1 - (FL - y) / 1300)
        s = r.uniform(1.5, 3.2) * (1 + 0.5 * pv)
        ctx.set_source_rgba(*col, a)
        ctx.arc(x, y, s, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(*col, a)
        gctx.arc(x, y, s * 3, 0, 2 * math.pi)
        gctx.fill()
    if t >= DROP:
        for b in BEATS:
            if 0 <= t - b < 0.7 and b >= DROP and b < T_BOOM + 2:
                for j in range(3):
                    rr = random.Random(int(b * 1000) + j)
                    ring.burst(ctx, gctx, rr.uniform(80, 1000), FL, t - b, int(b * 1000) + j, [BOSS, DIS, LIGHT],
                               n=10, speed=(150, 420), life=0.7, grav=-80, size=(1.5, 3), alpha=0.8)


def dust(ctx, gctx, t, x0, x1, t0, seed, col=(0.7, 0.5, 1.0), n=60, life=1.2, power=1.0):
    age = t - t0
    if not 0 <= age < life:
        return
    r = random.Random(seed)
    for _ in range(n):
        x = r.uniform(x0, x1)
        vx = r.uniform(-260, 260) * power
        vy = -r.uniform(80, 520) * power
        lf = life * r.uniform(0.5, 1)
        if age > lf:
            continue
        dr = (1 - math.exp(-2.5 * age)) / 2.5
        px, py = x + vx * dr, FL + vy * dr + 200 * age * age
        if py > FL:
            continue
        a = (1 - age / lf) * 0.8
        s = r.uniform(2, 6)
        ctx.set_source_rgba(*col, a * 0.7)
        ctx.arc(px, py, s, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(*col, a)
        gctx.arc(px, py, s * 2.5, 0, 2 * math.pi)
        gctx.fill()


def impacts(ctx, gctx, t):
    for th, pt, col, s in HITS:
        age = t - th
        if 0 <= age < 0.5:
            ring.burst(ctx, gctx, pt[0], pt[1], age, int(th * 997), [col, (1, 1, 1)], n=int(8 + 16 * s),
                       speed=(250, 700 * (0.5 + s)), life=0.4, grav=500, size=(1.5, 4))
            if age < 0.12:
                rad = 20 + 70 * s * (age / 0.12)
                for c, wd in ((gctx, 10), (ctx, 3)):
                    c.set_source_rgba(*col, 1 - age / 0.12)
                    c.set_line_width(wd)
                    c.arc(pt[0], pt[1], rad, 0, 2 * math.pi)
                    c.stroke()
    for lst, col in ((D_HITS, DIS), (O_HITS, OBS), (A_HITS, ANG)):
        for th in lst:
            age = t - th
            if 0 <= age < 0.5:
                cr = CR0
                ring.burst(ctx, gctx, cr[0], cr[1], age, int(th * 991), [col, LIGHT, (1, 1, 1)], n=22,
                           speed=(300, 1000), life=0.45, grav=400, size=(2, 5))
                if age < 0.14:
                    rad = 30 + 110 * (age / 0.14)
                    for c, wd in ((gctx, 14), (ctx, 4)):
                        c.set_source_rgba(*col, 1 - age / 0.14)
                        c.set_line_width(wd)
                        c.arc(cr[0], cr[1], rad, 0, 2 * math.pi)
                        c.stroke()


# ---------------- UI ----------------
def ui_text(ctx, gctx, txt, x, y, size, col, alpha=1.0, align="center", font=FONT, spacing=None, glow=0.6,
            jitter=None, outline=True):
    sp = size * 0.03 if spacing is None else spacing
    if outline:
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (-2, -2), (2, 2), (2, -2), (-2, 2)):
            draw_text(ctx, txt, x + ox, y + oy, size, (0, 0, 0, 0.8 * alpha), sp, align, font=font, jitter=jitter)
    if gctx is not None and glow > 0:
        draw_text(gctx, txt, x, y, size, (*col, alpha * glow), sp, align, font=font, jitter=jitter)
    lite = tuple(c + (1 - c) * 0.3 for c in col)
    draw_text(ctx, txt, x, y, size, (*lite, alpha), sp, align, font=font, jitter=jitter)


def health_bar(ctx, gctx, t, pv, alpha, label="FAILURE", hp=None, base=BOSS):
    if alpha <= 0:
        return
    if hp is None:
        hp = hp_at(t)
        ghost = max(hp, hp_at(t - 0.45)) if t > 1.0 else hp
    else:
        ghost = hp
    x0, x1, y0, h = 300, 770, 298, 38
    n = 20
    gap = 4
    sw = (x1 - x0 - gap * (n - 1)) / n
    low = hp < 20 and t < T_BOOM
    blink = 0.55 + 0.45 * math.cos(t * 18) if low else 1.0
    col = base if (hp >= 20 or label != "FAILURE") else (1.0, 0.25, 0.55)
    low = low and label == "FAILURE"
    ui_text(ctx, gctx, label, 112, y0 + h - 2, 46, col, alpha, align="left", glow=0.5 + 0.4 * pv)
    # moldura
    ctx.set_source_rgba(0, 0, 0, 0.7 * alpha)
    ctx.rectangle(x0 - 8, y0 - 8, x1 - x0 + 16, h + 16)
    ctx.fill()
    ctx.set_source_rgba(*col, 0.7 * alpha)
    ctx.set_line_width(2)
    ctx.rectangle(x0 - 8, y0 - 8, x1 - x0 + 16, h + 16)
    ctx.stroke()
    for i in range(n):
        sx = x0 + i * (sw + gap)
        f = clamp(hp / 100 * n - i)
        g = clamp(ghost / 100 * n - i)
        ctx.set_source_rgba(*col, 0.12 * alpha)
        ctx.rectangle(sx, y0, sw, h)
        ctx.fill()
        if g > f:
            ctx.set_source_rgba(1, 1, 1, 0.75 * alpha)
            ctx.rectangle(sx + sw * f, y0, sw * (g - f), h)
            ctx.fill()
        if f > 0:
            lite = tuple(c + (1 - c) * (0.25 + 0.3 * pv) for c in col)
            ctx.set_source_rgba(*lite, alpha * blink)
            ctx.rectangle(sx, y0, sw * f, h)
            ctx.fill()
            gctx.set_source_rgba(*col, (0.5 + 0.5 * pv) * alpha * blink)
            gctx.rectangle(sx - 2, y0 - 2, sw * f + 4, h + 4)
            gctx.fill()
    ui_text(ctx, gctx, f"{int(math.ceil(hp - 1e-6))}%", 900, y0 + h - 2, 44, col if hp > 0 else (1, 1, 1),
            alpha, align="right", glow=0.5 + 0.4 * pv)


def brand(ctx, alpha=1.0):
    draw_text(ctx, "@ThePsychArena", 44, 246, 24, (0.85, 0.85, 0.9, 0.55 * alpha), 1.5, font=THIN)


# ---------------- frame ----------------
_SURF = {}


def surfaces():
    if not _SURF:
        _SURF["s"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        _SURF["g"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        _SURF["u"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    return _SURF["s"], _SURF["g"], _SURF["u"]


def clear(c):
    c.save()
    c.set_operator(cairo.OPERATOR_CLEAR)
    c.paint()
    c.restore()


def render(t, fi=0):
    surf, gsurf, usurf = surfaces()
    ctx, gctx = cairo.Context(surf), cairo.Context(gsurf)
    clear(gctx)
    ctx.set_source_rgb(*neon.INK)
    ctx.paint()
    pk = pulse_k(t)
    pv = SYNC.pulse(t) * pk
    bi = SYNC.beat_index(t)
    cam = camera(t)
    for c in (ctx, gctx):
        apply_cam(c, cam)
    arena(ctx, gctx, t, pv, bi, 0)
    ember_field(ctx, gctx, t, pv)

    # luz final (atrás de tudo o resto)
    light = 0.0
    if t >= T_BOOM - 0.02:
        light = smooth((t - T_BOOM) / 0.5) * (1 - 0.85 * smooth((t - T_B2) / 0.9))
        cx, cy = CR0[0] + 160, CR0[1] - 220
        rad = 200 + 1700 * light
        rg = cairo.RadialGradient(cx, cy, 0, cx, cy, rad)
        rg.add_color_stop_rgba(0, *LIGHT, 0.98)
        rg.add_color_stop_rgba(0.45, 1.0, 0.85, 0.55, 0.85 * light + 0.1)
        rg.add_color_stop_rgba(1, 0.9, 0.6, 1.0, 0.0)
        ctx.set_source(rg)
        ctx.paint()
        neon.god_rays(ctx, gctx, cx, cy, 0.8 * light, t, col=(1.0, 0.9, 0.7), n=20, length=1800, seed=4)
        gctx.set_source(rg)
        gctx.paint_with_alpha(0.25)

    # segundo monstro (atrás, maior): surge do escuro só para a OBSESSION
    if t >= T_B2:
        g2 = B.geometry(FL, **boss2_params(t))
        e2 = 0.0 if t < T_B2 + 0.9 else 1.5 * math.exp(-(t - T_B2 - 0.9) / 0.25) + 0.9 + 0.3 * pv
        B.draw(ctx, gctx, g2, BOSS2, glow=0.7 + 0.6 * pv, eyes=e2, eye_col=EYE2, seed=3)
        dust(ctx, gctx, t, 560, 1080, T_B2, 6, col=BOSS2, n=80, life=1.4, power=1.1)
    # boss
    bp = boss_params(t)
    g = B.geometry(FL, **bp)
    if t < T_BOOM:
        eyes = 0.0 if t < 0.5 else (1.6 * math.exp(-(t - 0.5) / 0.25) + 0.9 + 0.35 * pv)
        if 16.2 <= t < DROP:
            eyes = 1.4
        spread = smooth((t - T_FINAL) / (T_BOOM - T_FINAL)) if t >= T_FINAL else 0.0
        glow = (0.75 + 0.6 * pv) * (1 + 0.6 * spread)
        B.draw(ctx, gctx, g, BOSS, glow=glow, eyes=eyes, eye_col=EYE, crack=crack_level(t), crack_col=DIS,
               spread=spread)
    else:
        gb = B.geometry(FL, **boss_params(T_BOOM - 0.01))
        B.fragments(ctx, gctx, gb, t - T_BOOM, 11, [BOSS, DIS, LIGHT, (0.8, 0.6, 1.0)])
    # poeira do gancho e dos impactos
    dust(ctx, gctx, t, 450, 1080, 0.0, 1, n=90, life=1.3, power=1.2)
    dust(ctx, gctx, t, 420, 680, T_SMASH_A, 2, col=(0.8, 0.5, 1.0), n=50, life=0.9)
    dust(ctx, gctx, t, 480, 700, T_BLOCK, 3, col=DIS, n=60, life=0.9, power=1.2)
    dust(ctx, gctx, t, 200, 420, 6.25, 4, col=MOT, n=25, life=0.7, power=0.5)
    if 0 <= t < 0.7:                                       # racha de néon no chão de onde ele sai
        a = 1 - t / 0.7
        for c, wd in ((gctx, 16), (ctx, 4)):
            c.set_source_rgba(*BOSS, a)
            c.set_line_width(wd)
            c.move_to(380, FL)
            c.line_to(1100, FL)
            c.stroke()
    neon.shockwave(ctx, gctx, 545, FL, (t - T_SMASH_A) / 0.6, BOSS, 0.6)
    neon.shockwave(ctx, gctx, 585, FL, (t - T_BLOCK) / 0.7, DIS, 1.0)
    neon.speed_lines(ctx, gctx, 585, FL - 260, (t - T_BLOCK) / 0.45, DIS, 17, n=30)
    neon.speed_lines(ctx, gctx, CR0[0], CR0[1], (t - T_FINAL) / 0.5, LIGHT, 23, n=34)
    neon.shockwave(ctx, gctx, CR0[0] + 100, FL, (t - T_BOOM) / 0.9, LIGHT, 1.3)

    # rasto do sprint da DISCIPLINE e da OBSESSION
    def streak(x0, x1, y, col, a):
        if a <= 0:
            return
        for c, wd, k in ((gctx, 50, 0.8), (ctx, 14, 0.55), (ctx, 4, 0.9)):
            lg = cairo.LinearGradient(x0, 0, x1, 0)
            lg.add_color_stop_rgba(0, *col, 0)
            lg.add_color_stop_rgba(1, *col, a * k)
            c.set_source(lg)
            c.set_line_width(wd)
            c.move_to(x0, y)
            c.line_to(x1, y)
            c.stroke()
    if 16.72 <= t < T_BLOCK + 0.25:
        u = clamp((t - 16.72) / (T_BLOCK - 16.74))
        xh = lerp(110, 585, u ** 0.7)
        streak(80, xh, FL - 70, DIS, 1 - clamp((t - T_BLOCK) / 0.25))
    if 13.0 <= t < 13.6:
        u = clamp((t - 13.0) / 0.35)
        streak(220, lerp(240, 520, smooth(u)), FL - 70, OBS, 0.7 * (1 - clamp((t - 13.35) / 0.25)))

    # bonecos
    hs = heroes(t)
    for name, p, col, a, gl in hs:
        neon.figure(ctx, gctx, p, col, glow=gl * (1 + 0.7 * pv), alpha=a)
        if name == "MOTIVATION" and 3.8 < t < T_SWAT:     # suor
            for j in range(3):
                age = (t * 1.6 + j / 3) % 1
                hx, hy = p["head"]
                ctx.set_source_rgba(0.7, 0.85, 1, 0.8 * (1 - age))
                ctx.arc(hx + 8 + 18 * age * (1 if j % 2 else -0.5), hy - 10 + 50 * age * age, 3, 0, 2 * math.pi)
                ctx.fill()
    impacts(ctx, gctx, t)

    # brilho + reflexo
    ctx.identity_matrix()
    gctx.identity_matrix()
    gain = 1.0 if t < T_BOOM else 1 - 0.35 * light
    fx.add_glow_hq(surf, gsurf, gain=gain, seed=fi)
    fy = to_screen(cam, (0, FL))[1]
    if fy < H - 5:
        neon.reflect(surf, fy, depth=min(420, H - fy), alpha=0.28)

    # ---- UI (fixa no ecrã) ----
    uctx = cairo.Context(usurf)
    clear(uctx)
    # nomes por cima (linhas alternadas)
    row = {"DISCIPLINE": 0, "OBSESSION": 1, "EGO": 0, "MOTIVATION": 1}
    for name, p, col, a, gl in hs:
        hx, hy = to_screen(cam, p["head"])
        y = hy - (S.HEAD_R + 22) * cam[0] - (30 if row[name] and t < 27 else 0)
        if t >= 25.5:
            y = hy - (S.HEAD_R + 22) * cam[0] - (30 if name in ("OBSESSION", "MOTIVATION") else 0)
        nx = clamp(hx, 100, 860)
        neon.name_tag(ctx, uctx, name, nx, y, col, alpha=min(1, a + 0.2), size=23)
    for txt, col, x, y, a, sc, shk, size in speech(t):
        sx, sy = to_screen(cam, (x, y))
        rr = random.Random(fi)
        neon.thought(ctx, uctx, txt, clamp(sx, 150, 760), sy, col, alpha=a, size=size, scale=sc, shake=shk, rnd=rr)
    # título do gancho
    if t < 4.2:
        a = min(1, (t - 0.25) / 0.15) if t > 0.25 else 0
        a *= 1 - ramp(t, 3.6, 4.2)
        if a > 0:
            sc = neon.pop(t - 0.25, 0.35)
            ctx.save()
            ctx.translate(W / 2, 450)
            ctx.scale(sc, sc)
            uctx.save()
            uctx.translate(W / 2, 450)
            uctx.scale(sc, sc)
            ui_text(ctx, uctx, "THE FINAL BOSS.", 0, 0, 96, (0.85, 0.7, 1.0), a, glow=0.7 + 0.3 * pv)
            ctx.restore()
            uctx.restore()
    bar_a = 1.0 if t < T_BOOM else 1 - clamp((t - T_BOOM) / 0.5)
    health_bar(ctx, uctx, t, pv, bar_a)
    if t >= T_B2 + 0.3:
        health_bar(ctx, uctx, t, pv, clamp((t - T_B2 - 0.3) / 0.2), label="MORE",
                   hp=100 * smooth((t - T_B2 - 0.4) / 0.9), base=BOSS2)
    brand(ctx)
    # frase final (dentro da luz)
    if t >= 28.0:
        grow = 1 + 0.06 * (t - 28.0) / 2.0
        for txt, col, t0, y in (("WHAT'S YOUR", (0.96, 0.96, 1.0), 28.0, 760),
                                ("FINAL BOSS?", OBS, 28.45, 890)):
            if t < t0:
                continue
            a = clamp((t - t0) / 0.12)
            sc = neon.pop(t - t0, 0.3) * grow
            for c in (ctx, uctx):
                c.save()
                c.translate(W / 2, y)
                c.scale(sc, sc)
            ui_text(ctx, uctx, txt, 0, 0, 112, col, a, glow=0.6 + 0.3 * pv)
            for c in (ctx, uctx):
                c.restore()
    fx.add_glow_hq(surf, usurf, tight=1.8, wide=7, k_tight=0.8, k_wide=0.4, seed=fi + 1)

    # flashes curtos e moderados
    fl = 0.0
    for tt, s in ((T_BLOCK, 0.3), (T_FINAL, 0.25), (T_BOOM, 0.45), (T_SMASH_A, 0.15)):
        if 0 <= t - tt < 0.3:
            fl = max(fl, s * math.exp(-(t - tt) / 0.07))
    if t >= DROP and t < T_BOOM:
        fl = max(fl, 0.06 * SYNC.pulse(t))
    if 0 <= t - T_JUMP < 0.2:
        fl = max(fl, 0.12 * (1 - (t - T_JUMP) / 0.2))
    if fl > 0.005:
        c = cairo.Context(surf)
        c.set_source_rgba(1, 0.96, 0.9, fl)
        c.paint()
    if 16.2 <= t < 16.84:                            # quase silêncio: vinheta escura
        c = cairo.Context(surf)
        ring.vignette(c, 0.75 * smooth((t - 16.2) / 0.3), inner=300, outer=1000)
    fx.add_grain(surf, 3.0, seed=fi)
    return surf


# ---------------- saída ----------------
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


def sheet(times=(0, 3, 8, 12, 16, 17, 21, 25, 29), name=None):
    from PIL import Image
    ensure_font()
    ims = []
    for t in times:
        s = render(t + (0.03 if t == 17 else 0), int(t * FPS))
        im = Image.frombuffer("RGBA", (W, H), bytes(s.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
        ims.append(im.resize((360, 640)))
    cols = 5
    rows = (len(ims) + cols - 1) // cols
    out = Image.new("RGB", (cols * 360, rows * 680), (20, 20, 24))
    from PIL import ImageDraw
    d = ImageDraw.Draw(out)
    for k, (t, im) in enumerate(zip(times, ims)):
        x, y = (k % cols) * 360, (k // cols) * 680
        out.paste(im, (x, y + 40))
        d.text((x + 10, y + 10), f"{t:g} s", fill=(255, 255, 255))
    path = name or os.path.join(OUT, f"{NAME}_frames.png")
    out.save(path)
    return path


def main():
    ensure_font()
    os.makedirs(OUT, exist_ok=True)
    print("BPM", SYNC.bpm, "offset música", round(SYNC.offset, 3), "drop vídeo", DROP,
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
                    "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-tune", "grain", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", final], check=True)
    prev = os.path.join(OUT, f"{NAME}_preview_musica.mp4")
    start = SYNC.offset
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", final, "-ss", f"{start:.3f}", "-i", MUSIC,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-af", f"afade=t=out:st={DUR - 0.4}:d=0.4", "-t", f"{DUR}", "-movflags", "+faststart", prev],
                   check=True)
    for p in parts:
        os.remove(p)
    os.remove(lst)
    os.rmdir(tmp)
    print(final, prev, sheet())
    print(f"Música: começar aos {start:.2f} s na app -> drop aos {DROP:.2f} s do vídeo.")


if __name__ == "__main__":
    main()
