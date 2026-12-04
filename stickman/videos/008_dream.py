"""Stickman #008 · "WHO CATCHES THEIR DREAM?" — estilo NÉON, 4 faixas de corrida com cidade em parallax.

MOTIVATION (azul), EGO (azul elétrico), OBSESSION (dourado intenso/laranja) e DISCIPLINE (dourado) correm cada um
na sua estrada; à frente de cada um voa uma estrela dourada com asas e a palavra "DREAM" que foge e acelera quando
o corredor acelera (o cão atrás do osso). Medidor "GAP: 12 m" em cada faixa.
  0–1 s   gancho: os 4 já a correr, título com impacto
  1–6 s   Motivation sprinta e fica a centímetros ("SO CLOSE!"); o sonho escapa por pouco
  6–11 s  Ego exibe-se ("LOOK AT ME"); Obsession acelera ("FASTER."); Discipline ritmo constante ("SAME PACE.")
  ~11 s   Motivation pára esgotada ("I'M DONE…"), o sonho some no horizonte, a cidade abranda e pára
  ~14 s   Ego tenta um atalho, tropeça e cai ("WAIT—")
  15–16,8 só restam Obsession e Discipline; quase silêncio visual, câmara a aproximar
  17,00   DROP: Obsession apanha o 1.º sonho, larga-o, aparece um MAIOR ("NOT ENOUGH.")
  17–24   Obsession apanha o 2.º e o 3.º (cada vez maiores e mais longe; pilha de estrelas largadas atrás)
  25–26,8 o sonho da Discipline cansa-se, olha para trás; GAP 12 -> 5 -> 1 m -> AGARRA-O (explosão dourada)
  27–30   Discipline em paz com o sonho nas mãos; Obsession some no horizonte; "WHICH ONE ARE YOU?"; corte seco
Pulsação: batidas reais (lib/beats.py) em tudo — brilho, títulos, estrelas, janelas, candeeiros, riscos,
zoom-murro; contida antes do drop, forte depois (flash curto, tremor no tempo forte, partículas a cada batida).

Música: Stakillaz (music/stakillaz.mp3), drop no segundo 20,968 -> começar aos 3,968 s -> drop aos 17,00 s. 129,2 BPM.

    python3 stickman/videos/008_dream.py                       # -> out/dream_v1.mp4 + preview + folha
    python3 stickman/videos/008_dream.py --frames 0,17 --dump /tmp/f
"""
import argparse
import math
import os
import random
import subprocess
import sys

import cairo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FPS, H, W, THIN, Writer, clamp, draw_text, ensure_font, lerp, pchip, ramp, window  # noqa: E402
from lib.fx import Particles, add_glow_hq, add_grain, blur_surface  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib.city import City  # noqa: E402
from lib.beats import BeatSync  # noqa: E402

S.set_scale(1.5)
K = S.K

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "dream_v1"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
MUSIC_DROP, MUSIC_BPM = 20.968, 129.2      # medido com lib/beats.py
DROP = 17.0
P = 60.0 / MUSIC_BPM
F_BEAT = MUSIC_BPM / 120.0                 # cadência com um passo por batida
HANDLE = "@ThePsychArena"
DURATION = 30.0
NF = int(round(DURATION * FPS))
DT = 1.0 / FPS


def beat(k):
    return DROP + k * P


# ---------- layout ----------
LANE_TOP, LANE_BOTTOM = 410, 1560
LH = (LANE_BOTTOM - LANE_TOP) / 4
GY = 0.77 * LH
RX = 300.0
NAMES = ["MOTIVATION", "EGO", "OBSESSION", "DISCIPLINE"]
COL = {"MOTIVATION": (0.32, 0.55, 1.0), "EGO": (0.10, 0.86, 1.0),
       "OBSESSION": (1.0, 0.56, 0.08), "DISCIPLINE": (1.0, 0.80, 0.30)}
GOLD = N.DREAM_GOLD
WHITE = N.WHITE


def ground(x):
    return GY


def gap_px(g):
    return 50 + 540 * (1 - math.exp(-g / 13.0))


def ease_in(u):
    u = clamp(u)
    return u * u


# ---------- eventos ----------
MOT_STOP = 11.0
EGO_DASH, EGO_TRIP = 13.25, 14.0
TENSE0, TENSE1 = 15.0, DROP - 0.03
C = [beat(1), beat(7), beat(13)]            # Obsession apanha os sonhos 1, 2 e 3
HOLD, THROW = 0.38, 0.55
NEW_D = 0.45                                 # o sonho seguinte aparece Ci + 0,45
OBS_GAPS = [12, 18, 26, 36]
OBS_SIZES = [1.0, 1.35, 1.75, 2.3]
D_TIRED, D_5, D_1, D_GRAB = beat(18), beat(19), beat(20), beat(21)   # 25,36 / 25,83 / 26,29 / 26,75
T_ASK = 28.3
PILE = [(92, GY - 16), (142, GY - 16), (117, GY - 48)]

# cadências (ciclos/s)
F_MOT = pchip([(0, 1.55), (1.4, 1.6), (2.2, 2.25), (3.8, 2.25), (4.6, 1.8), (6, 1.6), (10.0, 1.05), (10.6, 0.55),
               (MOT_STOP, 0.0)])
F_EGO = pchip([(0, 1.7), (EGO_DASH, 1.7), (EGO_DASH + 0.25, 2.4), (EGO_TRIP, 2.4)])
F_OBS = pchip([(0, 1.8), (6, 1.8), (11, 2.35), (TENSE1, 2.35), (DROP, 2.9), (31, 2.9)])

