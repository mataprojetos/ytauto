"""LF001 · cena 2 "I. SUNDAY NIGHT" (30 s): escreve a lista, cola-a na parede, põe o despertador, deita-se a sorrir.

Planos: A secretária (0–8) · B folha vista de cima, a lista a ser escrita (8–16,5) · C a lista colada na parede
(16,5–21,5, "This time is different.") · D despertador 6:00 no telemóvel (21,5–25,5) · E deitado, candeeiro apaga (25,5–30).
Uso: python3 ep001_stop/cena2.py <pasta>
"""
import math
import os
import random
import subprocess
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from lib import thoughts  # noqa: E402
import pensamentos  # noqa: E402
from lib import gfx, hero, props  # noqa: E402
from lib.gfx import INK  # noqa: E402
from lib.render import W, H, FPS, ease, ease_out, keys, fade_alpha, blinks, render, still  # noqa: E402

gfx.ensure_fonts()
OFF = 4.2  # o plano A passou de 8 s para 3,8 s (pedido do dono)
DUR = 30.0 - OFF
LAMP = (1.0, 0.72, 0.42)
HAND_FONT, MARKER = "Caveat SemiBold", "Permanent Marker"
TITLE_T = (8.3 - OFF, 9.3 - OFF)
LINES = [(s_, t_ - OFF) for s_, t_ in (("GYM  6 AM", 9.5), ("READ 10 PAGES", 11.1), ("NO PHONE IN BED", 12.7), ("SLEEP AT 11", 14.3))]
LINE_DUR = 1.4
T_B, T_C, T_D, T_E = 8.0 - OFF, 16.5 - OFF, 21.5 - OFF, 25.5 - OFF
T_SLAP, T_TAPE1, T_TAPE2 = 16.9 - OFF, 17.45 - OFF, 17.75 - OFF
T_TOGGLE = 22.6 - OFF
T_LAMP_OFF = 28.2 - OFF
T_THINK = 0.9  # nuvem de pensamento
WRITE_TIMES = [TITLE_T] + [(t0, t0 + LINE_DUR) for _, t0 in LINES]


def write_progress(t):
    """Progresso (0..1) do título e de cada linha da lista no instante t."""
    out = [ease_out((t - TITLE_T[0]) / (TITLE_T[1] - TITLE_T[0]))]
    out += [min(1, max(0, (t - t0) / LINE_DUR)) for _, t0 in LINES]
    return out


# ------------------------------------------------------------------------ a folha da lista (reutilizável)
def paper(c, prog, pen=None):
    """Folha A5 em coordenadas locais (0..600 x 0..820). prog = progresso do título + linhas; devolve o ponto da caneta."""
    gfx.rrect(c, 0, 0, 600, 820, 6)
    gfx.fill_stroke(c, gfx.lin(c, 0, 0, 600, 820, [(0, (0.98, 0.97, 0.93)), (1, (0.9, 0.88, 0.82))]), 4)
    for k in range(13):
        gfx.line(c, [(30, 150 + k * 52), (570, 150 + k * 52)], 2, (0.45, 0.6, 0.85, 0.45))
    gfx.line(c, [(90, 20), (90, 800)], 2.5, (0.85, 0.3, 0.3, 0.6))
    for k in range(6):  # furos do bloco
        c.arc(40 + k * 104, 18, 6, 0, 2 * math.pi)
        c.set_source_rgba(0.2, 0.18, 0.16, 0.5)
        c.fill()
    tip = None
    items = [("MONDAY.", MARKER, 74, 120, 110)] + [(s, HAND_FONT, 54, 175, 245 + i * 104) for i, (s, _) in enumerate(LINES)]
    for (txt, font, size, x, y), p in zip(items, prog):
        if p <= 0:
            continue
        if font == HAND_FONT:  # caixa de verificação desenhada à mão
            gfx.rrect(c, 118, y - 40, 38, 38, 4)
            c.set_line_width(4); c.set_source_rgba(0.12, 0.13, 0.22, min(1, p * 4)); c.stroke()
        c.select_font_face(font)
        c.set_font_size(size)
        w = c.text_extents(txt).x_advance
        c.save()
        c.rectangle(x - 10, y - size, (w + 20) * p, size * 1.5)
        c.clip()
        c.move_to(x, y)
        c.set_source_rgb(0.12, 0.13, 0.22)
        c.show_text(txt)
        if font == MARKER:
            gfx.line(c, [(x, y + 18), (x + w, y + 14)], 6, (0.85, 0.15, 0.12))
        c.restore()
        if 0 < p < 1:
            tip = (x + w * p, y - size * 0.25 + 10 * math.sin(p * 60))
    return tip


