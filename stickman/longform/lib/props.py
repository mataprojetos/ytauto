"""Adereços reutilizáveis dos vídeos longos: despertador digital, calendário, edredão, ecrã de telemóvel."""
import math

import cairo

from . import gfx
from .gfx import INK

CLOCK_RED = (1.0, 0.2, 0.13)


def digital_clock(c, x, y, s, hh="4", mm="20", colon=1.0):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    gfx.rrect(c, -110, -55, 220, 110, 22)
    gfx.fill_stroke(c, gfx.lin(c, 0, -55, 0, 55, [(0, (0.16, 0.16, 0.18)), (1, (0.06, 0.06, 0.07))]), 6)
    gfx.rrect(c, -92, -38, 184, 76, 10)
    c.set_source_rgb(0.07, 0.01, 0.01)
    c.fill()
    c.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(66)
    wh, wc, wm = (c.text_extents(t).x_advance for t in (hh, ":", mm))
    x0 = -(wh + wc + wm) / 2
    c.set_source_rgb(*CLOCK_RED)
    c.move_to(x0, 24); c.show_text(hh)
    c.set_source_rgba(*CLOCK_RED, 0.15 + 0.85 * colon)
    c.move_to(x0 + wh, 24); c.show_text(":")
    c.set_source_rgb(*CLOCK_RED)
    c.move_to(x0 + wh + wc, 24); c.show_text(mm)
    c.restore()


def calendar(c, x, y, s, title="MONDAY", crossed=16, circle=None):
    """Calendário de parede; `crossed` = quantos dias riscados (por ordem), `circle` = índice com círculo."""
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    gfx.rrect(c, -120, -150, 240, 290, 10)
    gfx.fill_stroke(c, (0.82, 0.8, 0.76), 6)
    gfx.rrect(c, -120, -150, 240, 56, 10)
    gfx.fill_stroke(c, (0.85, 0.12, 0.1), 6)
    for k in (-60, 0, 60):
        gfx.line(c, [(k, -170), (k, -135)], 8, (0.3, 0.3, 0.32))
    c.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(30)
    e = c.text_extents(title)
    c.set_source_rgb(1, 1, 1)
    c.move_to(-e.x_advance / 2, -110)
    c.show_text(title)
    n = 0
    for r in range(4):
        for k in range(5):
            cx, cy = -96 + k * 48, -60 + r * 50
            gfx.rrect(c, cx - 18, cy - 18, 36, 36, 4)
            c.set_source_rgba(0, 0, 0, 0.12)
            c.fill()
            if n < crossed:
                for d in (1, -1):
                    gfx.line(c, [(cx - 13, cy - 13 * d), (cx + 13, cy + 13 * d)], 7, (0.92, 0.1, 0.08))
            if circle == n:
                c.arc(cx, cy, 21, 0, 2 * math.pi)
                c.set_line_width(5)
                c.set_source_rgb(0.1, 0.55, 0.25)
                c.stroke()
            n += 1
    c.restore()


def blanket(c, pts, base=(0.17, 0.2, 0.33), folds=()):
    gfx.smooth(c, pts)
    gfx.fill_stroke(c, gfx.lin(c, 0, min(p[1] for p in pts), 0, max(p[1] for p in pts),
                               [(0, tuple(min(1, v * 1.35) for v in base)), (1, tuple(v * 0.55 for v in base))]), 6)
    for f in folds:
        gfx.line(c, f, 5, (*INK, 0.55))
        gfx.line(c, [(x + 4, y + 5) for x, y in f], 4, (1, 1, 1, 0.06))


FEED = [(0.95, 0.35, 0.45), (0.35, 0.6, 1.0), (1.0, 0.75, 0.3), (0.55, 0.4, 0.95), (0.3, 0.85, 0.65), (1.0, 0.5, 0.25)]


def feed_color(scroll):
    """Cor média do ecrã para um dado scroll (para pintar a luz na cara)."""
    i = int(scroll) % len(FEED)
    j = (i + 1) % len(FEED)
    f = scroll - int(scroll)
    a, b = FEED[i], FEED[j]
    mix = [a[k] * (1 - f) + b[k] * f for k in range(3)]
    return tuple(0.55 * v + 0.45 * w for v, w in zip(mix, (0.6, 0.78, 1.0)))


