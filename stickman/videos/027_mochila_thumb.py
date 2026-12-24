"""Capa do #027 a mochila: ele curvado até quase ao chão na encosta, mochila gigante a transbordar de pedras,
céu cinzento; texto grande por cima.

    python3 videos/027_mochila_thumb.py            # out/027_thumb.jpg (com texto) + out/027_thumb_clean.jpg
"""
import importlib
import os
import sys

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "videos"))
from lib2 import labels, r3d  # noqa: E402

V = importlib.import_module("027_mochila")
T = 6.55


def text(ctx, lines, y0, size, gold):
    y = y0
    for ln in lines:
        ctx.select_font_face(labels.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        sp = size * 0.06
        w = labels.measure(ctx, ln, size, sp)
        xx = V.W / 2 - w / 2
        ctx.new_path()
        for ch in ln:
            ctx.move_to(xx, y)
            ctx.text_path(ch)
            xx += ctx.text_extents(ch).x_advance + sp
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for lw, a in ((size * 0.30, 0.35), (size * 0.16, 1.0)):
            ctx.set_line_width(lw)
            ctx.set_source_rgba(0.01, 0.01, 0.02, a)
            ctx.stroke_preserve()
        ctx.set_source_rgb(*((1.0, 0.80, 0.30) if ln in gold else (0.97, 0.97, 0.98)))
        ctx.fill()
        y += size * 1.05


def main():
    V.setup()
    x = V.hero_pose(T)["pel"][0]
    gx = V.g(x)
    cam = r3d.Camera(r3d.v(x + 1.3, gx + 0.95, -5.6), r3d.v(x - 0.05, gx + 1.45, 0.0), fov_deg=44, W=V.W, Hs=V.H)
    V.camera_at = lambda t, shake=0.0: cam
    surf = V.render_frame(T)
    os.makedirs(V.TMP, exist_ok=True)
    from PIL import Image
    png = os.path.join(V.TMP, "thumb_clean.png")
    surf.write_to_png(png)
    Image.open(png).convert("RGB").save(os.path.join(V.OUT, "027_thumb_clean.jpg"), quality=90)
    ctx = cairo.Context(surf)
    text(ctx, ["CARRYING", "TOO MUCH"], 250, 150, {"TOO MUCH"})
    png2 = os.path.join(V.TMP, "thumb.png")
    surf.write_to_png(png2)
    out = os.path.join(V.OUT, "027_thumb.jpg")
    Image.open(png2).convert("RGB").save(out, quality=90)
    print(out, os.path.getsize(out))


if __name__ == "__main__":
    main()