def draw_paper_on(c, x, y, s, ang, prog):
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.scale(s, s)
    c.translate(-300, -410)
    tip = paper(c, prog)
    m = c.get_matrix()
    c.restore()
    return m.transform_point(*tip) if tip else None


# ------------------------------------------------------------------------ fundos
def night_wall(c, warm=1.0, x0=0, w=W):
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.06, 0.07, 0.1)), (1, (0.1, 0.1, 0.13))]))
    c.rectangle(x0, 0, w, H)
    c.fill()
    for x in range(x0, x0 + w, 46):
        c.rectangle(x, 0, 18, H)
        c.set_source_rgba(1, 1, 1, 0.016)
        c.fill()


def light_layer(spots, sigma=24):
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(L)
    for (x, y, r, col, a) in spots:
        gfx.glow_spot(g, x, y, r, col, a)
    return gfx.blur_layer(L, sigma)


def thought_cloud(c, u):
    """Nuvem de pensamento com o plano de segunda-feira (haltere, livro, despertador 6:00). u = tempo desde o início."""
    if u <= 0:
        return
    for k, (x, y, r) in enumerate(((1150, 360, 14), (1200, 318, 22))):
        if u > k * 0.15:
            sc = ease_out((u - k * 0.15) / 0.2)
            c.arc(x, y, r * sc, 0, 2 * math.pi)
            gfx.fill_stroke(c, (0.97, 0.96, 0.93), 5)
    sc = ease_out((u - 0.3) / 0.35) * (1 + 0.12 * math.sin(min(1, max(0, (u - 0.3) / 0.35)) * math.pi))
    if sc <= 0:
        return
    c.save()
    c.translate(1440, 225)
    c.scale(sc, sc)
    bumps = [(-170, 10, 70), (-110, -55, 80), (-15, -80, 90), (90, -60, 85), (170, 0, 70), (110, 60, 75), (0, 75, 80), (-110, 60, 75)]
    for x, y, r in bumps:
        c.arc(x, y, r + 5, 0, 2 * math.pi)
        c.set_source_rgb(*INK); c.fill()
    for x, y, r in bumps:
        c.arc(x, y, r, 0, 2 * math.pi)
        c.set_source_rgb(0.97, 0.96, 0.93); c.fill()
    ic = ease((u - 0.55) / 0.3)
    if ic > 0:
        c.push_group()
        # haltere (barra + 2 discos de cada lado)
        gfx.line(c, [(-205, 0), (-95, 0)], 9, (0.3, 0.3, 0.34))
        for x, hh in ((-196, 44), (-182, 60), (-118, 60), (-104, 44)):
            gfx.rrect(c, x - 7, -hh / 2, 14, hh, 4); gfx.fill_stroke(c, (0.22, 0.22, 0.26), 3.5)
        # livro aberto: capa, páginas brancas com linhas, lombada
        gfx.smooth(c, [(-62, -34), (0, -26), (62, -34), (66, 40), (0, 46), (-66, 40)])
        gfx.fill_stroke(c, (0.8, 0.25, 0.2), 4)
        for sx in (-1, 1):
            c.move_to(0, -22); c.curve_to(sx * 20, -32, sx * 44, -32, sx * 56, -28)
            c.line_to(sx * 58, 34); c.curve_to(sx * 44, 28, sx * 20, 28, 0, 38); c.close_path()
            gfx.fill_stroke(c, (0.98, 0.97, 0.92), 3.5)
            for k in range(4):
                gfx.line(c, [(sx * 10, -12 + k * 11), (sx * 46, -16 + k * 11)], 2.5, (0.45, 0.45, 0.5))
        gfx.line(c, [(0, -22), (0, 38)], 3.5, INK)
        # despertador clássico: 2 campainhas, martelo, pés, mostrador branco com 6:00
        cx = 135
        for sx in (-1, 1):
            c.save(); c.translate(cx + sx * 26, -36); c.rotate(sx * 0.5)
            c.arc(0, 0, 15, math.pi, 2 * math.pi); c.close_path(); gfx.fill_stroke(c, (0.85, 0.2, 0.18), 3.5)
            c.restore()
            gfx.line(c, [(cx + sx * 22, 34), (cx + sx * 32, 48)], 6, INK)
        gfx.line(c, [(cx, -42), (cx, -30)], 4, INK)
        c.arc(cx, 2, 40, 0, 2 * math.pi); gfx.fill_stroke(c, (0.85, 0.2, 0.18), 4)
        c.arc(cx, 2, 31, 0, 2 * math.pi); gfx.fill_stroke(c, (0.98, 0.97, 0.94), 3)
        c.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(24)
        e = c.text_extents("6:00"); c.move_to(cx - e.x_advance / 2, 11); c.set_source_rgb(*INK); c.show_text("6:00")
        c.pop_group_to_source()
        c.paint_with_alpha(ic)
    c.restore()


