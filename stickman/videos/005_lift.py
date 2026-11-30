"""Stickman #005 · "WHO LIFTS THE MOST IN 1 YEAR?" (Ego vs Motivation vs Discipline vs Obsession).

Peso morto, 4 lado a lado (vista de lado), kg por cima de cada um e "DAY N" a correr por baixo do título.
História (aprovada pelo dono, 30/11/2026):
  Ego carrega 200 kg logo no dia 2 e falha (0 reps) · Motivation +20 kg por dia, encrava nos 180 e desiste ·
  Discipline +2,5 kg por semana, chega aos 200 kg e pára ("GOAL REACHED.") · Obsession carrega 300 e
  no drop (17,0 s) levanta-os; depois nunca mais pára até ao último frame ("I WANT TO COMPETE. I WANT TO BE
  THE BEST."). Últimos 2 s: "DISCIPLINE GETS YOU THERE. OBSESSION TAKES YOU FURTHER." + "YES or NO?? 👇"
  por cima da ação, corte seco a meio de uma repetição.
Sem áudio no ficheiro final (o dono junta o Stakillaz na app: começar a música aos 3,97 s).

    python3 stickman/videos/005_lift.py                      # -> stickman/out/lift_v1.mp4 + pré-visualização + folha
    python3 stickman/videos/005_lift.py --frames 3,9,15,17,29.5 --dump /tmp/f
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
from lib.core import FPS, H, W, Writer, clamp, draw_text, ensure_font, lerp, pchip, ramp, text_width  # noqa: E402
from lib.fx import Particles, add_glow, twinkle  # noqa: E402
from lib import stick as S  # noqa: E402
from lib.beats import BeatSync  # noqa: E402
from lib.ui import GOLD, RED, ease_back, make_title  # noqa: E402

S.set_scale(2.8)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "lift_v5"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.0
NF = int(DURATION * FPS)
BPM = 129.2
PERIOD = 60.0 / BPM
END_TXT = 24.3      # frase final (quando a Discipline cumpre o objetivo)
YES_T = 27.0        # "YES or NO?? 👇"

# ---------- layout ----------
TOP = 262
FLOOR_Y = 1420
NAMES = ["EGO", "MOTIVATION", "DISCIPLINE", "OBSESSION"]
XS = {"EGO": 140, "MOTIVATION": 380, "DISCIPLINE": 620, "OBSESSION": 860}
COL = {"EGO": (1.0, 0.30, 0.40), "MOTIVATION": (1.0, 0.64, 0.10),
       "DISCIPLINE": (0.12, 0.80, 1.0), "OBSESSION": (0.74, 0.34, 1.0)}
GREY = (0.80, 0.80, 0.80)
NAME_Y = 790
KG_Y = 870
STATUS_Y = 920
R_PLATE = S.PLATE_R * S.K
MARGIN = 340        # cena prolongada para os lados: o zoom centrado nunca mostra faixas pretas


def ground(x):
    return FLOOR_Y


def rep_u(t, t0, period):
    """Repetições contínuas a partir de t0 (em baixo): 0 -> 1 (bloqueio) -> 0."""
    c = (t - t0) / period
    return 0.5 - 0.5 * math.cos(2 * math.pi * c), c


def q(v, step):
    return step * math.floor(v / step + 1e-6)


# ---------- personagens ----------
EGO_LOAD, EGO_PULL, EGO_FAIL, EGO_SIT = 2.6, 3.0, 4.35, 4.85


def st_ego(t, rnd):
    x = XS["EGO"]
    st = dict(w=60.0 if t < EGO_LOAD else 200.0, status=None, embers=0.9, alpha=1.0, gripping=True, u=0.0)
    if t < 2.2:
        u, _ = rep_u(t, -0.35, 1.15)
        u *= 1 - ramp(t, 1.85, 2.2)
        pose = S.deadlift_pose(FLOOR_Y, x, u)
    elif t < EGO_PULL:
        u = 0.0
        pose = S.deadlift_pose(FLOOR_Y, x, 0.0)
    elif t < EGO_FAIL:
        u = 0.07 * ramp(t, EGO_PULL, EGO_PULL + 0.4) + 0.012 * math.sin(t * 60)
        pose = S.deadlift_pose(FLOOR_Y, x, u)
        k = 1.5 * ramp(t, EGO_PULL, EGO_FAIL)
        pose = S.offset(pose, rnd.uniform(-k, k), rnd.uniform(-k, k))
    else:
        u = 0.0
        a = ramp(t, EGO_FAIL, EGO_SIT)
        pose = S.blend(S.deadlift_pose(FLOOR_Y, x, 0.0), S.sit_pose(ground, x - 22 * S.K), a)
        pose = S.offset(pose, 0, -26 * math.sin(math.pi * a))
        st["gripping"] = False
        st["status"] = ("0 REPS", EGO_FAIL + 0.1)
        st["embers"] = 0.25
        st["landed"] = abs(t - EGO_SIT) < 0.5 / FPS
    st.update(pose=pose, u=u)
    return st


MOT_FAST, MOT_STUCK, MOT_DROPBAR, MOT_UP, MOT_WALK = 5.2, 8.2, 9.15, 9.55, 9.95
MOT_FAST_P = 0.6


def st_motivation(t, rnd):
    x = XS["MOTIVATION"]
    st = dict(status=None, embers=1.4, alpha=1.0, gripping=True)
    if t < MOT_FAST:
        u, _ = rep_u(t, -0.15, 1.04)
        w = 60.0
    elif t < MOT_STUCK:
        u, c = rep_u(t, MOT_FAST, MOT_FAST_P)
        w = min(160.0, 80.0 + 20 * math.floor(c))
    elif t < MOT_DROPBAR:
        w = 180.0
        u = 0.28 * ramp(t, MOT_STUCK + 0.05, MOT_STUCK + 0.45) - 0.28 * ramp(t, 8.95, MOT_DROPBAR)
        u += 0.015 * math.sin(t * 55)
    else:
        w, u = 180.0, 0.0
    pose = S.deadlift_pose(FLOOR_Y, x, max(0.0, u))
    if MOT_STUCK < t < MOT_DROPBAR:
        k = 1.4
        pose = S.offset(pose, rnd.uniform(-k, k), rnd.uniform(-k, k))
    if t >= MOT_DROPBAR:
        st["gripping"] = False
        st["status"] = ("QUIT", MOT_UP)
        stand = S.stand_pose(ground, x - 4)
        if t < MOT_WALK:
            pose = S.blend(S.deadlift_pose(FLOOR_Y, x, 0.0), stand, ramp(t, MOT_DROPBAR + 0.1, MOT_UP))
        else:
            d = 75 * (t - MOT_WALK)
            xh = x - 4 - d
            pose = S.mirror(S.walk_pose(FLOOR_Y, xh, d * 0.075, slump=0.7), xh)
            pose = S.blend(stand, pose, ramp(t, MOT_WALK, MOT_WALK + 0.3))
            st["alpha"] = 1 - ramp(t, 10.6, 12.2)
        st["embers"] = 0.3 * st["alpha"]
    st.update(pose=pose, w=w, u=max(0.0, u))
    return st


DIS_LAST, DIS_GOAL, DIS_LOWER, DIS_REL, DIS_STAND = 23.5, 24.0, 24.7, 25.1, 25.6


def st_discipline(t, rnd):
    x = XS["DISCIPLINE"]
    w = min(250.0, q(60 + 190 * clamp(t / DIS_GOAL), 2.5))
    st = dict(w=w, status=None, embers=0.9, alpha=1.0, gripping=True)
    if t < DIS_LAST:
        u, _ = rep_u(t, DIS_LAST - 23.0, 1.0)   # termina em baixo em DIS_LAST
    elif t < DIS_GOAL:
        u = ramp(t, DIS_LAST, DIS_GOAL)
    elif t < DIS_LOWER:
        u = 1.0
    else:
        u = 1 - ramp(t, DIS_LOWER, DIS_REL)
    pose = S.deadlift_pose(FLOOR_Y, x, u)
    if t >= DIS_GOAL:
        st["status"] = ("GOAL", DIS_GOAL)
    if t >= DIS_REL:
        st["gripping"] = False
        stand = S.stand_pose(ground, x - 4)
        pose = S.blend(pose, stand, ramp(t, DIS_REL, DIS_STAND))
        br = 1.5 * math.sin(t * 2.2)  # respira, calma
        pose = {k: (v[0], v[1] + (br if k in ("head", "neck") else 0)) for k, v in pose.items()}
        st["embers"] = 0.5
    st.update(pose=pose, u=u)
    return st


OBS_BURST = DROP + 15 * PERIOD   # ≈23,97 s: a Discipline cumpre o objetivo e a Obsession explode (numa batida)
OBS_GRIND = OBS_BURST - 0.9      # tremor e aura a crescer até à explosão


def obs_count(t):
    """Depois da explosão: uma repetição por batida, bloqueio em cada batida (c = k + 0.5)."""
    return 0.5 + (t - OBS_BURST) / PERIOD


OBS_TOP = 400.0


def st_obsession(t, rnd):
    """Igual à Discipline (ritmo e peso) até ela cumprir o objetivo (250 kg); aí explode até aos 400 kg."""
    x = XS["OBSESSION"]
    st = dict(status=None, embers=1.4, alpha=1.0, gripping=True)
    if t < OBS_BURST:
        if t < DIS_LAST:
            u, _ = rep_u(t, DIS_LAST - 23.0, 1.0)        # mesma fase da Discipline
        else:
            u = ramp(t, DIS_LAST, OBS_BURST)
        w = q(60 + 190 * clamp(t / DIS_GOAL), 2.5)
        pose = S.deadlift_pose(FLOOR_Y, x, u)
        if t > OBS_GRIND:                                 # tensão antes do drop
            k = 0.4 + 1.8 * ramp(t, OBS_GRIND, OBS_BURST)
            pose = S.offset(pose, rnd.uniform(-k, k), rnd.uniform(-k, k))
            st["embers"] = 2.4
    else:
        c = obs_count(t)
        u = 0.5 - 0.5 * math.cos(2 * math.pi * c)
        w0 = 250.0
        n = math.floor(obs_count(NF / FPS - 1e-3))
        if math.floor(c) < 1:
            w = w0
        elif math.floor(c) < n:
            w = min(OBS_TOP, q(w0 + (OBS_TOP - w0) * math.floor(c) / n, 5))
        else:
            w = OBS_TOP
        pose = S.deadlift_pose(FLOOR_Y, x, u)
        st["embers"] = 3.2
        st["power"] = True
    st.update(pose=pose, w=w, u=u)
    return st


# ---------- pensamentos ----------
# (início, texto, estilo): 'w' cor da personagem, 'B' grande (frase da Obsession). '|' parte a linha.
THOUGHTS = {
    "EGO": [(2.45, "WATCH THIS."), (5.0, "THE BAR|IS BENT.")],
    "MOTIVATION": [(0.25, "LET'S GO!"), (5.45, "+20 EVERY|DAY!"), (9.6, "I'M DONE.")],
    "DISCIPLINE": [(6.2, "SMALL|PLATES."), (12.6, "STEADY."), (DIS_GOAL + 0.1, "GOAL|REACHED.")],
    "OBSESSION": [(10.4, "MORE."), (20.9, "NOT|ENOUGH."), (26.0, "I WANT TO COMPETE.|I WANT TO BE THE BEST.", "B")],
}
T_GROW, T_FALL, T_REST = 0.35, 0.6, 1.1


def wrap(txt, n=12):
    out = []
    for part in txt.split("|"):
        cur = ""
        for w in part.split():
            if cur and len(cur) + 1 + len(w) > n:
                out.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        out.append(cur)
    return out


def draw_thoughts(ctx, gctx, name, t, f, heads, rnd, pulse, alpha_mul=1.0):
    col = COL[name]
    lite = tuple(c + (1 - c) * 0.45 for c in col)
    for item in THOUGHTS[name]:
        t0, txt = item[0], item[1]
        style = item[2] if len(item) > 2 else "w"
        big = style == "B"
        hold = 4.2 if big else 1.35 + 0.03 * len(txt)
        age = t - t0
        if age < 0 or age > T_GROW + hold + T_FALL + T_REST:
            continue
        lines = wrap(txt, 30 if big else 12)
        size = 44 if big else 32
        lh = size * 1.1
        alpha, ang = alpha_mul, 0.0
        hx, hy = heads[f]
        cx = clamp(XS[name], 120, W - 120) if not big else clamp(XS[name] - 60, 260, W - 260)
        hold_y = hy - S.HEAD_R - (70 if big else 40)
        if age < T_GROW + hold:
            e = ease_back(age / T_GROW)
            sc = 0.12 + 0.88 * e
            u = clamp(age / T_GROW)
            x, y = lerp(hx, cx, u), lerp(hy - S.HEAD_R, hold_y, u)
            if big:
                sc *= 1 + 0.06 * pulse
        else:
            fs = min(f, int(round((t0 + T_GROW + hold) * FPS)))
            p0 = (cx, heads[fs][1] - S.HEAD_R - (70 if big else 40))
            lx, ly = cx - 50, FLOOR_Y - 4
            u = (age - T_GROW - hold) / T_FALL
            if u < 1:
                x = lerp(p0[0], lx, u)
                y = lerp(p0[1], ly, u * u)
                ang = -0.12 * u - 0.5 * math.sin(math.pi * u)
                sc = lerp(1.0, 0.8, u)
            else:
                r = age - T_GROW - hold - T_FALL
                x, y = lx, ly - 6 * abs(math.sin(r * 18)) * math.exp(-r * 9)
                ang, sc = -0.12, 0.8
                alpha *= 1 - clamp((r - T_REST * 0.4) / (T_REST * 0.6))
        n = len(lines)
        amp = (1.2 + 3.0 * pulse) if big else 0.0
        jit = (lambda i: (rnd.uniform(-amp, amp), rnd.uniform(-amp, amp))) if big else None
        for c, glow_pass in ((gctx, True), (ctx, False)):
            c.save()
            c.translate(x, y)
            c.rotate(ang)
            c.scale(sc, sc)
            for k, ln in enumerate(lines):
                yy = (k - (n - 1)) * lh
                if glow_pass:
                    draw_text(c, ln, 0, yy, size, (*col, (0.55 + 0.3 * pulse * big) * alpha), 2.4, "center")
                else:
                    draw_text(c, ln, 2, yy + 3, size, (0, 0, 0, 0.75 * alpha), 2.4, "center")
                    draw_text(c, ln, 0, yy, size, (*lite, alpha), 2.4, "center", jitter=jit)
            c.restore()


# ---------- desenho ----------
def n_plates(w):
    return int(clamp(round((w - 20) / 25), 1, 14))


def draw_plates(ctx, gctx, bar, w, col, alpha=1.0, pop=0.0, reflect=False):
    """Discos vistos de lado: anéis na cor da personagem, os de trás ligeiramente desviados."""
    n = n_plates(w)
    bx, by = bar
    for i in range(n - 1, -1, -1):
        ox = 4.0 * i
        r = R_PLATE * (1 + (0.18 * pop if i == n - 1 else 0))
        a = alpha * (1.0 if i == 0 else 0.55 - 0.03 * min(i, 10))
        ctx.arc(bx + ox, by, r, 0, 2 * math.pi)
        ctx.set_source_rgba(0.02, 0.02, 0.03, 0.55 * alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(*col, a)
        ctx.set_line_width(4.2 if i == 0 else 2.4)
        ctx.stroke()
        if i == 0:
            ctx.arc(bx, by, r * 0.62, 0, 2 * math.pi)
            ctx.set_source_rgba(*col, 0.35 * alpha)
            ctx.set_line_width(2)
            ctx.stroke()
    ctx.arc(bx, by, 6, 0, 2 * math.pi)
    ctx.set_source_rgba(0.92, 0.92, 0.95, alpha)
    ctx.fill()
    if gctx is not None and not reflect:
        gctx.arc(bx, by, R_PLATE, 0, 2 * math.pi)
        gctx.set_source_rgba(*col, (0.5 + 0.5 * pop) * alpha)
        gctx.set_line_width(7)
        gctx.stroke()


def fmt_kg(w):
    return f"{int(w)} KG" if abs(w - round(w)) < 1e-6 else f"{w:.1f} KG"


def draw_kg(ctx, gctx, name, w, since, t, pulse, dim):
    cx = XS[name]
    col = COL[name]
    power = name == "OBSESSION" and t >= OBS_BURST
    size = 56 if not power else lerp(60, 66, ramp(t, OBS_BURST, OBS_BURST + 2.5))
    pop = 1 + (0.22 if power else 0.14) * math.exp(-max(0.0, since) / 0.1)
    if power:
        pop += 0.04 * pulse
    c = tuple(lerp(a, 0.42, dim) for a in col)
    txt = fmt_kg(w)
    ctx.save()
    ctx.translate(cx, KG_Y)
    ctx.scale(pop, pop)
    draw_text(ctx, txt, 3, 4, size, (0, 0, 0, 0.7), 1.5, "center")
    draw_text(ctx, txt, 0, 0, size, (*c, 1.0), 1.5, "center")
    ctx.restore()
    if dim < 0.5:
        gctx.save()
        gctx.translate(cx, KG_Y)
        gctx.scale(pop, pop)
        draw_text(gctx, txt, 0, 0, size, (*c, 0.45 + (0.45 if power else 0.1) * pulse), 1.5, "center")
        gctx.restore()


def draw_check(ctx, x, y, s, rgba, lw=5):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(lw)
    ctx.set_source_rgba(*rgba)
    ctx.move_to(x - s * 0.5, y - s * 0.05)
    ctx.line_to(x - s * 0.12, y + s * 0.35)
    ctx.line_to(x + s * 0.55, y - s * 0.45)
    ctx.stroke()


def draw_status(ctx, gctx, name, status, t):
    if not status:
        return
    txt, t0 = status
    age = t - t0
    if age < 0:
        return
    cx = XS[name]
    sc = 0.2 + 0.8 * ease_back(age / 0.3)
    col = {"0 REPS": (0.95, 0.35, 0.35), "QUIT": (0.62, 0.62, 0.66), "GOAL": COL["DISCIPLINE"]}[txt]
    ctx.save()
    ctx.translate(cx, STATUS_Y)
    ctx.scale(sc, sc)
    tw = text_width(ctx, txt, 28, 4)
    extra = 34 if txt == "GOAL" else 0
    ctx.rectangle(-tw / 2 - 12 - extra / 2, -26, tw + 24 + extra, 36)
    ctx.set_source_rgba(*col, 0.14)
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, 0.85)
    ctx.set_line_width(1.8)
    ctx.stroke()
    draw_text(ctx, txt, -extra / 2, 0, 28, (*col, 1.0), 4, "center")
    if txt == "GOAL":
        draw_check(ctx, tw / 2 + 4, -9, 22, (*col, 1.0), 4)
    ctx.restore()
    if txt == "GOAL":
        gctx.save()
        gctx.translate(cx, STATUS_Y)
        gctx.scale(sc, sc)
        draw_text(gctx, txt, -extra / 2, 0, 28, (*col, 0.7), 4, "center")
        draw_check(gctx, tw / 2 + 4, -9, 22, (*col, 0.7), 6)
        gctx.restore()


def draw_name(ctx, name, dim):
    cx = XS[name]
    draw_text(ctx, name, cx + 2, NAME_Y + 2, 25, (0, 0, 0, 0.7), 2.6, "center")
    draw_text(ctx, name, cx, NAME_Y, 25, (*RED, 1.0 - 0.45 * dim), 2.6, "center")


def draw_floor(ctx, gctx, pulse):
    for c, wdt, rgba in ((gctx, 5 + 5 * pulse, (0.6, 0.6, 0.7, 0.25 + 0.4 * pulse)),
                         (ctx, 2.2 + 1.0 * pulse, (0.80, 0.80, 0.84, 0.5 + 0.35 * pulse))):
        c.set_line_width(wdt)
        c.set_source_rgba(*rgba)
        c.move_to(-MARGIN, FLOOR_Y)
        c.line_to(W + MARGIN, FLOOR_Y)
        c.stroke()


def draw_point_down(ctx, x, y, s):
    """Emoji 👇 desenhado por código (a Oswald não tem emojis): mão amarela a apontar para baixo."""
    fill, line = (1.0, 0.80, 0.29), (0.78, 0.50, 0.10)

    def rrect(x0, y0, w, h, r):
        ctx.new_sub_path()
        ctx.arc(x0 + w - r, y0 + r, r, -math.pi / 2, 0)
        ctx.arc(x0 + w - r, y0 + h - r, r, 0, math.pi / 2)
        ctx.arc(x0 + r, y0 + h - r, r, math.pi / 2, math.pi)
        ctx.arc(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2)
        ctx.close_path()

    ctx.save()
    ctx.translate(x, y)
    ctx.set_line_width(max(2.0, s * 0.045))
    # punho (costas da mão) com os dedos dobrados por baixo, à direita do indicador
    for x0, y0, w, h, r in [(-0.34, -0.60, 0.72, 0.52, 0.18),     # costas da mão
                            (-0.50, -0.52, 0.24, 0.30, 0.11),     # polegar dobrado à esquerda
                            (-0.06, -0.16, 0.16, 0.24, 0.08),     # dedos dobrados
                            (0.08, -0.17, 0.16, 0.24, 0.08),
                            (0.22, -0.19, 0.15, 0.22, 0.075),
                            (-0.30, -0.22, 0.22, 0.80, 0.11)]:    # indicador a apontar para baixo
        rrect(x0 * s, y0 * s, w * s, h * s, r * s)
        ctx.set_source_rgb(*fill)
        ctx.fill_preserve()
        ctx.set_source_rgb(*line)
        ctx.stroke()
    ctx.arc(-0.19 * s, 0.50 * s, 0.07 * s, 0, math.pi)   # unha
    ctx.set_source_rgba(*line, 0.6)
    ctx.stroke()
    ctx.restore()


# ---------- câmara ----------
CAM = [(0, 1.0, None), (2.4, 1.0, "EGO"), (3.0, 1.34, "EGO"), (5.3, 1.34, "EGO"), (5.9, 1.0, None),
       (8.0, 1.0, "MOTIVATION"), (8.5, 1.34, "MOTIVATION"), (10.3, 1.34, "MOTIVATION"), (10.9, 1.0, None),
       (14.4, 1.0, None), (15.0, 1.3, "PAIR"), (16.95, 1.45, "PAIR"), (DROP, 1.5, "PAIR"), (17.85, 1.0, None),
       (18.4, 1.0, "PAIR"), (19.2, 1.22, "PAIR"), (22.6, 1.25, "PAIR"), (OBS_BURST - 0.05, 1.36, "PAIR"),
       (OBS_BURST + 0.6, 1.0, None), (25.0, 1.0, "OBSESSION"), (25.6, 1.26, "OBSESSION"), (27.4, 1.26, "OBSESSION"),
       (28.1, 1.0, None), (30.0, 1.1, "OBSESSION")]
SCENE_C = (W / 2, (TOP + H) / 2)


def cam_focus(key):
    if key is None:
        return SCENE_C
    if key == "PAIR":   # Discipline e Obsession juntas
        return ((XS["DISCIPLINE"] + XS["OBSESSION"]) / 2, (NAME_Y - 40 + FLOOR_Y + 15) / 2)
    return (XS[key], (NAME_Y - 40 + FLOOR_Y + 15) / 2)


def camera(t):
    i = max(0, min(len(CAM) - 2, sum(1 for k in CAM if k[0] <= t) - 1))
    (t0, z0, k0), (t1, z1, k1) = CAM[i], CAM[i + 1]
    u = ramp(t, t0, t1)
    z = lerp(z0, z1, u)
    f0, f1 = cam_focus(k0), cam_focus(k1)
    fx, fy = lerp(f0[0], f1[0], u), lerp(f0[1], f1[1], u)
    k = 0.85 * clamp((z - 1.0) / 0.15)
    sx, sy = lerp(fx, SCENE_C[0], k), lerp(fy, SCENE_C[1], k)
    return z, sx - z * fx, sy - z * fy


# ---------- título ----------
CAPTIONS = [
    (0.0, [("WHO LIFTS THE MOST IN ", GREY, False), ("1 YEAR?", GOLD, True)]),
    (2.3, [("EGO ", COL["EGO"], True), ("LOADS 200 KG.", GREY, False)]),
    (5.2, [("MOTIVATION: ", COL["MOTIVATION"], True), ("+20 KG A DAY.", GREY, False)]),
    (10.0, [("DISCIPLINE: ", COL["DISCIPLINE"], True), ("+2.5 KG A WEEK.", GREY, False)]),
    (14.5, [("SAME WEIGHT. ", GREY, False), ("SAME PACE.", GOLD, True)]),
    (20.5, [("WHO BREAKS ", GREY, False), ("FIRST?", GOLD, True)]),
    (OBS_BURST, [("OBSESSION ", COL["OBSESSION"], True), ("KEEPS GOING.", GREY, False)]),
]
DAY = pchip([(0, 1), (2.3, 2), (5.2, 30), (10.0, 200), (14.6, 365), (DROP, 380), (30, 720)])


DAY_STAGES = [(0.0, (0.80, 0.80, 0.84)), (2.3, COL["EGO"]), (5.2, COL["MOTIVATION"]),
              (10.0, COL["DISCIPLINE"]), (14.5, GOLD), (OBS_BURST, COL["OBSESSION"])]


def draw_day(ctx, gctx, t, pulse):
    """Contador "DAY N" grande, na cor da etapa, com salto e brilho em cada mudança de etapa."""
    i = max(k for k, s in enumerate(DAY_STAGES) if s[0] <= t)
    t0, col = DAY_STAGES[i]
    if i > 0:
        col = tuple(lerp(a, b, ramp(t, t0, t0 + 0.3)) for a, b in zip(DAY_STAGES[i - 1][1], col))
    since = t - t0 if i > 0 else 9.0
    pop = 1 + 0.35 * math.exp(-since / 0.15) + (0.06 * pulse if t >= DROP else 0.02 * pulse)
    day = int(DAY(t))
    size = 74
    txt, num = "DAY ", str(day)
    w1 = text_width(ctx, txt, size * 0.62, 5)
    w2 = text_width(ctx, num, size, 3)
    x0 = -(w1 + w2) / 2
    for c, glow in ((gctx, True), (ctx, False)):
        c.save()
        c.translate(W / 2, 222)
        c.scale(pop, pop)
        if glow:
            draw_text(c, num, x0 + w1, 0, size, (*col, 0.75), 3)
        else:
            draw_text(c, txt, x0 + 2, 3, size * 0.62, (0, 0, 0, 0.7), 5)
            draw_text(c, txt, x0, 0, size * 0.62, (0.75, 0.75, 0.78, 0.95), 5)
            draw_text(c, num, x0 + w1 + 3, 4, size, (0, 0, 0, 0.7), 3)
            draw_text(c, num, x0 + w1, 0, size, (*col, 1.0), 3)
        c.restore()


def build_captions():
    tmp = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    out = []
    for t0, parts in CAPTIONS:
        wtot = sum(text_width(tmp, p[0], 70, 3.0) for p in parts) * 0.94
        size = min(70, 70 * 990 / wtot)
        out.append((t0, make_title(parts, TOP, size=size, spacing=3.0, base=138)))
    return out


def draw_final_text(ctx, t, pulse):
    a = ramp(t, END_TXT, END_TXT + 0.25)
    if a <= 0:
        return
    band = cairo.LinearGradient(0, 330, 0, 720)
    band.add_color_stop_rgba(0, 0, 0, 0, 0)
    band.add_color_stop_rgba(0.18, 0, 0, 0, 0.72 * a)
    band.add_color_stop_rgba(0.82, 0, 0, 0, 0.72 * a)
    band.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(band)
    ctx.rectangle(0, 330, W, 390)
    ctx.fill()
    sc = 0.85 + 0.15 * ease_back((t - END_TXT) / 0.3)
    lines = [[("DISCIPLINE ", COL["DISCIPLINE"]), ("GETS YOU THERE.", (0.95, 0.95, 0.95))],
             [("OBSESSION ", COL["OBSESSION"]), ("TAKES YOU FURTHER.", (0.95, 0.95, 0.95))]]
    for k, parts in enumerate(lines):
        y = 445 + k * 66
        size = 50
        wtot = sum(text_width(ctx, p[0], size, 2.2) for p in parts)
        ctx.save()
        ctx.translate(W / 2, y)
        ctx.scale(sc, sc)
        x = -wtot / 2
        for txt, col in parts:
            draw_text(ctx, txt, x + 3, 4, size, (0, 0, 0, 0.8 * a), 2.2)
            x += draw_text(ctx, txt, x, 0, size, (*col, a), 2.2) + 2.2
        ctx.restore()
    b = ramp(t, YES_T, YES_T + 0.25)
    if b > 0:
        size = 78
        txt = "YES or NO??"
        tw = text_width(ctx, txt, size, 3)
        hand = 70
        total = tw + 22 + hand
        bs = (0.6 + 0.4 * ease_back((t - YES_T) / 0.3)) * (1 + 0.05 * pulse)
        ctx.save()
        ctx.translate(W / 2, 640)
        ctx.scale(bs, bs)
        x0 = -total / 2
        draw_text(ctx, txt, x0 + 3, 5, size, (0, 0, 0, 0.8 * b), 3)
        draw_text(ctx, txt, x0, 0, size, (*GOLD, b), 3)
        bob = 8 * abs(math.sin((t - END_TXT) * 6))
        ctx.push_group()
        draw_point_down(ctx, x0 + tw + 22 + hand / 2, -40 + bob, hand)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(b)
        ctx.restore()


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
    sheet_f = {int(round(s * FPS)): s for s in [1, 3.8, 9.6, 15.2, 17.1, 21, 24.6, 27.5, 29.8]}
    sheet_imgs = {}

    sync = BeatSync.from_audio(args.music, DROP, bpm=BPM, music_drop=20.968) if args.music else BeatSync.grid(BPM, DROP)
    if args.music:
        print(f"música: BPM {sync.bpm}, drop no segundo {sync.info['drop']} -> começar a música no segundo {sync.offset:.2f}")
    caps = build_captions()
    heads = {n: [] for n in NAMES}
    last_w = {n: None for n in NAMES}
    w_since = {n: -9.0 for n in NAMES}

    rnd = random.Random(5)
    parts = [Particles(200 + i) for i in range(4)]
    sr = random.Random(11)
    dust = [dict(x=sr.uniform(-MARGIN, W + MARGIN), y=sr.uniform(TOP, FLOOR_Y), s=sr.uniform(3, 7), ph=sr.uniform(0, 6.28),
                 v=sr.uniform(10, 30)) for _ in range(76)]

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W + 2 * MARGIN, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W + 2 * MARGIN, H)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    for c in (ctx, gctx):
        c.translate(MARGIN, 0)   # coordenadas da cena iguais às do ecrã; margem dos dois lados
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out, silent_audio=False)
    dt = 1 / FPS
    fns = [st_ego, st_motivation, st_discipline, st_obsession]
    prev_c = 0.5

    for f in range(NF):
        t = f / FPS
        states = [fn(t, rnd) for fn in fns]
        pulse = sync.pulse(t)
        for n, st in zip(NAMES, states):
            heads[n].append(st["pose"]["head"])
            if last_w[n] is not None and st["w"] != last_w[n]:
                w_since[n] = t
            last_w[n] = st["w"]

        # --- partículas
        for i, s in enumerate(states):
            P, name = parts[i], NAMES[i]
            col = COL[name]
            ne = s["embers"]
            k = int(ne) + (1 if rnd.random() < ne - int(ne) else 0)
            for _ in range(k):
                px, py = S.limb_point(s["pose"], rnd.random(), rnd.random())
                sp = 2.2 if s.get("power") else 1.0
                P.emit(px, py, 1, vx=(-50 * sp, 50 * sp), vy=(-80 * sp, -10), life=(0.45, 1.1),
                       size=(1.3, 2.6), color=col, g=-30, kind="ember")
            if abs(t - w_since[name]) < dt / 2 and t > 0.1:   # disco novo: faíscas no disco
                bar = S.deadlift_bar(FLOOR_Y, XS[name], s["u"])
                big = name in ("EGO", "MOTIVATION")
                if big or name == "OBSESSION":
                    P.emit(bar[0], bar[1], 18 if big else 8, vx=(-200, 200), vy=(-220, 40), life=(0.25, 0.6),
                           size=(1.3, 2.6), color=col, g=500, kind="spark")
            if s.get("landed"):
                P.emit(XS[name] - 60, FLOOR_Y - 2, 14, vx=(-200, 200), vy=(-140, -20), size=(1.4, 3.2))
            if name in ("DISCIPLINE", "OBSESSION") and abs(t - DROP) < dt / 2:   # drop: as duas no bloqueio
                bar = S.deadlift_bar(FLOOR_Y, XS[name], 1.0)
                P.emit(bar[0], bar[1], 45, vx=(-380, 380), vy=(-380, 120), life=(0.3, 0.8),
                       size=(1.5, 3.0), color=col, g=420, kind="spark")
            if name == "OBSESSION" and abs(t - OBS_BURST) < dt / 2:
                bar = S.deadlift_bar(FLOOR_Y, XS[name], 1.0)
                P.emit(bar[0], bar[1], 110, vx=(-520, 520), vy=(-520, 160), life=(0.35, 1.0),
                       size=(1.6, 3.4), color=(0.85, 0.55, 1.0), g=420, kind="spark")
                P.emit(XS[name], FLOOR_Y - 3, 40, vx=(-320, 320), vy=(-200, -30), size=(2, 4.5))
            if name == "OBSESSION" and t >= OBS_BURST:
                c = obs_count(t)
                if math.floor(c) != math.floor(prev_c):          # cada bloqueio no chão: pó
                    P.emit(XS[name] + 4, FLOOR_Y - 2, 10, vx=(-220, 220), vy=(-110, -10), size=(1.4, 3.0))
                if abs((c % 1.0) - 0.5) < 0.5 / (PERIOD * FPS) + 1e-9:   # bloqueio: faíscas
                    bar = S.deadlift_bar(FLOOR_Y, XS[name], 1.0)
                    P.emit(bar[0], bar[1], 16, vx=(-260, 260), vy=(-260, 60), life=(0.2, 0.55),
                           size=(1.3, 2.6), color=(0.85, 0.55, 1.0), g=500, kind="spark")
                if rnd.random() < 0.5:
                    hx, hy = s["pose"]["head"]
                    P.emit(hx, hy - 4, 1, vx=(-140, 140), vy=(-220, -60), life=(0.5, 0.9), size=(2, 3.2),
                           color=(0.75, 0.6, 1.0), g=900, kind="sweat")
                prev_c = c
            if name in ("EGO", "MOTIVATION") and s["u"] > 0.01 and s["w"] >= 180 and rnd.random() < 0.4:
                hx, hy = s["pose"]["head"]
                P.emit(hx, hy - 4, 1, vx=(-120, 120), vy=(-180, -50), life=(0.4, 0.8), size=(1.8, 3),
                       color=(0.6, 0.8, 1.0), g=900, kind="sweat")
            P.step(dt)

        if only is not None and f not in only:
            continue

        # --- fundo e título
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)
        ci = max(i for i, c in enumerate(caps) if c[0] <= t)
        for i in (ci - 1, ci):
            if i < 0:
                continue
            a = ramp(t, caps[ci][0] + 0.04, caps[ci][0] + 0.16) if i == ci else 1 - ramp(t, caps[ci][0], caps[ci][0] + 0.06)
            if i == ci and ci == 0:
                a = 1.0
            if a <= 0:
                continue
            pop = 1 + 0.06 * (1 - ramp(t, caps[i][0], caps[i][0] + 0.3)) if i == ci and ci > 0 else 1.0
            ctx.save()
            ctx.translate(W / 2, 115)
            ctx.scale(pop, pop)
            ctx.translate(-W / 2, -115)
            ctx.set_source_surface(caps[i][1], 0, 0)
            ctx.paint_with_alpha(a)
            ctx.restore()
        draw_day(ctx, gctx, t, pulse)
        draw_text(ctx, HANDLE, 30, 247, 20, (0.88, 0.88, 0.9, 0.55), 1.5)

        draw_floor(ctx, gctx, pulse)

        # poeira a flutuar (ambiente)
        for sp in dust:
            x = sp["x"] + 12 * math.sin(t * 0.7 + sp["ph"])
            y = TOP + (sp["y"] - TOP - sp["v"] * t) % (FLOOR_Y - TOP)
            tw = 0.5 + 0.5 * math.sin(t * 3 + sp["ph"] * 3)
            ctx.arc(x, y, 1.2 + 1.2 * tw, 0, 2 * math.pi)
            ctx.set_source_rgba(0.7, 0.7, 0.8, 0.10 + 0.12 * tw + 0.1 * pulse)
            ctx.fill()

        obs = states[3]
        if t >= OBS_GRIND:  # aura roxa à volta da Obsession
            hx, hy = obs["pose"]["hip"]
            a = (0.18 + 0.32 * ramp(t, OBS_GRIND, OBS_BURST) + 0.14 * pulse * (t >= OBS_BURST))
            rg = cairo.RadialGradient(hx, hy - 60, 10, hx, hy - 60, 460)
            rg.add_color_stop_rgba(0, 0.55, 0.15, 0.95, a)
            rg.add_color_stop_rgba(1, 0.55, 0.15, 0.95, 0)
            ctx.set_source(rg)
            ctx.paint()
        dis = states[2]
        gl = ramp(t, DIS_GOAL, DIS_GOAL + 0.3) * (1 - 0.5 * ramp(t, 25.5, 26.5))
        if gl > 0:  # luz calma à volta da Discipline (objetivo cumprido)
            hx, hy = dis["pose"]["hip"]
            rg = cairo.RadialGradient(hx, hy - 50, 10, hx, hy - 50, 300)
            rg.add_color_stop_rgba(0, 0.1, 0.6, 0.9, 0.22 * gl)
            rg.add_color_stop_rgba(1, 0.1, 0.6, 0.9, 0)
            ctx.set_source(rg)
            ctx.paint()

        for i, s in enumerate(states):
            name = NAMES[i]
            col = COL[name]
            al = s["alpha"]
            shake = (0, 0)
            if s.get("power"):
                k = 1.0 + 3.5 * pulse
                shake = (rnd.uniform(-k, k), rnd.uniform(-k * 0.6, k * 0.6))
            for c in (ctx, gctx):
                c.save()
                c.translate(*shake)
            bar = S.deadlift_bar(FLOOR_Y, XS[name], s["u"])
            pop = math.exp(-max(0.0, t - w_since[name]) / 0.12)
            # reflexo no chão
            ctx.save()
            ctx.translate(0, 2 * FLOOR_Y)
            ctx.scale(1, -1)
            if al > 0.02:
                S.draw_figure(ctx, s["pose"], color=col, alpha=0.13 * al, core=0)
            draw_plates(ctx, None, bar, s["w"], col, alpha=0.16, reflect=True)
            ctx.restore()
            parts[i].draw(ctx, gctx)
            if al > 0.02:
                S.draw_figure(ctx, s["pose"], color=col, glow=(*col, 0.85 * al), gctx=gctx, alpha=al)
                if s.get("power"):
                    S.draw_figure(gctx, s["pose"], color=tuple(c * 0.6 for c in col), width=7 * S.K, core=0)
            dimp = 0.55 if (name in ("EGO", "MOTIVATION") and not s["gripping"]) else 0.0
            draw_plates(ctx, gctx, bar, s["w"], tuple(lerp(c, 0.45, dimp) for c in col), alpha=1.0 - 0.3 * dimp, pop=pop)
            for c in (ctx, gctx):
                c.restore()

        for i, s in enumerate(states):
            name = NAMES[i]
            draw_thoughts(ctx, gctx, name, t, f, heads[name], rnd, pulse, s["alpha"] if name == "MOTIVATION" else 1.0)

        for i, s in enumerate(states):
            name = NAMES[i]
            dim = 0.0
            if name == "EGO" and t > EGO_FAIL:
                dim = 0.6 * ramp(t, EGO_FAIL, EGO_FAIL + 0.6)
            if name == "MOTIVATION" and t > MOT_DROPBAR:
                dim = 0.7 * ramp(t, MOT_DROPBAR, MOT_DROPBAR + 0.6)
            draw_name(ctx, name, dim)
            draw_kg(ctx, gctx, name, s["w"], t - w_since[name], t, pulse, dim)
            draw_status(ctx, gctx, name, s["status"], t)

        for t_fl, rgb, k in ((DROP, (0.85, 0.9, 1.0), 0.5), (OBS_BURST, (0.9, 0.7, 1.0), 0.65)):  # clarões: drop e explosão
            if t >= t_fl:
                fl = math.exp(-(t - t_fl) / 0.12) * k
                if fl > 0.01:
                    ctx.rectangle(-MARGIN, TOP, W + 2 * MARGIN, H - TOP)
                    ctx.set_source_rgba(*rgb, fl)
                    ctx.fill()

        add_glow(surf, glow, scale=2, radius=5, gain=1.15 + (1.0 if t >= DROP else 0.6) * pulse)

        hot = (0.6 + 0.4 * pulse) if t >= DROP else 0
        ctx.set_source_rgba(min(1, 0.42 + 0.4 * hot + 0.25 * pulse), 0.07 + 0.05 * pulse, 0.07, 0.95)
        ctx.set_line_width(2)
        ctx.move_to(0, TOP)
        ctx.line_to(W, TOP)
        ctx.stroke()

        zp = 1 + (0.012 if t < DROP else 0.028) * pulse
        zc, tx, ty = camera(t)
        z = zc * zp
        cx0, cy0 = (tx + zc * SCENE_C[0], ty + zc * SCENE_C[1])
        tx, ty = cx0 - (cx0 - tx) * zp, cy0 - (cy0 - ty) * zp
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        fctx.save()
        fctx.rectangle(0, TOP + 1, W, H - TOP)
        fctx.clip()
        fctx.translate(tx, ty)
        fctx.scale(z, z)
        fctx.set_source_surface(surf, -MARGIN, 0)
        fctx.paint()
        fctx.restore()
        fctx.save()
        fctx.rectangle(0, 0, W, TOP + 1)
        fctx.clip()
        fctx.set_source_surface(surf, -MARGIN, 0)
        fctx.paint()
        fctx.restore()
        draw_final_text(fctx, t, pulse)   # por cima da câmara (ecrã fixo)

        if writer:
            writer.write(final)
        if args.dump:
            os.makedirs(args.dump, exist_ok=True)
            final.write_to_png(os.path.join(args.dump, f"t{t:05.2f}.png"))
        if f in sheet_f and not only:
            p = os.path.join(ROOT, "out", f"_sheet_{f}.png")
            final.write_to_png(p)
            sheet_imgs[sheet_f[f]] = p
        if f % 90 == 0:
            print(f"{t:5.1f}s", flush=True)

    if writer:
        writer.close()
        if args.music and sync.offset is not None:
            prev = args.out.replace(".mp4", "_preview_musica.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{sync.offset:.3f}",
                            "-i", args.music, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-t", "30", prev], check=True)
            print("pré-visualização com música:", prev)
    if sheet_imgs:
        make_sheet(sheet_imgs, args.sheet)
    print("pesos finais:", {n: last_w[n] for n in NAMES})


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
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
