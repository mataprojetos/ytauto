"""Stickman #005 · "YOU VS. THE CROWD" — estilo NÉON (lib/neon.py).

Uma porta enorme de néon com "YOUR DREAM" por cima. YOU empurra para ABRIR; do outro lado, a multidão
(Fear, Doubt, What Will They Think, Not Good Enough) empurra para FECHAR. A frincha de luz da porta é o
indicador de quem está a ganhar. Motivation ajuda e desiste; YOU fica de joelhos no DAY 120; no drop
(17,0 s) chega Discipline, depois Obsession; no DAY 365 a porta abre de golpe e a multidão cai para trás.
Sem áudio no ficheiro final. Pré-visualização com a faixa do Stakillaz (music/stakillaz.mp3):
drop no segundo 20,97 -> começa aos 3,97 s; 129,2 BPM.

    python3 stickman/videos/005_crowd.py                       # -> out/crowd_v1.mp4 + preview + folha
    python3 stickman/videos/005_crowd.py --frames 0,17 --dump /tmp/f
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
from lib.fx import Particles, add_glow  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib.beats import BeatSync  # noqa: E402

S.set_scale(1.85)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "crowd_v1"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")    # SEMPRE a do Stakillaz (pedido do dono)
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.0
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

T_FEAR, T_MOT, T_DOUBT, T_MOTGO = snap(3.0), snap(5.0), snap(7.0), snap(9.0)
T_WWTT, T_NGE, T_QUIT = snap(11.0), snap(13.0), snap(14.2)
T_OBS, T_PUSH, T_WIN, T_END = snap(21.0), snap(24.0), snap(27.0), snap(28.3)

STAGES = [(0.0, "YOU VS. THE CROWD.", 1), (T_FEAR, "FEAR JOINS.", 7), (T_MOT, "MOTIVATION HELPS.", 14),
          (T_DOUBT, "DOUBT JOINS.", 30), (T_MOTGO, "MOTIVATION LETS GO.", 45),
          (T_WWTT, "WHAT WILL THEY THINK JOINS.", 60), (T_NGE, "NOT GOOD ENOUGH JOINS.", 90),
          (T_QUIT, "ONE STEP FROM QUITTING.", 120), (DROP, "THEN DISCIPLINE SHOWS UP.", 150),
          (T_OBS, "OBSESSION JOINS.", 200), (T_PUSH, "PUSH.", 300), (T_WIN, "THE CROWD LOSES.", 365)]

# frincha (px entre o batente e a porta): o placar da luta
GAP = pchip([(0, 150), (1.8, 250), (T_FEAR - 0.1, 245), (T_FEAR + 0.75, 180), (T_MOT - 0.1, 170),
             (T_MOT + 0.75, 270), (T_DOUBT - 0.1, 258), (T_DOUBT + 0.7, 190), (T_MOTGO - 0.1, 180),
             (T_MOTGO + 0.6, 140), (T_WWTT - 0.1, 125), (T_WWTT + 0.7, 85), (T_NGE - 0.1, 75),
             (T_NGE + 0.6, 34), (T_QUIT, 30), (DROP - 0.2, 9), (DROP, 9), (DROP + 0.3, 11),
             (T_OBS - 0.1, 30), (T_OBS + 1.0, 70), (T_PUSH - 0.05, 105), (T_WIN - 0.02, 205)])

CROWD = [  # nome, cor, entrada
    ("FEAR", N.FEAR, T_FEAR), ("DOUBT", N.DOUBT, T_DOUBT),
    ("WHAT WILL\nTHEY THINK", N.PINK, T_WWTT), ("NOT GOOD\nENOUGH", N.ORANGE, T_NGE)]

THOUGHTS = [  # (início, quem, texto)
    (T_FEAR + 0.55, "FEAR", "you'll fail..."), (T_MOT + 0.35, "MOTIVATION", "let's go!"),
    (T_DOUBT + 0.55, "DOUBT", "who are you kidding?"), (T_MOTGO + 0.1, "MOTIVATION", "I'm done."),
    (T_WWTT + 0.55, "WHAT WILL\nTHEY THINK", "they'll laugh."),
    (T_NGE + 0.5, "NOT GOOD\nENOUGH", "you're not enough."), (T_QUIT + 0.45, "YOU", "I can't..."),
    (DROP + 0.35, "DISCIPLINE", "I got you."), (T_OBS + 0.4, "OBSESSION", "we don't stop."),
    (T_PUSH + 0.9, "FEAR", "no... no!")]
TH_DUR = 1.7


def door_x(t):
    """Borda esquerda da porta. No T_WIN abre de golpe (sai pela direita)."""
    e = PX + GAP(t)
    if t >= T_WIN:
        u = clamp((t - T_WIN) / 0.32)
        e += 1050 * (1 - (1 - u) ** 3)
    return e


def shake(t, rnd):
    k = 0.0
    if T_PUSH <= t < T_WIN:
        k = 1.2 + 2.8 * ramp(t, T_PUSH, T_WIN)
    if T_WIN <= t < T_WIN + 0.5:
        k = 9 * (1 - (t - T_WIN) / 0.5)
    if DROP <= t < DROP + 0.25:
        k = 6 * (1 - (t - DROP) / 0.25)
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
    slide = 0.5 + 0.5 * math.sin(t * 9)
    kneel = N.kneel_push(FLOOR, e - 72, (e, FLOOR - 66), slide)
    if t < DROP:
        return S.blend(push, kneel, ramp(t, T_QUIT - 0.2, T_QUIT + 0.45))
    if t < T_WIN:
        return S.blend(kneel, push, ramp(t, DROP + 0.05, DROP + 0.75))
    # porta aberta: tropeça para a luz e levanta os braços
    x0 = PX + GAP(T_WIN - 0.02) - REACH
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


def ally_pose(t, idx, front, t_in, t_out=None, start=-180, dur=0.6):
    """Aliado a empurrar as costas de quem está à frente (fila para a esquerda)."""
    flat = lambda x: FLOOR
    tx, ty = back_point(front, -1)
    slot = tx - REACH
    x, u = entry_x(t, t_in, slot, start, dur)
    ph = 2 * math.pi * (0.8 + 1.2 * (1 - u)) * t + idx
    p = S.push_pose(flat, x, ph, (x + (tx - slot), ty), lean=44, stride=8 + 10 * (1 - u), lift=5 + 8 * (1 - u))
    alpha = 1.0
    if t_out is not None and t >= t_out:
        k = t - t_out
        st = S.stand_pose(flat, slot, "down")
        p = S.blend(p, st, ramp(k, 0.0, 0.35))
        if k > 0.45:                                   # vira-se e vai-se embora
            w = k - 0.45
            xw = slot - 95 * w
            p = S.mirror(S.walk_pose(FLOOR, xw, 2 * math.pi * 1.4 * w, 0.6), xw)
        alpha = 1 - ramp(k, 1.0, 1.9)
    return p, alpha


def crowd_pose(t, i, front_x, t_in):
    """Membro da multidão a empurrar para a esquerda (porta ou costas de quem está à frente)."""
    flat = lambda x: FLOOR
    slot = front_x + REACH
    x, u = entry_x(t, t_in, slot, W + 160, 0.65)
    ph = 2 * math.pi * (0.8 + 1.4 * (1 - u)) * t + 2 * i
    if t < T_WIN:
        return N.push_left(flat, x, ph, (x - REACH, HAND_Y), lean=44, stride=8 + 10 * (1 - u), lift=5 + 8 * (1 - u)), x
    # a porta abre de golpe: projetados para a direita, caem de costas
    k = t - T_WIN
    xs = slot + (70 + 35 * i) * (1 - math.exp(-k * 6.0))
    return N.fall_back_right(FLOOR, xs, ramp(k, 0.0, 0.45), flail=k * 14), slot


# ---------- desenho ----------
def draw_figure(ctx, gctx, p, col, glow=0.9, alpha=1.0):
    """Boneco néon com contorno escuro (lê-se em silhueta contra a luz da porta)."""
    w = 3.8 * S.K
    gctx.save()                                   # sem bloom da luz por cima do boneco
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)
    gctx.set_source_rgba(0, 0, 0, 0.95 * alpha)
    gctx.set_line_width(w * 5)
    gctx.set_line_cap(cairo.LINE_CAP_ROUND)
    gctx.set_line_join(cairo.LINE_JOIN_ROUND)
    S._path(gctx, p)
    gctx.stroke()
    gctx.arc(p["head"][0], p["head"][1], S.HEAD_R + w * 2, 0, 2 * math.pi)
    gctx.fill()
    gctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.9 * alpha)
    ctx.set_line_width(w * 3.4)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    S._path(ctx, p)
    ctx.stroke()
    ctx.arc(p["head"][0], p["head"][1], S.HEAD_R + w * 0.65, 0, 2 * math.pi)
    ctx.fill()
    S.draw_figure(ctx, p, color=col, glow=(*col, glow), gctx=gctx, alpha=alpha, width=w)


def draw_door(ctx, gctx, e, t, light, dx=0.0):
    e += dx
    gap = max(0.0, e - PX)
    # luz que sai pela frincha
    if gap > 0.5:
        warm = (1.0, 0.90, 0.66)
        lg = cairo.LinearGradient(PX, 0, e, 0)
        lg.add_color_stop_rgba(0, *warm, 0.30)
        lg.add_color_stop_rgba(0.5, 1, 0.92, 0.72, 0.55)
        lg.add_color_stop_rgba(1, *warm, 0.30)
        ctx.set_source(lg)
        ctx.rectangle(PX, DOOR_TOP, gap, FLOOR - DOOR_TOP)
        ctx.fill()
        gctx.set_source_rgba(1, 0.80, 0.42, 0.25 + 0.3 * light)
        ctx_r = max(gap, 10)
        gctx.rectangle(PX - 20, DOOR_TOP - 10, ctx_r + 40, FLOOR - DOOR_TOP + 10)
        gctx.fill()
        # feixe que se abre no ar à frente da porta
        cx = PX + gap / 2
        rg = cairo.RadialGradient(cx, (DOOR_TOP + FLOOR) / 2, 0, cx, (DOOR_TOP + FLOOR) / 2, 260 + 1.6 * gap)
        rg.add_color_stop_rgba(0, 1, 0.85, 0.55, 0.16 * light + 0.04)
        rg.add_color_stop_rgba(1, 1, 0.85, 0.55, 0)
        ctx.set_source(rg)
        ctx.paint()
    # folha da porta (escura, contorno néon)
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
    # puxador do lado da luz
    ctx.set_source_rgba(1, 0.86, 0.5, 0.9)
    ctx.set_line_width(4)
    ctx.move_to(e + 16, DOOR_TOP + 230)
    ctx.line_to(e + 16, DOOR_TOP + 310)
    ctx.stroke()
    # batente + calha superior
    for c, wd, a in ((gctx, 8, 0.5), (ctx, 3, 0.9)):
        c.set_source_rgba(*edge, a)
        c.set_line_width(wd)
        c.move_to(PX, FLOOR)
        c.line_to(PX, DOOR_TOP - 14)
        c.line_to(W + 10, DOOR_TOP - 14)
        c.stroke()


def draw_sign(ctx, gctx, t, light, pulse, rnd):
    """Letreiro "YOUR DREAM" por cima da porta: néon dourado, mais vivo quanto mais luz passa."""
    flick = 1.0
    if 14.0 < t < DROP and rnd.random() < 0.18:
        flick = 0.35
    a = (0.45 + 0.55 * clamp(light)) * flick
    x, y = PX + 210, DOOR_TOP - 48
    col = (1.0, 0.80, 0.30)
    draw_text(gctx, "YOUR DREAM", x, y, 64, (*col, a * (0.9 + 0.5 * pulse)), 10, "center")
    draw_text(ctx, "YOUR DREAM", x, y, 64, (*col, a), 10, "center")
    draw_text(ctx, "YOUR DREAM", x, y, 64, (1, 0.95, 0.8, a * 0.55), 10, "center")


def floor_spill(ctx, e, light):
    """Luz da frincha derramada no chão, a abrir para a câmara."""
    gap = max(0.0, e - PX)
    if gap < 0.5:
        return
    ctx.save()
    ctx.move_to(PX, FLOOR + 1)
    ctx.line_to(PX + gap, FLOOR + 1)
    ctx.line_to(PX + gap * 2.2 + 260, H * 0.86)
    ctx.line_to(PX - gap * 1.0 - 200, H * 0.86)
    ctx.close_path()
    lg = cairo.LinearGradient(0, FLOOR, 0, H * 0.86)
    lg.add_color_stop_rgba(0, 1, 0.86, 0.55, 0.05 + 0.12 * light)
    lg.add_color_stop_rgba(1, 1, 0.86, 0.55, 0)
    ctx.set_source(lg)
    ctx.fill()
    ctx.restore()


def label_xy(p, row):
    hx, hy = p["head"]
    return hx, hy - S.HEAD_R - 18 - 36 * row


def draw_name(ctx, gctx, name, p, col, alpha, row=0):
    x, y = label_xy(p, row)
    lines = name.split("\n")
    for k, ln in enumerate(lines):
        N.name_tag(ctx, gctx, ln, clamp(x, 70, TEXT_MAX_X - 60), y - 22 * (len(lines) - 1 - k), col, alpha, 18)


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
    sheet_f = {int(round(s * FPS)): s for s in [0, 9, 15, 17, 24, 27, 29.5]}
    sheet_imgs = {}

    if args.music and not only:
        sync = BeatSync.from_audio(args.music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop medido {sync.info.get('drop')} (usado {MUSIC_DROP}) "
              f"-> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM, DROP)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out)
    dt = 1 / FPS
    rnd, srnd, trnd = random.Random(7), random.Random(8), random.Random(9)
    parts = Particles(11)
    burst = Particles(12)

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
        dx, dy = shake(t, srnd)

        N.background(ctx, FLOOR, (1, 0.85, 0.6), 0.05 * light)
        N.floor(ctx, gctx, FLOOR, 1.0)

        # --- poses
        you = you_pose(t, e)
        figs = []                                    # (nome, pose, cor, alpha, brilho, linha do nome)
        allies = []
        front = you
        if T_MOT <= t:
            mp, ma = ally_pose(t, 1, you, T_MOT, T_MOTGO)
            if ma > 0:
                allies.append(("MOTIVATION", mp, N.BLUE, ma, 0.9))
        if t >= DROP - 0.25:
            dp, _ = ally_pose(t, 2, front, DROP - 0.25, start=-260, dur=0.25)
            allies.append(("DISCIPLINE", dp, N.DISC_GOLD, 1.0, 1.25 + 0.6 * pulse))
            front = dp
            if t >= T_OBS - 0.35:
                op, _ = ally_pose(t, 3, front, T_OBS - 0.35, start=-260, dur=0.35)
                allies.append(("OBSESSION", op, N.OBS_GOLD, 1.0, 1.35 + 0.6 * pulse))
        if t >= T_WIN:                               # aliados endireitam-se quando a porta abre
            allies = [(n, S.blend(p, S.stand_pose(lambda x: FLOOR, p["hip"][0] + 60 * ramp(t, T_WIN, T_WIN + 0.6),
                                                  "up", t + k), ramp(t, T_WIN + 0.15, T_WIN + 0.8)), c, a, g)
                      for k, (n, p, c, a, g) in enumerate(allies)]
        crowd = []
        fx_ = (e if t < T_WIN else PX + GAP(T_WIN - 0.02)) + PW
        for i, (name, col, t_in) in enumerate(CROWD):
            if t < t_in:
                continue
            cp, x = crowd_pose(t, i, fx_, t_in)
            fx_ = x + (SPACE - REACH)
            fade = 1 - ramp(t, T_WIN + 0.9, T_WIN + 1.6)
            crowd.append((name, cp, col, fade, 0.85))
        you_glow = 0.9 + 0.3 * ramp(t, DROP, DROP + 0.5) - 0.35 * quiet
        figs = [("YOU", you, N.WHITE, 1.0, you_glow)] + allies + crowd

        # --- partículas
        for name, p, col, a, g in figs:
            if a <= 0.2:
                continue
            rate = 0.25
            if name in ("DISCIPLINE", "OBSESSION"):
                rate = 2.2
            elif name == "YOU" and t >= DROP:
                rate = 0.8
            n = int(rate) + (1 if rnd.random() < rate % 1 else 0)
            for _ in range(n):
                x, y = S.limb_point(p, rnd.random(), rnd.random())
                parts.emit(x, y, 1, vx=(-30, 30), vy=(-70, -15), life=(0.5, 1.1), size=(1.4, 3.0),
                           color=col, g=-25, kind="ember")
        if T_PUSH <= t < T_WIN and rnd.random() < 0.8:            # faíscas na borda da porta
            parts.emit(e, rnd.uniform(DOOR_TOP + 40, FLOOR - 20), 2, vx=(-260, -40), vy=(-200, 60),
                       life=(0.25, 0.6), size=(1.2, 2.4), color=(1, 0.85, 0.45), g=500, kind="spark")
        if T_QUIT <= t < DROP and rnd.random() < 0.15:             # frincha a raspar (pouco)
            parts.emit(e, rnd.uniform(DOOR_TOP, FLOOR), 1, vx=(-80, -10), vy=(-60, 30),
                       life=(0.2, 0.4), size=(1, 2), color=(1, 0.75, 0.4), g=300, kind="spark")
        if abs(t - DROP) < dt / 2 or abs(t - T_OBS) < dt / 2:
            src = allies[-1][1]["neck"]
            burst.emit(src[0], src[1], 90, vx=(-420, 420), vy=(-420, 240), life=(0.4, 1.0), size=(1.5, 3.2),
                       color=N.DISC_GOLD, g=300, kind="spark")
        if abs(t - T_WIN) < dt / 2:
            for _ in range(3):
                burst.emit(PX + 120, rnd.uniform(DOOR_TOP, FLOOR), 120, vx=(-650, 900), vy=(-700, 300),
                           life=(0.6, 1.5), size=(1.6, 3.6), color=(1, 0.86, 0.5), g=260, kind="spark")
        parts.step(dt)
        burst.step(dt)

        # --- cena
        for c in (ctx, gctx):
            c.save()
            c.translate(dx, dy)
        draw_door(ctx, gctx, e, t, light)
        draw_sign(ctx, gctx, t, light, pulse, trnd)
        for name, p, col, a, g in reversed(figs):
            if a > 0:
                draw_figure(ctx, gctx, p, col, g, a)
        parts.draw(ctx, gctx)
        burst.draw(ctx, gctx)
        for c in (ctx, gctx):
            c.restore()

        N.reflect(surf, FLOOR)
        N.reflect(glow, FLOOR, alpha=0.4)
        floor_spill(ctx, e + dx, light if t < T_WIN else 1.0)

        # --- texto (sem reflexo)
        rows = {"DOUBT": 1, "WHAT WILL\nTHEY THINK": 2, "DISCIPLINE": 1}
        txt_a = 1 - ramp(t, T_END - 0.3, T_END + 0.2)
        for name, p, col, a, g in figs:
            if a > 0.05:
                draw_name(ctx, gctx, name, p, col, a * txt_a, rows.get(name, 0))
        for t0, who, txt in THOUGHTS:
            age = t - t0
            if not 0 <= age <= TH_DUR:
                continue
            fig = next((fg for fg in figs if fg[0] == who), None)
            if fig is None:
                continue
            p, col = fig[1], fig[2]
            hx, hy = p["head"]
            big = who == "YOU"
            size = 44 if big else 34
            y = hy - {"DOUBT": 170, "WHAT WILL\nTHEY THINK": 200, "NOT GOOD\nENOUGH": 150}.get(who, 130)
            if big:
                y = hy - 110
            wtxt = len(txt) * size * 0.42
            x = clamp(hx, 50 + wtxt / 2, TEXT_MAX_X - wtxt / 2)
            a = min(1, age / 0.15) * (1 - ramp(age, TH_DUR - 0.35, TH_DUR)) * fig[3]
            N.thought(ctx, gctx, txt, x, y - 10 * smooth(age / TH_DUR), col, a, size, N.pop(age),
                      shake=1.6 if big or who == "FEAR" and t > T_PUSH else 0, rnd=rnd)

        # títulos + contador
        k = max(i for i, s in enumerate(STAGES) if s[0] <= t)
        t0, title, day = STAGES[k]
        age = t - t0
        prev_day = STAGES[k - 1][2] if k else 1
        shown_day = int(round(lerp(prev_day, day, smooth(age / 0.4))))
        ta = (1.0 if k == 0 else min(1, 0.35 + age / 0.12)) * txt_a
        ty = TITLE_Y + (0 if k == 0 else 14 * (1 - smooth(age / 0.25)))
        size = 64 if title == "PUSH." else 44
        N.neon_title(ctx, gctx, title, ty, size, N.WHITE, ta, pulse)
        N.day_counter(ctx, f"DAY {shown_day}", TITLE_Y + 50, txt_a)
        draw_text(ctx, HANDLE, 36, 236, 22, (0.85, 0.85, 0.9, 0.5), 1.5)

        add_glow(surf, glow, scale=2, radius=6, gain=1.15 + 0.55 * pulse)

        # --- final: flash + luz a encher o ecrã + "YOUR DREAM."
        fl = 0.0
        if T_WIN <= t:
            fl = 0.55 * math.exp(-(t - T_WIN) * 9)
        if abs(t - DROP) < 0.4 and t >= DROP:
            fl = max(fl, 0.22 * math.exp(-(t - DROP) * 12))
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        z = 1 + 0.008 * pulse + 0.05 * ramp(t, T_WIN, DURATION)
        fctx.save()
        fctx.translate(W / 2, FLOOR - 200)
        fctx.scale(z, z)
        fctx.translate(-W / 2, -(FLOOR - 200))
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()
        if fl > 0:                                    # clarão aditivo (sem lavar o preto de cinzento)
            fctx.set_operator(cairo.OPERATOR_ADD)
            fctx.set_source_rgba(1, 0.80, 0.45, fl)
            fctx.paint()
            fctx.set_operator(cairo.OPERATOR_OVER)
        fill = ramp(t, T_WIN + 0.5, T_END + 0.5)
        if fill > 0:
            cx, cy = PX + 300, (DOOR_TOP + FLOOR) / 2
            r = 150 + 2300 * smooth(fill)
            rg = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
            rg.add_color_stop_rgba(0, 1, 0.99, 0.95, min(1, 1.4 * fill))
            rg.add_color_stop_rgba(0.55, 1, 0.92, 0.70, 0.95 * fill)
            rg.add_color_stop_rgba(1, 1, 0.80, 0.40, 0)
            fctx.set_source(rg)
            fctx.paint()
        if t >= T_END:
            age = t - T_END
            a = min(1, age / 0.25)
            s = 92 * (1 + 0.06 * (1 - smooth(age / 0.4)) + 0.05 * age / (DURATION - T_END)) * (1 + 0.02 * pulse)
            draw_text(fctx, "YOUR DREAM.", W / 2 + 12, 930, s, (0.16, 0.10, 0.02, a), s * 0.28, "center",
                      font=N.THIN)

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
        if args.music and sync.offset is not None:
            prev = args.out.replace(".mp4", "_preview_musica.mp4")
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
