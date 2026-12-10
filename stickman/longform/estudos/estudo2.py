"""Estudo 2 (pedido do dono, 10/12/2026: mais detalhe, personagem nova e capa ao nível do Day One).

Gera: capa_v2.jpg (1280x720) e quarto_v2.jpg (1920x1080). Uso: python3 estudos/estudo2.py <pasta>
"""
import math
import os
import random
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib import gfx, hero  # noqa: E402
from lib.gfx import INK  # noqa: E402

gfx.ensure_fonts()
W, H = 1920, 1080
CLOCK_RED = (1.0, 0.18, 0.12)
SCREEN = (0.45, 0.72, 1.0)


def digital_clock(c, x, y, s, txt="3:07"):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    gfx.rrect(c, -110, -55, 220, 110, 22)
    gfx.fill_stroke(c, gfx.lin(c, 0, -55, 0, 55, [(0, (0.16, 0.16, 0.18)), (1, (0.06, 0.06, 0.07))]), 6)
    gfx.rrect(c, -92, -38, 184, 76, 10)
    c.set_source_rgb(0.05, 0.01, 0.01)
    c.fill()
    c.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(66)
    e = c.text_extents(txt)
    c.move_to(-e.x_advance / 2, 24)
    c.set_source_rgb(*CLOCK_RED)
    c.show_text(txt)
    c.restore()


def calendar(c, x, y, s):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    gfx.rrect(c, -120, -150, 240, 290, 10)
    gfx.fill_stroke(c, (0.82, 0.8, 0.76), 6)
    gfx.rrect(c, -120, -150, 240, 56, 10)
    gfx.fill_stroke(c, (0.75, 0.2, 0.18), 6)
    for k in (-60, 0, 60):
        gfx.line(c, [(k, -170), (k, -135)], 8, (0.3, 0.3, 0.32))
    c.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(30)
    c.set_source_rgb(1, 1, 1)
    c.move_to(-48, -110)
    c.show_text("MONDAY")
    for r in range(4):
        for k in range(5):
            cx, cy = -96 + k * 48, -60 + r * 50
            gfx.rrect(c, cx - 18, cy - 18, 36, 36, 4)
            c.set_source_rgba(0, 0, 0, 0.12)
            c.fill()
            if k == 0 or (r < 3 and k < 3):  # todas as segundas riscadas
                gfx.line(c, [(cx - 13, cy - 13), (cx + 13, cy + 13)], 6, (0.8, 0.12, 0.1))
                gfx.line(c, [(cx + 13, cy - 13), (cx - 13, cy + 13)], 6, (0.8, 0.12, 0.1))
    c.restore()


def blanket(c, pts, base=(0.17, 0.2, 0.33), folds=()):
    gfx.smooth(c, pts)
    gfx.fill_stroke(c, gfx.lin(c, 0, min(p[1] for p in pts), 0, max(p[1] for p in pts),
                               [(0, tuple(min(1, v * 1.35) for v in base)), (1, tuple(v * 0.55 for v in base))]), 6)
    for f in folds:
        gfx.line(c, f, 5, (*INK, 0.55))
        gfx.line(c, [(x + 4, y + 5) for x, y in f], 4, (1, 1, 1, 0.06))


