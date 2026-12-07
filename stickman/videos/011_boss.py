"""#011 "WHO DEFEATS THE FINAL BOSS?" — estilo das 4 FAIXAS (como o #004 run), fundo de masmorra
(`lib/lanes_bg.py`), cada personagem contra o seu próprio FEARS (monstro néon de `lib/boss.py`, ~1,5x o boneco).

Faixas (de cima para baixo): EGO (azul elétrico), OBSESSION (dourado-laranja), DISCIPLINE (dourado calmo),
MOTIVATION (azul). Nome no canto e barra "FEARS ███ %" por baixo do chão. Margens laterais de segurança
(o YouTube corta as laterais): nada importante fora de x 60..880. Os 4 lutam AO MESMO TEMPO o vídeo todo.

v4 (pedido do dono): MOTIVATION aguenta até ~15 s (varrida, fica sentada, volta no fim "WAIT FOR ME!");
EGO exibe-se até ao fim e aos ~22,6 s (FEARS a 10 %) leva uma pancada, voa para trás e fica partido no chão
("K.O."); OBSESSION cai de joelhos antes do drop, rola, levanta-se ("NOT DONE YET.") e destrói o FEARS aos
~23,5 s; depois corre (o percurso avança, `scroll_o`) até ao DREAMS (mesmo tamanho, verde-menta) e luta com
ele até ao corte seco a meio do salto; DISCIPLINE (o mesmo golpe no mesmo ponto) só o destrói aos ~28,1 s.
Zooms rápidos nos momentos-chave (`ZOOMS`: só a zona das faixas, título fixo). Drop 17,00 s (Stakillaz a
começar aos 3,97 s).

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
NAME = "boss_v4"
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


# ---------- coreografia (v4) ----------
# EGO perde aos ~22,6 s (boss a 10 %), OBSESSION destrói o FEARS aos ~23,5 s e corre até ao DREAMS,
# DISCIPLINE só o destrói aos ~28,1 s; MOTIVATION aguenta até aos ~15 s.
def _beat(t):
    return min(BEATS, key=lambda b: abs(b - t))


T_BLOCK = DROP
T_EGO_HIT = _beat(22.55)                 # o FEARS acerta no EGO (que se está a exibir)
T_EGO_LAND = T_EGO_HIT + 0.6
T_MOT_OUT = 15.2                         # a MOTIVATION é varrida
T_MOT_SIT = T_MOT_OUT + 0.65
T_MOT_UP = 25.2
T_MOT_BACK = 25.55
T_OBS_DOWN = 15.7
T_FIN = {"OBSESSION": _beat(23.5), "DISCIPLINE": _beat(28.14)}
T_BOOMS = {n: [b for b in BEATS if b > v + 0.3][0] for n, v in T_FIN.items()}
T_LEAPS = {n: v - 0.55 for n, v in T_FIN.items()}
T_RUN = T_BOOMS["OBSESSION"] + 0.28      # o percurso começa a avançar
T_ARRIVE = T_RUN + 2.05                  # chega ao DREAMS
RUN_D = 900.0                            # distância percorrida (px)
T_JUMP = 29.35
T_TITLE2 = T_BOOMS["DISCIPLINE"] + 0.12
XE_LAND = 250.0                          # onde o EGO fica no chão
DREAMS = (0.40, 1.0, 0.66)
DREAMS_EYE = (1.0, 0.85, 0.35)

# geometria de referência (monstro de pé)
G0 = B.geometry(GY, x=BX, scale=BS)
CHEST = G0["CR"]
SHIN = ((G0["kF"][0] + G0["fF"][0]) / 2 - 6, (G0["kF"][1] + G0["fF"][1]) / 2)
HEAD = (G0["Hd"][0] + 6, G0["Hd"][1] + 10)
TGT = {"chest": CHEST, "shin": SHIN, "head": HEAD, "knee": (G0["kF"][0] - 8, G0["kF"][1])}
HX = SHIN[0] - 46 * K / 1.25
X0 = 250.0

WIND = {"jab": 0.10, "cross": 0.14, "kick": 0.2, "upper": 0.18, "spin": 0.3, "slam": 0.34, "fast": 0.06}
REC = {"jab": 0.16, "cross": 0.18, "kick": 0.22, "upper": 0.2, "spin": 0.25, "slam": 0.3, "fast": 0.08}


def scroll_o(t):
    """Quanto o cenário da OBSESSION já deslizou (px)."""
    if t <= T_RUN:
        return 0.0
    if t >= T_ARRIVE:
        return RUN_D
    return RUN_D * smooth((t - T_RUN) / (T_ARRIVE - T_RUN))


def ev(t, kind, dmg, tgt="chest", side="R", big=False):
    return dict(t=t, kind=kind, dmg=dmg, tgt=tgt, side=side, big=big)


def _cycle(t0, t1, step, kinds, dmg, tgts=("chest",), big_every=0):
    out, k, t = [], 0, t0
    while t < t1:
        out.append(ev(t, kinds[k % len(kinds)], dmg, tgts[k % len(tgts)], "R" if k % 2 == 0 else "L",
                      big=bool(big_every) and k % big_every == big_every - 1))
        t += step
        k += 1
    return out


def _norm(events, t_a, t_b, total):
    sel = [e for e in events if t_a <= e["t"] < t_b]
    s = sum(e["dmg"] for e in sel) or 1
    for e in sel:
        e["dmg"] *= total / s


EGO_SHOW = [(2.55, 3.4), (4.85, 5.55), (8.65, 9.5), (13.2, 13.9), (21.85, T_EGO_HIT)]


def build_attacks():
    A = {}
    m = _cycle(0.55, 4.0, 0.25, ["jab", "cross", "jab", "upper", "kick"], 1.2, ("chest", "chest", "shin", "chest", "knee"), 5)
    m += _cycle(4.25, 9.6, 0.42, ["jab", "cross", "kick"], 0.8, ("chest", "shin", "knee"))
    m += _cycle(9.9, 14.9, 0.75, ["jab", "jab", "cross"], 0.4, ("shin",))
    m += [ev(b, ["jab", "cross", "upper"][k % 3], 1, "chest", "R" if k % 2 == 0 else "L")
          for k, b in enumerate(beats_in(26.3, 29.9))]
    A["MOTIVATION"] = m
    e = [ev(1.6, "spin", 3, big=True), ev(2.0, "jab", 2), ev(2.3, "cross", 2, side="L"),
         ev(3.7, "spin", 3, big=True), ev(4.1, "upper", 3, big=True), ev(4.5, "kick", 2, "knee"),
         ev(7.0, "spin", 3, big=True), ev(7.4, "jab", 2), ev(7.7, "cross", 2, side="L"), ev(8.3, "slam", 4, "head", big=True),
         ev(9.8, "spin", 3, big=True), ev(10.2, "jab", 2), ev(10.5, "cross", 2, side="L"), ev(11.0, "upper", 3, big=True),
         ev(11.6, "kick", 2, "knee"), ev(12.2, "spin", 3, big=True), ev(12.7, "slam", 4, "head", big=True),
         ev(14.2, "jab", 2), ev(14.5, "cross", 2, side="L"), ev(15.0, "spin", 3, big=True), ev(15.6, "upper", 3, big=True),
         ev(16.2, "kick", 2, "knee"), ev(16.6, "slam", 4, "head", big=True)]
    kinds = ["spin", "jab", "cross", "slam", "upper", "kick"]
    tg = {"slam": "head", "kick": "knee"}
    e += [ev(b, kinds[k % 6], 2, tg.get(kinds[k % 6], "chest"), "R" if k % 2 == 0 else "L",
             big=kinds[k % 6] in ("spin", "slam", "upper")) for k, b in enumerate(beats_in(17.4, 21.7))]
    _norm(e, 0, T_EGO_HIT, 90)                     # fica com 10 % quando leva a pancada
    A["EGO"] = e
    o = _cycle(0.4, 7.75, 1 / 6, ["fast"], 0.4, ("chest", "shin", "chest", "knee"))
    o += _cycle(9.0, 13.0, 1 / 6, ["fast"] * 5 + ["upper"], 0.5, ("chest", "shin", "head"))
    o += _cycle(13.1, 15.6, 0.36, ["jab", "cross"], 0.6, ("shin",))
    _norm(o, 0, DROP, 55)
    lo = T_LEAPS["OBSESSION"]
    post = sorted(beats_in(17.9, lo - 0.05) + [b + PER / 2 for b in beats_in(17.9, lo - 0.05 - PER / 2)])
    post = [x for x in post if not (20.9 < x < 22.1)]
    k4 = ["cross", "upper", "kick", "jab"]
    o += [ev(x, k4[k % 4], 1, ["chest", "chest", "knee", "chest"][k % 4], "R" if k % 2 == 0 else "L",
             big=(k % 4 == 1)) for k, x in enumerate(post)]
    _norm(o, DROP, lo, 37)
    o.append(ev(T_FIN["OBSESSION"], "slam", 8, "chest", big=True))
    dr = sorted(beats_in(T_ARRIVE + 0.3, T_JUMP - 0.1) + [b + PER / 2 for b in beats_in(T_ARRIVE + 0.3, T_JUMP - 0.1 - PER / 2)])
    o += [ev(x, k4[k % 4], 1.4, ["chest", "chest", "knee", "chest"][k % 4], "R" if k % 2 == 0 else "L",
             big=(k % 4 == 1)) for k, x in enumerate(dr)]
    A["OBSESSION"] = o
    ld = T_LEAPS["DISCIPLINE"]
    d = [ev(b, "jab", 1.5, "chest") for b in beats_in(0.6, 16.4)[::2] if not (11.9 < b < 12.5)]
    _norm(d, 0, DROP, 25)
    dpost = [b for b in beats_in(17.4, ld - 0.05) if not (20.75 < b < 21.15)]
    d += [ev(b, "cross" if k % 2 == 0 else "jab", 1, "chest", "R" if k % 2 == 0 else "L", big=(k % 4 == 3))
          for k, b in enumerate(dpost)]
    _norm(d, DROP, ld, 67)
    d.append(ev(T_FIN["DISCIPLINE"], "slam", 8, "chest", big=True))
    A["DISCIPLINE"] = d
    return A


ATK = build_attacks()
for _n in ATK:
    ATK[_n].sort(key=lambda e: e["t"])

COUNTERS = {"MOTIVATION": [(T_MOT_OUT, "swipe")],
            "EGO": [(5.9, "swipe"), (T_EGO_HIT, "punch")],
            "OBSESSION": [(8.0, "swipe"), (DROP, "smash"), (21.1, "swipe")],
            "DISCIPLINE": [(12.2, "swipe"), (DROP, "block"), (20.95, "swipe")]}
REACT = {"EGO": [(5.9, "hit", 55)],
         "OBSESSION": [(8.0, "hit", 95), (21.1, "hit", 75)],
         "DISCIPLINE": [(12.2, "block", 10), (20.95, "duck", 0)]}
ROAR = {"EGO": [(T_EGO_LAND + 0.15, T_EGO_LAND + 1.5)], "MOTIVATION": [(T_MOT_SIT + 0.1, T_MOT_SIT + 1.4)]}

# zooms nos momentos-chave: (início, fim, faixa, zoom, x do foco)
ZOOMS = [(2.5, 3.35, 0, 1.35, 640), (7.9, 8.95, 1, 1.3, 600), (12.0, 12.75, 2, 1.3, 640),
         (14.95, 15.85, 3, 1.4, 320), (15.95, 16.85, 1, 1.32, 640), (17.4, 18.45, 1, 1.45, 600),
         (19.3, 20.0, 2, 1.3, 640), (22.4, 23.3, 0, 1.45, 430), (23.32, 24.4, 1, 1.4, 640),
         (T_ARRIVE - 0.15, T_ARRIVE + 0.75, 1, 1.35, 640), (T_LEAPS["DISCIPLINE"] - 0.05, T_TITLE2, 2, 1.45, 640)]


def cam_zoom(t):
    """(zoom, x, y) do foco sobre a zona das faixas (o título fica fixo)."""
    if t < 0.8:                                             # gancho: abre a partir de perto
        return 1 + 0.15 * (1 - smooth(t / 0.8)), 640.0, LANE_TOP + 2 * LH
    for t0, t1, lane, z, fx_ in ZOOMS:
        if t0 <= t < t1:
            k = min(smooth((t - t0) / 0.14), 1 - smooth((t - t1 + 0.14) / 0.14))
            zz = z * (1 + 0.05 * (t - t0) / (t1 - t0))
            return 1 + (zz - 1) * k, float(fx_), LANE_TOP + lane * LH + LH * 0.42
    return 1.0, 540.0, 995.0


def fears_events(name):
    cut = T_FIN.get(name, 99)
    return [e for e in ATK[name] if e["t"] <= cut]


def hp_at(name, t):
    start = 100 * smooth(clamp((t - 0.1) / 0.8)) if t < 1.0 else 100
    dmg = sum(e["dmg"] for e in fears_events(name) if e["t"] <= t)
    v = min(start, 100 - dmg)
    if name in T_FIN and t >= T_FIN[name]:
        return 0.0
    return max(1.0, v)


def dreams_hp(t):
    if t < T_ARRIVE - 1.0:
        return 0.0
    fill = 100 * smooth(clamp((t - T_ARRIVE + 1.0) / 0.9))
    dmg = sum(e["dmg"] for e in ATK["OBSESSION"] if T_ARRIVE < e["t"] <= t)
    return max(1.0, fill - dmg)


def hitstop(name, t):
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


def base_hand(name, t):
    """Posição de repouso do braço da frente (contínua: sem saltos)."""
    ph = NAMES.index(name) * 1.3
    hand = _idle_hand(t, ph)
    if name in ("OBSESSION", "DISCIPLINE"):
        stun = L(150 + 15 * math.sin(t * 2 + ph), -560 + 10 * math.sin(t * 3))      # atordoado depois do bloqueio
        hand = _lin(hand, stun, smooth((t - DROP - 0.5) / 0.4))
    for a, b in ROAR.get(name, []):                         # rugido de vitória (sobe e desce suave)
        if a <= t < b:
            k = min(smooth((t - a) / 0.35), 1 - smooth((t - b + 0.45) / 0.45))
            hand = _lin(hand, L(40, -1000), k)
    return hand


def base_back(name, t):
    back = None
    for a, b in ROAR.get(name, []):
        if a <= t < b:
            k = min(smooth((t - a) / 0.35), 1 - smooth((t - b + 0.45) / 0.45))
            back = _lin(L(260, -150), L(380, -950), k)
    return back


def counter_hand(name, t, hand):
    for tc, kind in COUNTERS[name]:
        if kind == "swipe" and tc - 0.4 <= t < tc + 0.6:
            back, far = L(140, -300), L(-860, -170)
            if t < tc - 0.08:
                return _path(t, [(tc - 0.4, base_hand(name, tc - 0.4)), (tc - 0.08, back)])
            if t < tc + 0.06:
                k = (t - tc + 0.08) / 0.14
                p = _lin(back, far, k)
                return (p[0], p[1] - 16 * math.sin(math.pi * k))
            return _lin(far, hand, smooth((t - tc - 0.06) / 0.54))
        if kind == "punch" and tc - 0.35 <= t < tc + 0.8:
            pull, hit = L(230, -560), L(-640, -470)
            if t < tc - 0.07:
                return _path(t, [(tc - 0.35, base_hand(name, tc - 0.35)), (tc - 0.07, pull)])
            if t < tc + 0.03:
                return _lin(pull, hit, (t - tc + 0.07) / 0.1)
            if t < tc + 0.15:
                return hit
            return _lin(hit, hand, smooth((t - tc - 0.15) / 0.65))
        if kind in ("smash", "block") and tc - 1.0 <= t < tc + 0.9:
            top = L(60, -990)
            low = L(-560, -70) if kind == "smash" else L(-520, -330)
            if t < tc - 0.25:
                p = _path(t, [(tc - 1.0, base_hand(name, tc - 1.0)), (tc - 0.25, top)])
                return (p[0], p[1] + 1.2 * math.sin(t * 40) * smooth((t - tc + 1.0) / 0.75))
            if t < tc:
                return _lin(top, low, ((t - tc + 0.25) / 0.25) ** 2)
            if kind == "block":
                mid = L(120, -780)
                if t < tc + 0.25:
                    return _lin(low, mid, smooth((t - tc) / 0.25))
                return _lin(mid, hand, smooth((t - tc - 0.25) / 0.65))
            if t < tc + 0.3:
                return low
            return _lin(low, hand, smooth((t - tc - 0.3) / 0.6))
    return hand


def boss_params(name, t):
    ph = NAMES.index(name) * 1.3
    rise = 1.0
    if t < 1.0:
        u = clamp((t + 0.25 - 0.06 * NAMES.index(name)) / 1.0)
        rise = 1 - (1 - u) ** 3 * (1 - 2.2 * u * (1 - u))
    hand = base_hand(name, t)
    back = base_back(name, t)
    if 0.3 < t < 1.2:                                       # rugido ao sair do chão
        k = ramp(t, 0.3, 0.55) * (1 - ramp(t, 0.85, 1.2))
        hand = _lin(hand, L(60, -980), k)
        back = _lin(L(260, -150), L(380, -900), k)
    hand = counter_hand(name, t, hand)
    rear = 0.0
    if name in T_FIN and t >= T_FIN[name]:
        tf = T_FIN[name]
        rear = 0.9 * smooth((t - tf) / 0.35)
        hand = _lin(counter_hand(name, tf, base_hand(name, tf)), L(-120, -1000), smooth((t - tf) / 0.4))
        back = L(380, -950)
    fl = 0.0
    for e in fears_events(name):
        if 0 <= t - e["t"] < 0.4:
            fl += (0.5 + 0.25 * e["dmg"] + (1.2 if e["big"] else 0)) * math.exp(-(t - e["t"]) / 0.08)
    if name == "DISCIPLINE" and 0 <= t - T_BLOCK < 0.6:
        fl += 2.0 * math.exp(-(t - T_BLOCK) / 0.15)
    return dict(rise=rise, crouch=0.0, rear=rear, hand=hand, back_hand=back, flinch=min(fl, 3.0),
                breath=math.sin(t * 2.4 + ph), x=BX, scale=BS)


def dreams_params(t):
    x = BX + RUN_D - scroll_o(t)
    fl = 0.0
    for e in ATK["OBSESSION"]:
        if e["t"] > T_ARRIVE and 0 <= t - e["t"] < 0.4:
            fl += (0.6 + (1.2 if e["big"] else 0)) * math.exp(-(t - e["t"]) / 0.08)
    hand = (x + (-290 + 14 * math.sin(t * 1.5)) * BS, GY + (-350 + 12 * math.sin(t * 2.1)) * BS)
    if T_ARRIVE - 0.1 < t < T_ARRIVE + 1.0:                  # ruge quando ela chega
        k = min(smooth((t - T_ARRIVE + 0.1) / 0.3), 1 - smooth((t - T_ARRIVE - 0.6) / 0.4))
        hand = _lin(hand, (x + 60 * BS, GY - 980 * BS), k)
    return dict(rise=1.0, crouch=0.0, flinch=min(fl, 3.0), breath=math.sin(t * 2.0), x=x, scale=BS, hand=hand)


def boss_flash(events, t):
    f = 0.0
    for e in events:
        if 0 <= t - e["t"] < 0.2:
            f = max(f, (0.55 if e["big"] else 0.3 + 0.03 * e["dmg"]) * math.exp(-(t - e["t"]) / 0.05))
    return min(f, 0.8)


def crack_level(name, t):
    if name == "MOTIVATION":
        return 0.0
    return clamp((100 - hp_at(name, t)) / 100) * (0.95 if name != "EGO" else 0.6)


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
    b = 2.0 * K * math.sin(t * 2 * math.pi / PER)
    hip = (x, GY - (44 - 6 * crouch) * K + abs(b) * 0.5)
    neck = S.v_add(hip, S.v_mul(S.dirv(10 + 10 * crouch), S.TORSO))
    return _build(hip, 10 + 10 * crouch, [(x - 13 * K, GY), (x + 13 * K, GY)],
                  [(neck[0] + 14 * K, neck[1] + (8 - 4 * tense) * K), (neck[0] + 22 * K, neck[1] + (2 - 4 * tense) * K)])


def attack_pose(e, x, t):
    """Golpe com antecipação (puxar atrás), impacto no alvo e recuperação."""
    kind, side = e["kind"], e["side"]
    tg = TGT[e["tgt"]]
    w, r = WIND[kind], REC[kind]
    d = t - e["t"]
    u = -(1 - smooth(1 + d / w)) if d < 0 else smooth(d / r)
    ext = ((1 + u) ** 3) if u < 0 else (1 - u)
    back = clamp(-u * 2) if u < 0 else 0
    other = "L" if side == "R" else "R"
    if kind in ("jab", "cross", "fast"):
        step = (10 if kind == "cross" else 6) * K * ext
        hip = (x + step - 4 * K * back, GY - 43 * K)
        lean = 8 + (24 if kind == "cross" else 16) * ext - 8 * back
        neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
        pulled = (neck[0] - 6 * K * back + 6 * K, neck[1] + 10 * K)
        hands = {side: _lin(pulled, tg, ext), other: (neck[0] + 14 * K, neck[1] + 6 * K)}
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
    air = math.sin(math.pi * clamp((d + w) / (w + r * 0.7)))     # slam: salta e desce o punho
    lift = 70 * air
    hip = (x + 6 * K, GY - 44 * K - lift)
    lean = 20 + 12 * ext
    neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
    up = (neck[0] + 4 * K, neck[1] - 30 * K)
    return _build(hip, lean, [(x - 10 * K, GY - lift + 4 * K), (x + 12 * K, GY - lift - 6 * K * air)],
                  [_lin(up, tg, ext), _lin(up, (tg[0] - 6, tg[1] + 8), ext)])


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
    hip = (x, GY - 44 * K - lift)
    lean = 25 + 10 * u
    neck = S.v_add(hip, S.v_mul(S.dirv(lean), S.TORSO))
    cock = (neck[0] - 14 * K, neck[1] - 6 * K)
    return _build(hip, lean, [(x - 16 * K, GY - lift - 6 * K), (x + 10 * K, GY - lift - 16 * K)],
                  [_lin(cock, tgt, smooth(u)), (neck[0] + 12 * K, neck[1] + 10 * K)])


def arms_crossed(x, t):
    p = S.stand_pose(lambda _: GY, x)
    n = p["neck"]
    for sd, dx in (("L", 14), ("R", 18)):
        e, h = S.ik2(n, (n[0] + dx * K, n[1] + 14 * K), S.UPPER, S.FORE, bend=1)
        p["elb" + sd], p["hand" + sd] = e, h
    return S.offset(p, 0, 0.8 * math.sin(t * 2))


def show_off(x, t):
    return S.mirror(S.arms_up(S.stand_pose(lambda _: GY, x), t, spread=1.25), x)


def broken_pose(x):
    """Estendido de costas, cabeça para a esquerda (atirado para trás)."""
    return S.mirror(S.supine_pose(GY, x), x)


def react_offset(name, t):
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
            return S.run_pose(GY, lerp(HX - 120, HX, smooth(t / 0.5)), t * 2 * math.pi * 3, lean=18), 1, 1.0, False
        if t < T_MOT_OUT:
            p = fight_pose(name, HX, t)
            if t >= 9.9:                                    # cansada: curvada entre golpes
                near = min([abs(t - e["t"]) for e in ATK[name]] or [9])
                tired = smooth((t - 9.9) / 1.2) * smooth(clamp((near - 0.12) / 0.15))
                p = S.blend(p, S.hands_on_knees_pose(GY, HX, t, breath=1.4), 0.8 * tired)
            return p, 1, 1.0 - 0.3 * clamp((t - 9.9) / 3), False
        if t < T_MOT_SIT:
            u = (t - T_MOT_OUT) / (T_MOT_SIT - T_MOT_OUT)
            x = lerp(HX, SAFE_L + 20, u)
            y = GY - 110 * math.sin(math.pi * min(1, u * 1.05))
            q = S.offset(S.sit_pose(lambda _: GY, 0), x, y - GY)
            return rot_pose(q, (x, y - 20), -u * 2 * math.pi), 1, 0.8, False
        if t < T_MOT_UP:
            return S.offset(S.sit_pose(lambda _: GY, SAFE_L + 20), 0, 1.2 * math.sin(t * 3)), 1, 0.6, True
        if t < T_MOT_BACK:
            return S.blend(S.sit_pose(lambda _: GY, SAFE_L + 20), S.stand_pose(lambda _: GY, SAFE_L + 20),
                           smooth((t - T_MOT_UP) / (T_MOT_BACK - T_MOT_UP))), 1, 0.8, False
        if t < T_MOT_BACK + 0.6:
            x = lerp(SAFE_L + 20, HX, smooth((t - T_MOT_BACK) / 0.6))
            return S.run_pose(GY, x, t * 2 * math.pi * 3, lean=18), 1, 1.0, False
        return fight_pose(name, HX, t), 1, 1.0, False

    if name == "EGO":
        if t < 0.9:
            return arms_crossed(HX - 40, t), 1, 0.9, False
        if t < 1.25:
            return S.blend(arms_crossed(HX - 40, t), guard_pose(HX, t), smooth((t - 0.9) / 0.35)), 1, 0.9, False
        if t >= T_EGO_HIT:                                  # pancada: voa para trás e fica partido no chão
            if t < T_EGO_LAND:
                u = (t - T_EGO_HIT) / (T_EGO_LAND - T_EGO_HIT)
                x = lerp(HX, XE_LAND, u ** 0.75)
                lift = 95 * math.sin(math.pi * u)
                q = S.offset(guard_pose(0, t), x, -lift)
                return rot_pose(q, (x, GY - 40 - lift), -2.5 * math.pi * u), 1, 1.2, False
            bounce = 16 * abs(math.sin((t - T_EGO_LAND) * 14)) * math.exp(-(t - T_EGO_LAND) * 7)
            return S.offset(broken_pose(XE_LAND), 0, -bounce), 1, 0.7, True
        for a, b in EGO_SHOW:                               # exibe-se para "a plateia"
            if a <= t < b:
                last = b == T_EGO_HIT
                k = min(smooth((t - a) / 0.15), 1.0 if last else 1 - smooth((t - b + 0.15) / 0.15))
                return S.blend(guard_pose(HX, t), show_off(HX, t), k), 1, 1.1, False
        return fight_pose(name, HX, t), 1, 1.0, False

    if name == "OBSESSION":
        tf, lo = T_FIN[name], T_LEAPS[name]
        if t < 0.35:
            return S.run_pose(GY, lerp(HX - 140, HX, smooth(t / 0.35)), t * 2 * math.pi * 4, lean=26), 1, 1.1, False
        if t < 13.0:
            return fight_pose(name, HX, t), 1, 1.1, False
        if t < T_OBS_DOWN:
            a = 0.45 + 0.55 * (random.Random(int(t * FPS)).random() > 0.3 * smooth((t - 13) / 2))
            return fight_pose(name, HX, t), a, 0.85, False
        if t < DROP:
            u = smooth((t - T_OBS_DOWN) / 0.4)
            a = 0.35 + 0.65 * (random.Random(int(t * FPS) + 3).random() > 0.4)
            return S.blend(guard_pose(HX, t), S.kneel_pose(GY, HX), u), a, 0.6, False
        if t < DROP + 0.4:                                  # rola para trás e escapa ao punho
            u = (t - DROP) / 0.4
            x = lerp(HX, HX - 70, smooth(u))
            q = S.offset(S.kneel_pose(GY, 0), x, -40 * math.sin(math.pi * u))
            return rot_pose(q, (x, GY - 25), -2 * math.pi * smooth(u)), 1, 1.1, False
        if t < DROP + 0.8:                                  # levanta-se ("NOT DONE YET.")
            return S.blend(S.kneel_pose(GY, HX - 70), guard_pose(HX, t, 1), smooth((t - DROP - 0.4) / 0.4)), 1, 1.2, False
        if t < lo:
            return fight_pose(name, HX, t), 1, 1.15, False
        if t < tf + 0.05:                                   # golpe final
            u = (t - lo) / (tf - lo)
            lift = 95 * math.sin(math.pi * clamp(u * 0.9))
            return leap_pose(lerp(HX - 10, HX + 5, u), lift, smooth((u - 0.5) / 0.5), CHEST), 1, 1.3, False
        if t < tf + 0.45:
            u = (t - tf - 0.05) / 0.4
            return S.blend(leap_pose(HX + 5, 25 * (1 - u), 1 - u, CHEST), guard_pose(HX - 30, t), smooth(u)), 1, 1.1, False
        xr = HX - 60
        if t < T_RUN:
            return S.blend(guard_pose(HX - 30, t), S.run_pose(GY, xr, 0, lean=14), smooth((t - tf - 0.45) / (T_RUN - tf - 0.45))), 1, 1.1, False
        if t < T_ARRIVE + 0.35:                             # corre: o percurso avança
            sc = scroll_o(t)
            v = RUN_D * 1.5 / (T_ARRIVE - T_RUN) * 4 * clamp((t - T_RUN) / (T_ARRIVE - T_RUN)) * (1 - clamp((t - T_RUN) / (T_ARRIVE - T_RUN))) / 1.5
            x = xr + 60 * smooth((t - T_ARRIVE) / 0.35) if t >= T_ARRIVE else xr
            ph = 2 * math.pi * (sc / (S.run_speed(1.0)) + 0.9 * (t - T_RUN))
            return S.run_pose(GY, x, ph, lean=10 + 16 * clamp(v / 600)), 1, 1.25, False
        if t < T_JUMP:
            return fight_pose(name, HX, t), 1, 1.2, False
        u = (t - T_JUMP) / 0.65                             # salto contra o DREAMS (corte seco a meio)
        x = HX + 40 * u
        lift = 110 * math.sin(math.pi * 0.5 * min(1.0, u * 1.2))
        return leap_pose(x, lift, u, (HEAD[0], HEAD[1] - 10)), 1, 1.35, False

    # DISCIPLINE
    tf, ld = T_FIN[name], T_LEAPS[name]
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
    if t < ld:
        return fight_pose(name, HX, t), 1, 1.1, False
    if t < tf + 0.05:
        u = (t - ld) / (tf - ld)
        lift = 95 * math.sin(math.pi * clamp(u * 0.9))
        return leap_pose(lerp(HX - 10, HX + 5, u), lift, smooth((u - 0.5) / 0.5), CHEST), 1, 1.3, False
    if t < tf + 0.6:
        u = (t - tf - 0.05) / 0.55
        return S.blend(leap_pose(HX + 5, 25 * (1 - u), 1 - u, CHEST), S.kneel_pose(GY, HX - 10), smooth(u)), 1, 1.1, False
    p = S.blend(S.kneel_pose(GY, HX - 10), S.stand_pose(lambda _: GY, HX - 10), smooth((t - tf - 0.6) / 0.5))
    if t > tf + 1.15:
        p = S.arms_up(p, t, spread=0.9)
    return p, 1, 1.0, False


THOUGHTS = {
    "EGO": [(0.25, "TOO EASY."), (2.6, "WATCH THIS.", "R"), (8.7, "I DON'T NEED ANYONE."), (13.25, "I'M THE BEST."),
            (21.85, "LOOK AT ME!", "R")],
    "OBSESSION": [(1.6, "MORE."), (8.7, "AGAIN. AGAIN.", "R"), (DROP + 0.45, "NOT DONE YET.", "R"),
                  (T_ARRIVE + 0.1, "FINALLY.", "R")],
    "DISCIPLINE": [(2.2, "SAME SPOT."), (12.5, "AGAIN."), (19.4, "SAME SPOT."), (26.2, "ONE MORE.")],
    "MOTIVATION": [(0.3, "LET'S GO!"), (5.5, "KEEP GOING!"), (11.0, "SO TIRED..."), (T_MOT_SIT + 0.1, "...NEXT TIME."),
                   (T_MOT_BACK, "WAIT FOR ME!")],
}

_HEADS = {}


def heads_of(name):
    """Cabeça por frame, para as falas: presa dentro das margens (nada cortado na borda) e, no EGO,
    parada onde levou a pancada (a fala fica para trás quando ele voa)."""
    if name not in _HEADS:
        out, last = [], (X0, GY - 120)
        for f in range(int(DUR * FPS) + 2):
            t = f / FPS
            if name == "EGO" and t >= T_EGO_HIT:
                t = T_EGO_HIT - 1 / FPS
            p = pose_of(name, t)[0]
            if p is not None:
                last = (max(250.0, p["head"][0]), p["head"][1])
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


def hp_bar(ctx, gctx, hp, t, pulse, label="FEARS", col=BOSS, alpha=1.0, flash=0.0):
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
    c = col if hp >= 20 or label != "FEARS" else (1.0, 0.3, 0.55)
    blink = 0.55 + 0.45 * math.cos(t * 18) if (hp < 20 and hp > 0 and label == "FEARS") else 1.0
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
    evs = [(tc, 12 if kind in ("punch", "smash", "block") else 5) for tc, kind in COUNTERS[name]]
    evs += [(e["t"], 6 if e["big"] else 1.5) for e in ATK[name] if e["kind"] != "fast"]
    if name in T_FIN:
        evs += [(T_FIN[name], 10), (T_BOOMS[name], 12)]
    if name == "EGO":
        evs.append((T_EGO_LAND, 12))
    for tt, s_ in evs:
        if 0 <= t - tt < 0.5:
            k += s_ * math.exp(-(t - tt) / 0.12)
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
        scr = scroll_o(t) if name == "OBSESSION" else 0.0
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
            lanes_bg.OPTIONS[BG](ctx, gctx, i, col, lp, t, bi, LH, GY, DROP, scroll=scr)
        embers(ctx, gctx, t, col, lp, 40 + i, k=0.2 if tense > 0 else 1.0)

        # ---- monstros: FEARS (e DREAMS na faixa da OBSESSION)
        tb = T_BOOMS.get(name, 99)
        tf = T_FIN.get(name, 99)
        for c in (ctx, gctx):                               # o mundo desliza com o percurso
            c.save()
            c.translate(-scr, 0)
        if t < tb:
            g = B.geometry(GY, **boss_params(name, t))
            eyes = 0.0 if t < 0.5 else 1.6 * math.exp(-(t - 0.5) / 0.25) + 0.9 + 0.35 * lp
            if tense > 0:
                eyes = 1.4
            spread = smooth((t - tf) / (tb - tf)) if t >= tf else 0.0
            fw = boss_flash(fears_events(name), t)
            bcol = tuple(lerp(v, 1.0, fw) for v in BOSS)
            B.draw(ctx, gctx, g, bcol, glow=(0.75 + 0.6 * lp) * (1 + 0.6 * spread) + 1.5 * fw, eyes=eyes, eye_col=EYE,
                   crack=crack_level(name, t), crack_col=COL["OBSESSION"] if name == "OBSESSION" else COL["DISCIPLINE"],
                   spread=spread, crack_top=True, seed=7 + i)
        else:
            gb = B.geometry(GY, **boss_params(name, tb - 0.01))
            B.fragments(ctx, gctx, gb, t - tb, 11 + i, [BOSS, LIGHT, col, (0.8, 0.6, 1.0)], n=90, life=1.4)
            light = smooth((t - tb) / 0.4)
            if name == "OBSESSION":
                light *= 1 - smooth((t - tb - 0.6) / 1.2)
            if light > 0.01:
                cx, cy = CHEST[0] + 20, GY - 90
                rad = 80 + 600 * light
                rg = cairo.RadialGradient(cx, cy, 0, cx, cy, rad)
                rg.add_color_stop_rgba(0, *LIGHT, 0.6 * light)
                rg.add_color_stop_rgba(0.35, *col, 0.22 * light)
                rg.add_color_stop_rgba(1, *col, 0)
                ctx.set_source(rg)
                ctx.rectangle(cx - rad, -50, 2 * rad, LH + 100)
                ctx.fill()
                neon.god_rays(ctx, gctx, cx, cy, 0.7 * light, t, col=LIGHT, n=16, length=900, seed=4 + i)
        if name in T_FIN:
            neon.speed_lines(ctx, gctx, CHEST[0], CHEST[1], (t - tf) / 0.5, LIGHT, 23 + i, n=24)
            neon.shockwave(ctx, gctx, BX, GY, (t - tb) / 0.8, LIGHT, 0.6)
        for c in (ctx, gctx):
            c.restore()
        if name == "OBSESSION" and t >= T_RUN:
            gd = B.geometry(GY, **dreams_params(t))
            if gd["x"] < W + 300:
                ed = 0.8 + 0.3 * lp
                if t >= T_ARRIVE - 0.1:
                    ed += 1.5 * math.exp(-(t - T_ARRIVE + 0.1) / 0.25)
                fw = boss_flash([e for e in ATK[name] if e["t"] > T_ARRIVE], t)
                dcol = tuple(lerp(v, 1.0, fw) for v in DREAMS)
                B.draw(ctx, gctx, gd, dcol, glow=0.8 + 0.6 * lp + 1.5 * fw, eyes=ed, eye_col=DREAMS_EYE, seed=3)
            # riscos de velocidade enquanto corre
            v = clamp(4 * (scr / RUN_D) * (1 - scr / RUN_D) * 1.2) if t < T_ARRIVE else 0.0
            if v > 0.02:
                rr = random.Random(77)
                for _ in range(14):
                    y = rr.uniform(20, GY - 10)
                    ln = rr.uniform(90, 240)
                    x = (rr.uniform(0, W + 400) - scr * rr.uniform(1.6, 2.4)) % (W + 400) - 200
                    for c, wd, a in ((gctx, 4, 0.35), (ctx, 1.6, 0.25)):
                        lg = cairo.LinearGradient(x, 0, x + ln, 0)
                        lg.add_color_stop_rgba(0, *col, a * v)
                        lg.add_color_stop_rgba(1, *col, 0)
                        c.set_source(lg)
                        c.set_line_width(wd)
                        c.move_to(x, y)
                        c.line_to(x + ln, y)
                        c.stroke()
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
            if kind == "swipe" and 0 <= t - tc < 0.25:
                a = 1 - (t - tc) / 0.25
                for c, wd in ((gctx, 18), (ctx, 4)):
                    c.set_source_rgba(*BOSS, 0.7 * a)
                    c.set_line_width(wd)
                    c.arc(BX - 40, GY - 150, 150, math.pi * 0.62, math.pi * 1.05)
                    c.stroke()
            if kind == "punch" and 0 <= t - tc < 0.45:      # pancada no EGO
                ring.burst(ctx, gctx, HX + 8, GY - 95, t - tc, 4242, [BOSS, (1, 1, 1), col], n=40,
                           speed=(250, 900), life=0.45, grav=200, size=(2, 5))
                neon.speed_lines(ctx, gctx, HX + 8, GY - 95, (t - tc) / 0.35, (1, 1, 1), 31, n=18)
        if name == "EGO":
            dust(ctx, gctx, t, XE_LAND - 90, XE_LAND + 60, T_EGO_LAND, 33, col, n=40, life=1.0, power=1.1)
            neon.shockwave(ctx, gctx, XE_LAND, GY, (t - T_EGO_LAND) / 0.5, col, 0.3)
        if name == "DISCIPLINE":
            neon.shockwave(ctx, gctx, HX, GY, (t - T_BLOCK) / 0.6, col, 0.4)
            neon.speed_lines(ctx, gctx, HX + 10, GY - 110, (t - T_BLOCK) / 0.4, col, 17, n=22)
            dust(ctx, gctx, t, HX - 60, HX + 60, T_BLOCK, 22, col, n=34, life=0.8, power=1.2)
        if t >= DROP and active:                            # partículas em cada batida
            for b in BEATS:
                if 0 <= t - b < 0.6 and DROP <= b:
                    rr = random.Random(int(b * 1000) + i)
                    ring.burst(ctx, gctx, rr.uniform(SAFE_L, BAR_R), GY, t - b, int(b * 1000) + i, [col, LIGHT],
                               n=8, speed=(80, 220), life=0.6, grav=-60, size=(1.2, 2.4), alpha=0.8)

        # ---- boneco
        if p is not None:
            broken = name == "EGO" and t >= T_EGO_LAND
            a_fig = pa
            if broken:                                      # néon a falhar
                rf = random.Random(int(t * FPS) * 3 + 1).random()
                a_fig = 0.35 if rf < 0.25 else (0.7 if rf < 0.45 else 1.0)
            S.draw_figure(ctx, p, color=col, glow=(*col, pg * (1 + 0.6 * lp)), gctx=gctx, alpha=a_fig)
            if broken:                                      # partido: falhas nos membros, faíscas e X nos olhos
                for a_, b_ in (("neck", "hip"), ("hip", "kneeL"), ("elbR", "handR"), ("kneeR", "footR")):
                    ax, ay = p[a_]
                    bx, by = p[b_]
                    mx, my = (ax + bx) / 2, (ay + by) / 2
                    dx, dy = bx - ax, by - ay
                    n = math.hypot(dx, dy) or 1
                    nx, ny = -dy / n * 7, dx / n * 7
                    ctx.set_source_rgba(0, 0, 0, 1)
                    ctx.set_line_width(5)
                    ctx.move_to(mx - nx, my - ny)
                    ctx.line_to(mx + nx, my + ny)
                    ctx.stroke()
                    ph_ = (t * 2.2 + mx * 0.01) % 1
                    ring.burst(ctx, gctx, mx, my, ph_ * 0.5, int(mx) + int(t * 2.2), [col, (1, 1, 1)], n=5,
                               speed=(40, 140), life=0.5, grav=200, size=(1, 2))
                S.draw_x_eyes(ctx, p["head"], size=S.HEAD_R * 0.3, alpha=a_fig)
            if name == "MOTIVATION" and 9.9 < t < T_MOT_OUT:
                for j in range(3):
                    age = (t * 1.6 + j / 3) % 1
                    hx, hy = p["head"]
                    ctx.set_source_rgba(0.7, 0.85, 1, 0.8 * (1 - age))
                    ctx.arc(hx + 6 + 12 * age * (1 if j % 2 else -0.5), hy - 8 + 34 * age * age, 2.4, 0, 2 * math.pi)
                    ctx.fill()
        impacts(ctx, gctx, name, t, col)
        if name == "EGO" and T_EGO_LAND <= t < T_EGO_LAND + 1.6:   # "K.O."
            age = t - T_EGO_LAND
            a = clamp(age / 0.08) * (1 - smooth((age - 1.2) / 0.4))
            sc = neon.pop(age, 0.25) * 1.15
            for c in (ctx, gctx):
                c.save()
                c.translate(380, GY - 115)
                c.rotate(-0.08)
                c.scale(sc, sc)
            draw_text(ctx, "K.O.", 3, 4, 78, (0, 0, 0, 0.8 * a), 4, "center")
            draw_text(gctx, "K.O.", 0, 0, 78, (1.0, 0.25, 0.2, a), 4, "center")
            draw_text(ctx, "K.O.", 0, 0, 78, (1.0, 0.85, 0.3, a), 4, "center")
            for c in (ctx, gctx):
                c.restore()
        f = int(round(t * FPS))
        draw_thoughts(ctx, gctx, THOUGHTS[name], t, f, heads_of(name), lambda x: GY, rnd, FPS, col=col,
                      pulse=lp, back=90, rise=26)
        for c in (ctx, gctx):
            c.restore()

        # ---- escurecer quem caiu / tensão, flashes, halo da batida
        dim = 0.22 if frozen else 0.0
        if tense > 0 and name != "OBSESSION":
            dim = max(dim, 0.45 * tense)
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
        if name == "EGO" and 0 <= t - T_EGO_HIT < 0.3:
            fl = 0.35 * math.exp(-(t - T_EGO_HIT) / 0.07)
        if name in T_FIN:
            for tt, s_ in ((tf, 0.3), (tb, 0.5)):
                if 0 <= t - tt < 0.3:
                    fl = max(fl, s_ * math.exp(-(t - tt) / 0.08))
        if fl > 0.01:
            ctx.set_source_rgba(1, 0.97, 0.9, fl)
            ctx.paint()
        if lp > 0:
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
        # ---- barra de vida da faixa
        if name == "OBSESSION" and t >= T_ARRIVE - 1.0:
            fl_d = max([math.exp(-(t - e["t"]) / 0.08) for e in ATK[name] if e["t"] > T_ARRIVE and 0 <= t - e["t"] < 0.3] or [0])
            hp_bar(ctx, gctx, dreams_hp(t), t, lp, label="DREAMS", col=DREAMS,
                   alpha=clamp((t - T_ARRIVE + 1.0) / 0.2), flash=fl_d)
        else:
            a = 1.0 if t < tb else 1 - clamp((t - tb - 0.6) / 0.4)
            if name == "DISCIPLINE" and t >= tb + 1.0:
                a = 0.0
            hit_fl = max([math.exp(-(t - e["t"]) / 0.08) for e in fears_events(name) if 0 <= t - e["t"] < 0.3] or [0])
            hp_bar(ctx, gctx, hp_at(name, t), t, lp, label="FEARS", alpha=a, flash=hit_fl)
            if name == "DISCIPLINE" and t >= tb + 0.6:
                a2 = clamp((t - tb - 0.6) / 0.2)
                sc = neon.pop(t - tb - 0.6, 0.3)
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
    fctx.save()
    fctx.translate(W / 2, H * 0.45)
    fctx.scale(z, z)
    fctx.translate(-W / 2, -H * 0.45)
    fctx.set_source_surface(surf, 0, 0)
    fctx.paint()
    fctx.restore()
    cz, cx, cy = cam_zoom(t)
    if cz > 1.001:                                          # zoom só na zona das faixas
        fctx.save()
        fctx.rectangle(0, LANE_TOP, W, LANE_BOTTOM - LANE_TOP)
        fctx.clip()
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        fctx.translate(cx, cy)
        fctx.scale(cz * z, cz * z)
        fctx.translate(-cx, -cy)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()
        fctx.set_source_rgba(min(1, 0.42 + 0.35 * pulse), 0.07, 0.07, 0.95)     # moldura da zona com zoom
        fctx.set_line_width(3)
        for y in (LANE_TOP, LANE_BOTTOM):
            fctx.move_to(0, y)
            fctx.line_to(W, y)
        fctx.stroke()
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
          "| finais", {n: round(v, 2) for n, v in T_FIN.items()}, "explosões", {n: round(v, 2) for n, v in T_BOOMS.items()},
          "| EGO KO", round(T_EGO_HIT, 2), "| corrida", round(T_RUN, 2), "->", round(T_ARRIVE, 2))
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
