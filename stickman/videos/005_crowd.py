"""Stickman #005 · "YOU VS. THE CROWD" — estilo NÉON (lib/neon.py). v2.

Uma porta enorme de néon com "YOUR DREAM" por cima. YOU empurra para ABRIR; do outro lado, a multidão
(Fear, Doubt, What Will They Think, Not Good Enough) empurra para FECHAR. A frincha de luz da porta é o
indicador de quem está a ganhar. Motivation ajuda e desiste; YOU fica de joelhos no DAY 120 e o letreiro
apaga-se; no DROP (20,97 s) Discipline cai como um relâmpago (onda de choque, a porta salta), depois
Obsession; PUSH empurra a porta batida a batida; no DAY 365 a porta abre de golpe e a multidão cai.
Fecha com uma frase introspetiva na letra do canal (Oswald, cinzento + dourado).
v6: zooms de câmara (crise apertada na frincha, recuo antes do drop, avanços no PUSH); títulos fixos.
v5: bloom em vírgula flutuante (halo apertado + largo, sem bandas), grão fino, crf 16.
v4: sonho atrás da porta mais escuro, raios mais suaves, nomes com contorno escuro.
v3: porta em contraluz com o "sonho" visível pela frincha e raios de luz; frase final ao centro,
escrita dentro da luz da porta aberta ("THE LOUDEST VOICES / WERE IN YOUR HEAD.").
v2 (pedido do dono): cores próprias (diferentes da referência), luz da porta que não tapa os bonecos,
drop mais vistoso e mais tarde, frase final nossa.
Sem áudio no ficheiro final. Pré-visualização com a faixa do Stakillaz (music/stakillaz.mp3): o drop do
vídeo está no mesmo segundo do drop da música (20,97 s) -> a música começa no INÍCIO (0,00 s); 129,2 BPM.

    python3 stickman/videos/005_crowd.py                       # -> out/crowd_v2.mp4 + preview + folha
    python3 stickman/videos/005_crowd.py --frames 0,21 --dump /tmp/f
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
from lib.beats import BeatSync  # noqa: E402

S.set_scale(1.85)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "crowd_v6"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")    # SEMPRE a do Stakillaz (pedido do dono)
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 20.97             # = drop da música -> a música começa no segundo 0
NF = int(DURATION * FPS)
P = 60.0 / MUSIC_BPM


def snap(t):
    """Encaixa um instante na grelha de batidas (fase presa ao drop)."""
    return DROP + round((t - DROP) / P) * P


# ---------- layout ----------
FLOOR = 1300
DOOR_TOP = 690
PX = 330                 # batente esquerdo da porta (a luz sai entre ele e a porta)
PW = 170                 # largura da folha da porta
TITLE_Y = 330
SPACE = 82               # distância entre ancas de quem empurra em fila
REACH = 100              # anca de quem empurra -> superfície empurrada
HAND_Y = FLOOR - 128
TEXT_MAX_X = 905         # nada de texto na coluna dos botões do YouTube

T_FEAR, T_MOT, T_DOUBT, T_MOTGO = snap(2.8), snap(5.2), snap(7.6), snap(10.0)
T_WWTT, T_NGE, T_QUIT = snap(12.4), snap(14.8), snap(16.8)
T_OBS, T_PUSH, T_WIN, T_END = snap(23.3), snap(25.4), snap(27.3), snap(27.95)
T_DARK = DROP - 0.45     # o letreiro apaga-se mesmo antes do drop

COL = {"YOU": N.YOU_GREEN, "FEAR": N.FEAR, "DOUBT": N.DOUBT, "WHAT WILL\nTHEY THINK": N.SILVER,
       "NOT GOOD\nENOUGH": N.TEAL, "MOTIVATION": N.MOT_ORANGE, "DISCIPLINE": N.DISC_RED,
       "OBSESSION": N.OBS_MAGENTA}
LIGHT = (1.0, 0.88, 0.62)

STAGES = [(0.0, "YOU VS. THE CROWD.", 1), (T_FEAR, "FEAR JOINS.", 7), (T_MOT, "MOTIVATION HELPS.", 14),
          (T_DOUBT, "DOUBT JOINS.", 30), (T_MOTGO, "MOTIVATION LETS GO.", 45),
          (T_WWTT, "WHAT WILL THEY THINK JOINS.", 60), (T_NGE, "NOT GOOD ENOUGH JOINS.", 90),
          (T_QUIT, "ONE STEP FROM QUITTING.", 120), (DROP, "THEN DISCIPLINE SHOWS UP.", 150),
          (T_OBS, "OBSESSION JOINS.", 200), (T_PUSH, "PUSH.", 300), (T_WIN, "THE CROWD LOSES.", 365)]

# frincha (px entre o batente e a porta): o placar da luta
GAP = pchip([(0, 150), (1.6, 250), (T_FEAR - 0.1, 245), (T_FEAR + 0.75, 180), (T_MOT - 0.1, 170),
             (T_MOT + 0.75, 270), (T_DOUBT - 0.1, 258), (T_DOUBT + 0.7, 190), (T_MOTGO - 0.1, 180),
             (T_MOTGO + 0.6, 140), (T_WWTT - 0.1, 125), (T_WWTT + 0.7, 85), (T_NGE - 0.1, 75),
             (T_NGE + 0.6, 34), (T_QUIT, 30), (18.4, 20), (18.9, 12), (DROP - 0.3, 7), (DROP, 7),
             (DROP + 0.2, 50), (T_OBS - 0.1, 62), (T_OBS + 0.25, 98), (T_PUSH, 110)])
PUSH_TO = 215
N_PUSH = max(1, round((T_WIN - T_PUSH) / P))

CROWD = [("FEAR", T_FEAR), ("DOUBT", T_DOUBT), ("WHAT WILL\nTHEY THINK", T_WWTT), ("NOT GOOD\nENOUGH", T_NGE)]

THOUGHTS = [  # (início, quem, texto)
    (T_FEAR + 0.55, "FEAR", "you'll fail..."), (T_MOT + 0.35, "MOTIVATION", "let's go!"),
    (T_DOUBT + 0.55, "DOUBT", "who are you kidding?"), (T_MOTGO + 0.1, "MOTIVATION", "I'm done."),
    (T_WWTT + 0.55, "WHAT WILL\nTHEY THINK", "they'll laugh."),
    (T_NGE + 0.5, "NOT GOOD\nENOUGH", "you're not enough."), (T_QUIT + 0.45, "YOU", "I can't..."),
    (19.0, "FEAR", "just quit."), (DROP + 0.35, "DISCIPLINE", "get up."), (DROP + 0.75, "FEAR", "what?!"),
    (T_OBS + 0.4, "OBSESSION", "we don't stop."), (T_PUSH + 0.9, "FEAR", "no... no!")]
TH_DUR = 1.7
TH_DX = {"just quit.": -110}      # com o zoom da crise, puxar para dentro do ecrã


def camera(t, e):
    """Câmara: (zoom, foco no mundo, ponto do ecrã onde o foco fica, peso do zoom final).
    - crise (porta quase fechada): aproxima devagar até à frincha e ao YOU de joelhos;
    - mesmo antes do relâmpago do drop: recua de golpe para o plano geral;
    - PUSH: avança um bocadinho em cada solavanco, colado à borda da porta;
    - fim: entra na luz da porta aberta (frase ao centro)."""
    f, a, z = [W / 2, FLOOR - 200], [W / 2, FLOOR - 200], 1.0
    c = smooth(ramp(t, T_NGE + 0.4, DROP - 0.2)) * (1 - smooth(ramp(t, DROP - FALL - 0.07, DROP - FALL + 0.03)))
    if c > 0:
        f = [lerp(f[0], PX + 70, c), lerp(f[1], FLOOR - 160, c)]
        a = [lerp(a[0], W / 2, c), lerp(a[1], H * 0.645, c)]
        z *= 1 + 0.5 * c
    if T_PUSH <= t < T_WIN + 0.4:
        v = (min(t, T_WIN) - T_PUSH) / P
        k = int(v)
        pw = 1 - smooth(ramp(t, T_WIN, T_WIN + 0.4))
        z *= 1 + (0.035 * min(N_PUSH, k + smooth((v - k) / 0.15))) * pw
        pt = (min(e, PX + PUSH_TO), FLOOR - 260)
        f = [lerp(f[0], pt[0], pw), lerp(f[1], pt[1], pw)]
        a = [lerp(a[0], pt[0], pw), lerp(a[1], pt[1], pw)]
    cam = smooth(ramp(t, T_WIN + 0.35, T_END + 0.7))    # entra na porta aberta
    f = [lerp(f[0], (PX + W) / 2 + 20, cam), lerp(f[1], 1010, cam)]
    a = [lerp(a[0], W / 2, cam), lerp(a[1], H / 2, cam)]
    return z * (1 + 0.42 * cam), f, a, cam

# impactos: (instante, cor, força) -> relâmpago + onda de choque + riscos
IMPACTS = [(DROP, N.DISC_RED, 1.0), (T_OBS, N.OBS_MAGENTA, 0.75)]


def gap_at(t):
    if t < T_PUSH:
        return GAP(t)
    # PUSH: a porta abre aos solavancos, um em cada batida
    v = (min(t, T_WIN - 0.02) - T_PUSH) / P
    k = int(v)
    step = (PUSH_TO - GAP(T_PUSH)) / N_PUSH
    return GAP(T_PUSH) + step * min(N_PUSH, k + smooth((v - k) / 0.22))


def door_x(t):
    """Borda esquerda da porta. No T_WIN abre de golpe (sai pela direita)."""
    e = PX + gap_at(t)
    if t >= T_WIN:
        u = clamp((t - T_WIN) / 0.30)
        e += 1050 * (1 - (1 - u) ** 3)
    return e


def shake(t, rnd):
    k = 0.0
    if T_PUSH <= t < T_WIN:
        v = (t - T_PUSH) / P
        k = 1.0 + 7 * math.exp(-(v - int(v)) * P * 14)          # tranco em cada batida
    if T_WIN <= t < T_WIN + 0.5:
        k = 12 * (1 - (t - T_WIN) / 0.5)
    for t0, _, s in IMPACTS:
        if t0 <= t < t0 + 0.45:
            k = max(k, 16 * s * (1 - (t - t0) / 0.45))
    return (rnd.uniform(-k, k), rnd.uniform(-k, k)) if k else (0.0, 0.0)


# ---------- personagens ----------
def entry_x(t, t0, slot, start, dur):
    u = clamp((t - t0) / dur)
    return lerp(start, slot, 1 - (1 - u) ** 3), u


def you_pose(t, e):
    flat = lambda x: FLOOR
    ph = 2 * math.pi * 0.8 * t
    hip = e - REACH
    push = S.push_pose(flat, hip, ph, (e, HAND_Y), lean=44, stride=8, lift=5)
    if t < T_QUIT - 0.2:
        return push
    slide = 0.5 + 0.5 * math.sin(t * 9) if t < T_DARK else 0.0
    kneel = N.kneel_push(FLOOR, e - 72, (e, FLOOR - 66), slide)
    if t < DROP:
        return S.blend(push, kneel, ramp(t, T_QUIT - 0.2, T_QUIT + 0.45))
    if t < T_WIN:
        return S.blend(kneel, push, ramp(t, DROP + 0.2, DROP + 0.7))
    # porta aberta: avança para a luz e levanta os braços
    x0 = PX + gap_at(T_WIN - 0.02) - REACH
    u = clamp((t - T_WIN) / 0.7)
    x = x0 + 150 * smooth(u)
    walk = S.walk_pose(FLOOR, x, 2 * math.pi * 1.6 * (t - T_WIN), 0)
    p = S.blend(S.push_pose(flat, x, ph, (x + REACH, HAND_Y), lean=44, stride=8, lift=5), walk, ramp(u, 0, 0.4))
    return S.blend(p, S.stand_pose(flat, x, "up", t), ramp(t, T_WIN + 0.6, T_WIN + 1.0))


def back_point(p, sign):
    """Ponto das costas de quem está à frente (sign=-1 se vira para a direita, +1 se para a esquerda)."""
    hx, hy = p["hip"]
    nx, ny = p["neck"]
    return (hx + sign * 10, lerp(hy, ny, 0.55))


def ally_walk(t, idx, front, t_in, t_out=None):
    """Aliado que entra a correr pela esquerda e empurra as costas de quem está à frente."""
    flat = lambda x: FLOOR
    tx, ty = back_point(front, -1)
    slot = tx - REACH
    x, u = entry_x(t, t_in, slot, -180, 0.6)
    ph = 2 * math.pi * (0.8 + 1.2 * (1 - u)) * t + idx
    p = S.push_pose(flat, x, ph, (x + (tx - slot), ty), lean=44, stride=8 + 10 * (1 - u), lift=5 + 8 * (1 - u))
    alpha = 1.0
    if t_out is not None and t >= t_out:
        k = t - t_out
        p = S.blend(p, S.stand_pose(flat, slot, "down"), ramp(k, 0.0, 0.35))
        if k > 0.45:                                   # vira-se e vai-se embora
            w = k - 0.45
            xw = slot - 95 * w
            p = S.mirror(S.walk_pose(FLOOR, xw, 2 * math.pi * 1.4 * w, 0.6), xw)
        alpha = 1 - ramp(k, 1.0, 1.9)
    return p, alpha


FALL = 0.14              # segundos de queda do céu antes do impacto


def ally_land(t, idx, front, t_hit):
    """Aliado que CAI do céu como um relâmpago, aterra de joelho (punho no chão) e põe-se a empurrar."""
    flat = lambda x: FLOOR
    tx, ty = back_point(front, -1)
    slot = tx - REACH
    if t < t_hit:
        u = clamp((t - (t_hit - FALL)) / FALL)
        st = S.stand_pose(flat, slot, "up", t)
        return S.offset(st, 0, -1500 * (1 - u) ** 2)
    land = S.kneel_pose(FLOOR, slot - 10, 0.0)
    ph = 2 * math.pi * 0.8 * t + idx
    push = S.push_pose(flat, slot, ph, (tx, ty), lean=44, stride=8, lift=5)
    return S.blend(land, push, ramp(t, t_hit + 0.3, t_hit + 0.6))


def crowd_pose(t, i, front_x, t_in):
    """Membro da multidão a empurrar para a esquerda (porta ou costas de quem está à frente)."""
    flat = lambda x: FLOOR
    slot = front_x + REACH
    x, u = entry_x(t, t_in, slot, W + 160, 0.65)
    ph = 2 * math.pi * (0.8 + 1.4 * (1 - u)) * t + 2 * i
    if t < T_WIN:
        return N.push_left(flat, x, ph, (x - REACH, HAND_Y), lean=44, stride=8 + 10 * (1 - u), lift=5 + 8 * (1 - u)), x
    k = t - T_WIN                                     # a porta abre de golpe: caem de costas
    xs = slot + (70 + 35 * i) * (1 - math.exp(-k * 6.0))
    return N.fall_back_right(FLOOR, xs, ramp(k, 0.0, 0.45), flail=k * 14), slot


# ---------- desenho ----------
def draw_figure(ctx, gctx, p, col, glow=0.9, alpha=1.0):
    """Boneco néon com sombra escura à volta (lê-se em silhueta contra a luz da porta)."""
    w = 3.8 * S.K
    gctx.save()                                   # sem bloom da luz por cima do boneco
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)
    gctx.set_source_rgba(0, 0, 0, 0.97 * alpha)
    gctx.set_line_width(w * 7)
    gctx.set_line_cap(cairo.LINE_CAP_ROUND)
    gctx.set_line_join(cairo.LINE_JOIN_ROUND)
    S._path(gctx, p)
    gctx.stroke()
    gctx.arc(p["head"][0], p["head"][1], S.HEAD_R + w * 3, 0, 2 * math.pi)
    gctx.fill()
    gctx.restore()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, a in ((w * 7.5, 0.4), (w * 5.0, 0.7), (w * 3.2, 1.0)):     # silhueta escura em degradê (contraluz)
        ctx.set_source_rgba(0, 0, 0, a * alpha)
        ctx.set_line_width(wd)
        S._path(ctx, p)
        ctx.stroke()
        ctx.arc(p["head"][0], p["head"][1], S.HEAD_R + wd * 0.32, 0, 2 * math.pi)
        ctx.fill()
    S.draw_figure(ctx, p, color=col, glow=(*col, glow), gctx=gctx, alpha=alpha, width=w)


HORIZON = FLOOR - 200
SUN_X = PX + 250


def _hills(seed, base, amp, n=9):
    r = random.Random(seed)
    xs = [PX - 40 + i * (W + 80 - PX) / n for i in range(n + 1)]
    return [(x, base - r.uniform(0.3, 1.0) * amp) for x in xs]


HILLS = [(_hills(31, HORIZON + 10, 80), (0.86, 0.52, 0.24)), (_hills(32, HORIZON + 60, 60), (0.62, 0.30, 0.12))]
MOTES = [(random.Random(40 + i).uniform(PX, W), random.Random(80 + i).uniform(0, 1),
          random.Random(120 + i).uniform(18, 50), random.Random(160 + i).uniform(1.5, 3.5)) for i in range(70)]


def draw_dream(ctx, t, light):
    """O mundo do outro lado da porta (fixo no ecrã; a porta só o vai destapando)."""
    sky = cairo.LinearGradient(0, DOOR_TOP, 0, FLOOR)
    sky.add_color_stop_rgb(0, 1.0, 0.86, 0.62)
    sky.add_color_stop_rgb((HORIZON - DOOR_TOP) / (FLOOR - DOOR_TOP), 1.0, 0.74, 0.40)
    sky.add_color_stop_rgb(1, 0.70, 0.36, 0.14)
    ctx.set_source(sky)
    ctx.paint()
    sun = cairo.RadialGradient(SUN_X, HORIZON, 0, SUN_X, HORIZON, 230)
    sun.add_color_stop_rgba(0, 1, 1, 0.97, 1)
    sun.add_color_stop_rgba(0.28, 1, 0.96, 0.80, 0.95)
    sun.add_color_stop_rgba(0.32, 1, 0.88, 0.55, 0.55)
    sun.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
    ctx.set_source(sun)
    ctx.paint()
    for pts, col in HILLS:
        ctx.move_to(PX - 40, FLOOR)
        for x, y in pts:
            ctx.line_to(x, y)
        ctx.line_to(W + 40, FLOOR)
        ctx.close_path()
        ctx.set_source_rgba(*col, 0.85)
        ctx.fill()
    for x, ph, v, r in MOTES:                     # poeira dourada a subir
        y = FLOOR - ((ph * (FLOOR - DOOR_TOP) + v * t) % (FLOOR - DOOR_TOP))
        ctx.set_source_rgba(1, 1, 0.92, 0.75)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
    dim = 0.52                                    # v4: o sonho mais suave (o dono achou-o brilhante demais)
    if T_DARK <= t < DROP:                        # antes do drop até o sonho escurece
        dim = 0.78
    ctx.set_source_rgba(0, 0, 0, dim)
    ctx.paint()


def god_rays(ctx, gctx, e, t, k):
    """Feixes em leque a sair da frincha (por trás dos bonecos); k = intensidade."""
    gap = max(0.0, e - PX)
    if gap < 1 or k <= 0:
        return
    cx, cy = PX + gap / 2, DOOR_TOP + 140
    r = random.Random(5)
    for i in range(11):
        a0 = math.radians(r.uniform(15, 165) + 6 * math.sin(t * 0.7 + i))
        wd = math.radians(r.uniform(3, 8)) * (1 + gap / 300)
        L = 1400
        lg = cairo.RadialGradient(cx, cy, 0, cx, cy, L)
        lg.add_color_stop_rgba(0, *LIGHT, 0.10 * k * r.uniform(0.5, 1))
        lg.add_color_stop_rgba(1, *LIGHT, 0)
        for c in (ctx, gctx):
            c.new_path()
            c.move_to(cx - gap / 2, cy)
            c.line_to(cx + math.cos(a0 - wd) * L, cy + math.sin(a0 - wd) * L)
            c.line_to(cx + math.cos(a0 + wd) * L, cy + math.sin(a0 + wd) * L)
            c.line_to(cx + gap / 2, cy)
            c.close_path()
            c.set_source(lg)
            c.fill()


def draw_door(ctx, gctx, e, t, light, dx=0.0):
    e += dx
    gap = max(0.0, e - PX)
    if gap > 0.5:
        # contraluz completo: pela frincha vê-se o "sonho" (céu dourado, sol no horizonte, colinas, poeira a subir)
        ctx.save()
        ctx.rectangle(PX, DOOR_TOP, gap, FLOOR - DOOR_TOP)
        ctx.clip()
        draw_dream(ctx, t, light)
        ctx.restore()
        for xx in (PX, e):                                     # arestas da frincha bem vivas
            ctx.set_source_rgba(1, 0.95, 0.8, 0.9)
            ctx.set_line_width(2.5)
            ctx.move_to(xx, DOOR_TOP)
            ctx.line_to(xx, FLOOR)
            ctx.stroke()
        gctx.set_source_rgba(*LIGHT, (0.10 + 0.08 * light) * (0.45 if T_DARK <= t < DROP else 1))
        gctx.rectangle(PX - 16, DOOR_TOP - 10, max(gap, 8) + 32, FLOOR - DOOR_TOP + 10)
        gctx.fill()
        cx, cy = PX + gap / 2, DOOR_TOP + 120
        rg = cairo.RadialGradient(cx, cy, 0, cx, cy, 240 + 1.4 * gap)
        rg.add_color_stop_rgba(0, *LIGHT, 0.14 * light + 0.03)
        rg.add_color_stop_rgba(1, *LIGHT, 0)
        ctx.set_source(rg)
        ctx.paint()
    edge = (0.80, 0.82, 0.92)
    ctx.set_source_rgb(0.018, 0.018, 0.026)
    ctx.rectangle(e, DOOR_TOP, PW, FLOOR - DOOR_TOP)
    ctx.fill()
    for c, wd, a in ((gctx, 7, 0.55), (ctx, 2.6, 0.9)):
        c.set_source_rgba(*edge, a)
        c.set_line_width(wd)
        c.rectangle(e, DOOR_TOP, PW, FLOOR - DOOR_TOP)
        c.stroke()
    for (y0, y1) in ((DOOR_TOP + 40, DOOR_TOP + 250), (DOOR_TOP + 290, FLOOR - 40)):
        ctx.set_source_rgba(*edge, 0.25)
        ctx.set_line_width(1.6)
        ctx.rectangle(e + 28, y0, PW - 56, y1 - y0)
        ctx.stroke()
    ctx.set_source_rgba(1, 0.86, 0.5, 0.9)
    ctx.set_line_width(4)
    ctx.move_to(e + 16, DOOR_TOP + 230)
    ctx.line_to(e + 16, DOOR_TOP + 310)
    ctx.stroke()
    for c, wd, a in ((gctx, 8, 0.5), (ctx, 3, 0.9)):
        c.set_source_rgba(*edge, a)
        c.set_line_width(wd)
        c.move_to(PX, FLOOR)
        c.line_to(PX, DOOR_TOP - 14)
        c.line_to(W + 10, DOOR_TOP - 14)
        c.stroke()


def draw_sign(ctx, gctx, t, light, pulse, rnd):
    """Letreiro "YOUR DREAM": a falhar na crise, apagado antes do drop, volta a acender com tudo."""
    flick = 1.0
    if T_QUIT + 1.0 < t < T_DARK and rnd.random() < 0.22:
        flick = 0.3
    if T_DARK <= t < DROP:
        flick = 0.06
    if DROP <= t < DROP + 0.5:
        flick = 1.6 - 1.2 * (t - DROP)
    a = clamp((0.45 + 0.55 * clamp(light)) * flick, 0, 1.4) * (1 - ramp(t, T_WIN + 0.3, T_WIN + 0.9))
    x, y = PX + 210, DOOR_TOP - 48
    col = (1.0, 0.80, 0.30)
    draw_text(gctx, "YOUR DREAM", x, y, 64, (*col, min(1, a * (0.9 + 0.5 * pulse))), 10, "center")
    draw_text(ctx, "YOUR DREAM", x, y, 64, (*col, min(1, a)), 10, "center")
    draw_text(ctx, "YOUR DREAM", x, y, 64, (1, 0.95, 0.8, min(1, a) * 0.55), 10, "center")


def floor_spill(ctx, e, light):
    gap = max(0.0, e - PX)
    if gap < 0.5:
        return
    ctx.move_to(PX, FLOOR + 1)
    ctx.line_to(PX + gap, FLOOR + 1)
    ctx.line_to(PX + gap * 2.2 + 260, H * 0.86)
    ctx.line_to(PX - gap * 1.0 - 200, H * 0.86)
    ctx.close_path()
    lg = cairo.LinearGradient(0, FLOOR, 0, H * 0.86)
    lg.add_color_stop_rgba(0, *LIGHT, 0.04 + 0.10 * light)
    lg.add_color_stop_rgba(1, *LIGHT, 0)
    ctx.set_source(lg)
    ctx.fill()


def draw_name(ctx, gctx, name, p, col, alpha, row=0):
    hx, hy = p["head"]
    y = hy - S.HEAD_R - 18 - 36 * row
    lines = name.split("\n")
    for k, ln in enumerate(lines):
        N.name_tag(ctx, gctx, ln, clamp(hx, 70, TEXT_MAX_X - 60), y - 24 * (len(lines) - 1 - k), col, alpha, 20)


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
    sheet_f = {int(round(s * FPS)): s for s in [0, 9, 15, 19, 21, 22, 24, 26, 27.5, 29.5]}
    sheet_imgs = {}

    if args.music and not only:
        sync = BeatSync.from_audio(args.music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop no segundo {MUSIC_DROP} -> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM, DROP)

    ink, accent = (0.07, 0.045, 0.02), (0.72, 0.20, 0.02)
    phrase = [[("THE LOUDEST VOICES", ink)], [("WERE IN YOUR ", ink), ("HEAD.", accent)]]

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out, crf=16)
    dt = 1 / FPS
    rnd, srnd, trnd, lrnd = random.Random(7), random.Random(8), random.Random(9), random.Random(10)
    parts = Particles(11)
    burst = Particles(12)
    land_x = {}

    for f in range(NF if not only else max(only) + 1):
        t = f / FPS
        ctx, gctx = cairo.Context(surf), cairo.Context(glow)
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)

        pulse = sync.pulse(t)
        quiet = ramp(t, T_QUIT, T_QUIT + 0.4) * (1 - ramp(t, DROP - 0.03, DROP))
        pulse *= 1 - 0.85 * quiet
        e = door_x(t)
        gap = e - PX
        light = clamp(gap / 230) if t < T_WIN else 1.0
        if T_DARK <= t < DROP:
            light *= 0.5
        dx, dy = shake(t, srnd)

        N.background(ctx, FLOOR, LIGHT, 0.05 * light)
        N.floor(ctx, gctx, FLOOR, 1.0)

        # --- poses
        you = you_pose(t, e)
        allies = []
        if T_MOT <= t:
            mp, ma = ally_walk(t, 1, you, T_MOT, T_MOTGO)
            if ma > 0:
                allies.append(("MOTIVATION", mp, ma, 0.9))
        front = you
        if t >= DROP - FALL:
            dp = ally_land(t, 2, front, DROP)
            allies.append(("DISCIPLINE", dp, 1.0, 1.2 + 0.6 * pulse))
            land_x.setdefault(DROP, dp["hip"][0])
            front = dp
            if t >= T_OBS - FALL:
                op = ally_land(t, 3, front, T_OBS)
                allies.append(("OBSESSION", op, 1.0, 1.25 + 0.6 * pulse))
                land_x.setdefault(T_OBS, op["hip"][0])
        if t >= T_WIN:                               # aliados endireitam-se e levantam os braços
            yx = you["hip"][0]
            allies = [(n, S.blend(p, S.stand_pose(lambda x: FLOOR, lerp(p["hip"][0], yx - 95 * (k + 1),
                                                                        ramp(t, T_WIN, T_WIN + 0.7)),
                                                  "up", t + k), ramp(t, T_WIN + 0.15, T_WIN + 0.8)), a, g)
                      for k, (n, p, a, g) in enumerate(a_ for a_ in allies if a_[0] != "MOTIVATION")]
        crowd = []
        fx_ = (e if t < T_WIN else PX + gap_at(T_WIN - 0.02)) + PW
        for i, (name, t_in) in enumerate(CROWD):
            if t < t_in:
                continue
            cp, x = crowd_pose(t, i, fx_, t_in)
            fx_ = x + (SPACE - REACH)
            crowd.append((name, cp, 1 - ramp(t, T_WIN + 1.2, T_WIN + 2.0), 0.85))
        you_glow = 0.95 + 0.3 * ramp(t, DROP, DROP + 0.5) - 0.35 * quiet
        figs = [("YOU", you, 1.0, you_glow)] + allies + crowd

        # --- partículas
        for name, p, a, g in figs:
            if a <= 0.2:
                continue
            rate = 0.25
            if name in ("DISCIPLINE", "OBSESSION"):
                rate = 2.4
            elif name == "YOU" and t >= DROP:
                rate = 0.9
            n = int(rate) + (1 if rnd.random() < rate % 1 else 0)
            for _ in range(n):
                x, y = S.limb_point(p, rnd.random(), rnd.random())
                parts.emit(x, y, 1, vx=(-30, 30), vy=(-70, -15), life=(0.5, 1.1), size=(1.4, 3.0),
                           color=COL[name], g=-25, kind="ember")
        if T_PUSH <= t < T_WIN:                                   # faíscas em cada solavanco
            v = (t - T_PUSH) / P
            if v - int(v) < dt / P:
                for _ in range(2):
                    burst.emit(e, rnd.uniform(DOOR_TOP + 40, FLOOR - 20), 30, vx=(-420, -40), vy=(-300, 120),
                               life=(0.3, 0.7), size=(1.3, 2.8), color=(1, 0.85, 0.5), g=600, kind="spark")
            elif rnd.random() < 0.5:
                parts.emit(e, rnd.uniform(DOOR_TOP + 40, FLOOR - 20), 1, vx=(-200, -30), vy=(-150, 60),
                           life=(0.2, 0.5), size=(1.2, 2.2), color=(1, 0.85, 0.45), g=500, kind="spark")
        if T_QUIT <= t < T_DARK and rnd.random() < 0.15:
            parts.emit(e, rnd.uniform(DOOR_TOP, FLOOR), 1, vx=(-80, -10), vy=(-60, 30),
                       life=(0.2, 0.4), size=(1, 2), color=(1, 0.75, 0.4), g=300, kind="spark")
        for t0, col, s in IMPACTS:
            if abs(t - t0) < dt / 2 and t0 in land_x:
                lx = land_x[t0]
                burst.emit(lx, FLOOR - 10, int(160 * s), vx=(-700, 700), vy=(-650, -40), life=(0.4, 1.2),
                           size=(1.6, 3.6), color=col, g=650, kind="spark")
                burst.emit(lx, FLOOR - 4, int(60 * s), vx=(-500, 500), vy=(-120, -10), life=(0.5, 1.0),
                           size=(2, 4), color=(1, 1, 1), g=200, kind="ember")
                burst.emit(e, (DOOR_TOP + FLOOR) / 2, int(80 * s), vx=(-200, 500), vy=(-500, 300),
                           life=(0.3, 0.8), size=(1.4, 3), color=LIGHT, g=500, kind="spark")
        if abs(t - T_WIN) < dt / 2:
            for _ in range(3):
                burst.emit(PX + 120, rnd.uniform(DOOR_TOP, FLOOR), 120, vx=(-650, 900), vy=(-700, 300),
                           life=(0.6, 1.5), size=(1.6, 3.6), color=LIGHT, g=260, kind="spark")
        parts.step(dt)
        burst.step(dt)

        # --- cena
        for c in (ctx, gctx):
            c.save()
            c.translate(dx, dy)
        rays = 0.25 * light * (0.3 if T_DARK <= t < DROP else 1)
        for t0, _, s_ in IMPACTS:
            if t >= t0:
                rays += 1.4 * s_ * math.exp(-(t - t0) * 2.2)
        if t >= T_WIN:
            rays += 0.9 * math.exp(-(t - T_WIN) * 1.5)
        god_rays(ctx, gctx, e + dx, t, rays)
        draw_door(ctx, gctx, e, t, light)
        draw_sign(ctx, gctx, t, light, pulse, trnd)
        for t0, col, s in IMPACTS:                    # relâmpago + onda de choque + riscos
            if t0 in land_x or t >= t0 - FALL:
                lx = land_x.get(t0)
                if lx is None:
                    continue
                if t0 - FALL <= t < t0 + 0.2:
                    a = 1.0 if t < t0 + 0.06 else (1 - (t - t0 - 0.06) / 0.14) * (0.6 + 0.4 * lrnd.random())
                    N.lightning(ctx, gctx, lx, -20, FLOOR - 40, col, a, lrnd, width=7 * s + 3)
                u = (t - t0) / 0.75
                N.shockwave(ctx, gctx, lx, FLOOR, u, col, s)
                N.shockwave(ctx, gctx, lx, FLOOR, (t - t0 - 0.12) / 0.75, (1, 1, 1), s * 0.7)
                N.speed_lines(ctx, gctx, lx, FLOOR - 120, (t - t0) / 0.4, col, int(t0 * 100))
        if T_WIN <= t:
            N.shockwave(ctx, gctx, PX + 150, FLOOR, (t - T_WIN) / 0.8, LIGHT, 1.1)
        for name, p, a, g in reversed(figs):
            if a > 0:
                draw_figure(ctx, gctx, p, COL[name], g, a)
        parts.draw(ctx, gctx)
        burst.draw(ctx, gctx)
        for c in (ctx, gctx):
            c.restore()

        N.reflect(surf, FLOOR)
        N.reflect(glow, FLOOR, alpha=0.2)
        floor_spill(ctx, e + dx, light if t < T_WIN else 0.8)

        # --- texto (sem reflexo)
        rows = {"DOUBT": 1, "WHAT WILL\nTHEY THINK": 2, "DISCIPLINE": 1, "MOTIVATION": 1}
        txt_a = 1 - ramp(t, T_END - 0.3, T_END + 0.1)
        name_a = 1 - ramp(t, T_WIN + 0.2, T_WIN + 0.6)
        for name, p, a, g in figs:
            if a > 0.05:
                draw_name(ctx, gctx, name, p, COL[name], a * name_a, rows.get(name, 0))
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
            y = hy - {"DOUBT": 170, "WHAT WILL\nTHEY THINK": 200, "NOT GOOD\nENOUGH": 150, "DISCIPLINE": 170}.get(who, 130)
            wtxt = len(txt) * size * 0.42
            x = clamp(hx + TH_DX.get(txt, 0), 50 + wtxt / 2, TEXT_MAX_X - wtxt / 2)
            a = min(1, age / 0.15) * (1 - ramp(age, TH_DUR - 0.35, TH_DUR)) * fig[2]
            N.thought(ctx, gctx, txt, x, y - 10 * smooth(age / TH_DUR), col, a, size, N.pop(age),
                      shake=1.6 if big or (who == "FEAR" and t > DROP) else 0, rnd=rnd)

        add_glow_hq(surf, glow, gain=1.1 + 0.5 * pulse, seed=f)

        # --- composição final: zoom ao ritmo + murro de zoom nos impactos + clarões
        fl, punch = 0.0, 0.0
        for t0, col, s in IMPACTS:
            if t >= t0:
                fl = max(fl, 0.30 * s * math.exp(-(t - t0) * 11))
                punch = max(punch, 0.08 * s * math.exp(-(t - t0) * 6))
        if T_WIN <= t:
            fl = max(fl, 0.3 * math.exp(-(t - T_WIN) * 10))
            punch = max(punch, 0.06 * math.exp(-(t - T_WIN) * 5))
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        z, (fxw, fyw), (axs, ays), cam = camera(t, e)
        z *= 1 + 0.008 * pulse + punch
        fctx.save()
        fctx.translate(axs, ays)
        fctx.scale(z, z)
        fctx.translate(-fxw, -fyw)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()
        if fl > 0:                                    # clarão aditivo
            fctx.set_operator(cairo.OPERATOR_ADD)
            fctx.set_source_rgba(1, 0.80, 0.55, fl)
            fctx.paint()
            fctx.set_operator(cairo.OPERATOR_OVER)

        k = max(i for i, s in enumerate(STAGES) if s[0] <= t)
        t0, title, day = STAGES[k]
        age = t - t0
        prev_day = STAGES[k - 1][2] if k else 1
        shown_day = int(round(lerp(prev_day, day, smooth(age / 0.4))))
        ta = (1.0 if k == 0 else min(1, 0.35 + age / 0.12)) * txt_a
        ty = TITLE_Y + (0 if k == 0 else 14 * (1 - smooth(age / 0.25)))
        size = 64 if title == "PUSH." else 44
        if title == "PUSH.":                          # PUSH. bate com cada solavanco
            size *= 1 + 0.12 * math.exp(-((t - T_PUSH) / P % 1) * P * 10)
        N.neon_title(fctx, None, title, ty, size, N.WHITE, ta, pulse)
        N.day_counter(fctx, f"DAY {shown_day}", TITLE_Y + 50, txt_a)

        draw_text(fctx, HANDLE, 36, 236, 22, (0.85, 0.85, 0.9, 0.5 * (1 - 0.6 * cam)), 1.5)
        # frase final ao centro, escrita DENTRO da luz da porta (a cena continua por trás)
        for j, (parts_l, t_l, y_l) in enumerate(((phrase[0], T_END, 905), (phrase[1], T_END + 0.55, 1020))):
            if t >= t_l:
                age = t - t_l
                N.phrase_line(fctx, parts_l, W / 2, y_l, 96 * N.pop(age, 0.3) * (1 + 0.012 * pulse),
                              min(1, age / 0.15))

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
            print(f"{t:5.1f}s  frincha {gap:6.1f}px  {title}", flush=True)

    if writer:
        writer.close()
        tmp = args.out.replace(".mp4", "_tmp.mp4")         # recompressão (o grão pesa: 87 MB -> ~25 MB)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "21", "-tune", "grain", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags",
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
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