# ------------------------------------------------------------------------------------------- capa
def capa(path, frase="I'LL START MONDAY."):
    s, c = gfx.surface(W, H)
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.05, 0.06, 0.09)), (1, (0.02, 0.02, 0.03))]))
    c.paint()
    # quarto escuro atrás: cabeceira da cama e janela fria ao fundo
    gfx.rrect(c, 420, 520, 1080, 420, 40)
    gfx.fill_stroke(c, gfx.lin(c, 0, 520, 0, 940, [(0, (0.14, 0.11, 0.1)), (1, (0.05, 0.04, 0.04))]), 6)
    for k in range(6):
        gfx.line(c, [(500 + k * 180, 560), (500 + k * 180, 920)], 4, (0, 0, 0, 0.35))
    calendar(c, 250, 470, 1.05)
    gfx.glow_spot(c, 250, 470, 330, (1, 0.5, 0.3), 0.06)
    # mesa de cabeceira + despertador vermelho (adereço)
    gfx.rrect(c, 1450, 880, 380, 260, 14)
    gfx.fill_stroke(c, (0.12, 0.09, 0.08), 6)
    digital_clock(c, 1640, 800, 1.35)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(glow)
    gfx.glow_spot(g, 1640, 800, 360, CLOCK_RED, 0.55)
    gfx.glow_spot(g, 1010, 930, 520, SCREEN, 0.55)
    gfx.composite(c, gfx.blur_layer(glow, 20), cairo.OPERATOR_ADD)
    # personagem: busto grande, cansado, iluminado pelo telemóvel
    c.save()
    c.translate(960, 1040)
    c.scale(2.0, 2.0)
    hero.hoodie_torso(c, w=300, h=260, hunch=0.6)
    c.restore()
    blanket(c, [(260, 1100), (420, 940), (700, 900), (980, 960), (1300, 900), (1560, 980), (1700, 1100)],
            folds=[[(520, 1000), (640, 960), (760, 1010)], [(1120, 990), (1250, 950), (1380, 1000)]])
    c.save()
    c.translate(960, 640)
    c.scale(2.35, 2.35)
    hero.head(c, dict(eye_open=0.48, brow="sad", mouth="frown", bags=1.0, red=0.7, look=(0.25, 1),
                      sweat=[(86, -46)]), light_dir=(0.2, 0.8), glow=(SCREEN, (20, 170), 210, 0.32))
    c.restore()
    # mãos a segurar o telemóvel em primeiro plano
    hero.sleeve(c, [(640, 1120), (800, 1010), (930, 960)], 90)
    hero.sleeve(c, [(1290, 1120), (1140, 1010), (1090, 965)], 90)
    hero.phone(c, 1010, 930, 120, 210, -0.12, SCREEN)
    hero.hand(c, 925, 975, 1.25, 2.1)
    hero.hand(c, 1100, 950, -1.45, 2.1)
    gfx.bloom(s, 0.8, 16, 0.5)
    gfx.grade(s, grain=5, vignette=0.6, seed=4)
    gfx.poster_text(c, frase, W / 2, 210, 178, outline=15, shadow=12)
    gfx.save_jpg(s, path, (1280, 720))


