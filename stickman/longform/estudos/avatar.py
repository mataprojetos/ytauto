"""Foto de perfil do canal @ThePsychArena (3 opções, só por código). 800x800 PNG + pré-visualização em círculo.

A cara: grande plano da personagem, decidido, luz laranja da marca.
B you vs you: metade normal, metade na sombra com o olho laranja (a voz interior).
C ícone: capuz em silhueta com dois olhos laranja (serve também para os Shorts).
Uso: python3 estudos/avatar.py <pasta>
"""
import math
import os
import subprocess
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib import gfx, hero  # noqa: E402
from lib.gfx import INK  # noqa: E402

S = 800
ORANGE = (1.0, 0.55, 0.18)


def bg(c, col_center=(0.16, 0.13, 0.12), col_edge=(0.04, 0.035, 0.04)):
    c.set_source(gfx.rad(c, S / 2, S / 2, S * 0.7, [(0, col_center), (1, col_edge)]))
    c.paint()


def ring(c, w=18, a=1.0):
    c.arc(S / 2, S / 2, S / 2 - w / 2 - 4, 0, 2 * math.pi)
    c.set_line_width(w); c.set_source_rgba(*ORANGE, a); c.stroke()


def option_a(path):
    s, c = gfx.surface(S, S)
    bg(c, (0.2, 0.13, 0.09))
    gfx.glow_spot(c, 560, 260, 420, ORANGE, 0.35)
    c.save(); c.translate(400, 900); c.scale(2.3, 2.3); hero.hoodie_torso(c, w=300, h=260, hunch=0.0); c.restore()
    c.save(); c.translate(400, 400); c.scale(2.45, 2.45)
    hero.head(c, dict(eye_open=0.95, brow="angry", mouth="smirk", bags=0.3, look=(0, 0)), light_dir=(0.5, -0.5),
              glow=(ORANGE, (90, -60), 170, 0.22))
    c.restore()
    gfx.bloom(s, 0.85, 14, 0.3)
    gfx.grade(s, grain=3, vignette=0.35)
    s.write_to_png(path)


def option_b(path):
    s, c = gfx.surface(S, S)
    bg(c, (0.14, 0.13, 0.15))
    c.save(); c.translate(400, 900); c.scale(2.3, 2.3); hero.hoodie_torso(c, w=300, h=260, hunch=0.0); c.restore()
    c.save(); c.translate(400, 400); c.scale(2.45, 2.45)
    hero.head(c, dict(eye_open=0.95, brow="neutral", mouth="flat", bags=0.4, look=(0, 0)), light_dir=(-0.6, -0.4))
    c.restore()
    # metade direita: sombra (a voz interior) com olho laranja e meio sorriso
    c.save()
    c.rectangle(400, 0, 400, S); c.clip()
    c.set_source_rgba(0.02, 0.02, 0.03, 0.86); c.paint()
    c.save(); c.translate(400, 400); c.scale(2.45, 2.45)
    c.arc(38, 6, 15, 0, 2 * math.pi); c.set_source_rgb(*ORANGE); c.fill()
    c.arc(38, 6, 6, 0, 2 * math.pi); c.set_source_rgb(0.15, 0.05, 0.0); c.fill()
    gfx.line(c, [(6, 62), (22, 66), (40, 58)], 5, (*ORANGE, 0.9))
    gfx.line(c, [(16, -38), (60, -46)], 9, (*ORANGE, 0.6))
    c.restore()
    c.restore()
    gfx.glow_spot(c, 400 + 38 * 2.45, 400 + 6 * 2.45, 120, ORANGE, 0.45)
    gfx.line(c, [(400, 60), (400, 740)], 6, (*ORANGE, 0.85))  # a divisão
    gfx.bloom(s, 0.8, 14, 0.5)
    gfx.grade(s, grain=3, vignette=0.35)
    s.write_to_png(path)


