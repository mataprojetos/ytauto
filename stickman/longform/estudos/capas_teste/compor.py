"""Põe o texto nas 3 capas de teste (A/B/C) com a letra do canal. Uso: python3 estudos/capas_teste/compor.py"""
import os
import sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from lib import gfx  # noqa: E402

gfx.ensure_fonts()
CFG = {"A": ("51 TIMES.", 0.30, 0.20, 190), "B": ("NOT TODAY.", 0.5, 0.19, 190), "C": ("I'LL START MONDAY.", 0.5, 0.19, 160)}
for k, (txt, cxr, yr, size) in CFG.items():
    img = cairo.ImageSurface.create_from_png(os.path.join(HERE, f"b1080_{k}.png"))
    W, H = img.get_width(), img.get_height()
    s, c = gfx.surface(W, H)
    c.set_source_surface(img, 0, 0); c.paint()
    c.select_font_face(gfx.TITLE); c.set_font_size(size)
    while c.text_extents(txt).x_advance > W * (0.56 if cxr < 0.5 else 0.9):
        size -= 4; c.set_font_size(size)
    gfx.poster_text(c, txt, W * cxr, H * yr, size, outline=17, shadow=14)
    out = os.path.join(HERE, f"capa_{k}.jpg")
    gfx.save_jpg(s, out, (1280, 720))
    print(out, os.path.getsize(out) // 1024, "KB")