# ------------------------------------------------------------------------ plano A: à secretária
def shot_a(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.08 * ease(t / T_B)
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2 - 20 * ease(t / T_B))
    night_wall(c)
    # janela escura com cidade (esquerda) e quadro de cortiça (direita)
    c.rectangle(170, 170, 330, 380)
    c.set_source(gfx.lin(c, 0, 170, 0, 550, [(0, (0.05, 0.08, 0.16)), (1, (0.1, 0.1, 0.2))]))
    c.fill()
    rnd = random.Random(5)
    for _ in range(36):
        c.rectangle(rnd.uniform(180, 490), rnd.uniform(380, 540), 6, 9)
        c.set_source_rgba(1, 0.8, 0.5, rnd.uniform(0.3, 0.8)); c.fill()
    c.rectangle(170, 170, 330, 380); c.set_line_width(14); c.set_source_rgb(0.04, 0.04, 0.05); c.stroke()
    gfx.line(c, [(335, 170), (335, 550)], 10, (0.04, 0.04, 0.05))
    gfx.rrect(c, 1420, 220, 330, 230, 8)
    gfx.fill_stroke(c, (0.5, 0.36, 0.24), 6)
    for (nx, ny, col) in ((1490, 290, (1, 0.85, 0.35)), (1600, 280, (0.6, 0.9, 0.6)), (1680, 360, (1, 0.6, 0.6)), (1520, 390, (0.6, 0.8, 1))):
        c.save(); c.translate(nx, ny); c.rotate(rnd.uniform(-0.15, 0.15)); c.rectangle(-40, -32, 80, 64)
        gfx.fill_stroke(c, col, 3); c.restore()
    # personagem atrás da secretária
    breathe = math.sin(2 * math.pi * t / 4.0)
    tap = max(0.0, math.sin(t * 7)) * 6  # caneta a bater no queixo
    hx, hy = 878, 700 - tap
    c.save(); c.translate(960, 650); c.scale(1.6, 1.6 * (1 + 0.008 * breathe)); hero.hoodie_torso(c, w=300, h=280, hunch=0.5); c.restore()
    hero.sleeve(c, [(800, 720), (760, 860), (hx - 10, hy + 40)], 66)
    hero.sleeve(c, [(1120, 720), (1160, 860), (1080, 930)], 66)
    # secretária
    c.rectangle(0, 860, W, H - 860)
    c.set_source(gfx.lin(c, 0, 860, 0, H, [(0, (0.42, 0.28, 0.18)), (1, (0.22, 0.14, 0.09))]))
    c.fill()
    gfx.line(c, [(0, 862), (W, 862)], 6, INK)
    for y in (920, 1000):
        gfx.line(c, [(0, y), (W, y + 6)], 2, (0, 0, 0, 0.18))
    # folha em branco na secretária (em perspetiva)
    c.save(); c.translate(960, 950); c.scale(1, 0.42); c.rotate(-0.05)
    gfx.rrect(c, -170, -170, 340, 340, 6); gfx.fill_stroke(c, (0.97, 0.96, 0.92), 4)
    for k in range(5):
        gfx.line(c, [(-140, -120 + k * 55), (140, -120 + k * 55)], 2, (0.45, 0.6, 0.85, 0.5))
    c.restore()
    hero.sleeve(c, [(1175, 866), (1100, 925)], 66)  # antebraço pousado na secretária (por cima do tampo)
    hero.hand(c, 1080, 935, -0.9, 1.5)
    # candeeiro de secretária
    gfx.rrect(c, 330, 840, 170, 34, 12); gfx.fill_stroke(c, (0.18, 0.18, 0.2), 5)
    gfx.line(c, [(415, 845), (470, 650), (610, 600)], 14, INK); gfx.line(c, [(415, 845), (470, 650), (610, 600)], 8, (0.3, 0.3, 0.33))
    c.save(); c.translate(640, 615); c.rotate(0.5)
    gfx.smooth(c, [(-70, -30), (60, -40), (90, 40), (-90, 40)]); gfx.fill_stroke(c, (0.3, 0.3, 0.33), 5)
    c.restore()
    # cabeça (determinado, um pouco de sorriso)
    c.save(); c.translate(960, 470 - 3 * breathe); c.scale(1.75, 1.75)
    hero.head(c, dict(eye_open=0.9 * blinks(t, [0.55, 2.9]) + 0.03, brow="neutral",
                      mouth="smile" if t > T_THINK + 0.6 else "flat", bags=0.5, look=(0.55, -0.85)),
              light_dir=(-0.7, 0.3), glow=(LAMP, (-130, 120), 260, 0.18))
    c.restore()
    # mão com a caneta encostada ao queixo
    gfx.line(c, [(hx + 4, hy - 10), (hx + 40, hy - 84)], 10, INK)
    gfx.line(c, [(hx + 4, hy - 10), (hx + 40, hy - 84)], 6, (0.15, 0.25, 0.6))
    hero.hand(c, hx, hy, 0.35, 1.5, fist=True)
    thought_cloud(c, t - T_THINK)
    gfx.composite(c, light_layer([(680, 760, 620, LAMP, 0.45), (960, 940, 420, LAMP, 0.35)]), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.82, 14, 0.4)
    gfx.grade(s, grain=5, vignette=0.6, seed=int(t * FPS))
    a = fade_alpha(t, 0.3, 3.3, 0.3)
    gfx.label(c, "I.  SUNDAY NIGHT", 120, 110, 32, (0.92, 0.9, 0.86, 0.9 * a), spacing=6)
    gfx.label(c, "9:47 PM", 120, 154, 24, (0.92, 0.9, 0.86, 0.55 * a), spacing=5)
    return s


