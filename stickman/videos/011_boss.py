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
from lib import lanes_bg  # noqa: E402

BG = os.environ.get("BOSS_BG", "DUNGEON")       # CITY (do #004) ou ARENA / DUNGEON / SYNTH / TEMPLE

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
OUT = os.path.join(ROOT, "out")
NAME = "boss_v3"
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


# ---------- coreografia (v3: os 4 a lutar ao mesmo tempo, o vídeo todo) ----------
T_BLOCK = DROP
T_LEAP = 23.95
T_FINAL = [b for b in BEATS if b > 24.7][0]
T_BOOM = [b for b in BEATS if b > T_FINAL + 0.3][0]
T_B2 = 26.0
T_CHARGE = 27.45
T_JUMP = 29.35
T_TITLE2 = 28.0
T_EGO_DOWN = 9.7            # o monstro esmaga o EGO
T_EGO_UP = 18.3
T_MOT_OUT = 7.6             # a MOTIVATION é varrida
T_MOT_BACK = 25.6
T_OBS_DOWN = 15.7

# geometria de referência (monstro de pé)
G0 = B.geometry(GY, x=BX, scale=BS)
CHEST = G0["CR"]
SHIN = ((G0["kF"][0] + G0["fF"][0]) / 2 - 6, (G0["kF"][1] + G0["fF"][1]) / 2)
HEAD = (G0["Hd"][0] + 6, G0["Hd"][1] + 10)
TGT = {"chest": CHEST, "shin": SHIN, "head": HEAD, "knee": (G0["kF"][0] - 8, G0["kF"][1])}
HX = SHIN[0] - 46 * K / 1.25      # onde o boneco fica a bater
X0 = 250.0

WIND = {"jab": 0.10, "cross": 0.14, "kick": 0.2, "upper": 0.18, "spin": 0.3, "slam": 0.34, "fast": 0.06}
REC = {"jab": 0.16, "cross": 0.18, "kick": 0.22, "upper": 0.2, "spin": 0.25, "slam": 0.3, "fast": 0.08}


def ev(t, kind, dmg, tgt="chest", side="R", big=False):
    return dict(t=t, kind=kind, dmg=dmg, tgt=tgt, side=side, big=big)


def _cycle(t0, t1, step, kinds, dmg, tgts=("chest",), big_every=0):
    out, k, t = [], 0, t0
    while t < t1:
        kd = kinds[k % len(kinds)]
        out.append(ev(t, kd, dmg, tgts[k % len(tgts)], "R" if k % 2 == 0 else "L",
                      big=bool(big_every) and k % big_every == big_every - 1))
        t += step
        k += 1
    return out


def _norm(events, t_a, t_b, total):
    sel = [e for e in events if t_a <= e["t"] < t_b]
    s = sum(e["dmg"] for e in sel) or 1
    for e in sel:
        e["dmg"] *= total / s


def build_attacks():
    A = {}
    # MOTIVATION: começa a todo o gás, perde força e é varrida
    m = _cycle(0.55, 4.0, 0.25, ["jab", "cross", "jab", "upper", "kick"], 1.2, ("chest", "chest", "shin", "chest", "knee"), 5)
    m += _cycle(4.3, 7.2, 0.6, ["jab", "jab", "cross"], 0.5, ("shin",))
    m += [ev(26.35, "jab", 1, "shin"), ev(26.75, "cross", 1, "chest", "L")]
    A["MOTIVATION"] = m
    # EGO: golpes vistosos, pára para se exibir
    e = [ev(1.6, "spin", 3, "chest", big=True), ev(2.0, "jab", 2), ev(2.3, "cross", 2, side="L"),
         ev(3.7, "spin", 3, big=True), ev(4.1, "upper", 3, big=True), ev(4.5, "kick", 2, "knee"),
         ev(7.0, "spin", 3, big=True), ev(7.4, "jab", 2), ev(7.7, "cross", 2, side="L"), ev(8.3, "slam", 4, "head", big=True)]
    bb = beats_in(19.3, 27.9)[::2]
    e += [ev(b, ["jab", "cross", "upper"][k % 3], 1.6, "chest", "R" if k % 2 == 0 else "L", big=(k % 3 == 2))
          for k, b in enumerate(bb) if not (22.6 < b < 23.3)]
    A["EGO"] = e
    # OBSESSION: sem parar, mais e mais
    o = _cycle(0.4, 7.75, 1 / 6, ["fast"], 0.4, ("chest", "shin", "chest", "knee"))
    o += _cycle(8.7, 13.0, 1 / 6, ["fast", "fast", "fast", "fast", "fast", "upper"], 0.5, ("chest", "shin", "head"), 0)
    o += _cycle(13.1, 15.6, 0.36, ["jab", "cross"], 0.6, ("shin",))
    _norm(o, 0, DROP, 55)
    post = [b + PER / 2 for b in beats_in(17.9, 23.6) if not (21.4 < b + PER / 2 < 22.2)]
    o += [ev(t, ["cross", "upper", "kick", "jab"][k % 4], 1, ["chest", "chest", "knee", "chest"][k % 4],
             "R" if k % 2 == 0 else "L", big=(k % 4 == 1)) for k, t in enumerate(post)]
    _norm(o, DROP, T_LEAP, 37)
    o.append(ev(T_FINAL, "slam", 8, "chest", big=True))
    A["OBSESSION"] = o
    # DISCIPLINE: o mesmo golpe, no mesmo ponto, ao ritmo (antes do drop a cada 2 batidas)
    d = [ev(b, "jab", 1.5, "chest") for b in beats_in(0.6, 16.4)[::2] if not (11.9 < b < 12.5)]
    _norm(d, 0, DROP, 25)
    dpost = [b for b in beats_in(17.4, 23.9) if not (20.75 < b < 21.15)]
    d += [ev(b, "cross" if k % 2 == 0 else "jab", 1, "chest", "R" if k % 2 == 0 else "L", big=(k % 4 == 3))
          for k, b in enumerate(dpost)]
    _norm(d, DROP, T_LEAP, 67)
    d.append(ev(T_FINAL, "slam", 8, "chest", big=True))
    A["DISCIPLINE"] = d
    return A


