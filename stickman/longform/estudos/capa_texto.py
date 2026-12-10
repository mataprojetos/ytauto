"""Põe o título da capa (Luckiest Guy, branco, contorno escuro) por cima de uma imagem base 16:9.

Uso: python3 estudos/capa_texto.py base.png "I'LL START MONDAY." saida.jpg
"""
import os
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib import gfx  # noqa: E402

gfx.ensure_fonts()
base, frase, out = sys.argv[1:4]
img = cairo.ImageSurface.create_from_png(base)
W, H = img.get_width(), img.get_height()
s, c = gfx.surface(W, H)
c.set_source_surface(img, 0, 0)
c.paint()
size = 178 * W / 1920
c.select_font_face(gfx.TITLE)
c.set_font_size(size)
while c.text_extents(frase).x_advance > W * 0.9:
    size *= 0.95
    c.set_font_size(size)
gfx.poster_text(c, frase, W / 2, H * 0.2, size, outline=15 * W / 1920, shadow=12 * W / 1920)
gfx.save_jpg(s, out, (1280, 720))
print(out, os.path.getsize(out) // 1024, "KB")