# ------------------------------------------------------------------------ plano B: a lista vista de cima
def shot_b(t):
    s, c = gfx.surface(W, H)
    u = (t - T_B) / (T_C - T_B)
    z = 1.04 + 0.06 * u
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    c.set_source(gfx.lin(c, 0, 0, W, H, [(0, (0.45, 0.3, 0.19)), (1, (0.25, 0.16, 0.1))]))
    c.paint()
    for k in range(9):  # tábuas da secretária
        gfx.line(c, [(0, k * 140 + 20), (W, k * 140 + 40)], 3, (0, 0, 0, 0.22))
        for j in range(5):
            gfx.line(c, [(j * 430 + k * 37, k * 140 + 70), (j * 430 + 200 + k * 37, k * 140 + 75)], 2, (0, 0, 0, 0.07))
    # caneca e telemóvel virado ao contrário (adereços)
    c.arc(1600, 260, 95, 0, 2 * math.pi); gfx.fill_stroke(c, (0.88, 0.86, 0.82), 6)
    c.arc(1600, 260, 70, 0, 2 * math.pi); c.set_source_rgb(0.25, 0.14, 0.08); c.fill()
    gfx.rrect(c, 1450, 620, 170, 320, 26); gfx.fill_stroke(c, (0.1, 0.1, 0.12), 6)
    prog = write_progress(t)
    tip = draw_paper_on(c, 860, 545, 1.18, -0.04, prog)
    # mão + caneta a seguir a ponta
    if tip is None:
        last = max([k for k, p in enumerate(prog) if p >= 1] + [0])
        lines_y = [110, 245, 349, 453, 557]
        tip = (860 + 200, 545 - 410 * 1.18 + lines_y[min(last, 4)] * 1.18 + 70)
    px, py = tip
    sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(sh)
    g.translate(30, 40)
    gfx.line(g, [(px, py), (px + 150, py + 260)], 26, (0, 0, 0, 0.5))
    g.arc(px + 190, py + 320, 90, 0, 2 * math.pi); g.set_source_rgba(0, 0, 0, 0.5); g.fill()
    gfx.composite(c, gfx.blur_layer(sh, 16))
    hero.sleeve(c, [(px + 460, py + 820), (px + 270, py + 420), (px + 130, py + 230)], 150)
    gfx.line(c, [(px, py), (px + 160, py + 270)], 22, INK)
    gfx.line(c, [(px + 2, py + 4), (px + 158, py + 266)], 14, (0.15, 0.25, 0.6))
    gfx.line(c, [(px, py), (px + 22, py + 36)], 10, (0.85, 0.85, 0.85))
    hero.hand(c, px + 95, py + 175, -0.55, 3.0, fist=True)
    # luz quente do candeeiro (canto superior esquerdo)
    gfx.composite(c, light_layer([(300, 120, 1400, LAMP, 0.35)], 30), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.86, 12, 0.3)
    gfx.grade(s, grain=5, vignette=0.55, seed=int(t * FPS))
    return s