# ------------------------------------------------------------------------------------------- quarto
def quarto(path):
    s, c = gfx.surface(W, H)
    floor_y = 760
    # parede com papel às riscas subtis
    c.set_source(gfx.lin(c, 0, 0, 0, floor_y, [(0, (0.07, 0.09, 0.13)), (1, (0.11, 0.13, 0.18))]))
    c.rectangle(0, 0, W, floor_y)
    c.fill()
    for x in range(0, W, 46):
        c.rectangle(x, 0, 18, floor_y)
        c.set_source_rgba(1, 1, 1, 0.018)
        c.fill()
    c.rectangle(0, floor_y - 34, W, 34)
    gfx.fill_stroke(c, (0.08, 0.08, 0.1), 4)  # rodapé
    # chão de madeira em perspetiva
    c.set_source(gfx.lin(c, 0, floor_y, 0, H, [(0, (0.12, 0.08, 0.07)), (1, (0.2, 0.13, 0.1))]))
    c.rectangle(0, floor_y, W, H - floor_y)
    c.fill()
    vx, vy = 960, 380
    for k in range(-14, 15):
        x0 = vx + k * 150
        t = (floor_y - vy) / (H + 200 - vy)
        gfx.line(c, [(vx + (x0 - vx) * t, floor_y), (x0, H + 200)], 3, (0, 0, 0, 0.35))
    for y in (800, 860, 950, 1060):
        gfx.line(c, [(0, y), (W, y)], 2, (0, 0, 0, 0.18))
    # tapete
    c.save(); c.translate(900, 930); c.scale(1, 0.22); c.arc(0, 0, 560, 0, 2 * math.pi); c.restore()
    gfx.fill_stroke(c, gfx.rad(c, 900, 930, 560, [(0, (0.28, 0.2, 0.16)), (1, (0.16, 0.11, 0.09))]), 5)
    # janela com estores e luar
    wx, wy, ww, wh = 1360, 170, 360, 400
    c.rectangle(wx, wy, ww, wh)
    c.set_source(gfx.lin(c, 0, wy, 0, wy + wh, [(0, (0.2, 0.3, 0.5)), (1, (0.1, 0.14, 0.26))]))
    c.fill()
    rnd = random.Random(2)
    for _ in range(40):  # janelas da cidade lá fora
        bx, by = rnd.uniform(wx, wx + ww), rnd.uniform(wy + 220, wy + wh)
        c.rectangle(bx, by, 6, 9)
        c.set_source_rgba(1, 0.8, 0.5, rnd.uniform(0.3, 0.8))
        c.fill()
    gfx.glow_spot(c, wx + 270, wy + 90, 70, (0.9, 0.95, 1), 0.9)
    for k in range(14):
        y = wy + 8 + k * 28
        gfx.rrect(c, wx - 10, y, ww + 20, 16, 4)
        gfx.fill_stroke(c, (0.62, 0.66, 0.72) if k < 6 else (0.32, 0.35, 0.4), 2)
    c.rectangle(wx - 14, wy - 14, ww + 28, wh + 28)
    c.set_line_width(14)
    c.set_source_rgb(0.05, 0.05, 0.06)
    c.stroke()
    # quadro de cortiça com objetivos esquecidos + prateleira com livros e planta
    gfx.rrect(c, 180, 190, 330, 230, 8)
    gfx.fill_stroke(c, (0.55, 0.4, 0.27), 6)
    notes = [((240, 250), (1, 0.85, 0.35), "GYM"), ((350, 240), (0.6, 0.9, 0.6), "READ"),
             ((440, 290), (1, 0.6, 0.6), "START"), ((260, 350), (0.6, 0.8, 1), "SAVE $"),
             ((380, 360), (1, 0.85, 0.35), "2027")]
    for (nx, ny), col, txt in notes:
        c.save(); c.translate(nx, ny); c.rotate(rnd.uniform(-0.15, 0.15))
        c.rectangle(-42, -34, 84, 68); gfx.fill_stroke(c, col, 3)
        c.select_font_face("Bangers"); c.set_font_size(26); e = c.text_extents(txt)
        c.move_to(-e.x_advance / 2, 10); c.set_source_rgb(0.15, 0.12, 0.12); c.show_text(txt)
        c.arc(0, -26, 5, 0, 2 * math.pi); c.set_source_rgb(0.8, 0.1, 0.1); c.fill()
        c.restore()
    gfx.rrect(c, 640, 300, 360, 18, 4)
    gfx.fill_stroke(c, (0.25, 0.17, 0.13), 4)
    x = 660
    for k in range(9):
        bw, bh = rnd.uniform(18, 30), rnd.uniform(60, 92)
        col = rnd.choice([(0.6, 0.2, 0.2), (0.2, 0.35, 0.55), (0.75, 0.6, 0.3), (0.25, 0.45, 0.3), (0.5, 0.5, 0.55)])
        gfx.rrect(c, x, 300 - bh, bw, bh, 3)
        gfx.fill_stroke(c, col, 3)
        x += bw + 2
    c.rectangle(930, 250, 40, 50); gfx.fill_stroke(c, (0.6, 0.35, 0.25), 3)
    for a in (-0.9, -0.4, 0.1, 0.6):
        c.save(); c.translate(950, 250); c.rotate(a); c.scale(1, 2.4); c.arc(0, -14, 12, 0, 2 * math.pi); c.restore()
        gfx.fill_stroke(c, (0.25, 0.5, 0.3), 3)
    # cama: cabeceira, colchão, almofadas, edredão amarrotado
    gfx.rrect(c, 330, 470, 920, 320, 30)
    gfx.fill_stroke(c, gfx.lin(c, 0, 470, 0, 790, [(0, (0.24, 0.17, 0.14)), (1, (0.12, 0.08, 0.07))]), 6)
    gfx.rrect(c, 300, 690, 980, 130, 24)
    gfx.fill_stroke(c, (0.75, 0.75, 0.78), 6)
    for px in (470, 760):
        gfx.smooth(c, [(px - 130, 640), (px, 615), (px + 130, 640), (px + 135, 700), (px, 712), (px - 135, 700)])
        gfx.fill_stroke(c, gfx.lin(c, 0, 615, 0, 712, [(0, (0.92, 0.92, 0.95)), (1, (0.6, 0.62, 0.7))]), 5)
    blanket(c, [(560, 700), (820, 660), (1100, 690), (1300, 720), (1310, 840), (1000, 870), (700, 850), (520, 800)],
            folds=[[(700, 720), (820, 760), (900, 740)], [(1000, 720), (1100, 780), (1200, 760)], [(760, 820), (900, 800)]])
    for lx in (330, 1240):
        gfx.rrect(c, lx, 810, 30, 70, 6)
        gfx.fill_stroke(c, (0.12, 0.08, 0.07), 4)
    # mesa de cabeceira: candeeiro apagado, despertador, caneca, cabo
    gfx.rrect(c, 1300, 640, 230, 230, 12)
    gfx.fill_stroke(c, (0.22, 0.15, 0.12), 6)
    gfx.line(c, [(1320, 755), (1510, 755)], 4, (*INK, 0.7))
    c.arc(1415, 712, 7, 0, 2 * math.pi); c.arc(1415, 812, 7, 0, 2 * math.pi)
    c.set_source_rgb(0.75, 0.6, 0.35); c.fill()
    digital_clock(c, 1360, 610, 0.42)
    gfx.rrect(c, 1450, 585, 44, 55, 8); gfx.fill_stroke(c, (0.85, 0.85, 0.82), 4)
    c.arc(1500, 610, 13, -1.4, 1.4); c.set_line_width(6); c.set_source_rgb(*INK); c.stroke()
    gfx.line(c, [(1460, 470), (1480, 585)], 5, INK)
    gfx.smooth(c, [(1420, 470), (1500, 470), (1520, 520), (1400, 520)])
    gfx.fill_stroke(c, (0.55, 0.5, 0.45), 5)
    # ténis no chão
    for sx, sy in ((1500, 960), (1585, 985)):
        gfx.smooth(c, [(sx - 60, sy), (sx - 40, sy - 34), (sx + 20, sy - 30), (sx + 66, sy - 4), (sx + 60, sy + 14), (sx - 60, sy + 14)])
        gfx.fill_stroke(c, (0.85, 0.85, 0.88), 5)
        gfx.line(c, [(sx - 62, sy + 8), (sx + 62, sy + 8)], 6, (0.95, 0.5, 0.2))
    # personagem sentada na beira da cama, de cabeça baixa no telemóvel
    k = 0.92
    c.save()
    c.translate(900, 470)
    c.scale(k, k)
    # sombra no chão
    sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(sh)
    g.save(); g.translate(900, 930); g.scale(1, 0.18); g.arc(0, 0, 240, 0, 2 * math.pi); g.restore()
    g.set_source_rgba(0, 0, 0, 0.6); g.fill()
    c.restore()
    gfx.composite(c, gfx.blur_layer(sh, 14))
    c.save()
    c.translate(900, 470)
    c.scale(k, k)
    for sx in (-1, 1):  # pernas: coxas para a frente, canelas, ténis
        gfx.line(c, [(sx * 60, 330), (sx * 82, 380), (sx * 86, 470)], 64, INK)
        gfx.line(c, [(sx * 60, 330), (sx * 82, 380), (sx * 86, 470)], 54, hero.PANTS)
        c.save(); c.translate(sx * 92, 480); c.scale(1.35, 0.7); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore()
        gfx.fill_stroke(c, (0.62, 0.62, 0.66), 5)
    gfx.smooth(c, [(-120, 290), (120, 290), (130, 360), (-130, 360)])
    gfx.fill_stroke(c, hero.PANTS, 6)
    c.save(); c.translate(0, 88); hero.hoodie_torso(c, w=240, h=220, hunch=1.0); c.restore()
    hero.sleeve(c, [(-112, 140), (-96, 230), (-32, 268)], 50)
    hero.sleeve(c, [(112, 140), (96, 230), (32, 268)], 50)
    hero.phone(c, 0, 262, 50, 90, 0.0, SCREEN)
    hero.hand(c, -34, 272, 1.3, 0.95)
    hero.hand(c, 34, 272, -1.3, 0.95)
    c.save(); c.translate(0, 0); c.scale(0.95, 0.95)
    hero.head(c, dict(eye_open=0.55, brow="sad", mouth="flat", bags=0.8, red=0.4, look=(0, 1)),
              light_dir=(0.1, 0.9), glow=(SCREEN, (0, 220), 230, 0.3))
    c.restore()
    c.restore()
    # luz: luar pelos estores em faixas no chão + brilho do telemóvel + despertador
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(L)
    for kk in range(6, 14):
        y0 = wy + 8 + kk * 28
        g.move_to(wx, y0); g.line_to(wx + ww, y0); g.line_to(wx + ww - 900, y0 + 560); g.line_to(wx - 980, y0 + 560)
        g.close_path()
        g.set_source_rgba(0.55, 0.7, 1.0, 0.05)
        g.fill()
    gfx.glow_spot(g, 900, 710, 340, SCREEN, 0.45)
    gfx.glow_spot(g, 1360, 610, 120, CLOCK_RED, 0.5)
    gfx.composite(c, gfx.blur_layer(L, 10), cairo.OPERATOR_ADD)
    gfx.bloom(s, 0.82, 14, 0.5)
    # texto: capítulo e a voz interior
    gfx.label(c, "I.  EVERY NIGHT", 120, 110, 30, (0.85, 0.85, 0.88, 0.85), spacing=6)
    gfx.label(c, "3:07 AM", 120, 152, 24, (0.85, 0.85, 0.88, 0.5), spacing=5)
    gfx.label(c, "just one more video.", 300, 560, 44, (1.0, 0.62, 0.3, 1), italic=True)
    gfx.grade(s, grain=5, vignette=0.55, seed=3)
    gfx.save_jpg(s, path)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    capa(os.path.join(out, "capa_v2.jpg"))
    quarto(os.path.join(out, "quarto_v2.jpg"))
    print("ok")