ATK = build_attacks()
for _n in ATK:
    ATK[_n].sort(key=lambda e: e["t"])

# contra-ataques do monstro: (t do golpe, tipo) e reação do boneco (t, tipo, deslocamento)
COUNTERS = {"MOTIVATION": [(T_MOT_OUT, "swipe")],
            "EGO": [(5.9, "swipe"), (T_EGO_DOWN, "smash"), (23.0, "swipe")],
            "OBSESSION": [(8.0, "swipe"), (DROP, "smash"), (21.8, "swipe")],
            "DISCIPLINE": [(12.2, "swipe"), (DROP, "block"), (20.95, "swipe")]}
REACT = {"EGO": [(5.9, "hit", 55), (23.0, "block", 12)],
         "OBSESSION": [(8.0, "hit", 95), (21.8, "hit", 75)],
         "DISCIPLINE": [(12.2, "block", 10), (20.95, "duck", 0)]}

# taunts dos monstros cujos bonecos estão no chão (ação nas faixas paradas)
TAUNT = {"EGO": (10.6, T_EGO_UP - 0.3), "MOTIVATION": (8.6, T_MOT_BACK)}


def hp_events(name):
    return [(e["t"], e["dmg"]) for e in ATK[name]]


def hp_at(name, t):
    if t < 1.0:
        start = 100 * smooth(clamp((t - 0.1) / 0.8))
    else:
        start = 100
    dmg = sum(e["dmg"] for e in ATK[name] if e["t"] <= t)
    v = start - dmg if t >= 1.0 else min(start, 100 - dmg)
    if name in ("OBSESSION", "DISCIPLINE") and t >= T_FINAL:
        return 0.0
    return max(0.0 if name in ("OBSESSION", "DISCIPLINE") else 1.0, v)


def hits(name):
    return ATK[name]


def hitstop(name, t):
    """Pausa de impacto: congela a animação do boneco 2–3 frames depois de cada golpe."""
    for e in ATK[name]:
        st = 0.1 if e["big"] else (0.0 if e["kind"] == "fast" else 0.05)
        if e["t"] <= t < e["t"] + st:
            return e["t"]
    return t


# ---------- monstros ----------
def _idle_hand(t, ph=0.0):
    return L(-290 + 14 * math.sin(t * 1.7 + ph), -350 + 12 * math.sin(t * 2.4 + ph))


def _path(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t0 <= t < t1:
            u = smooth((t - t0) / (t1 - t0))
            return (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u))
    return keys[-1][1]


def _lin(a, b, k):
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))


def counter_hand(name, t, hand):
    for tc, kind in COUNTERS[name]:
        if kind == "swipe" and tc - 0.4 <= t < tc + 0.6:
            back, far = L(140, -300), L(-860, -170)
            if t < tc - 0.08:
                return _path(t, [(tc - 0.4, hand), (tc - 0.08, back)])
            if t < tc + 0.06:
                k = (t - tc + 0.08) / 0.14
                p = _lin(back, far, k)
                return (p[0], p[1] - 16 * math.sin(math.pi * k))
            return _path(t, [(tc + 0.06, far), (tc + 0.6, hand)])
        if kind in ("smash", "block") and tc - 1.0 <= t < tc + 0.9:
            top = L(60, -990)
            low = L(-560, -70) if kind == "smash" else L(-520, -330)
            if t < tc - 0.25:
                p = _path(t, [(tc - 1.0, hand), (tc - 0.25, top)])
                return (p[0], p[1] + 1.2 * math.sin(t * 40))
            if t < tc:
                return _lin(top, low, ((t - tc + 0.25) / 0.25) ** 2)
            if kind == "block":
                return _path(t, [(tc, low), (tc + 0.25, L(120, -780)), (tc + 0.9, hand)])
            return _path(t, [(tc, low), (tc + 0.3, low), (tc + 0.9, hand)])
    return hand


