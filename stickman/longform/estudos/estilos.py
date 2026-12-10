"""Estudos de estilo dos vídeos longos (@ThePsychArena): frame A, frame B e capa, só por código.

Uso: python3 stickman/longform/estudos/estilos.py <pasta_saida>
"""
import math
import os
import random
import sys

import cairo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from lib import core  # noqa: E402

core.ensure_font()
BOLD, THIN = "Oswald", "Inter Light"
CREAM = (0.93, 0.90, 0.82)
AMBER = (1.0, 0.56, 0.20)


def font(ctx, name, size, italic=False):
    ctx.select_font_face(name, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if name == BOLD else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text(ctx, s, x, y, size, rgb, name=THIN, italic=False, align="left", a=1.0, spacing=0.0):
    font(ctx, name, size, italic)
    w = sum(ctx.text_extents(ch).x_advance for ch in s) + spacing * (len(s) - 1)
    x = x - w / 2 if align == "center" else x
    ctx.set_source_rgba(*rgb, a)
    for ch in s:
        ctx.move_to(x, y)
        ctx.show_text(ch)
        x += ctx.text_extents(ch).x_advance + spacing


def radial(ctx, x, y, r, rgb, a, w, h):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *rgb, a)
    g.add_color_stop_rgba(1, *rgb, 0)
    ctx.set_source(g)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()


def poly(ctx, pts, width, rgb, a=1.0):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(width)
    ctx.set_source_rgba(*rgb, a)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.stroke()


def stick(ctx, j, width, rgb, head_r, glow=None, head_fill=None):
    """j: dicionário com head, neck, hip, e listas l_arm, r_arm, l_leg, r_leg (pontos a partir do tronco)."""
    chains = [[j["neck"], j["hip"]], [j["neck"]] + j["l_arm"], [j["neck"]] + j["r_arm"],
              [j["hip"]] + j["l_leg"], [j["hip"]] + j["r_leg"]]
    if glow:
        for k in range(10, 0, -1):
            for c in chains:
                poly(ctx, c, width + k * 5, glow, 0.035)
            ctx.arc(*j["head"], head_r + k * 2.5, 0, 2 * math.pi)
            ctx.set_source_rgba(*glow, 0.035)
            ctx.fill()
    for c in chains:
        poly(ctx, c, width, rgb)
    ctx.arc(*j["head"], head_r, 0, 2 * math.pi)
    ctx.set_source_rgb(*(head_fill or rgb))
    ctx.fill()


