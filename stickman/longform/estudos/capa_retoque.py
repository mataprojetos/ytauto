"""Retoques por código na base da capa v3: hora do despertador (4:20) e vermelhos do calendário mais fortes.

Uso: python3 estudos/capa_retoque.py base1080.png saida.png
"""
import sys

import cairo
import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), ".."))
from lib import gfx  # noqa: E402

gfx.ensure_fonts()
src, out = sys.argv[1:3]
s = cairo.ImageSurface.create_from_png(src)
if s.get_format() != cairo.FORMAT_ARGB32:
    t = cairo.ImageSurface(cairo.FORMAT_ARGB32, s.get_width(), s.get_height())
    cc = cairo.Context(t); cc.set_source_surface(s); cc.paint(); s = t
a = gfx.arr(s).astype(np.float32)  # BGRA

# 1) vermelhos do calendário (zona à esquerda): mais saturados e um pouco mais claros
y0, y1, x0, x1 = 250, 620, 90, 410
reg = a[y0:y1, x0:x1]
b, g, r = reg[..., 0], reg[..., 1], reg[..., 2]
m = np.clip((r - np.maximum(g, b) - 20) / 45, 0, 1)
m = np.maximum(m, gaussian_filter(m, 1.2) * 1.6).clip(0, 1)  # engrossa um pouco os X
reg[..., 2] = r + m * (255 - r)
reg[..., 1] = g * (1 - 0.8 * m) + m * 20
reg[..., 0] = b * (1 - 0.8 * m) + m * 15
halo = gaussian_filter(m, 10)[..., None] * np.array([0.10, 0.12, 0.9])[None, None, :] * 110
reg[..., :3] = reg[..., :3] + halo

# 2) apagar "3:07": encher a zona dos dígitos com a cor do ecrã (degradê entre as bordas)
dy0, dy1, dx0, dx1 = 760, 852, 1548, 1742
left = a[dy0:dy1, dx0 - 6:dx0].mean(1)
right = a[dy0:dy1, dx1:dx1 + 6].mean(1)
tt = np.linspace(0, 1, dx1 - dx0)[None, :, None]
a[dy0:dy1, dx0:dx1] = left[:, None] * (1 - tt) + right[:, None] * tt
a[dy0:dy1, dx0:dx1, :3] = gaussian_filter(a[dy0:dy1, dx0:dx1, :3], (3, 3, 0))
gfx.arr(s)[...] = np.clip(a, 0, 255).astype(np.uint8)
s.mark_dirty()

# 3) desenhar "4:20" no mesmo vermelho, com brilho
c = cairo.Context(s)
glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, s.get_width(), s.get_height())
for tgt, col in ((glow, (1, 0.2, 0.12, 0.9)), (s, (0.93, 0.27, 0.2, 1))):
    k = cairo.Context(tgt)
    k.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    k.set_font_size(102)
    e = k.text_extents("4:20")
    k.move_to(1645 - e.x_advance / 2, 846)
    k.set_source_rgba(*col)
    k.show_text("4:20")
    if tgt is glow:
        gfx.blur_layer(glow, 12)
        gfx.composite(c, glow, cairo.OPERATOR_ADD, 0.8)
s.write_to_png(out)
