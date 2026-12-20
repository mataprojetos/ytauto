"""Capa do #022 rock bottom: vista de cima, grande angular, a pique para dentro do poço, com ele pendurado na
borda e a mão a escorregar (riscos, migalhas a cair), as saliências lá em baixo e o fundo negro.

    python3 videos/022_rockbottom_thumb.py            # out/022_thumb.jpg (com texto) + out/022_thumb_clean.jpg
"""
import importlib
import math
import os
import sys

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "videos"))
from lib2 import labels  # noqa: E402

V = importlib.import_module("022_rockbottom")
T = 1.05                                       # dedos a passar a aresta: riscos e migalhas já visíveis
POS = (0.10, 1.55, -0.80)
TGT = (0.05, -2.7, 1.05)
FOV = 92.0


def thumb_cam(t):
    c = V.S.Cam.look(np.array(POS), np.array(TGT), roll=0.0, fov_deg=FOV)
    return c


def text(ctx, lines, y0, size, gold_word):
    """Letras grossas espaçadas (família dos nomes), brancas com contorno escuro; uma palavra a dourado."""
    y = y0
    for ln in lines:
        ctx.select_font_face(labels.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        sp = size * 0.06
        w = labels.measure(ctx, ln, size, sp)
        x = V.W / 2 - w / 2
        ctx.new_path()
        xx = x
        for ch in ln:
            ctx.move_to(xx, y)
            ctx.text_path(ch)
            xx += ctx.text_extents(ch).x_advance + sp
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for lw, a in ((size * 0.30, 0.35), (size * 0.16, 1.0)):
            ctx.set_line_width(lw)
            ctx.set_source_rgba(0.01, 0.01, 0.02, a)
            ctx.stroke_preserve()
        col = (1.0, 0.80, 0.30) if ln == gold_word else (0.97, 0.97, 0.98)
        ctx.set_source_rgb(*col)
        ctx.fill()
        y += size * 1.05


def main():
    V.init_world()
    V.GRABS = V.compute_grabs()
    V._minds()
    V.camera_at = thumb_cam
    lp = V.light_params
    V.light_params = lambda t: (lambda w, r, c, st, g: (w, 1.6, c, st, g))(*lp(t))   # profundezas a negro
    surf = V.render_frame(T)
    c = cairo.Context(surf)
    g = cairo.RadialGradient(V.W / 2, V.H * 0.45, V.H * 0.25, V.W / 2, V.H * 0.45, V.H * 0.72)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    c.set_source(g)
    c.paint()
    out = os.path.join(V.OUT, "022_thumb_clean.jpg")
    png = os.path.join(V.TMP, "thumb_clean.png")
    os.makedirs(V.TMP, exist_ok=True)
    surf.write_to_png(png)
    from PIL import Image
    Image.open(png).convert("RGB").save(out, quality=92)
    ctx = cairo.Context(surf)
    text(ctx, ["DON'T", "LET GO"], 1180, 160, "LET GO")
    png2 = os.path.join(V.TMP, "thumb.png")
    surf.write_to_png(png2)
    Image.open(png2).convert("RGB").save(os.path.join(V.OUT, "022_thumb.jpg"), quality=92)
    print(out, os.path.join(V.OUT, "022_thumb.jpg"))


if __name__ == "__main__":
    main()
