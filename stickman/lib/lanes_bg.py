"""Fundos alternativos para o estilo das 4 FAIXAS (#011 boss): cada função desenha uma faixa em coordenadas
locais (0..W, 0..LH) com o chão em GY. Assinatura: bg(ctx, gctx, i, col, pulse, t, beat_i, LH, GY, drop, scroll=0).
scroll (px): o cenário desliza para a esquerda (personagem a correr); por agora só a masmorra o usa.

    ARENA     — coliseu néon: bancadas com plateia em silhueta, flashes de telemóvel, holofotes a bater.
    DUNGEON   — masmorra do boss: parede de pedra, tochas a tremeluzir, correntes, chão de lajes.
    SYNTH     — videojogo retro: céu roxo, sol às riscas, montanhas em arame, grelha do chão a correr.
    TEMPLE    — templo em ruínas: céu vermelho com lua gigante, colunas partidas, cinza a subir.
"""
import math
import random

import cairo

from .core import W

_CACHE = {}


def _floor_line(ctx, gctx, GY, col, pulse, base=(0.85, 0.85, 0.88)):
    ctx.set_source_rgba(*base, 0.55 + 0.3 * pulse)
    ctx.set_line_width(2)
    ctx.move_to(0, GY)
    ctx.line_to(W, GY)
    ctx.stroke()
    gctx.set_source_rgba(*col, 0.25 + 0.45 * pulse)
    gctx.set_line_width(6)
    gctx.move_to(0, GY)
    gctx.line_to(W, GY)
    gctx.stroke()


def arena(ctx, gctx, i, col, pulse, t, beat_i, LH, GY, drop, scroll=0.0):
    lg = cairo.LinearGradient(0, 0, 0, GY)
    lg.add_color_stop_rgba(0, 0.0, 0.0, 0.02, 1)
    lg.add_color_stop_rgba(1, 0.05 + col[0] * 0.06, 0.03 + col[1] * 0.05, 0.08 + col[2] * 0.06, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, 0, W, GY)
    ctx.fill()
    r = random.Random(30 + i)
    # bancadas em degraus com cabeças
    for row in range(4):
        y = GY * 0.30 + row * GY * 0.13
        ctx.set_source_rgba(0.06 + 0.012 * row, 0.05 + 0.012 * row, 0.09 + 0.012 * row, 1)
        ctx.rectangle(0, y, W, GY - y)
        ctx.fill()
        x = r.uniform(-10, 10)
        while x < W + 20:
            bob = 2.5 * max(0.0, math.sin(t * 7 + x * 0.05)) * (1 if t >= drop else 0.3)
            ctx.set_source_rgba(0.13 + 0.02 * row, 0.12 + 0.02 * row, 0.17 + 0.02 * row, 1)
            ctx.arc(x, y - 4 - bob, 5.5 + row * 0.6, 0, 2 * math.pi)
            ctx.fill()
            ctx.rectangle(x - 7, y - bob, 14, 10)
            ctx.fill()
            if r.random() < 0.06 and ((beat_i + int(x)) % 3 == 0):          # flash de telemóvel
                a = 0.4 + 0.6 * pulse
                ctx.set_source_rgba(1, 1, 1, a)
                ctx.arc(x + 4, y - 10 - bob, 1.8, 0, 2 * math.pi)
                ctx.fill()
                gctx.set_source_rgba(1, 1, 1, a)
                gctx.arc(x + 4, y - 10 - bob, 5, 0, 2 * math.pi)
                gctx.fill()
            x += r.uniform(15, 24)
    # muro da arena com faixa néon
    ctx.set_source_rgba(0.03, 0.03, 0.05, 1)
    ctx.rectangle(0, GY - 26, W, 26)
    ctx.fill()
    for c, wd, a in ((gctx, 6, 0.4 + 0.5 * pulse), (ctx, 2, 0.6 + 0.4 * pulse)):
        c.set_source_rgba(*col, a)
        c.set_line_width(wd)
        c.move_to(0, GY - 26)
        c.line_to(W, GY - 26)
        c.stroke()
    # holofotes cruzados
    for k, x in enumerate((180, 900)):
        on = 1.0 if (t < drop or (beat_i + k) % 2 == 0) else 0.45
        a = (0.06 + 0.10 * pulse) * on
        ang = 0.35 * math.sin(t * 0.8 + k * 2) + (0.5 if k == 0 else -0.5)
        lg = cairo.LinearGradient(x, -20, x + math.sin(ang) * GY, GY)
        lg.add_color_stop_rgba(0, 1, 1, 1, a * 2)
        lg.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.move_to(x - 8, -20)
        ctx.line_to(x + 8, -20)
        ctx.line_to(x + math.sin(ang) * GY * 1.2 + 90, GY)
        ctx.line_to(x + math.sin(ang) * GY * 1.2 - 90, GY)
        ctx.close_path()
        ctx.set_source(lg)
        ctx.fill()
    # chão de areia escura
    lg = cairo.LinearGradient(0, GY, 0, LH)
    lg.add_color_stop_rgba(0, 0.10, 0.08, 0.07, 1)
    lg.add_color_stop_rgba(1, 0.03, 0.02, 0.02, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, GY, W, LH - GY)
    ctx.fill()
    _floor_line(ctx, gctx, GY, col, pulse)