X_MOT = pchip([(0, RX), (1.4, RX), (3.6, 480), (4.4, 470), (6, 340), (10.5, 290), (31, 290)])
X_EGO = pchip([(0, 330), (6, 330), (11, 295), (EGO_DASH, 295), (EGO_TRIP, 440), (31, 440)])
X_OBS = pchip([(0, RX), (6, RX), (11, 380), (TENSE1, 380), (C[0] - 0.15, 470), (C[0] + 0.5, 410),
               (C[1] - 0.9, 420), (C[1] - 0.1, 470), (C[1] + 0.6, 410), (C[2] - 0.9, 420), (C[2] - 0.1, 470),
               (C[2] + 0.6, 410), (27.0, 430), (29.7, 1300)])

G_MOT = pchip([(0, 12), (1.4, 12), (3.5, 0.8), (4.15, 0.5), (4.6, 4), (6, 10), (10.4, 14), (MOT_STOP, 16)])
G_EGO = pchip([(0, 12), (6, 12), (11, 15), (EGO_DASH, 15), (EGO_TRIP, 10.5)])


def f_of(n, t):
    if n == "MOTIVATION":
        return max(0.0, F_MOT(t)) if t < MOT_STOP else 0.0
    if n == "EGO":
        return F_EGO(t) if t < EGO_TRIP else 0.0
    if n == "OBSESSION":
        return F_OBS(t)
    return F_BEAT * (1 - ramp(t, D_GRAB, D_GRAB + 0.7)) if t >= D_GRAB else F_BEAT


def v_of(n, t):
    v = S.run_speed(f_of(n, t))
    if n == "EGO" and t >= EGO_TRIP:
        v = S.run_speed(2.4) * math.exp(-(t - EGO_TRIP) * 9)
    if n == "MOTIVATION" and t >= MOT_STOP:
        v = 0.0
    return v


def obs_target(t):
    """Índice do sonho atual da Obsession."""
    for i, c in enumerate(C):
        if t < c + NEW_D:
            return i
    return 3


def obs_gap(t):
    if t < DROP:
        return 12.0
    i = obs_target(t)
    if i == 0:
        return 12 * (1 - ease_in((t - DROP) / (C[0] - DROP)))
    t_new = C[i - 1] + NEW_D
    if i == 3:
        return float(pchip([(t_new, 36), (27.0, 30), (31, 30)])(t))
    a0 = t_new + 0.5
    if t < a0:
        return float(OBS_GAPS[i])
    u = (t - a0) / (C[i] - a0)
    return OBS_GAPS[i] * (1 - (u * u * (3 - 2 * u) * 0.5 + 0.5 * u * u))


def disc_gap(t):
    if t < D_5:
        return 12.0
    if t < D_1:
        return lerp(12, 5, ramp(t, D_5, D_5 + 0.2))
    if t < D_GRAB:
        return lerp(5, 1, ramp(t, D_1, D_1 + 0.2))
    return 1 - ramp(t, D_GRAB - 0.12, D_GRAB)


def gap_of(n, t):
    if n == "MOTIVATION":
        return G_MOT(t) if t < MOT_STOP else 16 + 40 * (t - MOT_STOP) ** 1.5
    if n == "EGO":
        return G_EGO(t) if t < EGO_TRIP else 10.5 + 30 * (t - EGO_TRIP) ** 1.5
    if n == "OBSESSION":
        return obs_gap(t)
    return disc_gap(t)


# ---------- pré-cálculo (fase da passada e deslocamento do chão por frame) ----------
PH, SCROLL = {}, {}
for _n in NAMES:
    ph = [2 * math.pi * F_BEAT * (0 - DROP)] if _n == "DISCIPLINE" else [0.3 * NAMES.index(_n)]
    sc = [0.0]
    for _f in range(1, NF + 2):
        _t = _f * DT
        ph.append(ph[-1] + 2 * math.pi * f_of(_n, _t) * DT)
        sc.append(sc[-1] + v_of(_n, _t) * DT)
    PH[_n], SCROLL[_n] = ph, sc
EGO_HIT_X = 482.0


def ego_barrier_x(f):
    return EGO_HIT_X + (SCROLL["EGO"][int(round(EGO_TRIP * FPS))] - SCROLL["EGO"][f])


THOUGHTS = {
    "MOTIVATION": [(0.45, "I GOT THIS!", False), (3.2, "SO CLOSE!", True), (11.05, "I'M DONE...", False)],
    "EGO": [(6.4, "LOOK AT ME", True), (12.45, "WATCH THIS.", False), (14.08, "WAIT—", True)],
    "OBSESSION": [(7.2, "FASTER.", False), (9.9, "FASTER.", True), (C[0] + 0.25, "NOT ENOUGH.", True),
                  (C[1] + 0.25, "MORE.", True), (C[2] + 0.25, "NOT ENOUGH.", True), (27.1, "MORE...", False)],
    "DISCIPLINE": [(8.4, "SAME PACE.", False), (19.0, "SAME PACE.", False)],
}
NARR = [(0.7, 10.95, "4 RUNNERS. 4 DREAMS.", WHITE), (11.05, 14.0, "MOTIVATION GAVE UP.", COL["MOTIVATION"]),
        (14.05, 15.0, "EGO FELL.", COL["EGO"]), (15.0, DROP, "TWO LEFT.", WHITE),
        (C[0], C[1], "OBSESSION: 1 DREAM", COL["OBSESSION"]), (C[1], C[2], "OBSESSION: 2 DREAMS", COL["OBSESSION"]),
        (C[2], D_TIRED, "OBSESSION: 3 DREAMS", COL["OBSESSION"]), (D_TIRED, D_GRAB, "WAIT...", GOLD),
        (D_GRAB, T_ASK, "CAUGHT. FOR GOOD.", GOLD)]


