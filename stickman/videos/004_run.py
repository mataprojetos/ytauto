"""Stickman #004 · "WHO RUNS THE MOST MILES IN A YEAR?" (Anger vs Obsession vs Discipline vs Motivation).

4 faixas, cada boneco a CORRER (ciclo de corrida limpo, chão + candeeiros + prédios em parallax),
contador de milhas por baixo do chão de cada faixa (fora da coluna dos botões do YouTube) e um
marcador de tempo grande por baixo do título: DAY 1 -> WEEK 1 -> MONTH 1 -> ... -> MONTH 12 -> YEAR 1.
História: Motivation dispara e senta-se no MONTH 1 ("NEXT WEEK..."); no drop (17,0 s) o tempo voa;
Anger cai três vezes e fica KO (X nos olhos); o joelho da Obsession cede; Discipline, sempre ao mesmo
ritmo (um passo por batida), cruza a meta no YEAR 1 com 1,095 milhas (3 por dia).
Sem áudio no ficheiro final. Pré-visualização com a faixa do Stakillaz (music/stakillaz.mp3):
drop no segundo 20,97 -> começa aos 3,97 s; 129,2 BPM).

    python3 stickman/videos/004_run.py                       # -> out/run_v1.mp4 + preview + folha
    python3 stickman/videos/004_run.py --frames 0,17 --dump /tmp/f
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
from lib.ui import GOLD, draw_label, draw_thoughts, make_title  # noqa: E402

S.set_scale(1.5)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "run_v1"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")    # SEMPRE a do Stakillaz (pedido do dono)
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2      # drop no segundo 20,97 -> começar aos 3,97 s
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.0
NF = int(DURATION * FPS)
P = 60.0 / MUSIC_BPM                      # uma batida
F_BEAT = MUSIC_BPM / 120.0                # cadência (ciclos/s) com um passo por batida

# ---------- layout ----------
LANE_TOP = 392
LANE_BOTTOM = 1600
LH = (LANE_BOTTOM - LANE_TOP) / 4
NAMES = ["ANGER", "OBSESSION", "DISCIPLINE", "MOTIVATION"]
COL = {"ANGER": (1.0, 0.16, 0.13), "OBSESSION": (0.74, 0.34, 1.0),
       "DISCIPLINE": (0.12, 0.80, 1.0), "MOTIVATION": (1.0, 0.64, 0.10)}
GY = 0.80 * LH                            # linha do chão dentro da faixa
X0 = 380.0                                # posição base dos corredores
COUNTER_X = 870                           # contador alinhado à direita (fora da coluna de botões)
ICE = (0.62, 0.88, 1.0)


def ground(x):
    return GY


# ---------- tempo: etapas e dias ----------
_cum = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20]            # um mês a cada 2 batidas a partir do drop
MONTH_T = {k: DROP + _cum[k - 2] * P for k in range(2, 13)}   # MONTH 2 aos 17,0 ... MONTH 12 aos 26,29
YEAR_T = DROP + 22 * P                                       # 27,22 s: YEAR 1 (Discipline cruza a meta)
_dk = [(0, 0), (4, 1), (9, 7), (DROP, 30)] + [(MONTH_T[k], 30 * (k - 1)) for k in range(3, 13)] + [(YEAR_T, 365)]
_dt_, _dv_ = np.array([k[0] for k in _dk]), np.array([k[1] for k in _dk], float)


def days(t):
    return float(np.interp(t, _dt_, _dv_))


def stage(t):
    if t >= YEAR_T:
        return "YEAR 1", YEAR_T
    if t >= DROP:
        k = max(k for k in MONTH_T if MONTH_T[k] <= t + 1e-6)
        return f"MONTH {k}", MONTH_T[k]
    if t >= 9:
        return "MONTH 1", 9.0
    if t >= 4:
        return "WEEK 1", 4.0
    return "DAY 1", 0.0


# ---------- eventos ----------
MOT_WALK, MOT_STOP, MOT_SIT = 10.9, 12.4, 12.9
ANG_FALLS = [17.7, 19.3, 21.5]          # a terceira é a última
ANG_FALL_D, ANG_LIE, ANG_UP = 0.28, 0.32, 0.45
OBS_KNEE, OBS_LIMP, OBS_STOP = 22.4, 22.6, 23.8
TENSION = (15.0, DROP - 0.2)


# ---------- corredores ----------
class Runner:
    def __init__(self, name):
        self.name = name
        self.ph = 0.0
        self.scroll = 0.0
        self.miles = 0.0
        self.x = X0
        self.f = F_BEAT
        self.scroll_hist = []
        self.running = True
        self.frozen = False
        self.slide = 0.0
        self.bg = 0.0               # deslocamento do fundo (acelera com os meses a voar)


def anger_cadence_pre(t, rnd_segs):
    """Aos repelões: troços de sprint e de abrandar a arfar."""
    for t0, t1, f in rnd_segs:
        if t0 <= t < t1:
            return f
    return 1.4


_r = random.Random(5)
ANG_SEGS, _t = [], 0.0
while _t < DROP:
    d = _r.choice([0.45, 0.6, 0.8, 1.0])
    ANG_SEGS.append((_t, _t + d, 2.05 if len(ANG_SEGS) % 2 == 0 else 0.95))
    _t += d

POS_KEYS = {
    "DISCIPLINE": pchip([(0, X0), (30, X0)]),
    "OBSESSION": pchip([(0, X0), (4, 420), (9, 500), (DROP, 520), (DROP + 1.2, 590), (OBS_LIMP, 590),
                        (OBS_STOP, 520), (30, 520)]),
    "MOTIVATION": pchip([(0, X0), (1.5, 520), (4, 560), (9, 430), (MOT_STOP, 330), (30, 330)]),
}


def update(R, t, dt, rnd):
    """Avança um corredor um frame; devolve o estado para desenhar."""
    n = R.name
    st = dict(pose=None, v=0.0, x_eyes=False, knee=0.0, glow=0.85, embers=1.0, sit=False)
    rate = 0.0                     # milhas por dia
    if n == "DISCIPLINE":
        f = F_BEAT
        A = S.RUN_STRIDE
        if t >= YEAR_T:            # passou a meta: abranda até parar
            f = F_BEAT * (1 - ramp(t, YEAR_T, YEAR_T + 1.1))
        v = S.run_speed(F_BEAT) * (f / F_BEAT)
        R.ph = 2 * math.pi * F_BEAT * (t - DROP) + 0.0 if t < YEAR_T else R.ph + 2 * math.pi * f * dt
        R.x = X0 + 80 * ramp(t, YEAR_T, YEAR_T + 1.2)
        if t < YEAR_T:
            R.scroll_at_year = R.scroll + v * dt
        pose = S.run_pose(GY, R.x, R.ph, lean=13)
        win = ramp(t, YEAR_T + 0.9, YEAR_T + 1.5)
        if win > 0:
            pose = S.blend(pose, S.stand_pose(ground, R.x, arms="up", t=t), win)
        st.update(pose=pose, v=v, glow=0.85 + 0.4 * ramp(t, YEAR_T, YEAR_T + 0.6), embers=0.9)
        R.miles = 3 * days(min(t, YEAR_T))
        R.running = t < YEAR_T
        R.scroll += v * dt
        R.frozen = False
        return st

    if n == "MOTIVATION":
        if t < MOT_STOP:
            f = lerp(1.75, 1.0, ramp(t, 2.5, 9.0))
            walk = ramp(t, MOT_WALK - 0.4, MOT_WALK + 0.4)
            f = lerp(f, 0.8, ramp(t, 9.5, MOT_WALK)) * (1 - 0.55 * ramp(t, MOT_WALK, MOT_STOP))
            R.ph += 2 * math.pi * f * dt
            v = S.run_speed(f) * (1 - 0.55 * walk)
            R.x = POS_KEYS[n](t)
            run = S.run_pose(GY, R.x, R.ph, lean=lerp(16, 4, ramp(t, 6, 10)), lift=lerp(24, 10, ramp(t, 6, 11)))
            wk = S.walk_pose(GY, R.x, R.ph, slump=ramp(t, 10.5, 12.0))
            pose = S.blend(run, wk, walk)
            rate = lerp(6.0, 2.0, ramp(t, 3.0, 9.0)) * (1 - ramp(t, 9.5, MOT_STOP))
            R.scroll += v * dt
        else:
            v = 0.0
            stand = S.walk_pose(GY, R.x, R.ph, slump=1.0)
            sit = S.sit_pose(ground, R.x - 6)
            pose = S.blend(stand, sit, ramp(t, MOT_SIT - 0.35, MOT_SIT + 0.15))
            if t > MOT_SIT + 0.15:
                pose = S.offset(pose, 0, 1.2 * math.sin(t * 2.2))
            R.running = False
            R.frozen = True
            st["sit"] = True
        R.miles += rate * (days(t) - days(t - dt))
        st.update(pose=pose, v=v, embers=1.1 - 0.8 * ramp(t, 5, 11), glow=0.85 - 0.25 * ramp(t, 9, 13))
        return st

    if n == "OBSESSION":
        hurt = ramp(t, OBS_LIMP, OBS_LIMP + 0.6)
        if t < OBS_STOP:
            f = lerp(F_BEAT, 1.6, ramp(t, 4.0, 6.0))
            f = lerp(f, 1.95, ramp(t, DROP - 0.05, DROP + 0.3)) if t < OBS_LIMP else lerp(1.95, 0.9, hurt)
            f *= 1 - 0.5 * ramp(t, OBS_STOP - 0.5, OBS_STOP)
            R.ph += 2 * math.pi * f * dt
            v = S.run_speed(f) * (1 - 0.35 * hurt)
            R.x = POS_KEYS[n](t)
            pose = S.run_pose(GY, R.x, R.ph, lean=lerp(16, 24, ramp(t, DROP - 0.1, DROP + 0.3)) - 12 * hurt,
                              hurt=hurt, stride=S.RUN_STRIDE * (1 + 0.12 * ramp(t, DROP, DROP + 0.4)))
            rate = (3.2 if t < 4 else 3.8 if t < 9 else 4.2 if t < DROP else 4.0) * (1 - 0.75 * hurt)
            rate *= 1 - ramp(t, OBS_STOP - 0.5, OBS_STOP)
            R.scroll += v * dt
            R.last_run = pose
        else:
            v = 0.0
            pose = S.blend(R.last_run, S.knee_hold_pose(GY, R.x, t), ramp(t, OBS_STOP, OBS_STOP + 0.4))
            pose = S.offset(pose, rnd.uniform(-0.8, 0.8), rnd.uniform(-0.5, 0.5))
            R.running = False
            R.frozen = True
        R.miles += rate * (days(t) - days(t - dt))
        knee = ramp(t, OBS_KNEE, OBS_KNEE + 0.4)
        st.update(pose=pose, v=v, knee=knee, embers=1.2 + 1.3 * ramp(t, DROP, DROP + 0.3) * (1 - hurt),
                  glow=0.9 + 0.3 * ramp(t, DROP, DROP + 0.3) * (1 - hurt))
        return st

    # ANGER
    fall_i = None
    for i, tf in enumerate(ANG_FALLS):
        last = i == len(ANG_FALLS) - 1
        end = tf + ANG_FALL_D + ANG_LIE + ANG_UP
        if t >= tf and (last or t < end):
            fall_i = i
    if fall_i is None:
        if t < DROP:
            ftar = anger_cadence_pre(t, ANG_SEGS)
        else:
            ftar = 2.15
        R.f += (ftar - R.f) * min(1, dt * 9)
        f = R.f
        R.ph += 2 * math.pi * f * dt
        v = S.run_speed(f)
        R.slide *= math.exp(-dt * 1.6)
        xt = X0 + (f - 1.4) * 95 + R.slide
        R.x += (xt - R.x) * min(1, dt * 4)
        pose = S.run_pose(GY, R.x, R.ph, lean=16 + 10 * clamp((f - 1.3) / 0.8))
        if f > 1.8:
            pose = S.offset(pose, rnd.uniform(-1, 1), rnd.uniform(-1, 1))
        rate = 2.6 + 1.6 * clamp((f - 1.0) / 1.0) if t < DROP else 3.6
        R.scroll += v * dt
        R.last_run = pose
        R.last_v = v
        R.miles += rate * (days(t) - days(t - dt))
        st.update(pose=pose, v=v, embers=1.3 + 0.8 * (t >= DROP), glow=0.9)
        return st
    tf = ANG_FALLS[fall_i]
    last = fall_i == len(ANG_FALLS) - 1
    ft = t - tf
    # escorrega para a frente (o chão deixa de andar)
    v = R.last_v * math.exp(-ft * 9)
    R.scroll += v * dt
    slide_x = 70 * (1 - math.exp(-ft * 5))
    xb = R.x + slide_x
    if ft < ANG_FALL_D:                                    # tropeça: tronco a mergulhar
        k = ramp(ft, 0, ANG_FALL_D)
        stumble = S.run_pose(GY, xb, R.ph, lean=60, lift=8)
        pose = S.blend(R.last_run, stumble, min(1, k * 2)) if k < 0.5 else S.blend(
            stumble, S.prone_pose(GY, xb - 20), (k - 0.5) * 2)
    elif last or ft < ANG_FALL_D + ANG_LIE:
        pose = S.prone_pose(GY, xb - 20)
        if last:
            flop = ramp(ft, ANG_FALL_D + 0.45, ANG_FALL_D + 0.75)
            sup = S.supine_pose(GY, xb - 20)
            if flop >= 1:
                sup = S.offset(sup, 0, -3 * abs(math.sin((ft - ANG_FALL_D - 0.75) * 14)) *
                               math.exp(-(ft - ANG_FALL_D - 0.75) * 7))
            pose = S.blend(pose, sup, flop)
            st["x_eyes"] = flop >= 0.95
    else:                                                  # levanta-se: de joelhos -> a correr
        u = (ft - ANG_FALL_D - ANG_LIE) / ANG_UP
        kneel = S.kneel_pose(GY, xb - 8)
        if u < 0.5:
            pose = S.blend(S.prone_pose(GY, xb - 20), kneel, u * 2)
        else:
            R.ph += 2 * math.pi * 1.4 * dt
            pose = S.blend(kneel, S.run_pose(GY, xb, R.ph, lean=26), (u - 0.5) * 2)
        if u > 0.97:
            R.x, R.slide, R.f = xb, 0.0, 1.6
    R.running = not last
    R.frozen = last
    st.update(pose=pose, v=v, embers=0.9 if not last else 0.3 * (1 - ramp(ft, 1.0, 2.5)), glow=0.85, fallen=True,
              impact=abs(ft - ANG_FALL_D) < dt / 2, fall_x=xb)
    return st


THOUGHTS = {
    "ANGER": [(4.5, "FASTER!", "r"), (10.1, "FASTER!!", "r"), (20.4, "I CAN GO FASTER!", "R")],
    "OBSESSION": [(4.4, "MORE."), (10.7, "MORE. MORE."), (DROP + 0.05, "MORE!", "R"), (23.25, "MY KNEE...", "r")],
    "DISCIPLINE": [(5.3, "ONE MILE AT A TIME."), (11.8, "SAME PACE."), (21.9, "ONE MILE AT A TIME.")],
    "MOTIVATION": [(0.3, "LET'S GO!"), (7.0, "SO TIRED..."), (MOT_SIT + 0.1, "NEXT WEEK...")],
}


# ---------- cenário ----------
SKY_TW = 1500


def make_skyline(seed, near=False):
    """Faixa de prédios (repete-se horizontalmente). near=False: camada distante, mais alta e escura;
    near=True: camada próxima, mais baixa, um pouco mais clara (cinza azulado)."""
    r = random.Random(seed)
    h = int(GY) + 2
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, SKY_TW, h)
    c = cairo.Context(surf)
    x = 0
    while x < SKY_TW:
        w = r.uniform(70, 150) if near else r.uniform(40, 110)
        bh = r.uniform(20, 0.30 * LH) if near else r.uniform(40, 0.50 * LH)
        if near and r.random() < 0.3:
            x += r.uniform(30, 90)                          # ruas entre prédios
        c.set_source_rgba(*((0.095, 0.105, 0.14) if near else (0.05, 0.055, 0.08)), 1)
        c.rectangle(x, GY - bh, w - 4, bh)
        c.fill()
        for _ in range(int(w * bh / 900)):                 # janelinhas acesas
            if r.random() < 0.5:
                c.set_source_rgba(0.9, 0.8, 0.55, r.uniform(0.10, 0.26) if near else r.uniform(0.06, 0.16))
                ww = 5 if near else 3
                c.rectangle(x + r.uniform(4, w - 10), GY - r.uniform(8, bh - 6), ww, ww + 1)
                c.fill()
        x += w
    return surf


def draw_scene(ctx, gctx, R, col, pulse, t, sky, speedlines, intensity):
    sc = R.scroll
    bg = R.bg
    sky, sky_near = sky
    # céu: gradiente muito escuro com um toque da cor da personagem junto ao horizonte
    lg = cairo.LinearGradient(0, 0, 0, GY)
    lg.add_color_stop_rgba(0, 0.0, 0.0, 0.0, 1)
    lg.add_color_stop_rgba(1, col[0] * 0.10, col[1] * 0.10, col[2] * 0.10, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, 0, W, GY)
    ctx.fill()
    # prédios ao longe (parallax 0,10) e mais perto (0,28)
    for layer, fac in ((sky, 0.10), (sky_near, 0.28)):
        ox = -((bg * fac) % SKY_TW)
        for k in range(2):
            ctx.set_source_surface(layer, ox + k * SKY_TW, 0)
            ctx.paint()
    # candeeiros de rua (parallax 0,6)
    sp = 330
    ox = -((bg * 0.6) % sp)
    for k in range(-1, int(W / sp) + 2):
        x = ox + k * sp
        top = GY - 0.55 * LH
        ctx.set_source_rgba(0.17, 0.17, 0.2, 1)
        ctx.set_line_width(3)
        ctx.move_to(x, GY)
        ctx.line_to(x, top)
        ctx.line_to(x + 18, top)
        ctx.stroke()
        rg = cairo.RadialGradient(x + 18, top + 4, 0, x + 18, top + 4, 70)
        rg.add_color_stop_rgba(0, 1.0, 0.9, 0.7, 0.16)
        rg.add_color_stop_rgba(1, 1.0, 0.9, 0.7, 0)
        ctx.set_source(rg)
        ctx.arc(x + 18, top + 4, 70, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(1.0, 0.88, 0.65, 0.55)
        gctx.arc(x + 18, top + 5, 5, 0, 2 * math.pi)
        gctx.fill()
        ctx.set_source_rgba(1.0, 0.95, 0.85, 0.9)
        ctx.arc(x + 18, top + 5, 2.6, 0, 2 * math.pi)
        ctx.fill()
    # pista
    lg = cairo.LinearGradient(0, GY, 0, LH)
    lg.add_color_stop_rgba(0, 0.07, 0.07, 0.08, 1)
    lg.add_color_stop_rgba(1, 0.02, 0.02, 0.02, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, GY, W, LH - GY)
    ctx.fill()
    ox = -(sc % 80)                                         # tracejado da pista (parallax 1)
    ctx.set_source_rgba(0.85, 0.85, 0.85, 0.22)
    for k in range(-1, int(W / 80) + 2):
        ctx.rectangle(ox + k * 80, GY + 14, 30, 3)
    ctx.fill()
    ox = -((sc * 1.35) % 140)                               # frente (mais rápido que o chão)
    ctx.set_source_rgba(0.6, 0.6, 0.65, 0.10)
    for k in range(-1, int(W / 140) + 2):
        ctx.rectangle(ox + k * 140, LH - 22, 60, 2)
    ctx.fill()
    # linha do chão com brilho na cor da personagem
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
    # linhas de velocidade (depois do drop, só quem corre)
    if intensity > 0.01:
        for s in speedlines:
            x = (s["x0"] - sc * s["m"]) % (W + 500) - 250
            for c, a, wd in ((gctx, 0.35, 4), (ctx, 0.22, 1.6)):
                lgr = cairo.LinearGradient(x, 0, x + s["len"], 0)
                lgr.add_color_stop_rgba(0, *col, a * intensity)
                lgr.add_color_stop_rgba(1, *col, 0)
                c.set_source(lgr)
                c.set_line_width(wd)
                c.move_to(x, s["y"])
                c.line_to(x + s["len"], s["y"])
                c.stroke()


def draw_finish(ctx, gctx, x, t):
    """Meta: faixa xadrez no chão + poste com bandeira."""
    if x < -80 or x > W + 80:
        return
    sq = 9
    for row in range(2):
        for k in range(int((LH - GY) / sq)):
            if (k + row) % 2 == 0:
                ctx.set_source_rgba(0.95, 0.95, 0.95, 0.9)
            else:
                ctx.set_source_rgba(0.05, 0.05, 0.05, 0.9)
            ctx.rectangle(x - sq + row * sq, GY + k * sq, sq, sq)
            ctx.fill()
    top = GY - 0.62 * LH
    ctx.set_source_rgba(0.9, 0.9, 0.92, 1)
    ctx.set_line_width(3.5)
    ctx.move_to(x, GY)
    ctx.line_to(x, top)
    ctx.stroke()
    wave = 4 * math.sin(t * 9)
    fw, fh = 64, 40
    for i in range(4):
        for j in range(3):
            ctx.set_source_rgba(*((0.95, 0.95, 0.95) if (i + j) % 2 == 0 else (0.06, 0.06, 0.06)), 1)
            x0 = x + i * fw / 4
            y0 = top + j * fh / 3 + wave * (i / 4)
            ctx.rectangle(x0, y0, fw / 4 + 0.5, fh / 3 + 0.5)
            ctx.fill()
    gctx.set_source_rgba(1, 1, 1, 0.35)
    gctx.set_line_width(10)
    gctx.move_to(x, GY)
    gctx.line_to(x, top)
    gctx.stroke()


def draw_counter(ctx, gctx, miles, col, frozen, win, pulse, t):
    num = f"{int(round(miles)):,}"
    size = 46 * (1 + 0.25 * win)
    unit = " MILES"
    us = 22 * (1 + 0.2 * win)
    wu = text_width(ctx, unit, us, 1.5)
    wn = text_width(ctx, num, size, 1.5)
    y = LH - 14
    x = COUNTER_X - wu - wn
    if frozen:
        c = (0.55, 0.55, 0.58)
    else:
        c = tuple(lerp(a, b, win) for a, b in zip(col, (1.0, 0.95, 0.75)))
    draw_text(ctx, num, x + 2, y + 3, size, (0, 0, 0, 0.7), 1.5)
    if not frozen:
        draw_text(gctx, num, x, y, size, (*col, 0.75 + 0.25 * pulse + 0.5 * win), 1.5)
    draw_text(ctx, num, x, y, size, (*c, 1), 1.5)
    draw_text(ctx, unit, x + wn, y, us, (*c, 0.85), 1.5)
    if frozen:                                     # ícone de pausa: contador parado
        ctx.set_source_rgba(0.55, 0.55, 0.58, 0.8)
        ctx.rectangle(x - 24, y - 26, 5, 22)
        ctx.rectangle(x - 15, y - 26, 5, 22)
        ctx.fill()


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
    sheet_f = {int(round(s * FPS)): s for s in [0, 12, 17, 21, 24, 27, 29.5]}
    sheet_imgs = {}

    if args.music and not only:
        sync = BeatSync.from_audio(args.music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop no segundo {MUSIC_DROP} -> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM, DROP)

    grey = (0.80, 0.80, 0.80)
    t1a = make_title([("WHO RUNS THE MOST", grey, False)], LANE_TOP, size=78, base=128)
    t1b = make_title([("MILES", GOLD, True), (" IN A YEAR?", grey, False)], LANE_TOP, size=78, base=212)
    title2 = make_title([("WHICH ONE ARE ", grey, False), ("YOU?", GOLD, True)], LANE_TOP, size=86, base=200)
    skies = [(make_skyline(70 + i), make_skyline(170 + i, near=True)) for i in range(4)]
    sr = random.Random(9)
    speedlines = [[dict(x0=sr.uniform(0, W + 500), y=sr.uniform(18, GY - 8), len=sr.uniform(70, 230),
                        m=sr.uniform(2.2, 3.6)) for _ in range(16)] for _ in range(4)]
    sparkles = [dict(x=sr.uniform(-60, W + 60), y=sr.uniform(0.05, 0.95), s=sr.uniform(4, 11),
                     ph=sr.uniform(0, 6.28), v=sr.uniform(8, 25)) for _ in range(46)]

    runners = [Runner(n) for n in NAMES]
    runners[2].scroll_at_year = 0.0
    rnd = random.Random(7)
    trnd = random.Random(8)
    parts = [Particles(100 + i) for i in range(4)]
    heads = {n: [] for n in NAMES}
    prev_c = [0.0] * 4

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out)
    dt = 1 / FPS

    for f in range(NF):
        t = f / FPS
        states = [update(R, t, dt, rnd) for R in runners]
        for R, st in zip(runners, states):
            heads[R.name].append(st["pose"]["head"])
            R.scroll_hist.append(R.scroll)
            R.bg += st["v"] * (1 + 0.9 * ramp(t, DROP, DROP + 0.4)) * dt
        pulse = sync.pulse(t)
        tense = ramp(t, TENSION[0], TENSION[0] + 0.4) * (1 - ramp(t, DROP - 0.03, DROP))
        pulse *= 1 - 0.85 * tense

        # --- partículas
        for i, (R, s) in enumerate(zip(runners, states)):
            Pt, col = parts[i], COL[R.name]
            v = s["v"]
            ne = s["embers"]
            n = int(ne) + (1 if rnd.random() < ne - int(ne) else 0)
            for _ in range(n):
                px, py = S.limb_point(s["pose"], rnd.random(), rnd.random())
                Pt.emit(px, py, 1, vx=(-v * 0.9 - 40, -v * 0.4 + 10), vy=(-60, -5), life=(0.4, 0.9),
                        size=(1.2, 2.4), color=col, g=-30, kind="ember")
            c = (R.ph / (2 * math.pi)) % 1.0                 # pó em cada passo
            if R.running and v > 30:
                for foot, cc in (("footL", 0.0), ("footR", 0.5)):
                    if (prev_c[i] - cc) % 1.0 > (c - cc) % 1.0:
                        fx, fy = s["pose"][foot]
                        Pt.emit(fx, GY - 2, 4, vx=(-v * 0.9, -v * 0.3), vy=(-70, -15), life=(0.3, 0.7),
                                size=(1.4, 3.0), color=(0.7, 0.68, 0.66), g=200)
                        if t >= DROP:
                            Pt.emit(fx, GY - 2, 3, vx=(-v, -v * 0.4), vy=(-120, -20), life=(0.15, 0.35),
                                    size=(1.0, 2.0), color=col, g=300, kind="spark")
            prev_c[i] = c
            if s.get("impact"):                                 # queda do Anger
                x = s["fall_x"]
                Pt.emit(x, GY - 3, 26, vx=(-160, 160), vy=(-160, -20), life=(0.4, 1.0), size=(2, 4.5),
                        color=(0.7, 0.66, 0.62), g=380)
                Pt.emit(x + 40, GY - 6, 12, vx=(-200, 220), vy=(-220, -20), life=(0.15, 0.4), size=(1.2, 2.2),
                        color=(1.0, 0.45, 0.3), g=400, kind="spark")
            if s["knee"] > 0 and not R.frozen and rnd.random() < 0.6:
                kx, ky = s["pose"]["kneeR"]
                Pt.emit(kx, ky, 1, vx=(-v * 0.5 - 30, 0), vy=(-50, 10), life=(0.2, 0.5), size=(1.4, 2.6),
                        color=(1.0, 0.2, 0.15), g=-20, kind="ember")
            if R.name == "DISCIPLINE" and abs(t - YEAR_T) < dt / 2:
                Pt.emit(R.x + 30, GY - 70, 110, vx=(-500, 600), vy=(-460, 260), life=(0.4, 1.3), size=(1.6, 3.6),
                        color=ICE, g=120, kind="spark")
            if t >= DROP and abs(t - DROP) < dt / 2 and R.running:
                Pt.emit(R.x, GY - 60, 50, vx=(-600, 200), vy=(-300, 200), life=(0.2, 0.7), size=(1.4, 3.0),
                        color=col, g=200, kind="spark")
            Pt.step(dt)

        if only is not None and f not in only:
            continue

        # --- fundo, título e marcador de tempo
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)
        sw = ramp(t, 28.0, 28.2)
        if sw < 1:
            for tt in (t1a, t1b):
                ctx.set_source_surface(tt, 0, 0)
                ctx.paint_with_alpha(1 - sw)
        if sw > 0:
            pop = 1 + 0.06 * (1 - ramp(t, 28.1, 28.45))
            ctx.save()
            ctx.translate(W / 2, 170)
            ctx.scale(pop, pop)
            ctx.translate(-W / 2, -170)
            ctx.set_source_surface(title2, 0, 0)
            ctx.paint_with_alpha(sw)
            ctx.restore()

        label, t_stage = stage(t)
        age = t - t_stage
        big = label == "YEAR 1"
        pop = 1 + (0.45 if big else 0.28) * math.exp(-age / 0.10)
        tcol = GOLD if big else (0.97, 0.97, 0.97)
        tsize = 74 * (1.12 if big else 1.0) * pop
        ty = 312
        jit = None
        if tense > 0:
            jit = (lambda i: (trnd.uniform(-1.6, 1.6), trnd.uniform(-1.6, 1.6)))
        gl_a = 0.55 + 0.45 * pulse + (0.5 if big else 0)
        gcol = GOLD if (big or t >= DROP) else (0.75, 0.85, 1.0)
        draw_text(gctx, label, W / 2, ty + tsize * 0.35, tsize, (*gcol, gl_a * (1 - sw * 0.5)), 4, "center")
        draw_text(ctx, label, W / 2 + 3, ty + tsize * 0.35 + 4, tsize, (0, 0, 0, 0.6), 4, "center")
        draw_text(ctx, label, W / 2, ty + tsize * 0.35, tsize, (*tcol, 1), 4, "center", jitter=jit)
        fl_t = math.exp(-age / 0.12) * (0.9 if t >= DROP else 0.5)    # flash no marcador a cada salto
        if fl_t > 0.02:
            rg = cairo.RadialGradient(W / 2, ty, 0, W / 2, ty, 360)
            rg.add_color_stop_rgba(0, *gcol, 0.35 * fl_t)
            rg.add_color_stop_rgba(1, *gcol, 0)
            gctx.set_source(rg)
            gctx.rectangle(0, ty - 120, W, LANE_TOP - 4 - (ty - 120))
            gctx.fill()
        # barra do ano (dias / 365)
        bx0, bx1, by = 300, W - 300, 358
        prog = days(t) / 365.0
        ctx.set_source_rgba(1, 1, 1, 0.12)
        ctx.rectangle(bx0, by, bx1 - bx0, 6)
        ctx.fill()
        ctx.set_source_rgba(*(GOLD if t >= DROP else (0.9, 0.9, 0.95)), 0.95)
        ctx.rectangle(bx0, by, (bx1 - bx0) * prog, 6)
        ctx.fill()
        gctx.set_source_rgba(*GOLD, 0.6 if t >= DROP else 0.2)
        gctx.rectangle(bx0, by - 2, (bx1 - bx0) * prog, 10)
        gctx.fill()
        draw_text(ctx, HANDLE, 30, 380, 20, (0.88, 0.88, 0.9, 0.55), 1.5)

        for i, (R, s) in enumerate(zip(runners, states)):
            name = R.name
            col = COL[name]
            top = LANE_TOP + i * LH
            for c in (ctx, gctx):
                c.save()
                c.translate(0, top)
                c.rectangle(0, 0, W, LH)
                c.clip()
            alive = R.running
            lp = pulse if (t < DROP or alive or (name == "DISCIPLINE" and t < YEAR_T + 1.5)) else 0.0
            k = 0.0
            if tense > 0:
                k = 0.6 + 1.2 * ramp(t, TENSION[0], DROP)
            if t >= DROP and alive:
                k = max(k, 1.2 * lp)
            if name == "ANGER" and s.get("impact"):
                k = 8
            shake = (trnd.uniform(-k, k), trnd.uniform(-k * 0.7, k * 0.7)) if k else (0.0, 0.0)
            lz = 1 + (0.03 if t < DROP else 0.06) * lp
            for c in (ctx, gctx):
                c.save()
                c.translate(*shake)
                if lz != 1.0:
                    c.translate(W * 0.45, LH * 0.6)
                    c.scale(lz, lz)
                    c.translate(-W * 0.45, -LH * 0.6)
            inten = ramp(t, DROP, DROP + 0.25) * (1.0 if alive else 0.0) * (s["v"] / 400 if s["v"] < 400 else 1.0)
            draw_scene(ctx, gctx, R, col, lp, t, skies[i], speedlines[i], inten)
            if name == "DISCIPLINE":
                fx = R.x + 6 + S.run_speed(F_BEAT) * (YEAR_T - t) if t < YEAR_T else \
                    X0 + 6 - (R.scroll - R.scroll_at_year)
                draw_finish(ctx, gctx, fx, t)

            parts[i].draw(ctx, gctx)
            # joelho da Obsession em brasa
            if s["knee"] > 0:
                kx, ky = s["pose"]["kneeR"]
                a = s["knee"] * (0.55 + 0.45 * abs(math.sin(t * 7)))
                rg = cairo.RadialGradient(kx, ky, 0, kx, ky, 46)
                rg.add_color_stop_rgba(0, 1.0, 0.15, 0.1, 0.8 * a)
                rg.add_color_stop_rgba(1, 1.0, 0.1, 0.05, 0)
                ctx.set_source(rg)
                ctx.arc(kx, ky, 46, 0, 2 * math.pi)
                ctx.fill()
                gctx.set_source_rgba(1, 0.1, 0.05, 0.9 * a)
                gctx.arc(kx, ky, 14, 0, 2 * math.pi)
                gctx.fill()
            S.draw_figure(ctx, s["pose"], color=col, glow=(*col, s["glow"]), gctx=gctx)
            if s["knee"] > 0:
                kx, ky = s["pose"]["kneeR"]
                ctx.set_source_rgba(1, 0.35, 0.3, s["knee"])
                ctx.arc(kx, ky, 5.5, 0, 2 * math.pi)
                ctx.fill()
            if s["x_eyes"]:
                hx, hy = s["pose"]["head"]
                S.draw_x_eyes(ctx, (hx, hy), size=S.HEAD_R * 0.27)
                ko = t - (ANG_FALLS[-1] + ANG_FALL_D + 0.75)
                if 0 <= ko < 1.8:                     # estrelinhas de KO à volta da cabeça (desenho animado)
                    a = 1 - ramp(ko, 1.2, 1.8)
                    for j in range(3):
                        ang = ko * 5 + j * 2.094
                        twinkle(ctx, hx + 30 * math.cos(ang), hy - 26 + 9 * math.sin(ang), 7,
                                (1.0, 0.92, 0.5, 0.9 * a))

            # meta cortada: luz branca/azulada e brilhos
            if name == "DISCIPLINE" and t >= YEAR_T:
                Lt = ramp(t, YEAR_T, YEAR_T + 1.2)
                cx, cy = R.x + 40, GY * 0.55
                R_ = 160 + 900 * Lt
                rad = cairo.RadialGradient(cx, cy, 0, cx, cy, R_)
                rad.add_color_stop_rgba(0, 0.95, 0.98, 1.0, 0.75 * Lt)
                rad.add_color_stop_rgba(0.12, 0.72, 0.88, 1.0, 0.5 * Lt)
                rad.add_color_stop_rgba(0.5, 0.35, 0.55, 0.95, 0.2 * Lt)
                rad.add_color_stop_rgba(1, 0.2, 0.3, 0.7, 0)
                ctx.set_source(rad)
                ctx.paint()
                for sp in sparkles:
                    x = sp["x"] + 10 * math.sin(t * 0.8 + sp["ph"])
                    y = (sp["y"] * LH - sp["v"] * (t - YEAR_T)) % (LH * 1.05)
                    tw = 0.5 + 0.5 * math.sin(t * 4 + sp["ph"] * 3)
                    vis = clamp((R_ - math.hypot(x - cx, y - cy)) / 150)
                    if vis > 0:
                        twinkle(ctx, x, y, sp["s"] * (0.6 + 0.5 * tw), (0.75, 0.88, 1.0, (0.35 + 0.65 * tw) * vis))
                wc = tuple(lerp(a, 1.0, 0.55) for a in col)
                S.draw_figure(ctx, s["pose"], color=wc, glow=(*col, Lt), gctx=gctx, alpha=Lt, width=4.4 * S.K)

            hist = R.scroll_hist
            drift = (lambda tt, h=hist: h[max(0, min(len(h) - 1, int(round(tt * FPS))))])
            draw_thoughts(ctx, gctx, THOUGHTS[name], t, f, heads[name], ground, trnd, FPS, col=col, pulse=lp,
                          back=110, rise=34, drift=drift)
            for c in (ctx, gctx):
                c.restore()

            # flashes
            fl = 0.0
            if t >= DROP and alive or (t >= DROP and name == "DISCIPLINE"):
                fl = math.exp(-(t - DROP) / 0.12) * 0.6
            if name == "DISCIPLINE" and t >= YEAR_T:
                fl = max(fl, math.exp(-(t - YEAR_T) / 0.16) * 0.8)
            if fl > 0.01:
                ctx.set_source_rgba(0.95, 0.97, 1.0, fl)
                ctx.paint()

            dim = 0.0
            if R.frozen:
                dim = 0.42
            if tense > 0:
                dim = max(dim, 0.22 * tense)
            if name != "DISCIPLINE" and t > YEAR_T:
                dim = max(dim, 0.5 * ramp(t, YEAR_T, YEAR_T + 0.8))
            if dim > 0:
                ctx.set_source_rgba(0, 0, 0, dim)
                ctx.paint()
                gctx.set_operator(cairo.OPERATOR_DEST_OUT)
                gctx.set_source_rgba(0, 0, 0, dim)
                gctx.paint()
                gctx.set_operator(cairo.OPERATOR_OVER)

            if lp > 0:                                    # halo da cor a bater em cada batida
                a = (0.08 if t < DROP else 0.16) * lp
                for c, al in ((ctx, a), (gctx, a * 2.2)):
                    lg = cairo.LinearGradient(0, 0, 0, LH)
                    lg.add_color_stop_rgba(0, *col, al)
                    lg.add_color_stop_rgba(0.25, *col, 0)
                    lg.add_color_stop_rgba(0.75, *col, 0)
                    lg.add_color_stop_rgba(1, *col, al)
                    c.set_source(lg)
                    c.paint()
            draw_label(ctx, name)
            win = ramp(t, YEAR_T, YEAR_T + 0.5) if name == "DISCIPLINE" else 0.0
            draw_counter(ctx, gctx, R.miles, col, R.frozen, win, lp, t)
            for c in (ctx, gctx):
                c.restore()

        add_glow(surf, glow, scale=2, radius=5, gain=1.1 + (0.6 if t < DROP else 0.45) * pulse)

        for i in range(5):                                       # divisórias vermelhas a pulsar
            y = LANE_TOP + i * LH
            ctx.set_source_rgba(min(1, 0.42 + 0.35 * pulse), 0.07 + 0.04 * pulse, 0.07, 0.95)
            ctx.set_line_width(2 + 1.5 * pulse)
            ctx.move_to(0, y)
            ctx.line_to(W, y)
            ctx.stroke()

        z = 1 + 0.006 * pulse
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        fctx.save()
        fctx.translate(W / 2, H * 0.45)
        fctx.scale(z, z)
        fctx.translate(-W / 2, -H * 0.45)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()

        if writer:
            writer.write(final)
        if args.dump:
            os.makedirs(args.dump, exist_ok=True)
            final.write_to_png(os.path.join(args.dump, f"t{t:05.2f}.png"))
        if f in sheet_f and not only:
            p = os.path.join(os.path.dirname(args.sheet), f"_f{f:03d}.png")
            final.write_to_png(p)
            sheet_imgs[sheet_f[f]] = p
        if f % 90 == 0:
            print(f"{t:5.1f}s  milhas: " + "  ".join(f"{R.name[:3]} {R.miles:.0f}" for R in runners), flush=True)

    print("finais: " + "  ".join(f"{R.name} {R.miles:.0f}" for R in runners))
    if writer:
        writer.close()
        if args.music and sync.offset is not None:
            prev = args.out.replace(".mp4", "_preview_STAKILLAZ.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{sync.offset:.3f}",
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
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