def grain(surf, amount, seed=1):
    surf.flush()
    a = np.ndarray((surf.get_height(), surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    n = np.random.default_rng(seed).normal(0, amount, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3].astype(np.int16) + n, 0, 255).astype(np.uint8)
    surf.mark_dirty()


def vignette(ctx, w, h, strength):
    g = cairo.RadialGradient(w / 2, h / 2, h * 0.35, w / 2, h / 2, w * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, strength)
    ctx.set_source(g)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()


# ---------------------------------------------------------------- estilo A: palco escuro minimalista
def estilo_a(path):
    W, H = 1920, 1080
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(0.075, 0.075, 0.08)
    c.paint()
    radial(c, 960, 560, 700, (0.16, 0.16, 0.17), 1, W, H)
    floor = 770
    poly(c, [(160, floor), (1760, floor)], 2, (0.35, 0.35, 0.37))
    # janela com lua
    c.set_line_width(3)
    c.set_source_rgb(0.32, 0.32, 0.35)
    c.rectangle(1380, 200, 190, 190)
    c.move_to(1475, 200); c.line_to(1475, 390); c.move_to(1380, 295); c.line_to(1570, 295)
    c.stroke()
    radial(c, 1525, 245, 60, (0.9, 0.9, 0.95), 0.25, W, H)
    c.arc(1525, 245, 17, 0, 2 * math.pi); c.set_source_rgb(0.82, 0.82, 0.86); c.fill()
    # cama + mesa de cabeceira com despertador
    c.set_source_rgb(0.16, 0.17, 0.24)
    c.rectangle(560, 690, 420, 55); c.fill()
    poly(c, [(560, 640), (560, floor)], 10, (0.22, 0.22, 0.26))
    poly(c, [(980, 745), (980, floor)], 8, (0.22, 0.22, 0.26))
    c.set_source_rgb(0.13, 0.13, 0.15); c.rectangle(400, 670, 120, 100); c.fill()
    c.set_source_rgb(0.05, 0.05, 0.05); c.rectangle(418, 625, 84, 45); c.fill()
    text(c, "5:00", 460, 660, 34, AMBER, BOLD, align="center")
    radial(c, 460, 648, 90, AMBER, 0.12, W, H)
    # personagem sentada na beira da cama, curvada para o telemóvel
    me = dict(head=(905, 548), neck=(880, 590), hip=(850, 688),
              l_arm=[(915, 645), (935, 600)], r_arm=[(905, 650), (930, 606)],
              l_leg=[(935, 694), (940, floor)], r_leg=[(920, 700), (918, floor)])
    radial(c, 932, 585, 150, (0.45, 0.75, 1.0), 0.22, W, H)  # luz do ecrã
    stick(c, me, 11, CREAM, 30)
    c.set_source_rgb(0.75, 0.9, 1.0); c.rectangle(925, 585, 16, 26); c.fill()
    # a voz interior: sombra com contorno âmbar
    shadow = dict(head=(1108, 470), neck=(1128, 520), hip=(1160, 650),
                  l_arm=[(1075, 565), (1000, 590)], r_arm=[(1160, 590), (1180, 650)],
                  l_leg=[(1140, 705), (1132, floor)], r_leg=[(1182, 705), (1195, floor)])
    stick(c, shadow, 20, (0.02, 0.02, 0.02), 36, glow=AMBER)
    for ex in (1094, 1116):
        c.save(); c.translate(ex, 468); c.scale(1, 0.45)
        c.arc(0, 0, 6, 0, 2 * math.pi); c.restore()
        c.set_source_rgb(*AMBER); c.fill()
    text(c, "just one more day.", 1190, 430, 46, AMBER, THIN, italic=True)
    text(c, "DAY 1", 120, 110, 26, (0.6, 0.6, 0.62), THIN, spacing=6)
    vignette(c, W, H, 0.6)
    grain(s, 4)
    s.write_to_png(path)


# ---------------------------------------------------------------- estilo B: cinematográfico
def estilo_b(path):
    W, H = 1920, 1080
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.05, 0.07, 0.10)
    g.add_color_stop_rgb(1, 0.02, 0.03, 0.04)
    c.set_source(g); c.paint()
    floor = 820
    c.set_source_rgb(0.035, 0.04, 0.05); c.rectangle(0, floor, W, H - floor); c.fill()
    # janela grande com cidade desfocada e chuva
    wx, wy, ww, wh = 260, 230, 560, 470
    c.save(); c.rectangle(wx, wy, ww, wh); c.clip()
    g = cairo.LinearGradient(0, wy, 0, wy + wh)
    g.add_color_stop_rgb(0, 0.07, 0.10, 0.16); g.add_color_stop_rgb(1, 0.16, 0.12, 0.12)
    c.set_source(g); c.paint()
    rnd = random.Random(3)
    for _ in range(70):  # bokeh das luzes da cidade
        x, y = rnd.uniform(wx, wx + ww), rnd.uniform(wy + 180, wy + wh)
        col = rnd.choice([(1, 0.62, 0.3), (1, 0.8, 0.5), (0.5, 0.7, 1.0)])
        r = rnd.uniform(6, 22)
        radial(c, x, y, r, col, rnd.uniform(0.25, 0.6), W, H)
    for _ in range(260):  # chuva no vidro
        x, y = rnd.uniform(wx, wx + ww), rnd.uniform(wy, wy + wh)
        poly(c, [(x, y), (x - 4, y + rnd.uniform(14, 40))], 1.2, (0.75, 0.82, 0.9), 0.18)
    c.restore()
    c.set_line_width(14); c.set_source_rgb(0.015, 0.018, 0.022)
    c.rectangle(wx, wy, ww, wh)
    c.move_to(wx + ww / 2, wy); c.line_to(wx + ww / 2, wy + wh)
    c.move_to(wx, wy + wh / 2); c.line_to(wx + ww, wy + wh / 2)
    c.stroke()
    # feixe de luz quente (volumétrico) da janela para o chão
    c.save()
    c.move_to(wx, wy); c.line_to(wx + ww, wy); c.line_to(1500, floor + 120); c.line_to(620, floor + 120)
    c.close_path()
    g = cairo.LinearGradient(wx, wy, 1100, floor)
    g.add_color_stop_rgba(0, 1, 0.66, 0.38, 0.10); g.add_color_stop_rgba(1, 1, 0.66, 0.38, 0.03)
    c.set_source(g); c.fill(); c.restore()
    radial(c, 1060, floor + 30, 420, (1, 0.62, 0.35), 0.10, W, H)
    # sombra comprida no chão
    c.save(); c.translate(1180, floor + 4); c.scale(1, 0.12)
    c.arc(0, 0, 260, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(0, 0, 0, 0.55); c.fill()
    # personagem sentada no chão, encostada à parede, cabeça nos joelhos
    me = dict(head=(1052, 650), neck=(1040, 690), hip=(1010, floor - 22),
              l_arm=[(1078, 720), (1112, 700)], r_arm=[(1070, 735), (1105, 712)],
              l_leg=[(1100, 690), (1150, floor - 6)], r_leg=[(1090, 705), (1135, floor - 6)])
    stick(c, me, 15, CREAM, 34, glow=(1, 0.66, 0.38))
    # recorte de luz do lado da janela (rim light)
    c.arc(1052, 650, 34, math.pi * 0.85, math.pi * 1.45)
    c.set_line_width(4); c.set_source_rgba(1, 0.75, 0.5, 0.9); c.stroke()
    # primeiro plano desfocado (canto de uma mesa)
    for k in range(14, 0, -1):
        c.set_source_rgba(0.01, 0.01, 0.012, 0.08)
        c.rectangle(1560 - k * 6, 520 - k * 6, 500, 700); c.fill()
    vignette(c, W, H, 0.75)
    grain(s, 7, seed=2)
    # barras de cinema 2.39:1
    bar = (H - W / 2.39) / 2
    c.set_source_rgb(0, 0, 0)
    c.rectangle(0, 0, W, bar); c.rectangle(0, H - bar, W, bar); c.fill()
    text(c, "Nobody saw the fight.", W / 2, H - bar - 70, 40, (0.95, 0.95, 0.95), THIN, align="center")
    text(c, "CHAPTER 2  ·  THE SILENCE", 140, bar + 70, 22, (0.7, 0.7, 0.72), THIN, spacing=5)
    s.write_to_png(path)


# ---------------------------------------------------------------- capa (fórmula tipo Day One)
def capa(path, frase=("NOT", "TODAY.")):
    W, H = 1280, 720
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(0.04, 0.035, 0.03); c.paint()
    radial(c, 930, 260, 560, (1, 0.55, 0.22), 0.45, W, H)   # luz quente dramática
    radial(c, 930, 330, 260, (1, 0.75, 0.45), 0.25, W, H)
    floor = 640
    poly(c, [(560, floor), (1280, floor)], 2, (0.45, 0.32, 0.22))
    # adereço: despertador no chão a brilhar
    c.set_source_rgb(0.06, 0.05, 0.05); c.rectangle(1080, 560, 150, 80); c.fill()
    radial(c, 1155, 600, 140, AMBER, 0.35, W, H)
    text(c, "5:00", 1155, 622, 54, (1, 0.62, 0.25), BOLD, align="center")
    # beira da cama onde está sentado
    c.set_source_rgb(0.10, 0.09, 0.11); c.rectangle(600, 545, 470, 60); c.fill()
    c.set_source_rgb(0.16, 0.12, 0.10); c.rectangle(600, 535, 470, 14); c.fill()
    # personagem de cabeça nas mãos, sentada
    me = dict(head=(900, 330), neck=(895, 395), hip=(880, 545),
              l_arm=[(960, 470), (925, 345)], r_arm=[(830, 470), (870, 345)],
              l_leg=[(990, 560), (1000, floor)], r_leg=[(780, 560), (770, floor)])
    stick(c, me, 22, CREAM, 62, glow=(1, 0.6, 0.3))
    poly(c, [(878, 318), (898, 326)], 6, (0.1, 0.08, 0.06))   # sobrancelhas em tensão
    poly(c, [(922, 326), (942, 318)], 6, (0.1, 0.08, 0.06))
    poly(c, [(890, 375), (910, 368), (930, 375)], 6, (0.1, 0.08, 0.06))
    vignette(c, W, H, 0.7)
    # texto gigante: branco, condensado, contorno escuro, ponto final
    font(c, BOLD, 220)
    y = 300
    for line in frase:
        c.move_to(60, y)
        c.text_path(line)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgb(0, 0, 0); c.set_line_width(26); c.stroke_preserve()
        c.set_source_rgb(1, 1, 1); c.fill()
        y += 240
    grain(s, 4, seed=5)
    s.write_to_png(path)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    estilo_a(os.path.join(out, "estilo_A.png"))
    estilo_b(os.path.join(out, "estilo_B.png"))
    capa(os.path.join(out, "capa_teste.png"))
    print("ok", out)
