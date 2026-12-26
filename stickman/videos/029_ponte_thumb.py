"""Capa do #029 a ponte: a tábua podre a partir debaixo do EGO, o DISCIPLINE logo atrás, a luz do outro lado.

    python3 videos/029_ponte_thumb.py            # out/029_thumb.jpg (com texto) + out/029_thumb_clean.jpg
"""
import importlib
import os
import sys

import cairo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "videos"))
from lib2 import labels, r3d  # noqa: E402

V = importlib.import_module("029_ponte")
T = 13.88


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
        ctx.set_source_rgb(*((1.0, 0.82, 0.38) if ln in gold else (0.97, 0.97, 0.98)))
        ctx.fill()
        y += size * 1.05


def main():
    V.setup()
    cam = r3d.Camera(r3d.v(9.05, 1.0, -5.6), r3d.v(9.25, -0.15, 0.0), fov_deg=48, W=V.W, Hs=V.H)
    V.camera_at = lambda t, shake=0.0: cam
    surf = V.render_frame(T)
    os.makedirs(V.TMP, exist_ok=True)
    from PIL import Image
    png = os.path.join(V.TMP, "thumb_clean.png")
    surf.write_to_png(png)
    Image.open(png).convert("RGB").save(os.path.join(V.OUT, "029_thumb_clean.jpg"), quality=90)
    ctx = cairo.Context(surf)
    text(ctx, ["TEST EVERY", "STEP"], 1440, 128, {"STEP"})
    png2 = os.path.join(V.TMP, "thumb.png")
    surf.write_to_png(png2)
    out = os.path.join(V.OUT, "029_thumb.jpg")
    Image.open(png2).convert("RGB").save(out, quality=90)
    print(out, os.path.getsize(out))


if __name__ == "__main__":
    main()
