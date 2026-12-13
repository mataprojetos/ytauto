"""Stickman #017 · "YOU VS. THE CHAINS" — série "YOU vs." (#005 crowd, #015 scale, #016 boulder; estilo NÉON, mesmo ritmo).

YOU (branco) tenta caminhar para uma luz dourada "FREEDOM" à direita. Cada inimigo que entra prende uma CORRENTE
de néon da sua cor ao corpo de YOU e puxa-o para trás, ancorada a um bloco no chão à esquerda. O número e a
tensão das correntes são o placar. Motivation ajuda e larga; DAY 120 de joelhos; DROP 17,00 s: Discipline agarra-te
pelo braço e a primeira corrente rebenta; Obsession aos ~21 s; as correntes rebentam uma a uma nas batidas fortes;
DAY 365 rebenta a última, YOU salta para a luz, "FREEDOM." e corte seco.

Sem áudio no ficheiro final. Pré-visualização com Stakillaz a começar aos 3,97 s (drop da música 20,97 -> 17,00).

    python3 stickman/videos/017_chains.py                     # -> out/chains_v1.mp4 + preview + folha
    python3 stickman/videos/017_chains.py --frames 0,17 --dump /tmp/f
"""
import argparse
import math
import os
import random
import subprocess
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FPS, H, W, Writer, clamp, draw_text, ensure_font, lerp, pchip, ramp, smooth  # noqa: E402
from lib.fx import Particles, add_glow_hq, add_grain  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib import chains as CH  # noqa: E402
from lib.scale import spotlight, strain_marks, tug_pose  # noqa: E402
from lib.beats import BeatSync  # noqa: E402

S.set_scale(1.3)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "chains_v2"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.00
NF = int(DURATION * FPS)
P = 60.0 / MUSIC_BPM


def snap(t):
    return DROP + round((t - DROP) / P) * P


# ---------- layout ----------
FLOOR = 1480
TITLE_Y = 330
TEXT_MAX_X = 880
BASE_Z = 1.2                                           # cena maior (plano geral)
G = lambda x: FLOOR                                     # noqa: E731
BLOCK_X, BLOCK_W, BLOCK_H = 88, 96, 88
LX = 905                                                 # luz FREEDOM
GOLD = (1.0, 0.80, 0.30)
STEEL = (0.70, 0.74, 0.82)

T_FEAR, T_MOT, T_PAST, T_MOTGO = snap(2.9), snap(4.9), snap(6.9), snap(8.9)
T_COMF, T_OPI, T_QUIT = snap(10.9), snap(12.8), snap(14.2)
T_OBS, T_PULL, T_WIN, T_END = snap(21.0), snap(23.9), snap(27.0), snap(28.0)
T_DARK = DROP - 0.45
HOP = 0.45
FALL = 0.14
FLY = 0.12                                               # corrente a voar até ao corpo
T_LAND = T_WIN + 0.62                                    # YOU aterra na luz

COL = {"YOU": N.WHITE, "FEAR": N.WD_STRESS, "MOTIVATION": N.WD_MOT_BLUE, "THE PAST": (0.56, 0.64, 0.80),
       "COMFORT": (1.0, 0.68, 0.42), "OPINIONS": N.WD_LONELY, "DISCIPLINE": N.WD_GOLD,
       "OBSESSION": N.WD_GOLD_HOT, "FIRST": STEEL}

STAGES = [(0.0, "YOU VS. THE CHAINS.", 1), (T_FEAR, "FEAR JOINS.", 7), (T_MOT, "MOTIVATION HELPS.", 14),
          (T_PAST, "THE PAST JOINS.", 30), (T_MOTGO, "MOTIVATION LETS GO.", 45), (T_COMF, "COMFORT JOINS.", 60),
          (T_OPI, "OPINIONS JOIN.", 90), (T_QUIT, "ONE STEP FROM QUITTING.", 120),
          (DROP, "THEN DISCIPLINE SHOWS UP.", 150), (T_OBS, "OBSESSION JOINS.", 200), (T_PULL, "PULL.", 300),
          (T_WIN, "THE CHAINS BREAK.", 365), (T_END, "FREEDOM.", 365)]

# inimigos: entrada, distância ao YOU (pé da frente), inclinação
ENEMIES = ["FEAR", "THE PAST", "COMFORT", "OPINIONS"]
T_IN = {"FEAR": T_FEAR, "THE PAST": T_PAST, "COMFORT": T_COMF, "OPINIONS": T_OPI}
GAP = {"FEAR": 100, "THE PAST": 192, "COMFORT": 284, "OPINIONS": 372}
LEAN = {"FEAR": 36, "THE PAST": 30, "COMFORT": 26, "OPINIONS": 32}

# correntes: (id, dono, ponto do corpo, grossura, entrada, rebenta)
CHAINS = [
    ("FIRST", None, "footL", 2.0, -1.0, DROP),
    ("FEAR", "FEAR", "hip", 3.0, T_FEAR, T_WIN),
    ("PAST", "THE PAST", "footR", 2.8, T_PAST, T_OBS + 2 * P),
    ("COMF", "COMFORT", "torso", 5.0, T_COMF, T_PULL + 3 * P),
    ("OPI1", "OPINIONS", "neck", 1.5, T_OPI, T_OBS + 4 * P),
    ("OPI2", "OPINIONS", "elbL", 1.5, T_OPI + 0.08, T_OBS + 5 * P),
    ("OPI3", "OPINIONS", "kneeL", 1.5, T_OPI + 0.16, T_OBS + 6 * P),
]
BREAK = {c[0]: c[5] for c in CHAINS}
FELL = {"FEAR": T_WIN, "THE PAST": BREAK["PAST"], "COMFORT": BREAK["COMF"], "OPINIONS": BREAK["OPI3"]}

