"""Quarto em plano geral de frente (o mesmo do estudo do quarto), parametrizável para a montagem "The Loop".

draw_room(c, t, season, mess, list_state, pose, mood, scroll) desenha tudo em 1920x1080:
- season: "rain" | "summer" | "autumn" | "snow"   (o que se vê pela janela e a luz que entra)
- mess: 0..1 (roupa, latas, caixa de pizza, canecas a acumular)
- list_state: 0 colada · 0.5 torta · 1 caída no chão
- pose: "edge" (sentado na beira da cama) · "burrito" (enrolado no edredão) · "floor" (sentado no chão encostado à cama)
"""
import math
import random

import cairo

from . import gfx, hero, props
from .gfx import INK

W, H = 1920, 1080
FLOOR_Y = 760
WIN = (1360, 170, 360, 400)
SKY = {"rain": ((0.2, 0.26, 0.36), (0.12, 0.15, 0.22)), "summer": ((0.45, 0.7, 1.0), (0.85, 0.9, 1.0)),
       "autumn": ((0.95, 0.6, 0.35), (0.55, 0.3, 0.25)), "snow": ((0.08, 0.1, 0.22), (0.18, 0.2, 0.32))}
LIGHT = {"rain": ((0.55, 0.65, 0.85), 0.10), "summer": ((1.0, 0.85, 0.55), 0.32),
         "autumn": ((1.0, 0.6, 0.3), 0.2), "snow": ((0.6, 0.7, 1.0), 0.12)}


def _light_layer(spots, sigma=22):
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(L)
    for (x, y, r, col, a) in spots:
        gfx.glow_spot(g, x, y, r, col, a)
    return gfx.blur_layer(L, sigma)