def _bricks(LH, GY, seed):
    key = ("b", seed, int(LH))
    if key in _CACHE:
        return _CACHE[key]
    r = random.Random(seed)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, int(GY) + 2)
    c = cairo.Context(s)
    c.set_source_rgb(0.035, 0.032, 0.04)
    c.paint()
    bh = 26
    for row in range(int(GY / bh) + 1):
        off = (row % 2) * 30
        x = -off
        while x < W:
            bw = r.uniform(48, 70)
            v = r.uniform(0.06, 0.11)
            c.set_source_rgb(v, v * 0.92, v * 1.05)
            c.rectangle(x + 2, row * bh + 2, bw - 4, bh - 4)
            c.fill()
            if r.random() < 0.15:                                    # musgo / racha
                c.set_source_rgba(0.1, 0.2, 0.12, 0.35)
                c.rectangle(x + 4, row * bh + bh - 8, bw * 0.5, 4)
                c.fill()
            x += bw
    _CACHE[key] = s
    return s


def dungeon(ctx, gctx, i, col, pulse, t, beat_i, LH, GY, drop, scroll=0.0):
    ox = -(scroll % W)                                       # a parede desliza quando se corre
    for k in range(2):
        ctx.set_source_surface(_bricks(LH, GY, 50 + i), ox + k * W, 0)
        ctx.paint()
    # escuro em cima e nas pontas
    lg = cairo.LinearGradient(0, 0, 0, GY)
    lg.add_color_stop_rgba(0, 0, 0, 0, 0.85)
    lg.add_color_stop_rgba(1, 0, 0, 0, 0.25)
    ctx.set_source(lg)
    ctx.rectangle(0, 0, W, GY)
    ctx.fill()
    # correntes
    for x0 in (330, 760):
        x = (x0 - scroll) % (W + 200) - 100
        for k in range(7):
            ctx.set_source_rgba(0.25, 0.24, 0.27, 0.8)
            ctx.set_line_width(2.4)
            ctx.save()
            ctx.translate(x + 2 * math.sin(t * 1.5 + x), k * 13)
            ctx.scale(1, 1.6 if k % 2 == 0 else 0.6)
            ctx.arc(0, 4, 4, 0, 2 * math.pi)
            ctx.restore()
            ctx.stroke()
    # tochas
    for k, x0 in enumerate((130, 545, 960)):
        x = (x0 - scroll) % 1245 - 80
        y = GY * 0.42
        fl = 0.75 + 0.25 * math.sin(t * 17 + k * 3) * math.sin(t * 11 + k) + 0.5 * pulse
        rg = cairo.RadialGradient(x, y, 0, x, y, 170)
        rg.add_color_stop_rgba(0, 1.0, 0.55, 0.15, 0.32 * fl)
        rg.add_color_stop_rgba(1, 1.0, 0.4, 0.1, 0)
        ctx.set_source(rg)
        ctx.arc(x, y, 170, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(0.2, 0.17, 0.15, 1)
        ctx.rectangle(x - 4, y, 8, 30)
        ctx.fill()
        h = 26 * fl
        for c, k2, rgba in ((gctx, 1.6, (1.0, 0.5, 0.1, 0.9)), (ctx, 1.0, (1.0, 0.62, 0.18, 1)),
                            (ctx, 0.5, (1.0, 0.95, 0.7, 1))):
            c.move_to(x - 9 * k2, y)
            c.curve_to(x - 9 * k2, y - h * 0.5 * k2, x + 2 * math.sin(t * 9), y - h * k2 * 0.8, x, y - h * k2)
            c.curve_to(x + 2, y - h * 0.6 * k2, x + 9 * k2, y - h * 0.4 * k2, x + 9 * k2, y)
            c.close_path()
            c.set_source_rgba(*rgba)
            c.fill()
    # lajes
    lg = cairo.LinearGradient(0, GY, 0, LH)
    lg.add_color_stop_rgba(0, 0.09, 0.085, 0.10, 1)
    lg.add_color_stop_rgba(1, 0.02, 0.02, 0.025, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, GY, W, LH - GY)
    ctx.fill()
    ctx.set_source_rgba(0, 0, 0, 0.6)
    ctx.set_line_width(2)
    for k in range(-1, W // 120 + 2):
        x = k * 120 - (scroll % 120)
        ctx.move_to(x, GY)
        ctx.line_to(x - 40, LH)
    ctx.stroke()
    _floor_line(ctx, gctx, GY, col, pulse, base=(0.95, 0.75, 0.5))


def synth(ctx, gctx, i, col, pulse, t, beat_i, LH, GY, drop, scroll=0.0):
    lg = cairo.LinearGradient(0, 0, 0, GY)
    lg.add_color_stop_rgba(0, 0.03, 0.0, 0.08, 1)
    lg.add_color_stop_rgba(0.7, 0.20, 0.03, 0.30, 1)
    lg.add_color_stop_rgba(1, 0.45, 0.08, 0.40, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, 0, W, GY)
    ctx.fill()
    r = random.Random(60 + i)
    for _ in range(40):
        x, y = r.uniform(0, W), r.uniform(0, GY * 0.6)
        ctx.set_source_rgba(1, 1, 1, r.uniform(0.2, 0.7) * (0.6 + 0.4 * math.sin(t * 3 + x)))
        ctx.arc(x, y, r.uniform(0.6, 1.5), 0, 2 * math.pi)
        ctx.fill()
    # sol às riscas
    sx, sy, sr = 540 + 120 * (i - 1.5), GY - 8, GY * 0.62 * (1 + 0.03 * pulse)
    ctx.save()
    ctx.rectangle(0, 0, W, GY)
    ctx.clip()
    sg = cairo.LinearGradient(0, sy - sr, 0, sy)
    sg.add_color_stop_rgba(0, 1.0, 0.85, 0.3, 1)
    sg.add_color_stop_rgba(1, 1.0, 0.2, 0.55, 1)
    ctx.arc(sx, sy, sr, math.pi, 2 * math.pi)
    ctx.close_path()
    ctx.set_source(sg)
    ctx.fill()
    for k in range(6):
        y = sy - sr * (0.08 + 0.12 * k)
        ctx.set_source_rgba(0.20, 0.03, 0.30, 1)
        ctx.rectangle(sx - sr, y, 2 * sr, 3 + k * 1.3)
        ctx.fill()
    gctx.set_source_rgba(1.0, 0.4, 0.6, 0.35 + 0.3 * pulse)
    gctx.arc(sx, sy, sr, math.pi, 2 * math.pi)
    gctx.fill()
    ctx.restore()
    # montanhas em arame
    pts = [(x, GY - (40 + 50 * abs(math.sin(x * 0.011 + i)) + 25 * abs(math.sin(x * 0.027)))) for x in range(-20, W + 40, 40)]
    ctx.move_to(-20, GY)
    for p in pts:
        ctx.line_to(*p)
    ctx.line_to(W + 40, GY)
    ctx.close_path()
    ctx.set_source_rgba(0.05, 0.0, 0.10, 1)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.2, 0.9, 1.0, 0.6)
    ctx.set_line_width(1.5)
    ctx.stroke()
    # grelha do chão em perspetiva a correr
    ctx.set_source_rgb(0.04, 0.0, 0.08)
    ctx.rectangle(0, GY, W, LH - GY)
    ctx.fill()
    a = 0.5 + 0.5 * pulse
    ctx.set_source_rgba(1.0, 0.25, 0.85, a)
    ctx.set_line_width(1.4)
    for k in range(-12, 13):
        ctx.move_to(540 + k * 40, GY)
        ctx.line_to(540 + k * 260, LH)
    ph = (t * 1.2) % 1
    for k in range(6):
        u = (k + ph) / 6
        y = GY + (LH - GY) * u * u
        ctx.move_to(0, y)
        ctx.line_to(W, y)
    ctx.stroke()
    _floor_line(ctx, gctx, GY, col, pulse, base=(1.0, 0.6, 0.95))


def temple(ctx, gctx, i, col, pulse, t, beat_i, LH, GY, drop, scroll=0.0):
    lg = cairo.LinearGradient(0, 0, 0, GY)
    lg.add_color_stop_rgba(0, 0.05, 0.0, 0.01, 1)
    lg.add_color_stop_rgba(1, 0.30, 0.04, 0.03, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, 0, W, GY)
    ctx.fill()
    mx, my, mr = 200 + 230 * i, GY * 0.34, 62 * (1 + 0.02 * pulse)
    rg = cairo.RadialGradient(mx, my, mr * 0.5, mx, my, mr * 3)
    rg.add_color_stop_rgba(0, 1.0, 0.3, 0.2, 0.35 + 0.2 * pulse)
    rg.add_color_stop_rgba(1, 1.0, 0.2, 0.1, 0)
    ctx.set_source(rg)
    ctx.paint()
    ctx.set_source_rgba(1.0, 0.35, 0.25, 1)
    ctx.arc(mx, my, mr, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(0.8, 0.2, 0.15, 0.6)
    for dx, dy, rr in ((-18, -10, 12), (14, 16, 8), (20, -22, 6)):
        ctx.arc(mx + dx, my + dy, rr, 0, 2 * math.pi)
        ctx.fill()
    gctx.set_source_rgba(1.0, 0.3, 0.2, 0.6 + 0.3 * pulse)
    gctx.arc(mx, my, mr * 1.1, 0, 2 * math.pi)
    gctx.fill()
    # colunas partidas
    r = random.Random(80 + i)
    x = -40
    while x < W + 40:
        w = r.uniform(34, 52)
        h = r.uniform(0.35, 0.85) * GY
        ctx.set_source_rgba(0.06, 0.02, 0.03, 1)
        ctx.move_to(x, GY)
        ctx.line_to(x, GY - h)
        ctx.line_to(x + w * 0.4, GY - h + r.uniform(-14, 14))
        ctx.line_to(x + w, GY - h + r.uniform(5, 25))
        ctx.line_to(x + w, GY)
        ctx.close_path()
        ctx.fill()
        ctx.rectangle(x - 6, GY - 14, w + 12, 14)
        ctx.fill()
        x += w + r.uniform(90, 200)
    # cinza a subir
    for k in range(26):
        rr = random.Random(k * 7 + i)
        xx = (rr.uniform(0, W) + 10 * math.sin(t + k)) % W
        yy = GY - ((t * rr.uniform(15, 40) + rr.uniform(0, GY)) % GY)
        a = 0.5 + 0.5 * pulse
        ctx.set_source_rgba(1.0, 0.5, 0.25, a * 0.7)
        ctx.arc(xx, yy, 1.4, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(1.0, 0.4, 0.2, a * 0.6)
        gctx.arc(xx, yy, 4, 0, 2 * math.pi)
        gctx.fill()
    lg = cairo.LinearGradient(0, GY, 0, LH)
    lg.add_color_stop_rgba(0, 0.10, 0.04, 0.04, 1)
    lg.add_color_stop_rgba(1, 0.02, 0.01, 0.01, 1)
    ctx.set_source(lg)
    ctx.rectangle(0, GY, W, LH - GY)
    ctx.fill()
    _floor_line(ctx, gctx, GY, col, pulse, base=(1.0, 0.6, 0.5))


OPTIONS = {"ARENA": arena, "DUNGEON": dungeon, "SYNTH": synth, "TEMPLE": temple}