# posição do YOU (anca): o placar
XB = pchip([(0, 570), (T_FEAR + FLY, 658), (T_FEAR + 0.45, 630), (T_MOT + 0.15, 634), (T_PAST + FLY, 688),
            (T_PAST + 0.45, 660), (T_MOTGO + 0.1, 664), (T_MOTGO + 0.7, 638), (T_COMF + FLY, 634),
            (T_COMF + 0.5, 600), (T_OPI + 0.3, 596), (T_OPI + 0.85, 560), (T_QUIT + 0.2, 552),
            (DROP - 0.1, 538), (DROP + 0.7, 552), (T_OBS, 560), (T_OBS + 0.5, 570), (T_WIN, 588)])
KICKS = [(T_FEAR + FLY, -5), (T_PAST + FLY, -5), (T_COMF + FLY, -7), (T_OPI + 0.3, -6), (DROP, 6), (T_OBS, 5)]
LEAP_TO = LX

THOUGHTS = [
    (0.35, "YOU", "almost there."), (T_FEAR + 0.5, "FEAR", "you'll fail."), (T_MOT + 0.4, "MOTIVATION", "let's go!"),
    (T_PAST + 0.5, "THE PAST", "remember last time?"), (T_MOTGO + 0.05, "MOTIVATION", "I'm done."),
    (T_COMF + 0.5, "COMFORT", "stay. it's warm."), (T_OPI + 0.5, "OPINIONS", "who do you think you are?"),
    (T_QUIT + 0.45, "YOU", "I can't..."), (15.9, "FEAR", "stay down."), (DROP + 0.35, "DISCIPLINE", "get up."),
    (DROP + 0.85, "FEAR", "what?!"), (T_OBS + 0.4, "OBSESSION", "we don't stop."), (T_PULL + 0.9, "FEAR", "no... no!")]
TH_DUR = 1.7


def you_x(t):
    x = XB(min(t, T_WIN))
    for t0, a in KICKS:
        if t0 <= t < T_WIN:
            dt = t - t0
            x += a * math.exp(-dt * 3.5) * math.sin(2 * math.pi * 1.6 * dt)
    for cid, b in BREAK.items():                         # cada corrente que rebenta = um solavanco em frente
        if DROP <= b < T_WIN and t >= b:
            x += 13 * smooth(clamp((t - b) / 0.18))
    if T_PULL <= t < T_WIN:
        v = (t - T_PULL) / P
        x += 3 * (int(v) + smooth(min(1, (v - int(v)) / 0.2)))
    return x


def hop(t, t0, p0, p1, dur=HOP, height=220):
    u = clamp((t - t0) / dur)
    x = lerp(p0[0], p1[0], smooth(u))
    y = lerp(p0[1], p1[1], u) - height * 4 * u * (1 - u)
    return x, y, u


def stand_at(x, y, arms="down", t=0.0):
    return S.stand_pose(lambda _x: y, x, arms, t)


def attach_pt(p, key):
    if key == "torso":
        return lerp(p["neck"][0], p["hip"][0], 0.45), lerp(p["neck"][1], p["hip"][1], 0.45)
    return p[key]


def beat_heave(t, off=0.0):
    v = (t - DROP) / P + off
    return math.exp(-(v - math.floor(v)) * 4.5)


# ---------- YOU ----------
_last = {}


def you_pose(t, pulse):
    """Devolve (pose, esforço 0..1)."""
    K = S.K
    if t >= T_WIN + 0.05:                                # salta para a luz e levanta os braços
        start = _last["YOU"]
        t0 = T_WIN + 0.07
        sx = start["hip"][0]
        x, y, u = hop(t, t0, (sx, FLOOR), (LEAP_TO, FLOOR), T_LAND - t0, 230)
        if u < 1:
            run = S.run_pose(FLOOR, x, 2 * math.pi * (x - sx) / 90, lean=22)
            run = S.offset(run, 0, y - FLOOR)
            return S.blend(start, run, smooth(clamp((t - t0) / 0.12))), 0.0
        land = clamp((t - T_LAND) / 0.25)
        crouch = S.offset(stand_at(LEAP_TO, FLOOR, "down"), 0, 10 * K * (1 - land))
        return S.blend(crouch, stand_at(LEAP_TO, FLOOR, "up", t), smooth(land)), 0.0
    x = you_x(t)
    hip_y = FLOOR - 45 * K
    walk = 1 - smooth(ramp(t, T_FEAR, T_FEAR + 0.25))
    ph_walk = math.pi * (x - 570) / (2 * 13 * K)
    if walk >= 1:
        return S.walk_pose(FLOOR, x, ph_walk), 0.2
    effort = 0.5 + 0.25 * pulse
    crouch = 0.3 + 0.3 * pulse
    lean = 36 + 10 * ramp(t, T_COMF, T_OPI + 0.5)
    if t >= T_PULL:
        h = beat_heave(t)
        lean, crouch, effort = 50 + 6 * h, 0.3 + 0.6 * h, 0.8 + 0.2 * h
    elif t >= DROP:
        lean = 44
        effort = 0.7 + 0.2 * pulse
    ph = 2 * math.pi * 1.7 * t
    reach = (x + 140 * K, hip_y - 80 * K)
    p = S.push_pose(G, x, ph, reach, lean, stride=13, lift=8, crouch=crouch)
    if walk > 0:
        p = S.blend(p, S.walk_pose(FLOOR, x, ph_walk), walk)
    crisis = ramp(t, T_QUIT - 0.1, T_QUIT + 0.35) * (1 - smooth(ramp(t, DROP + 0.1, DROP + 0.7)))
    if crisis > 0:
        slide = 0.4 * smooth(clamp((t - T_QUIT) / 1.6))
        kp = N.kneel_push(FLOOR, x - 6 * K, (x + 85 * K, FLOOR - 26 * K), slide)
        p = S.blend(p, kp, crisis)
        effort = max(effort, 0.95 * crisis)
    tr = 1.0 + 2.2 * effort
    return S.offset(p, tr * math.sin(t * 57), 0.5 * tr * math.sin(t * 43)), effort