def window(c, t, season):
    wx, wy, ww, wh = WIN
    c.save()
    c.rectangle(wx, wy, ww, wh)
    c.clip()
    top, bot = SKY[season]
    c.set_source(gfx.lin(c, 0, wy, 0, wy + wh, [(0, top), (1, bot)]))
    c.paint()
    rnd = random.Random(7)
    # prédios ao longe
    for k in range(7):
        bx = wx + k * 55 + rnd.uniform(-8, 8)
        bh = rnd.uniform(90, 200)
        c.rectangle(bx, wy + wh - bh, 48, bh)
        c.set_source_rgba(0.05, 0.06, 0.1, 0.75 if season != "summer" else 0.35)
        c.fill()
        for j in range(8):
            if rnd.random() < 0.45 and season in ("rain", "snow", "autumn"):
                c.rectangle(bx + 8 + (j % 3) * 13, wy + wh - bh + 12 + (j // 3) * 22, 6, 9)
                c.set_source_rgba(1, 0.8, 0.5, 0.75)
                c.fill()
    if season == "summer":
        gfx.glow_spot(c, wx + 270, wy + 90, 160, (1, 0.95, 0.75), 0.9)
        c.arc(wx + 270, wy + 90, 34, 0, 2 * math.pi); c.set_source_rgb(1, 0.97, 0.85); c.fill()
    if season == "rain":
        for k in range(90):
            x = wx + (rnd.uniform(0, ww) + t * 40) % ww
            y = wy + (rnd.uniform(0, wh) + t * 900 * rnd.uniform(0.8, 1.2)) % wh
            gfx.line(c, [(x, y), (x - 6, y + 26)], 1.6, (0.8, 0.85, 0.95, 0.35))
    if season == "autumn":
        for k in range(16):
            ph = rnd.uniform(0, 10)
            x = wx + (rnd.uniform(0, ww) + 40 * math.sin(t * 1.5 + ph) + t * 30) % ww
            y = wy + (rnd.uniform(0, wh) + t * 120 * rnd.uniform(0.7, 1.3)) % wh
            c.save(); c.translate(x, y); c.rotate(t * 3 + ph); c.scale(1, 0.55)
            c.arc(0, 0, 9, 0, 2 * math.pi); c.restore()
            c.set_source_rgb(*rnd.choice([(0.9, 0.45, 0.15), (0.8, 0.3, 0.12), (0.95, 0.7, 0.2)])); c.fill()
    if season == "snow":
        for k in range(110):
            x = wx + (rnd.uniform(0, ww) + 20 * math.sin(t + k)) % ww
            y = wy + (rnd.uniform(0, wh) + t * 70 * rnd.uniform(0.6, 1.4)) % wh
            c.arc(x, y, rnd.uniform(1.5, 3.5), 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.85); c.fill()
        c.rectangle(wx, wy + wh - 26, ww, 26); c.set_source_rgb(0.92, 0.94, 1.0); c.fill()
    c.restore()
    # estores meio abertos + caixilho
    for k in range(14):
        y = wy + 8 + k * 28
        if k < 6:
            gfx.rrect(c, wx - 10, y, ww + 20, 16, 4)
            gfx.fill_stroke(c, (0.62, 0.66, 0.72), 2)
    c.rectangle(wx - 14, wy - 14, ww + 28, wh + 28)
    c.set_line_width(14); c.set_source_rgb(0.05, 0.05, 0.06); c.stroke()
    gfx.line(c, [(wx + ww / 2, wy), (wx + ww / 2, wy + wh)], 8, (0.05, 0.05, 0.06))


def background(c, t, season, mess, list_state):
    rnd = random.Random(2)
    c.set_source(gfx.lin(c, 0, 0, 0, FLOOR_Y, [(0, (0.07, 0.09, 0.13)), (1, (0.11, 0.13, 0.18))]))
    c.rectangle(0, 0, W, FLOOR_Y); c.fill()
    for x in range(0, W, 46):
        c.rectangle(x, 0, 18, FLOOR_Y); c.set_source_rgba(1, 1, 1, 0.018); c.fill()
    c.rectangle(0, FLOOR_Y - 34, W, 34); gfx.fill_stroke(c, (0.08, 0.08, 0.1), 4)
    c.set_source(gfx.lin(c, 0, FLOOR_Y, 0, H, [(0, (0.12, 0.08, 0.07)), (1, (0.2, 0.13, 0.1))]))
    c.rectangle(0, FLOOR_Y, W, H - FLOOR_Y); c.fill()
    vx, vy = 960, 380
    for k in range(-14, 15):
        x0 = vx + k * 150
        tt = (FLOOR_Y - vy) / (H + 200 - vy)
        gfx.line(c, [(vx + (x0 - vx) * tt, FLOOR_Y), (x0, H + 200)], 3, (0, 0, 0, 0.35))
    c.save(); c.translate(900, 930); c.scale(1, 0.22); c.arc(0, 0, 560, 0, 2 * math.pi); c.restore()
    gfx.fill_stroke(c, gfx.rad(c, 900, 930, 560, [(0, (0.28, 0.2, 0.16)), (1, (0.16, 0.11, 0.09))]), 5)
    window(c, t, season)
    # quadro de cortiça (os objetivos) e prateleira
    gfx.rrect(c, 180, 190, 330, 230, 8); gfx.fill_stroke(c, (0.55, 0.4, 0.27), 6)
    for (nx, ny), col, txt in (((240, 250), (1, 0.85, 0.35), "GYM"), ((350, 240), (0.6, 0.9, 0.6), "READ"),
                               ((440, 290), (1, 0.6, 0.6), "START"), ((260, 350), (0.6, 0.8, 1), "SAVE $")):
        c.save(); c.translate(nx, ny); c.rotate(rnd.uniform(-0.15, 0.15) + mess * 0.25 * rnd.uniform(-1, 1))
        c.rectangle(-42, -34, 84, 68); gfx.fill_stroke(c, col, 3)
        c.select_font_face("Bangers"); c.set_font_size(26); e = c.text_extents(txt)
        c.move_to(-e.x_advance / 2, 10); c.set_source_rgb(0.15, 0.12, 0.12); c.show_text(txt); c.restore()
    gfx.rrect(c, 640, 300, 360, 18, 4); gfx.fill_stroke(c, (0.25, 0.17, 0.13), 4)
    x = 660
    for k in range(9):
        bw, bh = rnd.uniform(18, 30), rnd.uniform(60, 92)
        col = rnd.choice([(0.6, 0.2, 0.2), (0.2, 0.35, 0.55), (0.75, 0.6, 0.3), (0.25, 0.45, 0.3), (0.5, 0.5, 0.55)])
        gfx.rrect(c, x, 300 - bh, bw, bh, 3); gfx.fill_stroke(c, col, 3); x += bw + 2
    # planta a murchar com o tempo
    c.rectangle(930, 250, 40, 50); gfx.fill_stroke(c, (0.6, 0.35, 0.25), 3)
    leaf = tuple(v * (1 - 0.5 * mess) + w * 0.5 * mess for v, w in zip((0.25, 0.5, 0.3), (0.45, 0.35, 0.15)))
    for a in (-0.9, -0.4, 0.1, 0.6):
        c.save(); c.translate(950, 250); c.rotate(a * (1 + 0.8 * mess)); c.scale(1, 2.4 - 0.9 * mess)
        c.arc(0, -14, 12, 0, 2 * math.pi); c.restore(); gfx.fill_stroke(c, leaf, 3)
    # calendário + a lista (colada → torta → caída)
    props.calendar(c, 1150, 300, 0.62, crossed=min(20, 16 + int(4 * mess)))
    ls = list_state
    if ls < 0.95:
        c.save(); c.translate(1290, 175); c.rotate(0.04 + ls * 0.9); c.translate(-1290, -175)
        c.save(); c.translate(1255, 260); c.scale(0.2, 0.2); c.translate(-300, -410)
        _paper(c)
        c.restore(); c.restore()
    # cama
    gfx.rrect(c, 330, 470, 920, 320, 30)
    gfx.fill_stroke(c, gfx.lin(c, 0, 470, 0, 790, [(0, (0.24, 0.17, 0.14)), (1, (0.12, 0.08, 0.07))]), 6)
    gfx.rrect(c, 300, 690, 980, 130, 24); gfx.fill_stroke(c, (0.75, 0.75, 0.78), 6)
    for px in (470, 760):
        gfx.smooth(c, [(px - 130, 640), (px, 615), (px + 130, 640), (px + 135, 700), (px, 712), (px - 135, 700)])
        gfx.fill_stroke(c, gfx.lin(c, 0, 615, 0, 712, [(0, (0.92, 0.92, 0.95)), (1, (0.6, 0.62, 0.7))]), 5)
    for lx in (330, 1240):
        gfx.rrect(c, lx, 810, 30, 70, 6); gfx.fill_stroke(c, (0.12, 0.08, 0.07), 4)
    # mesa de cabeceira com despertador e canecas (mais com a desarrumação)
    gfx.rrect(c, 1300, 640, 230, 230, 12); gfx.fill_stroke(c, (0.22, 0.15, 0.12), 6)
    gfx.line(c, [(1320, 755), (1510, 755)], 4, (*INK, 0.7))
    props.digital_clock(c, 1360, 610, 0.42, "6", "00")
    for k in range(1 + int(mess * 3)):
        mx = 1440 + k * 30
        gfx.rrect(c, mx, 585 - (k % 2) * 4, 38, 50, 7); gfx.fill_stroke(c, (0.85, 0.85, 0.82) if k % 2 == 0 else (0.75, 0.4, 0.3), 4)
    if ls >= 0.95:  # a lista caída no chão, junto à cama
        c.save(); c.translate(1180, 1000); c.rotate(-0.5); c.scale(0.24, 0.12); c.translate(-300, -410)
        _paper(c); c.restore()
    # tralha a acumular
    items = [(0.15, "hoodie", 120, 900), (0.3, "can", 1380, 960), (0.45, "pizza", 1520, 990), (0.55, "can", 560, 1010),
             (0.65, "clothes", 220, 990), (0.75, "chips", 1660, 930), (0.85, "can", 1450, 1040), (0.95, "pizza", 60, 1040)]
    for thr, kind, ix, iy in items:
        if mess >= thr:
            _junk(c, kind, ix, iy)


def _paper(c):
    gfx.rrect(c, 0, 0, 600, 820, 6)
    gfx.fill_stroke(c, (0.96, 0.95, 0.9), 14)
    c.select_font_face("Permanent Marker"); c.set_font_size(80); c.move_to(110, 120); c.set_source_rgb(0.12, 0.13, 0.22)
    c.show_text("MONDAY.")
    for k in range(4):
        gfx.line(c, [(110, 250 + k * 110), (480, 250 + k * 110)], 18, (0.12, 0.13, 0.22, 0.75))


def _junk(c, kind, x, y):
    if kind == "can":
        gfx.rrect(c, x - 16, y - 40, 32, 44, 6); gfx.fill_stroke(c, (0.75, 0.15, 0.15), 4)
        gfx.line(c, [(x - 16, y - 30), (x + 16, y - 30)], 3, (0.9, 0.9, 0.9))
    elif kind == "pizza":
        c.save(); c.translate(x, y); c.scale(1, 0.35)
        gfx.rrect(c, -95, -95, 190, 190, 8); c.restore(); gfx.fill_stroke(c, (0.78, 0.62, 0.42), 4)
        gfx.line(c, [(x - 60, y - 6), (x + 60, y - 6)], 3, (0.55, 0.4, 0.25))
    elif kind == "hoodie":
        gfx.smooth(c, [(x - 90, y + 20), (x - 50, y - 30), (x + 40, y - 40), (x + 100, y + 10), (x + 60, y + 40), (x - 60, y + 45)])
        gfx.fill_stroke(c, (0.35, 0.22, 0.4), 4)
    elif kind == "clothes":
        gfx.smooth(c, [(x - 80, y + 25), (x - 30, y - 25), (x + 50, y - 20), (x + 90, y + 25)])
        gfx.fill_stroke(c, (0.25, 0.4, 0.55), 4)
        gfx.smooth(c, [(x - 40, y + 30), (x + 10, y - 5), (x + 60, y + 30)])
        gfx.fill_stroke(c, (0.8, 0.8, 0.82), 4)
    elif kind == "chips":
        gfx.smooth(c, [(x - 40, y + 30), (x - 34, y - 40), (x + 34, y - 44), (x + 42, y + 30)])
        gfx.fill_stroke(c, (0.95, 0.75, 0.15), 4)
        c.arc(x, y - 6, 14, 0, 2 * math.pi); c.set_source_rgb(0.85, 0.2, 0.15); c.fill()


# ------------------------------------------------------------------------ poses da personagem (plano geral)
def _legs_sitting(c, k=1.0):
    for sx in (-1, 1):
        gfx.line(c, [(sx * 60, 330), (sx * 82, 380), (sx * 86, 470)], 64, INK)
        gfx.line(c, [(sx * 60, 330), (sx * 82, 380), (sx * 86, 470)], 54, hero.PANTS)
        c.save(); c.translate(sx * 92, 480); c.scale(1.35, 0.7); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore()
        gfx.fill_stroke(c, (0.62, 0.62, 0.66), 5)
    gfx.smooth(c, [(-120, 290), (120, 290), (130, 360), (-130, 360)])
    gfx.fill_stroke(c, hero.PANTS, 6)


def _arms_phone(c, scroll, on, py=262):
    hero.sleeve(c, [(-112, 140), (-100, 225), (-44, py + 8)], 50)
    hero.sleeve(c, [(112, 140), (100, 225), (44, py + 8)], 50)
    props.phone(c, 0, py, 50, 90, 0.0, on, scroll)
    hero.hand(c, -38, py + 12, 1.25, 1.15, pose="grip", side=-1)
    hero.hand(c, 38, py + 12, -1.25, 1.15, pose="grip")


def character(c, t, pose, mood, scroll, on=1.0):
    light = props.feed_color(scroll)
    breathe = math.sin(2 * math.pi * t / 4.2)
    glow = (light, (0, 220), 230, 0.32 * on)
    if pose == "edge":
        c.save(); c.translate(900, 470); c.scale(0.92, 0.92)
        _legs_sitting(c)
        c.save(); c.translate(0, 88); c.scale(1, 1 + 0.008 * breathe); hero.hoodie_torso(c, w=240, h=220, hunch=1.0); c.restore()
        _arms_phone(c, scroll, on)
        c.save(); c.scale(0.95, 0.95); hero.head(c, mood, light_dir=(0.1, 0.9), glow=glow); c.restore()
        c.restore()
        return (900, 710)
    if pose == "burrito":
        c.save(); c.translate(760, 520)
        # edredão a envolver a cabeça e o corpo, sentado em cima da cama
        gfx.smooth(c, [(-200, 300), (-210, 60), (-130, -150), (0, -200), (130, -150), (210, 60), (200, 300)])
        gfx.fill_stroke(c, gfx.lin(c, 0, -200, 0, 300, [(0, (0.26, 0.31, 0.52)), (1, (0.13, 0.15, 0.26))]), 6)
        for f in ([(-150, 0), (-110, 120), (-140, 240)], [(150, -20), (110, 110), (150, 230)]):
            gfx.line(c, f, 5, (*INK, 0.55))
        c.save(); c.translate(0, -40); c.scale(0.8, 0.8)
        hero.head(c, mood, light_dir=(0.1, 0.9), glow=glow); c.restore()
        gfx.smooth(c, [(-190, 150), (-60, 100), (60, 100), (190, 150), (180, 230), (-180, 230)])  # dobra do edredão à frente
        gfx.fill_stroke(c, (0.2, 0.24, 0.42), 6)
        props.phone(c, 0, 110, 46, 84, 0.0, on, scroll)
        hero.hand(c, -34, 122, 1.25, 1.05, pose="grip", side=-1)
        hero.hand(c, 34, 122, -1.25, 1.05, pose="grip")
        c.restore()
        return (760, 640)
    # floor: sentado no chão, costas na cama, joelhos para cima
    c.save(); c.translate(700, 620); c.scale(0.9, 0.9)
    c.save(); c.translate(0, 88); hero.hoodie_torso(c, w=240, h=200, hunch=0.8); c.restore()
    for sx in (-1, 1):  # joelhos dobrados à frente do tronco
        gfx.line(c, [(sx * 70, 300), (sx * 80, 220), (sx * 95, 360)], 66, INK)
        gfx.line(c, [(sx * 70, 300), (sx * 80, 220), (sx * 95, 360)], 56, hero.PANTS)
        c.save(); c.translate(sx * 105, 372); c.scale(1.35, 0.7); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore()
        gfx.fill_stroke(c, (0.62, 0.62, 0.66), 5)
    hero.sleeve(c, [(-112, 140), (-110, 200), (-44, 215)], 50)
    hero.sleeve(c, [(112, 140), (110, 200), (44, 215)], 50)
    props.phone(c, 0, 205, 50, 90, 0.0, on, scroll)
    hero.hand(c, -38, 215, 1.25, 1.15, pose="grip", side=-1)
    hero.hand(c, 38, 215, -1.25, 1.15, pose="grip")
    c.save(); c.scale(0.95, 0.95); hero.head(c, mood, light_dir=(0.1, 0.9), glow=glow); c.restore()
    c.restore()
    return (700, 800)


def draw_room(c, t, season="rain", mess=0.0, list_state=0.0, pose="edge", mood=None, scroll=0.0, on=1.0):
    background(c, t, season, mess, list_state)
    col, amt = LIGHT[season]
    # luz da janela no chão (estores) + luz do telemóvel na cara
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(L)
    wx, wy, ww, wh = WIN
    for kk in range(6, 14):
        y0 = wy + 8 + kk * 28
        g.move_to(wx, y0); g.line_to(wx + ww, y0); g.line_to(wx + ww - 900, y0 + 560); g.line_to(wx - 980, y0 + 560)
        g.close_path(); g.set_source_rgba(*col, amt * 0.4); g.fill()
    gfx.composite(c, gfx.blur_layer(L, 10), cairo.OPERATOR_ADD)
    pos = character(c, t, pose, mood or {}, scroll, on)
    light = props.feed_color(scroll)
    gfx.composite(c, _light_layer([(pos[0], pos[1] - 20, 330, light, 0.4 * on), (1360, 610, 110, props.CLOCK_RED, 0.45)], 12),
                  cairo.OPERATOR_ADD)
