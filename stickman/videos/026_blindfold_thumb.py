"""Capa do #026: frame do vídeo (ele a arrancar a venda no meio da multidão vendada) + 3 palavras grandes."""
import importlib.util
import os
import sys

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("v026", os.path.join(ROOT, "videos", "026_blindfold.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def main():
    t = 16.12
    cam = m.S.look(m.v(-7.35, 1.75, -3.75), m.v(-8.48, 1.62, -1.5), fov=44.0)
    surf, ctx = m.scene_platform(t, cam, lambda c: m.draw_hero(c, cam, t))
    m.vignette(ctx, 0.6)
    m.text_line(ctx, "OPEN YOUR", 290, 118)
    m.text_line(ctx, "EYES.", 470, 190, col=(0.95, 0.16, 0.18))
    out = os.path.join(ROOT, "out", "026_thumb.png")
    surf.write_to_png(out)
    from PIL import Image
    Image.open(out).convert("RGB").save(os.path.join(ROOT, "out", "026_thumb.jpg"), quality=90)
    os.remove(out)
    print("capa:", os.path.join(ROOT, "out", "026_thumb.jpg"))


if __name__ == "__main__":
    main()