# ---------- aliados (à direita, a puxar-te pela mão) ----------
def tug_to(anchor, lean, heave, t, fx0):
    """Aliado virado para a esquerda (tug_pose), posicionado para as mãos chegarem ao `anchor`."""
    fx = fx0
    p = hands = None
    for _ in range(4):
        p, hands = tug_pose(S, fx, FLOOR, anchor, lean, heave, (0.8 * math.sin(t * 53), 0.4 * math.sin(t * 41)))
        fx += anchor[0] - hands[0][0]
    return p, hands


def ally_pose(t, name, you, pulse):
    """Devolve (pose, alfa)."""
    K = S.K
    grip = you["handR"]
    if name == "MOTIVATION":
        land = T_MOT
        if t < land - HOP:
            return None, 0
        p, _ = tug_to(grip, 24 + 6 * pulse, 0.3 + 0.4 * pulse, t, grip[0] + 30)
        if t < land:
            x, y, u = hop(t, land - HOP, (W + 90, FLOOR), (p["hip"][0], FLOOR))
            return stand_at(x, y, "up", t * 3), 1
        if t < T_MOTGO:
            _last["MOTIVATION"] = p
            st = stand_at(p["hip"][0], FLOOR, "down")
            return S.blend(st, p, smooth(clamp((t - land) / 0.15))), 1
        k = t - T_MOTGO                                   # larga, vira costas e vai-se embora
        p0 = _last["MOTIVATION"]
        x0 = p0["hip"][0]
        xw = x0 + 85 * max(0.0, k - 0.3)
        wp = S.walk_pose(FLOOR, xw, 2 * math.pi * 1.2 * k, 0.8)
        return S.blend(p0, wp, smooth(clamp(k / 0.3))), 1 - ramp(k, 1.1, 1.9)
    t_hit = DROP if name == "DISCIPLINE" else T_OBS
    if t < t_hit - FALL:
        return None, 0
    if name == "DISCIPLINE":
        anchor = grip
        h = beat_heave(t) if t >= DROP else 0
        lean, heave = 34 + 8 * h, 0.2 + 0.7 * h
        fx0 = grip[0] + 30
    else:
        d = _last.get("DISCIPLINE_P")
        anchor = (d["hip"][0] + 4 * K, d["hip"][1] - 4 * K)
        h = beat_heave(t, 0.5)
        lean, heave = 30 + 8 * h, 0.2 + 0.7 * h
        fx0 = anchor[0] + 30
    if t >= T_WIN:                                       # a corrente cede: largam, recuam e festejam
        base = _last[name]
        bx0 = base["hip"][0]
        t0 = T_WIN + (0.0 if name == "DISCIPLINE" else 0.06)
        dest = bx0 - (70 if name == "DISCIPLINE" else 110)
        if t < t0:
            return base, 1
        x, y, u = hop(t, t0, (bx0, FLOOR), (dest, FLOOR), 0.4, 70)
        q = stand_at(x, y, "up", t * 1.3 + (0 if name == "DISCIPLINE" else 2))
        return S.blend(base, q, smooth(clamp((t - t0) / 0.15))), 1
    p, _ = tug_to(anchor, lean, heave, t, fx0)
    _last[name] = p
    if name == "DISCIPLINE":
        _last["DISCIPLINE_P"] = p
    if t < t_hit:
        u = clamp((t - (t_hit - FALL)) / FALL)
        return S.offset(p, 0, -1500 * (1 - u) ** 2), 1
    age = t - t_hit
    if age < 0.3:
        return S.offset(p, 0, 9 * K * (1 - age / 0.3)), 1
    return p, 1