def boss_params(name, t):
    ph = NAMES.index(name) * 1.3
    rise = 1.0
    if t < 1.0:
        u = clamp((t + 0.25 - 0.06 * NAMES.index(name)) / 1.0)
        rise = 1 - (1 - u) ** 3 * (1 - 2.2 * u * (1 - u))
    hand = _idle_hand(t, ph)
    back = None
    if 0.3 < t < 1.2:                                       # rugido ao sair
        k = ramp(t, 0.3, 0.55) * (1 - ramp(t, 0.85, 1.2))
        hand = _lin(hand, L(60, -980), k)
        back = _lin(L(260, -150), L(380, -900), k)
    if name in TAUNT and TAUNT[name][0] <= t < TAUNT[name][1]:   # bate no peito / ri-se ao ritmo
        bi = SYNC.beat_index(t)
        b0 = BEATS[bi] if bi >= 0 else 0
        k = math.exp(-max(0, t - b0) / 0.18)
        if bi % 4 < 2:
            hand = _lin(_idle_hand(t, ph), L(-120, -640), 0.6 + 0.4 * k)
            back = _lin(L(260, -150), L(250, -700), 0.5 + 0.5 * k)
        else:
            hand = _lin(_idle_hand(t, ph), L(40, -1000), k)
            back = _lin(L(260, -150), L(380, -950), k)
    hand = counter_hand(name, t, hand)
    if name in ("OBSESSION", "DISCIPLINE") and DROP + 0.9 <= t < T_FINAL:
        if not any(abs(t - tc) < 0.6 for tc, _ in COUNTERS[name] if tc > DROP + 0.5):
            hand = L(150 + 15 * math.sin(t * 2 + ph), -560 + 10 * math.sin(t * 3))   # atordoado
    rear = 0.0
    if name in ("OBSESSION", "DISCIPLINE") and t >= T_FINAL:
        rear = 0.9 * smooth((t - T_FINAL) / 0.35)
        hand = _path(t, [(T_FINAL, hand), (T_FINAL + 0.4, L(-120, -1000))])
        back = L(380, -950)
    fl = 0.0
    for e in ATK[name]:
        if 0 <= t - e["t"] < 0.4:
            fl += (0.5 + 0.25 * e["dmg"] + (1.2 if e["big"] else 0)) * math.exp(-(t - e["t"]) / 0.08)
    if name == "DISCIPLINE" and 0 <= t - T_BLOCK < 0.6:
        fl += 2.0 * math.exp(-(t - T_BLOCK) / 0.15)
    return dict(rise=rise, crouch=0.0, rear=rear, hand=hand, back_hand=back, flinch=min(fl, 3.0),
                breath=math.sin(t * 2.4 + ph), x=BX, scale=BS)


def boss_flash(name, t):
    f = 0.0
    for e in ATK[name]:
        if 0 <= t - e["t"] < 0.2:
            f = max(f, (0.55 if e["big"] else 0.3 + 0.03 * e["dmg"]) * math.exp(-(t - e["t"]) / 0.05))
    return min(f, 0.8)


def crack_level(name, t):
    if name not in ("DISCIPLINE", "OBSESSION", "EGO"):
        return 0.0
    return clamp((100 - hp_at(name, t)) / 100) * (0.95 if name != "EGO" else 0.5)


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