# ------------------------------------------------------------------------ plano C: a lista colada na parede
def shot_c(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.05 * ease((t - T_C) / (T_D - T_C))
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    night_wall(c)
    props.calendar(c, 520, 470, 1.25, crossed=16)
    # a folha bate na parede (pop) e fica
    k = ease_out((t - T_SLAP) / 0.18)
    if t >= T_SLAP - 0.25:
        sc = 0.62 * (1.25 - 0.25 * k) if t >= T_SLAP else 0.62 * 1.3
        off = 0 if t >= T_SLAP else (T_SLAP - t) * 900
        draw_paper_on(c, 1180, 520 + off, sc, 0.035, [1] * 5)
        if t >= T_SLAP:
            for (tx, ty, tt, ang) in ((1010, 270, T_TAPE1, -0.6), (1355, 285, T_TAPE2, 0.5)):
                if t >= tt:
                    c.save(); c.translate(tx, ty); c.rotate(ang)
                    c.rectangle(-60, -18, 120, 36); c.set_source_rgba(0.95, 0.93, 0.8, 0.55); c.fill()
                    c.restore()
    # mão a pressionar a folha
    hp = fade_alpha(t, T_SLAP - 0.35, T_SLAP + 0.45, 0.2)
    if hp > 0:
        yy = 560 + (1 - hp) * 500
        hero.sleeve(c, [(1300, yy + 600), (1240, yy + 260), (1200, yy + 90)], 110)
        hero.hand(c, 1200, yy, 0.1, 2.6)
    gfx.composite(c, light_layer([(260, 900, 1200, LAMP, 0.32)], 30), cairo.OPERATOR_ADD)
    shake = 6 * math.exp(-(t - T_SLAP) * 18) * math.sin((t - T_SLAP) * 90) if t > T_SLAP else 0
    c.identity_matrix()
    if shake:
        tmp, tc = gfx.surface(W, H); tc.set_source_surface(s, shake, 0); tc.paint(); s, c = tmp, tc
    gfx.bloom(s, 0.86, 12, 0.3)
    gfx.grade(s, grain=5, vignette=0.6, seed=int(t * FPS))
    a = fade_alpha(t, 18.2 - OFF, T_D + 1, 0.5)
    if a > 0:
        gfx.label(c, "This time is different.", W / 2, 980, 60, (1, 1, 1, a), align="center")
    return s


# ------------------------------------------------------------------------ plano D: despertador 6:00
def alarm_ui(c, t, x, y, w, h):
    gfx.rrect(c, x, y, w, h, 24)
    c.set_source(gfx.lin(c, 0, y, 0, y + h, [(0, (0.08, 0.08, 0.11)), (1, (0.03, 0.03, 0.05))]))
    c.fill()
    c.select_font_face("Inter Light"); c.set_font_size(30)
    c.set_source_rgba(1, 1, 1, 0.6); c.move_to(x + 40, y + 70); c.show_text("Alarm")
    on = ease((t - T_TOGGLE) / 0.2)
    for k, (hh, sub, active) in enumerate((("6:00", "AM · Monday", True), ("6:15", "AM · Monday", False), ("6:30", "AM · Monday", False))):
        yy = y + 150 + k * 175
        a = 1.0 if active else 0.35
        c.select_font_face("Inter Light"); c.set_font_size(96 if active else 72)
        c.set_source_rgba(1, 1, 1, a * (0.55 + 0.45 * on if active else 1)); c.move_to(x + 40, yy + 90); c.show_text(hh)
        c.set_font_size(28); c.set_source_rgba(1, 1, 1, 0.5 * a); c.move_to(x + 44, yy + 130); c.show_text(sub)
        tx, ty = x + w - 150, yy + 55
        val = on if active else 0
        gfx.rrect(c, tx, ty, 110, 60, 30)
        col = tuple(0.25 + (v - 0.25) * val for v in (0.2, 0.85, 0.4)) if active else (0.25, 0.25, 0.28)
        c.set_source_rgb(*col); c.fill()
        c.arc(tx + 30 + 50 * val, ty + 30, 25, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
    ta = fade_alpha(t, T_TOGGLE + 0.35, T_E + 1, 0.3)
    if ta > 0:
        gfx.rrect(c, x + 25, y + h - 250, w - 50, 90, 20)
        c.set_source_rgba(0.2, 0.2, 0.24, 0.95 * ta); c.fill()
        c.select_font_face("Inter Light"); c.set_font_size(25); c.set_source_rgba(1, 1, 1, ta)
        c.move_to(x + 48, y + h - 195); c.show_text("Alarm in 8 hours 13 minutes")


def shot_d(t):
    s, c = gfx.surface(W, H)
    c.set_source(gfx.rad(c, 400, 300, 1500, [(0, (0.3, 0.2, 0.12)), (1, (0.04, 0.035, 0.04))]))
    c.paint()
    props.blanket(c, [(-100, 1200), (-60, 820), (600, 760), (1300, 830), (2050, 760), (2050, 1200)], base=(0.18, 0.2, 0.32))
    gfx.composite(c, gfx.blur_layer(s, 8))
    y = 560 + 8 * math.sin(t * 1.4)
    hero.sleeve(c, [(1500, 1300), (1300, 1120), (1150, 1010)], 170)
    c.save(); c.translate(960, y); c.rotate(0.03)
    gfx.rrect(c, -230, -430, 460, 860, 70); gfx.fill_stroke(c, (0.08, 0.08, 0.1), 8)
    alarm_ui(c, t, -205, -400, 410, 800)
    c.restore()
    hero.hand(c, 1170, y + 390, -1.4, 3.1)
    # polegar a tocar no interruptor
    tap = fade_alpha(t, T_TOGGLE - 0.4, T_TOGGLE + 0.15, 0.2)
    if tap > 0:
        hero.sleeve(c, [(1700, 1300), (1500, 900), (1190, 470 + (1 - tap) * 200)], 120)
        hero.hand(c, 1150, 420 + (1 - tap) * 200, -1.9, 2.6, fist=True)
    gfx.composite(c, light_layer([(960, y, 520, (0.75, 0.8, 1.0), 0.25), (300, 200, 900, LAMP, 0.25)], 26), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.85, 14, 0.35)
    gfx.grade(s, grain=5, vignette=0.6, seed=int(t * FPS))
    return s


# ------------------------------------------------------------------------ plano E: deitado, candeeiro apaga
def shot_e(t):
    s, c = gfx.surface(W, H)
    u = ease((t - T_E) / (DUR - T_E))
    z = 1.0 + 0.08 * u
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    props.bedroom_top(c)  # chão, cama com estrutura e mesa de cabeceira
    gfx.rrect(c, 520, 120, 880, 420, 90)
    gfx.fill_stroke(c, gfx.rad(c, 960, 300, 600, [(0, (0.97, 0.97, 1)), (1, (0.7, 0.72, 0.8))]), 6)
    gfx.line(c, [(640, 330), (800, 360)], 5, (0, 0, 0, 0.15)); gfx.line(c, [(1150, 300), (1280, 330)], 5, (0, 0, 0, 0.15))
    breathe = math.sin(2 * math.pi * t / 4.6)
    closing = ease((t - (26.9 - OFF)) / 0.6)
    hero.lying_body_top(c)
    c.save(); c.translate(960, 400); c.rotate(0.06); c.scale(1.55, 1.55)
    hero.head(c, dict(eye_open=max(0.05, 0.75 * (1 - closing)), brow="neutral", mouth="smile", bags=0.4, look=(0, 0)),
              light_dir=(-0.6, -0.3), glow=(LAMP, (-160, 0), 260, 0.2 * (1 - ease((t - T_LAMP_OFF) / 0.1))))
    c.restore()
    props.blanket(c, [(-80, 1200), (-80, 600), (500, 560), (960, 600 + 6 * breathe), (1420, 560), (1470, 600), (1470, 1200)],
                  base=(0.2, 0.24, 0.42), folds=[[(600, 700), (760, 660), (900, 720)], [(1100, 760), (1280, 700), (1400, 760)],
                                                 [(300, 900), (500, 860)], [(1500, 950), (1700, 900)]])
    lamp_on = 1 - ease((t - T_LAMP_OFF) / 0.08)
    gfx.composite(c, light_layer([(200, 260, 1100, LAMP, 0.4 * lamp_on)], 30), cairo.OPERATOR_ADD)
    c.identity_matrix()
    if lamp_on < 1:  # quarto às escuras, só luar frio
        c.set_source_rgba(0.02, 0.03, 0.08, 0.72 * (1 - lamp_on)); c.paint()
        L = light_layer([(1500, 200, 900, (0.5, 0.65, 1.0), 0.18 * (1 - lamp_on))], 30)
        gfx.composite(c, L, cairo.OPERATOR_ADD)
    gfx.bloom(s, 0.85, 14, 0.35)
    gfx.grade(s, grain=5, vignette=0.65, seed=int(t * FPS))
    return s


def _frame(t):
    if t < T_B:
        return shot_a(t)
    if t < T_C:
        return shot_b(t)
    if t < T_D:
        return shot_c(t)
    if t < T_E:
        return shot_d(t)
    return shot_e(t)



def frame(t):
    """Frame da cena + texto da cabeça (pensamentos e voz interior)."""
    return thoughts.draw(_frame(t), t, pensamentos.CENA2)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        print(still(frame, [0.5, 2.0, 3.6, 8.0, 15.3, 19.3, 22.8, 24.8], os.path.join(out, "cena2_stills.jpg")))
        sys.exit()
    wav = os.path.join(out, "cena2.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "cena2_som.py"), wav], check=True)
    print(render(frame, DUR, os.path.join(out, "cena2.mp4"), wav, fade=(0.0, 0.5)))