# ---------- inimigos (à esquerda, a puxar as correntes) ----------
def enemy_pose(t, name, you, pulse):
    """Devolve (pose, mãos, alfa) ou (None, None, 0)."""
    K = S.K
    t_in = T_IN[name]
    if t < t_in - HOP:
        return None, None, 0
    if t >= FELL[name]:                                  # corrente rebentou: cai de costas para a esquerda
        base, hands = _last[name]
        u = clamp((t - FELL[name]) / 0.5)
        xh = base["hip"][0] - 120 * (1 - (1 - u) ** 2)
        air = 70 * math.sin(math.pi * clamp(u / 0.7))
        fb = S.mirror(N.fall_back_right(FLOOR, xh, smooth(u), flail=t * 11), xh)
        q = S.offset(S.blend(base, fb, smooth(clamp(u * 1.5))), 0, -air)
        return q, (q["handL"], q["handR"]), 1
    yx = you["hip"][0] if t < T_WIN else _last["YOU"]["hip"][0]
    fx = yx - GAP[name]
    target = attach_pt(you, {"FEAR": "hip", "THE PAST": "footR", "COMFORT": "torso", "OPINIONS": "neck"}[name])
    yank = 0.0
    if t_in + FLY <= t:
        yank = math.exp(-(t - t_in - FLY) * 4)
    heave = 0.25 + 0.3 * pulse + 0.6 * yank
    lean = LEAN[name] + 6 * yank
    if DROP <= t:                                       # a perder: puxam com tudo, a tremer
        heave = 0.5 + 0.4 * math.exp(-((t - DROP) / P % 1) * 3)
        lean += 6
    m_anchor = (2 * fx - target[0], min(target[1], FLOOR - 30 * K))
    p, (ha, hb) = tug_pose(S, fx, FLOOR, m_anchor, lean, heave,
                           (0.6 * math.sin(t * 49 + len(name)), 0.4 * math.sin(t * 37)))
    p = S.mirror(p, fx)
    hands = ((2 * fx - ha[0], ha[1]), (2 * fx - hb[0], hb[1]))
    if name == "THE PAST":                               # cabeça caída, a olhar para trás
        p["head"] = (p["head"][0] - 2 * K, p["head"][1] + 4 * K)
    _last[name] = (p, hands)
    if t < t_in:
        x, y, u = hop(t, t_in - HOP, (-90, FLOOR), (p["hip"][0], FLOOR))
        q = stand_at(x, y, "up", t * 3)
        return q, (q["handR"], q["handR"]), 1
    age = t - t_in
    if age < 0.2:
        st = stand_at(p["hip"][0], FLOOR, "down")
        p = S.blend(st, p, smooth(age / 0.2))
    return p, hands, 1


def rear_enemy(t):
    """O inimigo mais atrás ainda de pé (é ele que fica ligado ao bloco)."""
    alive = [n for n in ENEMIES if T_IN[n] <= t and t < FELL[n]]
    return alive[-1] if alive else None


# ---------- câmara ----------
def camera(t, you_mid):
    f, a, z = [505, 1290], [W / 2, 1250], BASE_Z
    c = smooth(ramp(t, T_OPI + 0.4, DROP - 0.25)) * (1 - smooth(ramp(t, DROP - FALL - 0.07, DROP - FALL + 0.03)))
    if c > 0:
        f = [lerp(f[0], you_mid[0] + 60, c), lerp(f[1], you_mid[1] - 60, c)]
        a = [W / 2, lerp(a[1], H * 0.6, c)]
        z *= 1 + 0.5 * c
    if T_PULL <= t < T_WIN + 0.4:
        v = (min(t, T_WIN) - T_PULL) / P
        k = int(v)
        pw = 1 - smooth(ramp(t, T_WIN, T_WIN + 0.4))
        z *= 1 + 0.012 * min(10, k + smooth(min(1, (v - k) / 0.15))) * pw
    cam = smooth(ramp(t, T_WIN + 0.3, T_END + 0.6))      # avança para a luz
    f = [lerp(f[0], LX - 150, cam), lerp(f[1], FLOOR - 330, cam)]
    a = [lerp(a[0], W / 2, cam), lerp(a[1], 1150, cam)]
    z *= 1 + 0.22 * cam
    f[0] = clamp(f[0], a[0] / z, W - (W - a[0]) / z)
    f[1] = clamp(f[1], a[1] / z, H - (H - a[1]) / z)
    return z, f, a


IMPACTS = [(DROP, N.WD_GOLD, 1.0), (T_OBS, N.WD_GOLD_HOT, 0.75)]


def shake(t, rnd, beat_k):
    k = 0.0
    if T_PULL <= t < T_WIN:
        v = (t - T_PULL) / P
        k = 1.5 + 6 * math.exp(-(v - int(v)) * P * 14)
    for t0, _, s in IMPACTS:
        if t0 <= t < t0 + 0.45:
            k = max(k, 14 * s * (1 - (t - t0) / 0.45))
    for b in BREAK.values():
        if b <= t < b + 0.25:
            k = max(k, 9 * (1 - (t - b) / 0.25))
    if T_LAND <= t < T_LAND + 0.5:
        k = max(k, 12 * (1 - (t - T_LAND) / 0.5))
    k = max(k, beat_k)
    return (rnd.uniform(-k, k), rnd.uniform(-k, k)) if k else (0.0, 0.0)