# ---------- títulos (camada nítida + brilho desfocado, para pulsar) ----------
def title_layers(lines, h=400):
    """lines: [(parts=[(txt, cor, brilho?)], base_y, size)] -> (nítido, brilho)."""
    sharp = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, h)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, h)
    c, g = cairo.Context(sharp), cairo.Context(glow)
    from lib.core import text_width
    for parts, base, size in lines:
        sp = size * 0.045
        total = sum(text_width(c, p[0], size, sp) for p in parts)
        x = (W - total) / 2
        for txt, col, glw in parts:
            for ox, oy in ((3, 4), (-2, 2), (2, -1)):
                draw_text(c, txt, x + ox, base + oy, size, (0, 0, 0, 0.6), sp)
            draw_text(g, txt, x, base, size, (*col, 1.0 if glw else 0.35), sp)
            x += draw_text(c, txt, x, base, size, (*col, 1.0), sp) + sp
    gb = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, h)
    o = cairo.Context(gb)
    o.set_source_surface(blur_surface(glow, 16), 0, 0)
    o.paint()
    o.set_source_surface(blur_surface(glow, 6), 0, 0)
    o.paint_with_alpha(0.6)
    return sharp, gb


def paint_title(ctx, layers, cx, cy, scale, alpha, glow_a, dx=0.0, dy=0.0):
    sharp, gb = layers
    ctx.save()
    ctx.translate(cx + dx, cy + dy)
    ctx.scale(scale, scale)
    ctx.translate(-cx, -cy)
    ctx.set_source_surface(gb, 0, 0)
    ctx.paint_with_alpha(clamp(glow_a * alpha))
    if glow_a > 1:
        ctx.paint_with_alpha(clamp((glow_a - 1) * alpha))
    ctx.set_source_surface(sharp, 0, 0)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


def draw_thought(ctx, gctx, txt, head, t0, t, col, pulse, strong, rnd):
    age = t - t0
    dur = 1.55
    if age < 0 or age > dur:
        return
    a = ramp(age, 0, 0.1) * (1 - ramp(age, dur - 0.3, dur))
    sc = N.pop(age, 0.3) * (1 + (0.09 if strong else 0.05) * pulse)
    x, y = head[0] + 34, head[1] - 34 - 10 * age
    N.thought(ctx, gctx, txt, x, y, col, a, size=38 if strong else 33, scale=sc, align="left",
              shake=(1.6 + 2.5 * pulse) if strong else 0.0, rnd=rnd)


def draw_gap(ctx, gctx, val, col, pulse, state, flash):
    """Medidor 'GAP 12 m' à direita, por baixo da estrada (fora da coluna dos botões)."""
    y = LH - 12
    xr = 880
    s = 40 * (1 + 0.07 * pulse + 0.35 * flash)
    if state == "lost":
        txt, c = "LOST", (0.5, 0.5, 0.54)
    elif state == "caught":
        txt, c = "CAUGHT", GOLD
    else:
        txt, c = f"{max(0, int(round(val)))} m", col
    c = tuple(lerp(a, 1.0, 0.6 * flash) for a in c)
    from lib.core import text_width
    w = text_width(ctx, txt, s, 1.5)
    draw_text(ctx, txt, xr + 2, y + 3, s, (0, 0, 0, 0.7), 1.5, "right")
    if state != "lost":
        draw_text(gctx, txt, xr, y, s, (*c, 0.55 + 0.4 * pulse + 0.5 * flash), 1.5, "right")
    draw_text(ctx, txt, xr, y, s, (*c, 1), 1.5, "right")
    draw_text(ctx, "GAP", xr - w - 12, y, 21, (0.75, 0.75, 0.8, 0.85), 4, "right", font=THIN)