def phone(c, x, y, w, h, ang=0.0, on=1.0, scroll=0.0, reflection=None):
    """Telemóvel com feed a deslizar (`scroll` em cartões). on=0 → ecrã preto (vidro com reflexo).
    reflection: função(ctx) que desenha o reflexo dentro do ecrã (em coordenadas do ecrã, centro 0,0)."""
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    gfx.rrect(c, -w / 2, -h / 2, w, h, w * 0.16)
    gfx.fill_stroke(c, (0.08, 0.08, 0.1), max(3, w * 0.06))
    sx, sy, sw, sh = -w / 2 + w * 0.08, -h / 2 + w * 0.08, w * 0.84, h - w * 0.16
    gfx.rrect(c, sx, sy, sw, sh, w * 0.1)
    c.save()
    c.clip()
    c.set_source_rgb(0.015, 0.015, 0.02)
    c.paint()
    if reflection:
        reflection(c)
    if on > 0:
        c.push_group()
        c.set_source_rgb(0.08, 0.09, 0.12)
        c.paint()
        card = sh * 0.42
        off = (scroll % 1) * (card + sh * 0.04)
        for k in range(-1, 4):
            idx = int(scroll) + k
            col = FEED[idx % len(FEED)]
            cy = sy + sh * 0.04 + k * (card + sh * 0.04) - off
            gfx.rrect(c, sx + sw * 0.06, cy, sw * 0.88, card, sw * 0.06)
            c.set_source(gfx.lin(c, 0, cy, 0, cy + card, [(0, col), (1, tuple(v * 0.6 for v in col))]))
            c.fill()
            for li in range(2):
                gfx.rrect(c, sx + sw * 0.08, cy + card + sh * 0.005 + li * sh * 0.012, sw * (0.7 - li * 0.25), sh * 0.008, 2)
                c.set_source_rgba(1, 1, 1, 0.5)
                c.fill()
        c.pop_group_to_source()
        c.paint_with_alpha(on)
    # brilho do vidro
    c.set_source(gfx.lin(c, sx, sy, sx + sw, sy + sh, [(0, (1, 1, 1, 0.10)), (0.35, (1, 1, 1, 0.0)), (1, (1, 1, 1, 0.03))]))
    c.paint()
    c.restore()
    c.restore()


def bedroom_top(c, W=1920, H=1080, stand=True):
    """Quarto visto de cima: chão de madeira, cama com estrutura e cabeceira (colchão até x≈1470) e
    mesa de cabeceira no chão à direita (x 1590–1880), cada um com a sua sombra. Devolve a área do colchão."""
    # chão de tábuas
    c.set_source(gfx.lin(c, 0, 0, W, H, [(0, (0.36, 0.25, 0.17)), (1, (0.26, 0.17, 0.11))]))
    c.paint()
    for k in range(0, W + 120, 120):
        gfx.line(c, [(k, 0), (k, H)], 3, (0, 0, 0, 0.3))
        for j in range(4):
            y = (j * 330 + (k // 120) * 140) % (H + 200) - 100
            gfx.line(c, [(k, y), (k + 120, y)], 2.5, (0, 0, 0, 0.22))
    # sombras (cama e mesa) desfocadas no chão
    sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(sh)
    g.rectangle(-60, -20, 1600, H + 60); g.set_source_rgba(0, 0, 0, 0.6); g.fill()
    if stand:
        gfx.rrect(g, 1605, 250, 300, 540, 16); g.set_source_rgba(0, 0, 0, 0.6); g.fill()
    gfx.composite(c, gfx.blur_layer(sh, 18))
    # estrutura da cama em madeira + cabeceira
    c.rectangle(-60, -20, 1560, H + 60)
    gfx.fill_stroke(c, gfx.lin(c, 1440, 0, 1520, 0, [(0, (0.3, 0.2, 0.14)), (1, (0.2, 0.13, 0.09))]), 6)
    c.rectangle(-60, -20, 1560, 90)
    gfx.fill_stroke(c, gfx.lin(c, 0, -20, 0, 70, [(0, (0.34, 0.23, 0.16)), (1, (0.22, 0.15, 0.1))]), 6)
    # colchão com lençol (borda arredondada e lado em sombra)
    gfx.rrect(c, -40, 70, 1510, H + 40, 26)
    gfx.fill_stroke(c, gfx.lin(c, 1380, 0, 1470, 0, [(0, (0.52, 0.54, 0.62)), (1, (0.4, 0.42, 0.5))]), 5)
    gfx.line(c, [(1452, 90), (1452, H + 10)], 3, (1, 1, 1, 0.08))
    if stand:
        gfx.rrect(c, 1590, 230, 290, 530, 14)
        gfx.fill_stroke(c, gfx.lin(c, 1590, 0, 1880, 0, [(0, (0.42, 0.29, 0.2)), (1, (0.3, 0.2, 0.14))]), 6)
        gfx.rrect(c, 1604, 244, 262, 502, 10)
        c.set_line_width(3); c.set_source_rgba(1, 1, 1, 0.08); c.stroke()
    return (-40, 70, 1470, H)