def draw_name(ctx, gctx, name, p, col, alpha, row=0):
    hx, hy = p["head"]
    y = hy - S.HEAD_R - 16 - 28 * row
    if row < 0:                                           # aliados: nome por baixo dos pés
        hx = p["hip"][0]
        y = max(p["footL"][1], p["footR"][1]) + 34 + 26 * (-row - 1)
    half = len(name) * 19 * 0.42 + 6
    N.name_tag(ctx, gctx, name, clamp(hx, 60 + half, TEXT_MAX_X - half), y, col, alpha, 19)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames")
    ap.add_argument("--dump")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "out", VER + "_frames.png"))
    ap.add_argument("--music", default=MUSIC if os.path.exists(MUSIC) else None)
    args = ap.parse_args()
    ensure_font()

    only = {int(round(float(s) * FPS)) for s in args.frames.split(",")} if args.frames else None
    sheet_f = {int(round(s * FPS)): s for s in [0, 5, 9, 13, 15, 17, 21, 27, 29.5]}
    sheet_imgs = {}

    if args.music:
        sync = BeatSync.from_audio(args.music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop {MUSIC_DROP} -> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM, DROP)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out, crf=16)
    dt = 1 / FPS
    rnd, srnd, lrnd = random.Random(7), random.Random(8), random.Random(10)
    parts, burst = Particles(11), Particles(12)
    links = CH.Links(13)
    land_x = {}
    last_beat = -99
    break_pt = {}

    for f in range(NF if not only else max(only) + 1):
        t = f / FPS
        ctx, gctx = cairo.Context(surf), cairo.Context(glow)
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)

        pulse = sync.pulse(t)
        quiet = ramp(t, T_QUIT, T_QUIT + 0.4) * (1 - ramp(t, DROP - 0.03, DROP))
        pulse *= 1 - 0.85 * quiet
        post = t >= DROP
        bi = sync.beat_index(t)
        new_beat = bi != last_beat
        last_beat = bi
        bt = t - sync.beats[bi] if bi >= 0 else 9
        down = post and bi % 2 == 0
        beat_shake = 3.0 * math.exp(-bt * 14) if down and t < T_WIN else 0.0
        dx, dy = shake(t, srnd, beat_shake)
        dark = 1.0 if T_DARK <= t < DROP else 0.0
        win = t - T_LAND
        hot = 0.35 * math.exp(-win * 2.0) + 0.1 if win >= 0 else 0.0

        # --- poses
        you, effort = you_pose(t, pulse)
        if t < T_WIN:
            _last["YOU"] = you
        figs = [("YOU", you, 1.0, 0.75 + 0.15 * ramp(t, DROP, DROP + 0.5) - 0.3 * quiet)]
        allies = {}
        for name in ("MOTIVATION", "DISCIPLINE", "OBSESSION"):
            p, a = ally_pose(t, name, you, pulse)
            if p is not None and a > 0:
                allies[name] = p
                figs.append((name, p, a, 0.8 if name == "MOTIVATION" else 0.72 + 0.3 * pulse))
                if name != "MOTIVATION":
                    land_x.setdefault(DROP if name == "DISCIPLINE" else T_OBS, (p["hip"][0], FLOOR))
        enemy = {}
        for name in ENEMIES:
            p, hands, a = enemy_pose(t, name, you, pulse)
            if p is not None:
                enemy[name] = (p, hands)
                figs.append((name, p, a, 0.8))

        # --- correntes: geometria
        ring = (BLOCK_X + BLOCK_W / 2 - 6, FLOOR - 30)
        chain_draw = []                                 # (pts, col, thick, alpha)
        for cid, owner, key, thick, t_in, t_br in CHAINS:
            col = COL[owner] if owner else STEEL
            if owner is not None and owner not in enemy:
                continue
            att = attach_pt(you, key)
            if owner is None:
                hand = ring
            else:
                ep, hands = enemy[owner]
                hand = hands[0]
                if t >= t_in and cid in ("FEAR", "PAST", "COMF", "OPI1"):
                    if owner == rear_enemy(t):          # o de trás: corrente arrastada até ao bloco
                        tail = CH.along_floor(hands[1], ring, FLOOR)
                    else:                               # os outros: ponta curta caída atrás
                        tail = CH.span(hands[1], (hands[1][0] - 34, FLOOR - 3), 6, 0, t, 5, floor=FLOOR)
                    chain_draw.append((tail, col, thick * 0.8, 0.6))
            if t < t_in:
                continue
            if t < t_br:
                u = clamp((t - t_in) / FLY)
                tension = 0.75 + 0.2 * pulse
                if t_in + FLY <= t < t_in + FLY + 0.5:
                    tension = 1.0
                if post:
                    tension = 0.95 + 0.05 * pulse
                if owner is None:
                    tension = 0.55 + 0.3 * pulse if not post else 1.0
                end = (lerp(hand[0], att[0], u), lerp(hand[1], att[1], u))
                L = math.hypot(att[0] - hand[0], att[1] - hand[1])
                sag = (1 - tension) * (0.18 * L + 20) + 2
                trem = (2.5 + 4 * (t >= T_PULL)) * (tension > 0.94) * (thick / 3) ** 0.5
                pts = CH.span(hand, end, sag * u, trem, t, floor=FLOOR) if owner else \
                    CH.along_floor(att, hand, FLOOR, 30)[::-1]
                if owner is None and post:
                    pts = CH.span(hand, att, 2, trem, t, floor=FLOOR)
                chain_draw.append((pts, col, thick, 1.0))
                if abs(t - (t_in + FLY)) < dt / 2 and t_in > 0:      # estalido ao prender
                    burst.emit(att[0], att[1], 12, vx=(-200, 200), vy=(-220, -40), life=(0.2, 0.45),
                               size=(1.2, 2.4), color=col, g=500, kind="spark")
                break_pt[cid] = (lerp(hand[0], att[0], 0.55), lerp(hand[1], att[1], 0.55) + sag * 0.9)
            else:
                age = t - t_br
                bp = break_pt.get(cid, att)
                if abs(age) < dt / 2:                    # REBENTA: faíscas, elos a voar
                    links.emit(bp[0], bp[1], 11 if thick > 2 else 6, col, thick, vx=(-480, 380), vy=(-620, -120))
                    burst.emit(bp[0], bp[1], 26, vx=(-460, 460), vy=(-500, 60), life=(0.25, 0.6),
                               size=(1.1, 2.4), color=col, g=600, kind="spark")
                k = math.exp(-age * 5)
                if owner is not None:                    # ponta do inimigo chicoteia para trás e cai
                    e = (lerp(hand[0], bp[0], 0.5 * k), min(FLOOR - 3, lerp(hand[1], bp[1], 0.5 * k) + 500 * age * age))
                    chain_draw.append((CH.span(hand, e, 10, 0, t, 6, floor=FLOOR), col, thick, 1.0))
                else:
                    e = (lerp(ring[0], bp[0], 0.6 * k) + 40, FLOOR - 3)
                    chain_draw.append((CH.span(ring, e, 4, 0, t, 6, floor=FLOOR), col, thick, 1.0))
                sw = 10 * math.sin(age * 7) * math.exp(-age * 2)     # coto pendurado no corpo
                stub_end = (att[0] - 14 + sw, att[1] + 26 + 4 * thick)
                if t >= T_WIN + 0.07 and t < T_LAND:
                    stub_end = (att[0] - 34, att[1] + 10)
                chain_draw.append((CH.span(att, stub_end, 4, 0, t, 3), col, thick, 1.0))
                if abs(age - 0.0) < dt / 2:
                    break_pt[cid + "_flash"] = (bp, t_br, col)

        # --- partículas
        for name, p, a, g in figs:
            if a <= 0.2:
                continue
            rate = 1.0 if name in ("DISCIPLINE", "OBSESSION") else (0.8 if name == "YOU" and post else 0.2)
            n = int(rate) + (1 if rnd.random() < rate % 1 else 0)
            for _ in range(n):
                x, y = S.limb_point(p, rnd.random(), rnd.random())
                parts.emit(x, y, 1, vx=(-30, 30), vy=(-70, -15), life=(0.5, 1.1), size=(1.4, 3.0),
                           color=COL[name], g=-25, kind="ember")
        if t < T_WIN and rnd.random() < 0.35 + 0.4 * effort:            # pó dos pés a escorregar
            fx_, fy_ = you["footL"]
            parts.emit(fx_, FLOOR - 2, 1, vx=(-90, 10), vy=(-80, -10), life=(0.3, 0.7), size=(1.4, 2.8),
                       color=(0.7, 0.7, 0.75), g=250, kind="dust")
        if post and new_beat and t < T_WIN and "DISCIPLINE" in allies:   # faíscas na mão em cada batida
            hx, hy = you["handR"]
            parts.emit(hx, hy, 12, vx=(-120, 260), vy=(-260, -40), life=(0.3, 0.7), size=(1.2, 2.6),
                       color=GOLD, g=500, kind="spark")
        if T_PULL <= t < T_WIN and new_beat:
            hx, hy = you["hip"]
            burst.emit(hx, hy, 18, vx=(-380, 380), vy=(-380, 80), life=(0.3, 0.6), size=(1.2, 2.6),
                       color=(1, 0.85, 0.5), g=600, kind="spark")
        if effort > 0.3 and t < T_WIN and rnd.random() < 0.05 + 0.3 * effort:   # suor
            hx, hy = you["head"]
            parts.emit(hx, hy - 4, 1, vx=(-160, 20), vy=(-160, -60), life=(0.35, 0.6), size=(1.6, 2.6),
                       color=(0.85, 0.9, 1.0), g=700, kind="sweat")
        for t0, col, s in IMPACTS:
            if abs(t - t0) < dt / 2 and t0 in land_x:
                lx, ly = land_x[t0]
                burst.emit(lx, ly - 6, int(34 * s), vx=(-500, 500), vy=(-550, -40), life=(0.4, 1.0),
                           size=(1.3, 2.8), color=col, g=650, kind="spark")
        if abs(win) < dt / 2:
            for _ in range(1):
                burst.emit(LEAP_TO, FLOOR - 120, 60, vx=(-800, 800), vy=(-1000, -100), life=(0.6, 1.6),
                           size=(1.6, 3.8), color=GOLD, g=420, kind="spark")
        if win >= 0 and rnd.random() < 0.8:
            parts.emit(LX + rnd.uniform(-60, 60), FLOOR - rnd.uniform(0, 400), 1, vx=(-40, 40), vy=(-120, -30),
                       life=(0.6, 1.2), size=(1.4, 3.0), color=GOLD, g=-20, kind="ember")
        parts.step(dt)
        burst.step(dt)
        links.step(dt, FLOOR)

        # --- cena
        N.background(ctx, FLOOR, (1, 0.85, 0.6), 0.02 + 0.05 * hot)
        N.floor(ctx, gctx, FLOOR, 1.0 + 0.4 * pulse * post)
        for cc in (ctx, gctx):
            cc.save()
            cc.translate(dx, dy)
        lk = 0.5 + 0.08 * pulse * (0.5 + 0.5 * post)
        lk *= 1 - 0.45 * quiet - 0.55 * dark
        lk += 0.12 * smooth(ramp(t, DROP, DROP + 0.2)) * math.exp(-max(0, t - DROP) * 1.5)
        lk += 0.1 * ramp(t, T_PULL, T_WIN) + 0.5 * hot
        rays = 0.04 * lk + (0.18 * math.exp(-win * 1.8) if win >= 0 else 0)
        N.god_rays(ctx, gctx, LX, FLOOR - 260, rays, t, seed=5)
        CH.freedom_light(ctx, gctx, LX, FLOOR, min(1.0, lk), t, pulse, label_a=(1 - ramp(t, T_WIN, T_WIN + 0.3)) * (1 - ramp(t, T_OPI + 0.3, T_OPI + 0.7) * (1 - ramp(t, DROP - 0.1, DROP + 0.3))))
        # luzes de teatro (alternam à batida depois do drop)
        base = 0.03 * (1 - 0.8 * quiet)
        la = ra = base
        if post and t < T_WIN:
            la = base + 0.03 * (pulse if bi % 2 == 0 else 0.2 * pulse)
            ra = base + 0.025 * (pulse if bi % 2 == 1 else 0.2 * pulse)
        if dark:
            la, ra = 0.0, 0.01
        yx = you["hip"][0]
        spotlight(ctx, yx - 40, yx, FLOOR, 150, (0.9, 0.92, 1.0), la + 0.02 * quiet)
        spotlight(ctx, 260, 250, FLOOR, 190, N.WD_STRESS, 0.6 * ra)
        if win >= 0:
            Rr = 300 + 500 * smooth(ramp(t, T_LAND, T_END + 0.6))
            rg = cairo.RadialGradient(LX, FLOOR - 200, 0, LX, FLOOR - 200, Rr)
            rg.add_color_stop_rgba(0, 1, 0.9, 0.65, min(0.2, 0.1 + 0.2 * hot))
            rg.add_color_stop_rgba(0.45, 1, 0.75, 0.35, 0.06 * min(1, hot + 0.3))
            rg.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
            ctx.set_source(rg)
            ctx.paint()
        CH.draw_block(ctx, gctx, BLOCK_X, FLOOR, BLOCK_W, BLOCK_H, STEEL, pulse * (1 - quiet),
                      rings=[ring])
        for t0, col, s in IMPACTS:
            if t0 not in land_x:
                continue
            lx, ly = land_x[t0]
            if t0 - FALL <= t < t0 + 0.2:
                a = 1.0 if t < t0 + 0.06 else (1 - (t - t0 - 0.06) / 0.14) * (0.6 + 0.4 * lrnd.random())
                N.lightning(ctx, gctx, lx, -20, ly - 30, col, 0.22 * a, lrnd, width=1.5 * s + 1.0)
            ctx.new_path()
            gctx.new_path()
            N.shockwave(ctx, gctx, lx, ly, (t - t0) / 0.6, col, s * 0.3)
            N.speed_lines(ctx, gctx, lx, ly - 100, (t - t0) / 0.3, col, int(t0 * 100), n=7)
        for cid, b in BREAK.items():                      # anel de luz onde a corrente rebenta
            bp = break_pt.get(cid + "_flash")
            if bp and b <= t < b + 0.5:
                ctx.new_path()
                gctx.new_path()
                ctx.new_path()
                gctx.new_path()
                CH.snap_ring(ctx, gctx, bp[0][0], bp[0][1], (t - b) / 0.35, bp[2])
                N.speed_lines(ctx, gctx, bp[0][0], bp[0][1], (t - b) / 0.28, bp[2], int(b * 100), n=8)
        if win >= 0:
            ctx.new_path()
            gctx.new_path()
            N.shockwave(ctx, gctx, LEAP_TO, FLOOR, win / 0.8, GOLD, 0.45)
            N.speed_lines(ctx, gctx, LEAP_TO, FLOOR - 140, win / 0.35, GOLD, 77, n=8)
        if T_WIN + 0.07 <= t < T_LAND:                    # riscos de velocidade atrás do salto
            hx, hy = you["hip"]
            for i in range(6):
                yy = hy - 40 + i * 16
                ctx.move_to(hx - 30, yy)
                ctx.line_to(hx - 30 - 90 - 30 * (i % 3), yy)
            ctx.set_source_rgba(1, 1, 1, 0.35)
            ctx.set_line_width(2)
            ctx.stroke()
        # correntes por trás dos bonecos? não: por cima do corpo, mas os inimigos por cima das suas pontas
        order = ["OBSESSION", "DISCIPLINE", "MOTIVATION", "OPINIONS", "COMFORT", "THE PAST", "FEAR"]
        for name, p, a, g in sorted([fg for fg in figs if fg[0] != "YOU"], key=lambda fg: order.index(fg[0])):
            N.figure(ctx, gctx, p, COL[name], g, a, head="ring")
        N.figure(ctx, gctx, you, COL["YOU"], figs[0][3], 1.0, head="ring")
        for pts, col, thick, a in chain_draw:
            CH.draw_chain(ctx, gctx, pts, col, thick, a, 0.5 + 0.3 * pulse)
        if effort > 0.45 and t < T_WIN:
            strain_marks(ctx, gctx, you["head"], S.HEAD_R, N.WHITE, t, min(1, (effort - 0.45) * 2.5), side=1)
        links.draw(ctx, gctx)
        parts.draw(ctx, gctx)
        burst.draw(ctx, gctx)
        for cc in (ctx, gctx):
            cc.restore()

        N.reflect(surf, FLOOR)
        N.reflect(glow, FLOOR, alpha=0.2)

        # --- texto do mundo
        rows = {"FEAR": 0, "THE PAST": 1, "COMFORT": 0, "OPINIONS": 1, "MOTIVATION": -1, "DISCIPLINE": -1,
                "OBSESSION": -2}
        for name, p, a, g in figs:
            if a <= 0.05:
                continue
            na = a
            if name == "YOU":
                na *= 1 - ramp(t, T_WIN, T_WIN + 0.2)
            elif name in ENEMIES:
                na *= 1 - ramp(t, FELL[name] + 0.2, FELL[name] + 0.5)
            else:
                na *= 1 - ramp(t, T_WIN, T_WIN + 0.2)
            draw_name(ctx, gctx, name, p, COL[name], na, rows.get(name, 0))
        for t0, who, txt in THOUGHTS:
            age = t - t0
            if not 0 <= age <= TH_DUR:
                continue
            fig = next((fg for fg in figs if fg[0] == who), None)
            if fig is None:
                continue
            p, col = fig[1], COL[who]
            hx, hy = p["head"]
            big = who in ("YOU", "DISCIPLINE")
            size = 44 if big else 34
            off = {"YOU": 150, "DISCIPLINE": 150, "OBSESSION": 120, "MOTIVATION": 130}.get(who, 115)
            if who in ENEMIES:
                off += 30 * rows[who]
            y = hy - off
            wtxt = len(txt) * size * 0.42
            x = clamp(hx, 60 + wtxt / 2, TEXT_MAX_X - wtxt / 2)
            a = min(1, age / 0.15) * (1 - ramp(age, TH_DUR - 0.35, TH_DUR)) * fig[2]
            N.thought(ctx, gctx, txt, x, y - 10 * smooth(age / TH_DUR), col, a, size, N.pop(age),
                      shake=1.6 if big or (who == "FEAR" and t > DROP) else 0, rnd=rnd)

        add_glow_hq(surf, glow, gain=0.62 + (0.18 + 0.12 * post) * pulse, seed=f)

        # --- composição final
        fl, punch = 0.0, 0.0
        for t0, col, s in IMPACTS:
            if t >= t0:
                fl = max(fl, 0.03 * s * math.exp(-(t - t0) * 14))
                punch = max(punch, 0.07 * s * math.exp(-(t - t0) * 6))
        for b in BREAK.values():
            if DROP < b <= t:
                punch = max(punch, 0.03 * math.exp(-(t - b) * 8))
        if win >= 0:
            fl = max(fl, 0.035 * math.exp(-win * 10))
            punch = max(punch, 0.06 * math.exp(-win * 5))
        if down and t < T_WIN:
            fl = max(fl, 0.018 * math.exp(-bt * 16))
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        you_mid = (you["hip"][0], (you["neck"][1] + you["hip"][1]) / 2)
        z, (fxw, fyw), (axs, ays) = camera(t, you_mid)
        z *= 1 + (0.02 if post else 0.008) * pulse + punch
        fctx.save()
        fctx.translate(axs, ays)
        fctx.scale(z, z)
        fctx.translate(-fxw, -fyw)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()
        if fl > 0:
            fctx.set_operator(cairo.OPERATOR_ADD)
            fctx.set_source_rgba(1, 0.82, 0.5, fl)
            fctx.paint()
            fctx.set_operator(cairo.OPERATOR_OVER)

        k = max(i for i, s in enumerate(STAGES) if s[0] <= t)
        t0, title, day = STAGES[k]
        age = t - t0
        prev_day = STAGES[k - 1][2] if k else 1
        shown_day = int(round(lerp(prev_day, day, smooth(age / 0.4))))
        ta = 1.0 if k == 0 else min(1, 0.35 + age / 0.12)
        ty = TITLE_Y + (0 if k == 0 else 14 * (1 - smooth(age / 0.25)))
        size = 64 if title in ("PULL.", "FREEDOM.") else 44
        if title == "PULL.":
            size *= 1 + 0.12 * math.exp(-((t - T_PULL) / P % 1) * P * 10)
        col = GOLD if title == "FREEDOM." else N.WHITE
        N.neon_title(fctx, None, title, ty, size, col, ta, pulse, max_w=800)
        N.day_counter(fctx, f"DAY {shown_day}", TITLE_Y + 50 + (14 if size > 50 else 0), 1.0)
        draw_text(fctx, HANDLE, 60, 236, 22, (0.85, 0.85, 0.9, 0.5), 1.5)

        add_grain(final, 2.6, f)
        if writer:
            writer.write(final)
        if args.dump and (only is None or f in only):
            os.makedirs(args.dump, exist_ok=True)
            final.write_to_png(os.path.join(args.dump, f"t{t:05.2f}.png"))
        if f in sheet_f and not only:
            pth = os.path.join(os.path.dirname(args.sheet), f"_f{f:03d}.png")
            final.write_to_png(pth)
            sheet_imgs[sheet_f[f]] = pth
        if f % 90 == 0:
            print(f"{t:5.1f}s  you {you['hip'][0]:6.1f}  {title}", flush=True)

    if writer:
        writer.close()
        tmp = args.out.replace(".mp4", "_tmp.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "21", "-tune", "grain", "-pix_fmt", "yuv420p", "-an", "-movflags",
                        "+faststart", tmp], check=True)
        os.replace(tmp, args.out)
        if args.music and sync.offset is not None:
            prev = args.out.replace(".mp4", "_preview_musica.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{max(0.0, sync.offset):.3f}",
                            "-i", args.music, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", prev], check=True)
            print("pré-visualização com música:", prev)
    if sheet_imgs:
        make_sheet(sheet_imgs, args.sheet)


def make_sheet(imgs, path):
    from PIL import Image, ImageDraw, ImageFont
    keys = sorted(imgs)
    tw, th = 300, 533
    sheet = Image.new("RGB", (tw * len(keys) + 10 * (len(keys) + 1), th + 60), (20, 20, 20))
    font = ImageFont.truetype(os.path.expanduser("~/.fonts/Oswald-Bold.ttf"), 30)
    d = ImageDraw.Draw(sheet)
    for j, k in enumerate(keys):
        im = Image.open(imgs[k]).convert("RGB").resize((tw, th), Image.LANCZOS)
        x = 10 + j * (tw + 10)
        sheet.paste(im, (x, 50))
        d.line([(x + tw // 2, 50), (x + tw // 2, 50 + th)], fill=(255, 0, 255), width=1)   # linha x = 540
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
