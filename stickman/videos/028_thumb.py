"""Capa do #028: cena do vídeo (CEO a nadar em moedas, empregado na manivela) + 'KNOW YOUR / WORTH'."""
import importlib.util
import os
import sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from lib import core  # noqa: E402

spec = importlib.util.spec_from_file_location("v028", os.path.join(HERE, "028_pipeline.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

scene, _ = v.render(2.75)
W, H = core.W, core.H
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)
ctx.set_source_rgb(0.012, 0.012, 0.016)
ctx.paint()
k = 0.80
ctx.save()
ctx.translate(W / 2 - W * k / 2 + 10, 470 - 210 * k)
ctx.scale(k, k)
ctx.set_source_surface(scene, 0, 0)
ctx.paint()
ctx.restore()
# véu escuro em cima para o texto
g = cairo.LinearGradient(0, 380, 0, 520)
g.add_color_stop_rgba(0, 0, 0, 0, 0.85)
g.add_color_stop_rgba(1, 0, 0, 0, 0)
ctx.rectangle(0, 0, W, 0)
ctx.set_source(g)
ctx.fill()


def big(text, y, size, rgb):
    w = core.text_width(ctx, text, size, spacing=4)
    x = W / 2 - w / 2
    core._face(ctx, core.FONT, False)
    ctx.set_font_size(size)
    ctx.new_path()
    xx = x
    for ch in text:
        ctx.move_to(xx, y)
        ctx.text_path(ch)
        xx += ctx.text_extents(ch).x_advance + 4
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(0, 0, 0)
    ctx.set_line_width(22)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*rgb)
    ctx.fill()


big("KNOW YOUR", 300, 150, (1, 1, 1))
big("WORTH", 470, 190, (1.0, 0.80, 0.22))
out = os.path.join(HERE, "..", "out", "028_thumb.png")
surf.write_to_png(out)
os.system(f"ffmpeg -v error -y -i {out} -q:v 3 {out[:-4]}.jpg && rm {out}")
print(out[:-4] + ".jpg")
