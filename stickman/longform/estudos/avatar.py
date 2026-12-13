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