# ---------- render ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="só estes tempos (s), separados por vírgula")
    ap.add_argument("--dump", help="pasta para gravar cada frame renderizado em PNG")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "out", VER + "_frames.png"))
    ap.add_argument("--music", default=MUSIC if os.path.exists(MUSIC) else None)
    args = ap.parse_args()
    ensure_font()

    only = {int(round(float(s) * FPS)) for s in args.frames.split(",")} if args.frames else None
    sheet_t = [0, 5, 11, 14, 17, 21, 26, 29.5]
    sheet_f = {int(round(s * FPS)): s for s in sheet_t}
    sheet_imgs = {}

    sync = BeatSync.from_audio(MUSIC, DROP, duration=DURATION + 1, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
    print(f"música: BPM {sync.bpm}, drop no segundo {MUSIC_DROP} -> começar no segundo {sync.offset:.3f}; "
          f"drop do vídeo aos {DROP:.2f} s")

    def beat_state(t):
        i = sync.beat_index(t)
        if i < 0:
            return 0.0, False, 0, 1.0
        b = float(sync.beats[i])
        k = int(round((b - DROP) / P))
        e = sync.energy(b + 0.03)
        if b < TENSE0:
            st = 0.55 + 0.45 * e
        elif b < DROP - 0.05:
            st = 0.3
        else:
            st = 0.8 + 0.2 * e
        age = t - b
        return math.exp(-age / 0.14) * st, k % 2 == 0, k, age

    title = title_layers([([("WHO CATCHES", (0.86, 0.86, 0.9), False)], 175, 104),
                          ([("THEIR ", (0.86, 0.86, 0.9), False), ("DREAM?", GOLD, True)], 290, 104)])
    title2 = title_layers([([("WHICH ONE", (0.86, 0.86, 0.9), False)], 175, 110),
                           ([("ARE ", (0.86, 0.86, 0.9), False), ("YOU?", GOLD, True)], 292, 110)])
    TCY = 230

    cities = {n: City(40 + 11 * i, GY, LH, COL[n]) for i, n in enumerate(NAMES)}
    parts = {n: Particles(100 + i) for i, n in enumerate(NAMES)}
    flaps = {n: 0.0 for n in NAMES}
    prev_c = {n: 0.0 for n in NAMES}
    heads = {n: (RX, 0) for n in NAMES}
    star_pos = {n: (0, 0) for n in NAMES}
    last_run = {}
    rnd = random.Random(7)
    trnd = random.Random(8)
    last_beat = -99

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    writer = None if only else Writer(args.out, silent_audio=False, crf=16)

    for f in range(NF):
        t = f * DT
        pulse, strong, bk, bage = beat_state(t)
        post = t >= DROP
        tense = ramp(t, TENSE0, TENSE0 + 0.5) * (1 - ramp(t, TENSE1, DROP))
        new_beat = bk != last_beat and bage < DT
        last_beat = bk

        # ---------- estado de cada corredor ----------
        S_ = {}
        for n in NAMES:
            ph = PH[n][f]
            v = v_of(n, t)
            st = dict(v=v, running=v > 20, glow=0.9, star=None, gap=gap_of(n, t), gstate="", dim=0.0, flash=0.0)
            if n == "MOTIVATION":
                x = X_MOT(t)
                if t < MOT_STOP - 0.35:
                    pose = S.run_pose(GY, x, ph, lean=lerp(17, 5, ramp(t, 6, 10.5)), lift=lerp(26, 10, ramp(t, 6, 10.8)))
                    last_run[n] = pose
                else:
                    stop = S.hands_on_knees_pose(GY, x + 8, t, breath=ramp(t, MOT_STOP, MOT_STOP + 0.4))
                    pose = S.blend(last_run[n], stop, ramp(t, MOT_STOP - 0.35, MOT_STOP + 0.1))
                st["glow"] = 0.9 - 0.35 * ramp(t, 9, 12)
                st["dim"] = 0.5 * ramp(t, 11.6, 12.6)
                if t > MOT_STOP + 0.4:
                    st["gstate"] = "lost"
            elif n == "EGO":
                x = X_EGO(t)
                if t < EGO_TRIP:
                    show = window(t, 6.2, 11.2, 0.35)
                    pose = S.run_pose(GY, x, ph, lean=lerp(15, -4, show), lift=24)
                    if show > 0:
                        look = 9 * K * math.sin((t - 6.2) * 3.6) * show
                        up = S.arms_up(pose, t, spread=1.0)
                        pose = S.blend(pose, up, show)
                        pose["head"] = (pose["head"][0] + look, pose["head"][1] - 2 * show)
                    last_run[n] = pose
                    st["fall_x"] = x
                else:
                    ft = t - EGO_TRIP
                    xb = x + 70 * (1 - math.exp(-ft * 5))
                    fd = 0.28
                    if ft < fd:
                        k = ft / fd
                        stumble = S.run_pose(GY, xb, ph, lean=60, lift=8)
                        pose = S.blend(last_run[n], stumble, min(1, k * 2)) if k < 0.5 else \
                            S.blend(stumble, S.prone_pose(GY, xb - 20), (k - 0.5) * 2)
                    else:
                        pose = S.prone_pose(GY, xb - 20)
                        if ft > 0.6:
                            pose = S.offset(pose, 0, -1.0 * abs(math.sin(ft * 3)))
                    st["impact"] = abs(ft - fd) < DT / 2
                    st["fall_x"] = xb
                st["dim"] = 0.5 * ramp(t, 14.9, 15.7)
                st["glow"] = 0.9 - 0.35 * ramp(t, 14.0, 15.0)
                if t > EGO_TRIP + 0.9:
                    st["gstate"] = "lost"
            elif n == "OBSESSION":
                x = X_OBS(t)
                lean = lerp(16, 24, ramp(t, 6, 11))
                pose = S.run_pose(GY, x, ph, lean=lean, lift=26, stride=S.RUN_STRIDE * (1 + 0.12 * post))
                i = obs_target(t)
                held = None
                for j, c in enumerate(C):
                    if c - 0.05 <= t < c + HOLD:
                        held = j
                if held is not None:
                    pose = S.arms_up(pose, t, spread=0.7)
                elif t >= DROP:
                    ai = C[i] - 0.6 if i < 3 else None
                    if ai is not None:
                        pass
                st["held"] = held
                st["glow"] = 1.0 + 0.25 * post
            else:  # DISCIPLINE
                x = RX
                if t < D_GRAB:
                    pose = S.run_pose(GY, x, ph, lean=13, lift=22)
                    last_run[n] = pose
                else:
                    stand = S.stand_pose(ground, x + 6, "down", t)
                    pose = S.blend(S.run_pose(GY, x, ph, lean=13, lift=22), stand, ramp(t, D_GRAB, D_GRAB + 0.7))
                st["glow"] = 0.95 + 0.6 * ramp(t, D_GRAB, D_GRAB + 0.3)
            st["x"] = x

            # --- estrela (sonho) desta faixa
            g = st["gap"]
            flaps[n] += 2 * math.pi * (1.4 + v / 140.0) * DT
            fl = math.sin(flaps[n])
            sx = x + 60 + gap_px(g)
            sy = GY - 118 + 7 * fl
            size, face, tired, alpha, look = 1.0, 1, 0.0, 1.0, 0.0
            if n == "MOTIVATION":
                sy -= 52 * window(t, 4.05, 5.0, 0.25)                     # esquiva-se à mão
                if t > MOT_STOP:
                    u = t - MOT_STOP
                    sx += 260 * u * u
                    sy -= 45 * u
                    size *= math.exp(-0.55 * u)
                    alpha = 1 - ramp(t, 12.6, 13.6)
                    look = -1 if t < MOT_STOP + 0.5 else 0
                if 2.9 < t < 4.5:
                    pose = S.reach_arm(pose, (sx - 20, sy + 10), "R", window(t, 2.9, 4.5, 0.3))
            elif n == "EGO":
                if t > EGO_TRIP + 0.2:
                    u = t - EGO_TRIP - 0.2
                    sx += 260 * u * u
                    sy -= 45 * u
                    size *= math.exp(-0.55 * u)
                    alpha = 1 - ramp(t, 15.4, 16.3)
            elif n == "OBSESSION":
                i = obs_target(t)
                size = OBS_SIZES[i]
                sy = GY - 118 - 18 * (size - 1) + 7 * fl
                if i > 0:
                    age = t - (C[i - 1] + NEW_D)
                    size *= N.pop(age, 0.35)
                    alpha = ramp(age, 0, 0.1)
                held = st["held"]
                if held is not None:            # sonho apanhado por cima da cabeça
                    hx, hy = pose["head"]
                    k = ramp(t, C[held] - 0.06, C[held])
                    size = OBS_SIZES[held]
                    sx = lerp(x + 60, hx + 6, k)
                    sy = lerp(GY - 118 - 18 * (size - 1), hy - 26 - 28 * size, k)
                    alpha = 1.0
                elif t < DROP + 0.01 or i == 0:
                    pass
                sx = min(sx, 935 - 30 * size)
                if t > 27.0:                    # some no horizonte (com o corredor)
                    alpha *= 1 - ramp(t, 28.6, 29.6)
            else:
                tired = ramp(t, D_TIRED - 0.35, D_TIRED + 0.1)
                face = -1 if t > D_TIRED - 0.2 else 1
                sy += 22 * tired
                if t >= D_GRAB - 0.12:          # nas mãos
                    neck = pose["neck"]
                    hold = (neck[0] + 34 * K, neck[1] + 20 * K)
                    k = ramp(t, D_GRAB - 0.12, D_GRAB)
                    sx, sy = lerp(sx, hold[0], k), lerp(sy, hold[1], k)
                    size = 1.0 + 0.25 * ramp(t, D_GRAB, D_GRAB + 0.5)
                    pose = S.hold_front(pose, (sx - 4, sy + 6))
                    tired = tired * (1 - ramp(t, D_GRAB, D_GRAB + 0.4))
                    face = 1 if t > D_GRAB + 0.3 else -1
                    fl = math.sin(t * 3.2) * 0.4
                    sy += 0 if t < D_GRAB else 2 * math.sin(t * 2)
                    st["gstate"] = "caught" if t > D_GRAB + 0.05 else ""
            st.update(pose=pose, star=dict(x=sx, y=sy, size=size, flap=fl, face=face, tired=tired, alpha=alpha,
                                           look=look))
            star_pos[n] = (sx, sy)
            heads[n] = pose["head"]
            S_[n] = st

        # ---------- partículas ----------
        for n in NAMES:
            st, Pt, col = S_[n], parts[n], COL[n]
            pose, v = st["pose"], st["v"]
            c = (PH[n][f] / (2 * math.pi)) % 1.0
            if st["running"]:
                if rnd.random() < 0.6 + (0.8 if post else 0):
                    px, py = S.limb_point(pose, rnd.random(), rnd.random())
                    Pt.emit(px, py, 1, vx=(-v * 0.9 - 40, -v * 0.4 + 10), vy=(-60, -5), life=(0.4, 0.9),
                            size=(1.2, 2.4), color=col, g=-30, kind="ember")
                for foot, cc in (("footL", 0.0), ("footR", 0.5)):
                    if (prev_c[n] - cc) % 1.0 > (c - cc) % 1.0:
                        fx_, _ = pose[foot]
                        Pt.emit(fx_, GY - 2, 4, vx=(-v * 0.9, -v * 0.3), vy=(-70, -15), life=(0.3, 0.7),
                                size=(1.4, 3.0), color=(0.7, 0.68, 0.66), g=200)
            prev_c[n] = c
            s = st["star"]
            if s["alpha"] > 0.3 and not (n == "DISCIPLINE" and t > D_GRAB + 0.4):
                if rnd.random() < 0.4 + v / 600:
                    Pt.emit(s["x"] - 20 * s["size"], s["y"], 1, vx=(-v * 0.8 - 30, -v * 0.3), vy=(-20, 20),
                            life=(0.3, 0.7), size=(1.0, 2.2), color=GOLD, g=-10, kind="ember")
            if new_beat and tense < 0.5:                      # partículas a cada batida
                if st["running"] or (n == "DISCIPLINE" and t > D_GRAB):
                    nb = 12 if post else 3
                    for _ in range(nb):
                        px, py = S.limb_point(pose, rnd.random(), rnd.random())
                        Pt.emit(px, py, 1, vx=(-260, 120), vy=(-200, 40), life=(0.2, 0.5), size=(1.0, 2.2),
                                color=col, g=250, kind="spark")
                if s["alpha"] > 0.3:
                    Pt.emit(s["x"], s["y"], 8 if post else 2, vx=(-220, 220), vy=(-220, 160), life=(0.2, 0.5),
                            size=(1.0, 2.0), color=GOLD, g=150, kind="spark")
            if st.get("impact"):
                xi = st["fall_x"]
                Pt.emit(xi, GY - 3, 26, vx=(-160, 160), vy=(-160, -20), life=(0.4, 1.0), size=(2, 4.5),
                        color=(0.7, 0.66, 0.62), g=380)
                Pt.emit(xi + 40, GY - 6, 12, vx=(-200, 220), vy=(-220, -20), life=(0.15, 0.4), size=(1.2, 2.2),
                        color=COL["EGO"], g=400, kind="spark")
            if n == "OBSESSION":
                for c_ in C:
                    if abs(t - c_) < DT / 2:
                        Pt.emit(s["x"], s["y"], 70, vx=(-420, 420), vy=(-380, 260), life=(0.3, 0.9),
                                size=(1.4, 3.2), color=GOLD, g=160, kind="spark")
            if n == "DISCIPLINE" and abs(t - D_GRAB) < DT / 2:
                Pt.emit(s["x"], s["y"], 170, vx=(-650, 650), vy=(-520, 380), life=(0.4, 1.4), size=(1.6, 3.8),
                        color=GOLD, g=110, kind="spark")
                Pt.emit(s["x"], s["y"], 60, vx=(-300, 300), vy=(-300, 200), life=(0.6, 1.6), size=(1.5, 3.0),
                        color=(1, 0.95, 0.8), g=-20, kind="ember")
            if post and abs(t - DROP) < DT / 2 and st["running"]:
                Pt.emit(st["x"], GY - 60, 50, vx=(-600, 200), vy=(-300, 200), life=(0.2, 0.7), size=(1.4, 3.0),
                        color=col, g=200, kind="spark")
            Pt.step(DT)

        if only is not None and f not in only:
            continue

        # ---------- câmara ----------
        z = 1.0 + 0.12 * (1 - ramp(t, 0, 0.45))                       # gancho: recua para o plano
        cy = LANE_TOP + 2 * LH
        cx = W / 2
        zt = 0.07 * ramp(t, TENSE0, 16.8) * (1 - ramp(t, 16.82, 16.97))   # crise: aproxima das duas últimas
        zf = 0.10 * ramp(t, 27.0, 30.0)                                  # fim: aproxima da Discipline
        z += zt + zf
        if zt > 0:
            cy = lerp(cy, LANE_TOP + 3 * LH, zt / 0.07)
        if zf > 0:
            k = zf / 0.10
            cy, cx = lerp(cy, LANE_TOP + 3.5 * LH, k), lerp(cx, 380, k)
        punch = (0.010 if not post else (0.022 + (0.01 if strong else 0))) * pulse
        z += punch
        shake = (0.0, 0.0)
        if post and strong:
            a = 5.0 * pulse
            shake = (trnd.uniform(-a, a), trnd.uniform(-a * 0.7, a * 0.7))
        if abs(t - DROP) < 0.25:
            a = 10 * (1 - (t - DROP) / 0.25) if t >= DROP else 0
            shake = (shake[0] + trnd.uniform(-a, a), shake[1] + trnd.uniform(-a, a))
        if 0 <= t - D_GRAB < 0.3:
            a = 9 * (1 - (t - D_GRAB) / 0.3)
            shake = (shake[0] + trnd.uniform(-a, a), shake[1] + trnd.uniform(-a, a))

        # ---------- fundo ----------
        ctx.set_source_rgb(*N.INK)
        ctx.paint()
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)

        for c in (ctx, gctx):
            c.save()
            c.rectangle(0, LANE_TOP - 2, W, LANE_BOTTOM - LANE_TOP + 4)
            c.clip()
            c.translate(cx + shake[0], cy + shake[1])
            c.scale(z, z)
            c.translate(-cx, -cy)

        for li, n in enumerate(NAMES):
            st, col = S_[n], COL[n]
            top = LANE_TOP + li * LH
            for c in (ctx, gctx):
                c.save()
                c.translate(0, top)
                c.rectangle(0, 0, W, LH)
                c.clip()
            alive = st["running"] or (n == "DISCIPLINE" and t < D_GRAB + 2.0)
            lp = pulse * (1.0 if alive or t < 11 else 0.35)
            city = cities[n]
            sc = SCROLL[n][f]
            city.sky(ctx, gctx, sc, lp, bk)
            city.road(ctx, gctx, sc, lp)
            spd = st["v"] / 700.0
            sl = clamp(spd - 0.35) * (0.35 + 0.65 * lp) * (1.6 if post else 0.8) * (1 - tense)
            city.speed_lines(ctx, gctx, sc, sl)

            # Ego: placa do atalho + barreira onde tropeça
            if n == "EGO" and 12.0 < t < 16.5:
                bx = ego_barrier_x(f)
                if -100 < bx < W + 300:
                    sxp = bx - 150
                    ctx.set_source_rgba(0.3, 0.3, 0.34, 1)
                    ctx.set_line_width(3)
                    ctx.move_to(sxp, GY)
                    ctx.line_to(sxp, GY - 120)
                    ctx.stroke()
                    N._glow_text(ctx, gctx, "SHORTCUT", sxp, GY - 128, 26, (0.3, 1.0, 0.6), 1.0, 2.5, "center",
                                 0.6 + 0.4 * lp, font="Oswald")
                    ax, ay = sxp + 62, GY - 138
                    for cc_, wd, rgba in ((gctx, 7, (0.3, 1.0, 0.6, 0.6)), (ctx, 3, (0.6, 1.0, 0.8, 1))):
                        cc_.set_source_rgba(*rgba)
                        cc_.set_line_width(wd)
                        cc_.move_to(ax, ay + 10)
                        cc_.line_to(ax + 22, ay - 10)
                        cc_.move_to(ax + 8, ay - 11)
                        cc_.line_to(ax + 22, ay - 10)
                        cc_.line_to(ax + 21, ay + 3)
                        cc_.stroke()
                    for cc_, wd, rgba in ((gctx, 9, (1.0, 0.3, 0.2, 0.6)), (ctx, 4, (1.0, 0.45, 0.35, 1))):
                        cc_.set_source_rgba(*rgba)
                        cc_.set_line_width(wd)
                        cc_.move_to(bx - 14, GY)
                        cc_.line_to(bx - 14, GY - 26)
                        cc_.move_to(bx + 14, GY)
                        cc_.line_to(bx + 14, GY - 26)
                        cc_.move_to(bx - 20, GY - 22)
                        cc_.line_to(bx + 20, GY - 22)
                        cc_.stroke()

            # Obsession: pilha de sonhos largados (atrás) e o que está a ser atirado
            if n == "OBSESSION":
                for j, c_ in enumerate(C):
                    t0 = c_ + HOLD
                    if t < t0:
                        continue
                    u = clamp((t - t0) / THROW)
                    hx, hy = S_[n]["x"] + 6, GY - 190
                    px, py = PILE[j]
                    xx = lerp(hx, px, u)
                    yy = lerp(hy, py, u) - 80 * math.sin(math.pi * u)
                    sz = OBS_SIZES[j] * lerp(1.0, 0.55, u)
                    N.dream_star(ctx, gctx, xx, yy, sz, 0.0, 1.0, 0.4 * (1 - u), rot=-6 * u + (j * 0.5) * (u >= 1),
                                 grey=0.8 * u, label=u < 0.5, tired=1.0)

            # estrela do sonho
            s = st["star"]
            sg = (0.75 + 0.6 * lp) if t < DROP else (0.9 + 0.9 * lp)
            if tense > 0:
                sg *= 1 - 0.5 * tense
            if n == "DISCIPLINE" and t >= D_GRAB:
                sg = 1.6 + 1.0 * lp
                k = ramp(t, D_GRAB, D_GRAB + 0.8)
                N.god_rays(ctx, gctx, s["x"], s["y"], 0.9 * k * (0.8 + 0.4 * lp), t, col=GOLD, n=20, length=900)
                rg = cairo.RadialGradient(s["x"], s["y"], 0, s["x"], s["y"], 420)
                rg.add_color_stop_rgba(0, 1.0, 0.85, 0.45, 0.35 * k)
                rg.add_color_stop_rgba(1, 1.0, 0.85, 0.45, 0)
                ctx.set_source(rg)
                ctx.paint()
            if n == "DISCIPLINE" and t >= D_GRAB - 0.12:
                pass
            star_args = dict(size=s["size"] * (1 + (0.03 if t < DROP else 0.07) * lp), flap=s["flap"],
                             alpha=s["alpha"], glow=sg, face=s["face"], look=s["look"], tired=s["tired"])
            front_star = n == "DISCIPLINE" and t >= D_GRAB - 0.12 or (n == "OBSESSION" and st.get("held") is not None)
            if not front_star:
                N.dream_star(ctx, gctx, s["x"], s["y"], **star_args)
            # reflexo do boneco na estrada molhada
            S.draw_figure(ctx, S.reflect_pose(st["pose"], GY), color=tuple(c_ * 0.5 for c_ in col), alpha=0.18,
                          core=0)
            parts[n].draw(ctx, gctx)
            gl = st["glow"] * (1 + (0.35 if t < DROP else 0.8) * lp) * (1 - 0.4 * tense)
            N.figure(ctx, gctx, st["pose"], col, glow=gl)
            if front_star:
                N.dream_star(ctx, gctx, s["x"], s["y"], **star_args)

            for (t0, txt, strong_) in THOUGHTS[n]:
                draw_thought(ctx, gctx, txt, heads[n], t0, t, col, lp, strong_, trnd)

            # flashes da faixa
            fl = 0.0
            if n == "OBSESSION":
                for c_ in C:
                    if t >= c_:
                        fl = max(fl, 0.32 * math.exp(-(t - c_) / 0.12))
            if n == "DISCIPLINE" and t >= D_GRAB:
                fl = max(fl, 0.6 * math.exp(-(t - D_GRAB) / 0.2))
            if fl > 0.01:
                ctx.set_source_rgba(1.0, 0.92, 0.7, fl)
                ctx.paint()

            dim = st["dim"]
            if tense > 0 and n in ("OBSESSION", "DISCIPLINE"):
                dim = max(dim, 0.22 * tense)
            if n != "DISCIPLINE" and t > D_GRAB:
                dim = max(dim, 0.45 * ramp(t, D_GRAB + 0.2, D_GRAB + 1.2))
            if dim > 0:
                ctx.set_source_rgba(0, 0, 0, dim)
                ctx.paint()
                gctx.set_operator(cairo.OPERATOR_DEST_OUT)
                gctx.set_source_rgba(0, 0, 0, dim)
                gctx.paint()
                gctx.set_operator(cairo.OPERATOR_OVER)
            if lp > 0:                                         # halo da cor a bater nas bordas da faixa
                a = (0.05 if t < DROP else 0.12) * lp
                lg = cairo.LinearGradient(0, 0, 0, LH)
                lg.add_color_stop_rgba(0, *col, a)
                lg.add_color_stop_rgba(0.2, *col, 0)
                lg.add_color_stop_rgba(0.8, *col, 0)
                lg.add_color_stop_rgba(1, *col, a)
                gctx.set_source(lg)
                gctx.paint()

            # nome e medidor
            na = 1.0 - 0.45 * (dim > 0.3)
            N._glow_text(ctx, gctx, n, 26, 40, 25, col, na, 25 * 0.22, "left", 0.3 + 0.4 * lp, lite=0.25)
            gfl = 0.0
            if n == "OBSESSION":
                for c_ in C:
                    if t >= c_ - 0.02:
                        gfl = max(gfl, math.exp(-(t - c_) / 0.25))
            if n == "DISCIPLINE":
                for tt in (D_5, D_1, D_GRAB):
                    if t >= tt:
                        gfl = max(gfl, math.exp(-(t - tt) / 0.25))
            draw_gap(ctx, gctx, st["gap"], col, lp, st["gstate"], gfl)
            for c in (ctx, gctx):
                c.restore()

        # divisórias finas a pulsar
        for i in range(5):
            y = LANE_TOP + i * LH
            ctx.set_source_rgba(0.45, 0.45, 0.55, 0.35 + 0.35 * pulse)
            ctx.set_line_width(1.5 + 1.2 * pulse)
            ctx.move_to(0, y)
            ctx.line_to(W, y)
            ctx.stroke()
        for c in (ctx, gctx):
            c.restore()

        # ---------- títulos (fixos no ecrã) ----------
        tp = (0.018 if t < DROP else 0.04) * pulse
        sw = ramp(t, T_ASK - 0.15, T_ASK)
        if t < 0.22:                                        # gancho: título bate com impacto
            u = t / 0.22
            sc = 1 + 0.55 * (1 - u) ** 2
            j = 9 * (1 - u)
            dx, dy = trnd.uniform(-j, j), trnd.uniform(-j, j)
        else:
            sc, dx, dy = 1.0, 0.0, 0.0
        ga = 0.55 + (0.45 if t < DROP else 1.0) * pulse
        if tense > 0:
            ga *= 1 - 0.4 * tense
        if sw < 1:
            paint_title(ctx, title, W / 2, TCY, sc + tp, 1 - sw, ga, dx, dy)
        if sw > 0:
            age = t - T_ASK + 0.15
            paint_title(ctx, title2, W / 2, TCY, N.pop(age, 0.28) + tp, sw, ga + 0.4)
        for (t0, t1, txt, col) in NARR:
            if t0 <= t < t1:
                a = ramp(t, t0, t0 + 0.12) * (1 - ramp(t, t1 - 0.12, t1)) * (1 - sw)
                N.neon_title(ctx, gctx, txt, 364, size=30, col=col, alpha=a, pulse=pulse)
        draw_text(ctx, HANDLE, 30, 396, 20, (0.88, 0.88, 0.9, 0.55), 1.5)

        gain = (1.0 + 0.35 * pulse) if t < DROP else (1.05 + 0.7 * pulse)
        gain *= 1 - 0.3 * tense
        add_glow_hq(surf, glow, gain=gain, seed=f)

        # flashes globais (curtos e moderados)
        fl = 0.35 * math.exp(-t / 0.15)
        if post:
            fl = max(fl, 0.45 * math.exp(-(t - DROP) / 0.12))
            if strong:
                fl = max(fl, 0.05 * pulse)
        if fl > 0.01:
            ctx.set_source_rgba(1, 0.97, 0.9, fl)
            ctx.paint()
        add_grain(surf, 2.6, f)

        if writer:
            writer.write(surf)
        if args.dump and (only is None or f in only):
            os.makedirs(args.dump, exist_ok=True)
            surf.write_to_png(os.path.join(args.dump, f"t{t:05.2f}.png"))
        if f in sheet_f and not only:
            pth = os.path.join(os.path.dirname(args.sheet), f"_sheet_{f:03d}.png")
            surf.write_to_png(pth)
            sheet_imgs[sheet_f[f]] = pth
        if f % 90 == 0:
            print(f"{t:5.1f}s", flush=True)

    if writer:
        writer.close()
        tmp = args.out.replace(".mp4", "_tmp.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "21", "-tune", "grain", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", tmp],
                       check=True)
        os.replace(tmp, args.out)
        if args.music:
            prev = args.out.replace(".mp4", "_preview_musica.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{sync.offset:.3f}",
                            "-i", args.music, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", prev], check=True)
            print("pré-visualização com música:", prev, f"(música a começar aos {sync.offset:.2f} s)")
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
        d.text((x + 4, 8), f"{k:g} s".replace(".", ","), fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