def _build(hip, lean, feet, hands, head_lean=None):
    neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
    head = S.v_add(neck, S.v_mul(S.dirv((lean - 8) if head_lean is None else head_lean), S.HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    for s, ft in zip(("L", "R"), feet):
        kn, f = S.ik2(hip, ft, S.THIGH, S.SHIN, bend=-1)
        p["knee" + s], p["foot" + s] = kn, f
    for s, hd in zip(("L", "R"), hands):
        el, h = S.ik2(neck, hd, S.UPPER, S.FORE, bend=1)
        p["elb" + s], p["hand" + s] = el, h
    return p


def guard_pose(x, t, tense=0.0, crouch=0.0):
    b = 2.0 * K * math.sin(t * 2 * math.pi / PER)               # balanço ao ritmo
    hip = (x, GY - (44 - 6 * crouch) * K + abs(b) * 0.5)
    neck = S.v_add(hip, S.v_mul(S.dirv(10 + 10 * crouch), S.TORSO))
    return _build(hip, 10 + 10 * crouch, [(x - 13 * K, GY), (x + 13 * K, GY)],
                  [(neck[0] + 14 * K, neck[1] + (8 - 4 * tense) * K), (neck[0] + 22 * K, neck[1] + (2 - 4 * tense) * K)])


def attack_pose(e, x, t):
    """Golpe com antecipação (puxar atrás), impacto no alvo e recuperação. t relativo ao golpe."""
    kind, side = e["kind"], e["side"]
    tg = TGT[e["tgt"]]
    w, r = WIND[kind], REC[kind]
    d = t - e["t"]
    if d < 0:
        u = -smooth(-d / w) if d > -w else -1.0
        u = -(1 - smooth(1 + d / w))           # -1 no início da antecipação -> 0 no impacto
    else:
        u = smooth(d / r)                      # 0 no impacto -> 1 recuperado
    ext = (1 + u) if u < 0 else (1 - u)        # 0..1..0 (extensão)
    ext = ext ** (3 if u < 0 else 1)
    back = clamp(-u * 2) if u < 0 else 0       # puxar atrás
    other = "L" if side == "R" else "R"
    if kind in ("jab", "cross", "fast"):
        step = (10 if kind == "cross" else 6) * K * ext
        hip = (x + step - 4 * K * back, GY - 43 * K)
        lean = 8 + (24 if kind == "cross" else 16) * ext - 8 * back
        neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
        pulled = (neck[0] - 6 * K * back + 6 * K, neck[1] + 10 * K)
        strike = _lin(pulled, tg, ext)
        guard = (neck[0] + 14 * K, neck[1] + 6 * K)
        hands = {side: strike, other: guard}
        return _build(hip, lean, [(x - 14 * K, GY), (x + 14 * K + step * 0.6, GY)], [hands["L"], hands["R"]])
    if kind == "upper":
        hip = (x + 8 * K * ext, GY - (36 + 12 * ext) * K - 10 * ext)
        lean = 18 - 14 * ext + 10 * back
        neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
        low = (neck[0] + 6 * K, neck[1] + 26 * K)
        hands = {side: _lin(low, (tg[0] - 4, tg[1] - 10), ext), other: (neck[0] + 14 * K, neck[1] + 6 * K)}
        return _build(hip, lean, [(x - 12 * K, GY), (x + 14 * K, GY - 6 * ext)], [hands["L"], hands["R"]])
    if kind in ("kick", "spin"):
        hip = (x - 6 * K * ext, GY - 46 * K)
        lean = -12 * ext + 4
        neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
        chamber = (x + 16 * K, GY - 34 * K)
        foot = _lin(chamber, (tg[0] + 4, tg[1] + 4), ext) if u >= -0.5 else _lin((x + 12 * K, GY), chamber, clamp(back * 2))
        p = _build(hip, lean, [(x - 14 * K, GY), foot],
                   [(neck[0] - 18 * K, neck[1] + 8 * K), (neck[0] + 16 * K, neck[1] + 4 * K)])
        if kind == "spin" and -0.75 < u < -0.25:            # pirueta: de costas a meio da antecipação
            p = S.mirror(p, x)
        return p
    # slam: salta e desce o punho
    air = math.sin(math.pi * clamp((d + w) / (w + r * 0.7)))
    lift = 70 * air
    hip = (x + 6 * K, GY - 44 * K - lift)
    lean = 20 + 12 * ext
    neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
    up = (neck[0] + 4 * K, neck[1] - 30 * K)
    hands = [_lin(up, tg, ext), _lin(up, (tg[0] - 6, tg[1] + 8), ext)]
    return _build(hip, lean, [(x - 10 * K, GY - lift + 4 * K), (x + 12 * K, GY - lift - 6 * K * air)], hands)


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


def leap_pose(x, lift, u, tgt):
    """Salto limpo em frente: joelhos dobrados, punho atrás -> à frente (u 0..1)."""
    hip = (x, GY - 44 * K - lift)
    lean = 25 + 10 * u
    neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
    cock = (neck[0] - 14 * K, neck[1] - 6 * K)
    p = _build(hip, lean, [(x - 16 * K, GY - lift - 6 * K), (x + 10 * K, GY - lift - 16 * K)],
               [_lin(cock, tgt, smooth(u)), (neck[0] + 12 * K, neck[1] + 10 * K)])
    return p


def arms_crossed(x, t):
    p = S.stand_pose(lambda _: GY, x)
    n = p["neck"]
    for sd, dx in (("L", 14), ("R", 18)):
        e, h = S.ik2(n, (n[0] + dx * K, n[1] + 14 * K), S.UPPER, S.FORE, bend=1)
        p["elb" + sd], p["hand" + sd] = e, h
    return S.offset(p, 0, 0.8 * math.sin(t * 2))


def show_off(x, t):
    """De frente para 'a plateia', braços no ar."""
    return S.mirror(S.arms_up(S.stand_pose(lambda _: GY, x), t, spread=1.25), x)


def react_offset(name, t):
    """Deslocamento x e pose especial das reações aos contra-ataques."""
    for tr, kind, dx in REACT.get(name, []):
        if kind == "hit" and tr <= t < tr + 0.95:
            if t < tr + 0.45:
                u = (t - tr) / 0.45
                return -dx * smooth(u), ("fly", u)
            u = (t - tr - 0.45) / 0.5
            return -dx * (1 - smooth(u)), ("run", u)
        if kind == "block" and tr - 0.12 <= t < tr + 0.35:
            return -dx * smooth(clamp((t - tr) / 0.15)) * (1 - smooth(clamp((t - tr - 0.15) / 0.2))), ("block", 0)
        if kind == "duck" and tr - 0.16 <= t < tr + 0.14:
            return 0.0, ("duck", 0)
    return 0.0, None


def fight_pose(name, x, t):
    """Pose de combate genérica: reação > golpe > guarda."""
    dx, re = react_offset(name, t)
    xx = x + dx
    if re:
        kind, u = re
        if kind == "fly":
            q = S.offset(guard_pose(0, t), xx, -30 * math.sin(math.pi * u))
            return rot_pose(q, (xx, GY - 40), -0.9 * math.sin(math.pi * u))
        if kind == "run":
            return S.run_pose(GY, xx, t * 2 * math.pi * 3.2, lean=22)
        if kind == "block":
            return block_pose(xx, 0.6)
        if kind == "duck":
            return guard_pose(xx, t, crouch=1.0)
    te = hitstop(name, t)
    best = None
    for e in ATK[name]:
        if e["t"] - WIND[e["kind"]] <= te <= e["t"] + REC[e["kind"]]:
            if best is None or abs(te - e["t"]) < abs(te - best["t"]):
                best = e
    if best is not None:
        return attack_pose(best, xx, te)
    return guard_pose(xx, t)


def pose_of(name, t):
    """(pose ou None, alpha, glow, caído?)."""
    if name == "MOTIVATION":
        if t < 0.5:
            x = lerp(HX - 120, HX, smooth(t / 0.5))
            return S.run_pose(GY, x, t * 2 * math.pi * 3, lean=18), 1, 1.0, False
        if t < T_MOT_OUT:
            p = fight_pose(name, HX, t)
            if 4.3 <= t:                                        # cansada: mais curvada e lenta
                tired = smooth((t - 4.3) / 1.0)
                q = S.hands_on_knees_pose(GY, HX, t, breath=1.4)
                near = any(abs(t - e["t"]) < 0.2 for e in ATK[name])
                if not near:
                    p = S.blend(p, q, 0.75 * tired)
            return p, 1, 1.0 - 0.3 * clamp((t - 4.3) / 2), False
        if t < T_MOT_OUT + 0.65:
            u = (t - T_MOT_OUT) / 0.65
            x = lerp(HX, SAFE_L + 20, u)
            y = GY - 110 * math.sin(math.pi * min(1, u * 1.05))
            q = S.offset(S.sit_pose(lambda _: GY, 0), x, y - GY)
            return rot_pose(q, (x, y - 20), -u * 2 * math.pi), 1, 0.8, False
        if t < 10.2:
            return S.sit_pose(lambda _: GY, SAFE_L + 20), 1, 0.6, True
        if t < 11.4:
            u = (t - 10.2) / 1.2
            x = lerp(SAFE_L + 20, -70, u)
            return S.mirror(S.walk_pose(GY, x, u * 9, slump=0.8), x), 1, 0.5, True
        if t < T_MOT_BACK:
            return None, 0, 0, True
        if t < 26.2:
            x = lerp(-60, HX, smooth((t - T_MOT_BACK) / 0.6))
            return S.run_pose(GY, x, t * 2 * math.pi * 3, lean=18), 1, 1.0, False
        return fight_pose(name, HX, t), 1, 1.0, False

    if name == "EGO":
        if t < 0.9:
            return arms_crossed(HX - 40, t), 1, 0.9, False
        if t < 1.25:
            return S.blend(arms_crossed(HX - 40, t), guard_pose(HX, t), smooth((t - 0.9) / 0.35)), 1, 0.9, False
        for a, b in ((2.55, 3.4), (4.85, 5.55), (8.65, T_EGO_DOWN - 0.2)):      # exibe-se
            if a <= t < b:
                k = min(smooth((t - a) / 0.15), 1 - smooth((t - b + 0.15) / 0.15))
                return S.blend(guard_pose(HX, t), show_off(HX, t), k), 1, 1.1, False
        if T_EGO_DOWN - 0.2 <= t < T_EGO_DOWN:
            return S.blend(show_off(HX, t), S.stand_pose(lambda _: GY, HX), smooth((t - T_EGO_DOWN + 0.2) / 0.15)), 1, 1, False
        if T_EGO_DOWN <= t < T_EGO_UP:
            q = S.prone_pose(GY, HX - 20)
            sq = 1 - 0.25 * math.exp(-max(0, t - T_EGO_DOWN) / 0.15)
            return {k: (v[0], GY - (GY - v[1]) * sq) for k, v in q.items()}, 1, 0.55, True
        if T_EGO_UP <= t < T_EGO_UP + 0.5:
            return S.blend(S.prone_pose(GY, HX - 20), guard_pose(HX, t), smooth((t - T_EGO_UP) / 0.5)), 1, 0.9, False
        return fight_pose(name, HX, t), 1, 1.0, False

    if name == "OBSESSION":
        if t < 0.35:
            x = lerp(HX - 140, HX, smooth(t / 0.35))
            return S.run_pose(GY, x, t * 2 * math.pi * 4, lean=26), 1, 1.1, False
        if t < 13.0:
            return fight_pose(name, HX, t), 1, 1.1, False
        if t < T_OBS_DOWN:
            a = 0.45 + 0.55 * (random.Random(int(t * FPS)).random() > 0.3 * smooth((t - 13) / 2))
            return fight_pose(name, HX, t), a, 0.85, False
        if t < DROP:
            u = smooth((t - T_OBS_DOWN) / 0.4)
            a = 0.35 + 0.65 * (random.Random(int(t * FPS) + 3).random() > 0.4)
            return S.blend(guard_pose(HX, t), S.kneel_pose(GY, HX), u), a, 0.6, False
        if t < DROP + 0.4:                                  # esquiva-se a rolar para trás
            u = (t - DROP) / 0.4
            x = lerp(HX, HX - 70, smooth(u))
            q = S.offset(S.kneel_pose(GY, 0), x, -40 * math.sin(math.pi * u))
            return rot_pose(q, (x, GY - 25), -2 * math.pi * smooth(u)), 1, 1.1, False
        if t < DROP + 0.75:
            return S.blend(S.kneel_pose(GY, HX - 70), guard_pose(HX, t), smooth((t - DROP - 0.4) / 0.35)), 1, 1.1, False
        if t < T_LEAP:
            return fight_pose(name, HX, t), 1, 1.15, False
        if t < T_FINAL + 0.05:                              # golpe final em dupla
            u = (t - T_LEAP) / (T_FINAL - T_LEAP)
            lift = 95 * math.sin(math.pi * clamp(u * 0.9))
            return leap_pose(lerp(HX - 10, HX + 5, u), lift, smooth((u - 0.5) / 0.5), CHEST), 1, 1.3, False
        if t < T_FINAL + 0.5:
            u = (t - T_FINAL - 0.05) / 0.45
            p = leap_pose(HX + 5, 25 * (1 - u), 1 - u, CHEST)
            return S.blend(p, S.hands_on_knees_pose(GY, HX - 10, t), smooth(u)), 1, 1.1, False
        if t < 26.6:
            return S.hands_on_knees_pose(GY, HX - 10, t, breath=1.3), 1, 0.9, False
        if t < T_CHARGE:
            return S.blend(S.hands_on_knees_pose(GY, HX - 10, t), guard_pose(HX - 10, t, 1),
                           smooth((t - 26.6) / 0.35)), 1, 1.0, False
        if t < T_JUMP:
            u = (t - T_CHARGE) / (T_JUMP - T_CHARGE)
            x = lerp(HX - 10, B2X - 230, smooth(u) * 0.3 + u * 0.7)
            return S.run_pose(GY, x, (t - T_CHARGE) * 2 * math.pi * 3.2, lean=24), 1, 1.25, False
        u = (t - T_JUMP) / 0.65
        x = B2X - 230 + 90 * u
        lift = 110 * math.sin(math.pi * 0.5 * min(1.0, u * 1.2))
        return leap_pose(x, lift, u, (x + 80, GY - 150 - lift * 0.6)), 1, 1.35, False

    # DISCIPLINE
    if t < 0.5:
        return S.blend(S.stand_pose(lambda _: GY, HX), guard_pose(HX, t), smooth(t / 0.5)), 1, 0.85, False
    if t < 16.75:
        return fight_pose(name, HX, t), 1, 0.85, False
    if t < T_BLOCK - 0.05:
        return S.blend(guard_pose(HX, t), block_pose(HX, 0.3), smooth((t - 16.75) / 0.15)), 1, 1.0, False
    if t < T_BLOCK + 0.42:
        return block_pose(HX, math.exp(-(t - T_BLOCK) / 0.12)), 1, 1.3, False
    if t < DROP + 0.5:
        return S.blend(block_pose(HX, 0), guard_pose(HX, t), smooth((t - T_BLOCK - 0.42) / 0.08)), 1, 1.1, False
    if t < T_LEAP:
        return fight_pose(name, HX, t), 1, 1.1, False
    if t < T_FINAL + 0.05:
        u = (t - T_LEAP) / (T_FINAL - T_LEAP)
        lift = 95 * math.sin(math.pi * clamp(u * 0.9))
        return leap_pose(lerp(HX - 10, HX + 5, u), lift, smooth((u - 0.5) / 0.5), CHEST), 1, 1.3, False
    if t < T_FINAL + 0.6:
        u = (t - T_FINAL - 0.05) / 0.55
        p = leap_pose(HX + 5, 25 * (1 - u), 1 - u, CHEST)
        return S.blend(p, S.kneel_pose(GY, HX - 10), smooth(u)), 1, 1.1, False
    p = S.blend(S.kneel_pose(GY, HX - 10), S.stand_pose(lambda _: GY, HX - 10), smooth((t - T_FINAL - 0.6) / 0.6))
    if t > T_FINAL + 1.6:
        p = S.arms_up(p, t, spread=0.9)
    return p, 1, 1.0, False


THOUGHTS = {
    "EGO": [(0.25, "TOO EASY."), (2.6, "WATCH THIS.", "R"), (8.7, "I DON'T NEED ANYONE."), (T_EGO_UP + 0.6, "FOCUS.")],
    "OBSESSION": [(1.6, "MORE."), (9.0, "AGAIN. AGAIN.", "R"), (22.3, "MORE!", "R"), (26.95, "FINALLY.", "R")],
    "DISCIPLINE": [(2.2, "SAME SPOT."), (12.5, "AGAIN."), (19.4, "SAME SPOT.")],
    "MOTIVATION": [(0.3, "LET'S GO!"), (5.3, "SO TIRED..."), (8.4, "...NEXT TIME."), (T_MOT_BACK + 0.1, "WAIT FOR ME!")],
}

_HEADS = {}


def heads_of(name):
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
    """Faíscas, anel e riscos de impacto + número de dano a saltar."""
    for e in ATK[name]:
        age = t - e["t"]
        if not 0 <= age < 0.8:
            continue
        pt = TGT[e["tgt"]]
        s = 1.6 if e["big"] else (0.5 if e["kind"] == "fast" else 0.9)
        if age < 0.45:
            ring.burst(ctx, gctx, pt[0], pt[1], age, int(e["t"] * 997) + len(name), [col, (1, 1, 1), LIGHT],
                       n=int(8 + 12 * s), speed=(150, 420 * s), life=0.42, grav=300, size=(1.4, 3.4))
        if age < 0.12:
            rad = 8 + 34 * s * (age / 0.12)
            for c, wd in ((gctx, 8), (ctx, 2.6)):
                c.set_source_rgba(*col, 1 - age / 0.12)
                c.set_line_width(wd)
                c.arc(pt[0], pt[1], rad, 0, 2 * math.pi)
                c.stroke()
            if e["big"] or e["kind"] in ("cross", "kick", "spin", "upper", "slam"):
                r = random.Random(int(e["t"] * 1000))
                for _ in range(9 if e["big"] else 5):        # riscos de impacto (estilo manga)
                    ang = r.uniform(0, 2 * math.pi)
                    r0, r1 = 14 + 40 * age / 0.12, 34 + (70 if e["big"] else 40) * (0.4 + age / 0.12)
                    for c, wd in ((gctx, 6), (ctx, 2.2)):
                        c.set_source_rgba(1, 1, 1, 1 - age / 0.12)
                        c.set_line_width(wd)
                        c.move_to(pt[0] + math.cos(ang) * r0, pt[1] + math.sin(ang) * r0)
                        c.line_to(pt[0] + math.cos(ang) * r1, pt[1] + math.sin(ang) * r1)
                        c.stroke()
        dmg = e["dmg"]
        if dmg >= 1.0 or e["big"]:                            # número de dano
            txt = f"-{max(1, round(dmg))}%"
            u = age / 0.8
            sc = neon.pop(age, 0.18) * (1.25 if e["big"] else 0.9)
            r = random.Random(int(e["t"] * 777))
            x = pt[0] + r.uniform(-30, 20)
            y = pt[1] - 30 - 50 * u
            a = 1 - smooth((u - 0.6) / 0.4)
            for c in (ctx, gctx):
                c.save()
                c.translate(x, y)
                c.scale(sc, sc)
            draw_text(ctx, txt, 2, 3, 30, (0, 0, 0, 0.75 * a), 1.5, "center")
            draw_text(gctx, txt, 0, 0, 30, (*col, 0.9 * a), 1.5, "center")
            draw_text(ctx, txt, 0, 0, 30, (*[v + (1 - v) * 0.45 for v in col], a), 1.5, "center")
            for c in (ctx, gctx):
                c.restore()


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
    if 2.4 <= t < 6.4:
        return "WHO WINS? COMMENT", 2.4
    return "ROUND 1", 0.0 if t < 2.4 else 6.4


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
    evs = [(tc, 10 if kind != "swipe" else 5) for tc, kind in COUNTERS[name]]
    evs += [(e["t"], 6 if e["big"] else 1.5) for e in ATK[name] if e["kind"] != "fast"]
    if name in ("OBSESSION", "DISCIPLINE"):
        evs += [(T_FINAL, 10), (T_BOOM, 12)]
    for tt, s in evs:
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
        col = GOLD if (big or lab.startswith("WHO")) else (0.97, 0.97, 0.97)
        jit = (lambda i: (rnd.uniform(-1.4, 1.4), rnd.uniform(-1.4, 1.4))) if tense > 0 else None
        draw_text(gctx, lab, W / 2, 330 + size * 0.35, size, (*(GOLD if big else (0.75, 0.85, 1.0)), 0.5 + 0.5 * pulse), 4, "center")
        draw_text(ctx, lab, W / 2 + 3, 334 + size * 0.35, size, (0, 0, 0, 0.6), 4, "center")
        draw_text(ctx, lab, W / 2, 330 + size * 0.35, size, (*col, 1), 4, "center", jitter=jit)
        if lab.startswith("WHO"):                           # seta a apontar para os comentários
            wl = text_width(ctx, lab, size, 4)
            ax, ay = W / 2 + wl / 2 + 28, 330
            bob = 5 * math.sin(t * 9)
            ctx.set_source_rgba(*GOLD, 1)
            ctx.move_to(ax - 9, ay - 14 + bob)
            ctx.line_to(ax + 9, ay - 14 + bob)
            ctx.line_to(ax + 9, ay + 2 + bob)
            ctx.line_to(ax + 18, ay + 2 + bob)
            ctx.line_to(ax, ay + 20 + bob)
            ctx.line_to(ax - 18, ay + 2 + bob)
            ctx.line_to(ax - 9, ay + 2 + bob)
            ctx.close_path()
            ctx.fill()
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
        if BG == "CITY":
            draw_scene(ctx, gctx, i, col, lp, t, bi)
        else:
            lanes_bg.OPTIONS[BG](ctx, gctx, i, col, lp, t, bi, LH, GY, DROP)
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
            fw = boss_flash(name, t)
            bcol = tuple(lerp(v, 1.0, fw) for v in BOSS)
            B.draw(ctx, gctx, g, bcol, glow=(0.75 + 0.6 * lp) * (1 + 0.6 * spread) + 1.5 * fw, eyes=eyes, eye_col=EYE,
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
                rad = 80 + 600 * light
                rg = cairo.RadialGradient(cx, cy, 0, cx, cy, rad)
                rg.add_color_stop_rgba(0, *LIGHT, 0.6 * light)
                rg.add_color_stop_rgba(0.35, *col, 0.22 * light)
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
        for tc, kind in COUNTERS[name]:
            if kind == "smash":
                dust(ctx, gctx, t, HX - 80, HX + 40, tc, 20 + i, BOSS, n=30, life=0.8)
                neon.shockwave(ctx, gctx, HX - 15, GY, (t - tc) / 0.5, BOSS, 0.25)
            if kind == "swipe" and 0 <= t - tc < 0.25:            # rasto da patada
                a = 1 - (t - tc) / 0.25
                for c, wd in ((gctx, 18), (ctx, 4)):
                    c.set_source_rgba(*BOSS, 0.7 * a)
                    c.set_line_width(wd)
                    c.arc(BX - 40, GY - 150, 150, math.pi * 0.62, math.pi * 1.05)
                    c.stroke()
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
        if name == "OBSESSION" and T_CHARGE <= t < T_JUMP + 0.6:
            x = pose_of(name, t)[0]["hip"][0]
            streak(x - 200, x - 10, 0.8)

        if p is not None:
            S.draw_figure(ctx, p, color=col, glow=(*col, pg * (1 + 0.6 * lp)), gctx=gctx, alpha=pa)
            if name == "MOTIVATION" and 4.5 < t < T_MOT_OUT:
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
        dim = 0.22 if frozen else 0.0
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
            hit_fl = max([math.exp(-(t - e["t"]) / 0.08) for e in ATK[name] if 0 <= t - e["t"] < 0.3] or [0])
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
