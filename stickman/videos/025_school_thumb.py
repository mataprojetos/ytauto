"""Capa do #025 School vs Self-taught: as duas cartas (ACCEPTED / REJECTED) do 1.º plano + título grande.

    python3 videos/025_school_thumb.py   # -> out/025_thumb.jpg
"""
import importlib.util
import os
import sys

import cairo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib import core  # noqa: E402

spec = importlib.util.spec_from_file_location("sc", os.path.join(ROOT, "videos", "025_school.py"))
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)
W, H = 1080, 1920


def main():
    core.ensure_font()
    surf, ctx = sc.new_surface()
    img = sc.render_frame(0.25)            # os dois a ler as cartas (ACCEPTED / REJECTED legíveis)
    # metade de cima (y 80..800 do frame) -> 0..720; metade de baixo (1080..1840) -> 1160..1920; faixa ao meio
    for (sy, dy, hh) in ((90, 0, 740), (1100, 1180, 740)):
        ctx.save()
        ctx.rectangle(0, dy, W, hh)
        ctx.clip()
        ctx.set_source_surface(img, 0, dy - sy)
        ctx.paint()
        ctx.restore()
    ctx.rectangle(0, 740, W, 440)
    ctx.set_source_rgb(0.05, 0.05, 0.07)
    ctx.fill()
    for y in (740, 1176):
        ctx.rectangle(0, y, W, 4)
        ctx.set_source_rgb(0.97, 0.97, 0.95)
        ctx.fill()

    def text(t, y, size, rgb, glow=None):
        w = core.text_width(ctx, t, size)
        x = (W - w) / 2
        if glow:
            for k in range(8, 0, -1):
                ctx.save()
                ctx.select_font_face(core.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(size)
                ctx.move_to(x, y)
                ctx.text_path(t)
                ctx.set_source_rgba(*glow, 0.05)
                ctx.set_line_width(k * 7)
                ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                ctx.stroke()
                ctx.restore()
        ctx.save()
        ctx.select_font_face(core.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        ctx.move_to(x, y)
        ctx.text_path(t)
        ctx.set_source_rgb(0.02, 0.02, 0.03)
        ctx.set_line_width(14)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*rgb)
        ctx.fill()
        ctx.restore()
    text("SCHOOL VS", 900, 150, (0.95, 0.95, 0.95))
    text("SELF-TAUGHT", 1060, 150, (0.96, 0.72, 0.28), glow=(1.0, 0.7, 0.2))
    text("WAIT FOR THE ENDING", 1140, 52, (0.92, 0.40, 0.36))
    out = os.path.join(ROOT, "out", "025_thumb.jpg")
    surf.write_to_png(out.replace(".jpg", ".png"))
    from PIL import Image
    Image.open(out.replace(".jpg", ".png")).convert("RGB").save(out, quality=90)
    os.remove(out.replace(".jpg", ".png"))
    print("capa:", out)


if __name__ == "__main__":
    main()