def option_c(path):
    s, c = gfx.surface(S, S)
    bg(c, (0.18, 0.1, 0.06))
    gfx.glow_spot(c, 400, 420, 380, ORANGE, 0.3)
    # capuz em silhueta (de frente) com a cara na sombra
    gfx.smooth(c, [(400, 120), (590, 220), (650, 470), (600, 640), (720, 820), (80, 820), (200, 640), (150, 470), (210, 220)])
    gfx.fill_stroke(c, gfx.lin(c, 0, 120, 0, 820, [(0, (0.2, 0.2, 0.23)), (1, (0.08, 0.08, 0.1))]), 10)
    gfx.smooth(c, [(400, 230), (530, 300), (560, 460), (500, 590), (400, 620), (300, 590), (240, 460), (270, 300)])
    c.set_source_rgb(0.02, 0.02, 0.03); c.fill()
    for sx in (-1, 1):  # olhos
        c.save(); c.translate(400 + sx * 75, 440); c.scale(1, 0.55); c.arc(0, 0, 34, 0, 2 * math.pi); c.restore()
        c.set_source_rgb(*ORANGE); c.fill()
        gfx.glow_spot(c, 400 + sx * 75, 440, 110, ORANGE, 0.5)
    for sx in (-1, 1):  # cordões laranja
        gfx.line(c, [(400 + sx * 60, 630), (400 + sx * 66, 760)], 14, ORANGE)
    gfx.bloom(s, 0.75, 16, 0.6)
    gfx.grade(s, grain=3, vignette=0.3)
    s.write_to_png(path)


def preview(paths, out):
    """Folha: cada opção em círculo grande (300 px) e pequeno (98 px, como no YouTube)."""
    tmp = []
    for p in paths:
        q = p.replace(".png", "_c.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vf",
                        "format=rgba,geq=lum='p(X,Y)':a='if(lt(hypot(X-W/2,Y-H/2),W/2),255,0)'", q], check=True)
        tmp.append(q)
    args = []
    for q in tmp:
        args += ["-i", q]
    fc = ""
    for i in range(3):
        fc += f"[{i}]split[b{i}][s{i}];[b{i}]scale=300:300[B{i}];[s{i}]scale=98:98[S{i}];"
    fc += "color=c=0x0f0f0f:s=1200x480[bg];"
    fc += "[bg][B0]overlay=60:40[x0];[x0][B1]overlay=450:40[x1];[x1][B2]overlay=840:40[x2];"
    fc += "[x2][S0]overlay=161:370[y0];[y0][S1]overlay=551:370[y1];[y1][S2]overlay=941:370"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", fc, "-frames:v", "1", out], check=True)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    gfx.ensure_fonts()
    ps = [os.path.join(out, f"avatar_{k}.png") for k in "ABC"]
    option_a(ps[0]); option_b(ps[1]); option_c(ps[2])
    preview(ps, os.path.join(out, "avatares_preview.png"))
    print("ok")


def option_c2(path):
    """C melhorada (escolha do dono): capuz com recorte laranja, pregas, olhos intensos, halo de arena e brasas."""
    import random
    s, c = gfx.surface(S, S)
    c.set_source(gfx.rad(c, 400, 400, 620, [(0, (0.3, 0.1, 0.04)), (0.45, (0.12, 0.04, 0.03)), (1, (0.02, 0.015, 0.02))]))
    c.paint()
    # halo de arena atrás (anel laranja desfocado + anel fino nítido)
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); g = cairo.Context(L)
    g.arc(400, 410, 300, 0, 2 * math.pi); g.set_line_width(40); g.set_source_rgba(*ORANGE, 0.7); g.stroke()
    gfx.composite(c, gfx.blur_layer(L, 26), cairo.OPERATOR_ADD)
    c.arc(400, 410, 300, 0, 2 * math.pi); c.set_line_width(5); c.set_source_rgba(1, 0.75, 0.45, 0.9); c.stroke()
    hood = [(400, 95), (575, 170), (660, 380), (640, 560), (610, 650), (740, 830), (60, 830), (190, 650), (160, 560), (140, 380), (225, 170)]
    # recorte de luz laranja à volta do capuz (desfocado, por trás)
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); g = cairo.Context(L)
    gfx.smooth(g, hood); g.set_line_width(34); g.set_source_rgba(*ORANGE, 0.95); g.stroke()
    gfx.composite(c, gfx.blur_layer(L, 18), cairo.OPERATOR_ADD)
    # capuz com volume
    gfx.smooth(c, hood)
    c.set_source(gfx.lin(c, 140, 0, 660, 0, [(0, (0.33, 0.31, 0.33)), (0.45, (0.2, 0.19, 0.22)), (1, (0.08, 0.08, 0.1))]))
    c.fill_preserve()
    c.set_line_width(8); c.set_source_rgb(*INK); c.stroke()
    c.save(); gfx.smooth(c, hood); c.clip()
    for pts, a in (([(250, 230), (205, 420), (230, 610)], 0.35), ([(560, 240), (600, 420), (575, 610)], 0.45),
                   ([(320, 150), (285, 260)], 0.25), ([(480, 150), (520, 260)], 0.3), ([(170, 690), (330, 740), (480, 735), (630, 690)], 0.3)):
        gfx.line(c, pts, 14, (0, 0, 0, a))
        gfx.line(c, [(x - 6, y - 4) for x, y in pts], 5, (1, 1, 1, 0.06))
    c.set_source(gfx.lin(c, 0, 95, 0, 300, [(0, (1, 0.7, 0.4, 0.22)), (1, (1, 0.7, 0.4, 0.0))])); c.paint()  # luz no topo
    c.restore()
    # abertura da cara (vazio escuro) com borda interior
    face = [(400, 215), (525, 280), (560, 450), (505, 585), (400, 620), (295, 585), (240, 450), (275, 280)]
    gfx.smooth(c, face)
    c.set_source(gfx.rad(c, 400, 430, 230, [(0, (0.0, 0.0, 0.0)), (0.8, (0.02, 0.02, 0.03)), (1, (0.08, 0.07, 0.08))])); c.fill_preserve()
    c.set_line_width(10); c.set_source_rgb(0.05, 0.05, 0.06); c.stroke()
    # olhos inclinados (determinados), núcleo quente e brilho forte
    G = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); g = cairo.Context(G)
    for sx in (-1, 1):
        for gc in (g, c):
            gc.save(); gc.translate(400 + sx * 78, 430); gc.rotate(sx * 0.38); gc.scale(1, 0.42)
            gc.arc(0, 0, 44, 0, 2 * math.pi); gc.restore()
            if gc is g:
                gc.set_source_rgba(*ORANGE, 1); gc.fill()
            else:
                gc.set_source(gfx.rad(gc, 400 + sx * 78, 430, 44, [(0, (1, 0.95, 0.8)), (0.55, (1, 0.7, 0.3)), (1, ORANGE)])); gc.fill()
        gfx.line(c, [(400 + sx * 30, 392 - 6), (400 + sx * 125, 402 - 26)], 10, (0.02, 0.02, 0.03))  # sobrancelha em sombra
    gfx.composite(c, gfx.blur_layer(G, 22), cairo.OPERATOR_ADD)
    gfx.composite(c, G and gfx.blur_layer(G, 8), cairo.OPERATOR_ADD)
    # cordões com pontas metálicas
    for sx in (-1, 1):
        gfx.line(c, [(400 + sx * 62, 640), (400 + sx * 70, 720), (400 + sx * 64, 780)], 18, INK)
        gfx.line(c, [(400 + sx * 62, 640), (400 + sx * 70, 720), (400 + sx * 64, 780)], 12, ORANGE)
        gfx.rrect(c, 400 + sx * 64 - 9, 778, 18, 34, 6); gfx.fill_stroke(c, (0.85, 0.85, 0.88), 4)
    # brasas a subir
    rnd = random.Random(11)
    E = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); g = cairo.Context(E)
    for _ in range(60):
        x = rnd.uniform(40, 760); y = rnd.uniform(60, 760)
        if 150 < x < 650 and 120 < y < 800 and rnd.random() < 0.85:
            continue
        r = rnd.uniform(2, 6)
        g.arc(x, y, r, 0, 2 * math.pi); g.set_source_rgba(1, rnd.uniform(0.5, 0.8), 0.25, rnd.uniform(0.5, 1)); g.fill()
    c.set_source_surface(E); c.paint()
    gfx.composite(c, gfx.blur_layer(E, 6), cairo.OPERATOR_ADD)
    gfx.bloom(s, 0.7, 18, 0.5)
    gfx.grade(s, grain=3, vignette=0.45)
    s.write_to_png(path)


def preview_one(p, out):
    q = p.replace(".png", "_c.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vf",
                    "format=rgba,geq=lum='p(X,Y)':a='if(lt(hypot(X-W/2,Y-H/2),W/2),255,0)'", q], check=True)
    fc = ("[0]split[b][s];[b]scale=420:420[B];[s]split[s1][s2];[s1]scale=98:98[S];[s2]scale=40:40[T];"
          "color=c=0x0f0f0f:s=760x480[bg];[bg][B]overlay=30:30[x];[x][S]overlay=520:170[y];[y][T]overlay=650:200")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", q, "-filter_complex", fc, "-frames:v", "1", out], check=True)
