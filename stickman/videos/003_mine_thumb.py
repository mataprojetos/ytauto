"""Capa (thumbnail) do Stickman #003 "Who reaches the diamonds?" — 1080x1920, tudo por código.

    python3 stickman/videos/003_mine_thumb.py   # -> stickman/out/003_thumb.jpg
"""
import math
import os
import random
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import H, W, draw_text, ensure_font  # noqa: E402
from lib.fx import add_glow, rock_texture, twinkle  # noqa: E402
from lib import stick as S  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from importlib import import_module  # noqa: E402

thumb1 = import_module("001_climb_thumb")   # texto com contorno e etiquetas
mine = import_module("003_mine")            # diamantes
outlined = thumb1.outlined
draw_gem = mine.draw_gem

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out", "003_thumb.jpg")
GOLD = (0.95, 0.72, 0.28)
PURPLE = (0.74, 0.34, 1.0)
TOP, BOT = 900, 1660            # túnel
FACE = 720                      # frente de escavação a rebentar


def main():
    ensure_font()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    r = random.Random(3)

    # rocha quente de fundo
    tex = rock_texture(W, H, 77, base=(30, 21, 19), var=15)
    ctx.set_source_surface(tex, 0, 0)
    ctx.paint()
    vg = cairo.LinearGradient(0, 0, 0, H)
    vg.add_color_stop_rgba(0, 0, 0, 0, 0.92)
    vg.add_color_stop_rgba(0.38, 0, 0, 0, 0.45)
    vg.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    ctx.set_source(vg)
    ctx.paint()

    # túnel negro até à frente de escavação
    ctx.move_to(-10, TOP + 10)
    for x in range(-10, FACE, 20):
        ctx.line_to(x, TOP + 8 * math.sin(x * 0.02))
    for k in range(13):
        u = k / 12
        ctx.line_to(FACE + 40 * math.sin(math.pi * u) + r.uniform(-14, 14), TOP + (BOT - TOP) * u)
    for x in range(FACE, -11, -20):
        ctx.line_to(x, BOT + 5 * math.sin(x * 0.03))
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgba(0.012, 0.01, 0.012, 0.97)
    ctx.fill()
    ctx.append_path(path)
    ctx.set_source_rgba(0.75, 0.7, 0.68, 0.6)
    ctx.set_line_width(3)
    ctx.stroke()

    # explosão de luz branca/azulada a sair da rocha
    cx, cy = FACE + 150, (TOP + BOT) / 2
    rad = cairo.RadialGradient(cx, cy, 0, cx, cy, 760)
    rad.add_color_stop_rgba(0, 0.97, 0.99, 1.0, 0.95)
    rad.add_color_stop_rgba(0.15, 0.72, 0.88, 1.0, 0.6)
    rad.add_color_stop_rgba(0.5, 0.35, 0.55, 0.95, 0.22)
    rad.add_color_stop_rgba(1, 0.2, 0.3, 0.7, 0)
    ctx.set_source(rad)
    ctx.paint()

    # pedras a voar
    for _ in range(70):
        a = r.uniform(-2.4, 0.6)
        d = r.uniform(60, 520)
        x, y = FACE + math.cos(a) * d, cy + math.sin(a) * d * 0.8
        s = r.uniform(5, 18)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(r.uniform(0, 6.3))
        ctx.move_to(-s, s * 0.6)
        ctx.line_to(0, -s)
        ctx.line_to(s, s * 0.5)
        ctx.close_path()
        ctx.set_source_rgba(0.6, 0.52, 0.48, 1)
        ctx.fill()
        ctx.restore()

    # diamantes grandes a rebentar da rocha
    gems = [(gx, gy, gs, r.uniform(-0.3, 0.3)) for gx, gy, gs in
            ((FACE + 150, cy - 40, 70), (FACE + 300, cy + 130, 52), (FACE + 260, cy - 230, 44),
             (FACE + 90, cy + 250, 36), (FACE + 330, cy - 70, 34), (FACE + 130, cy - 300, 26))]
    for gx, gy, gs, ga in gems:
        draw_gem(ctx, gctx, gx, gy, gs, ga, 1.0, 0.45)
    for _ in range(30):
        a, d = r.uniform(0, 6.28), r.uniform(80, 560)
        twinkle(ctx, cx + math.cos(a) * d, cy + math.sin(a) * d * 0.75, r.uniform(5, 13),
                (0.85, 0.95, 1.0, r.uniform(0.5, 1)))

    # Obsession grande a socar a rocha, braços em brasa
    S.set_scale(3.4)
    gy = BOT
    lean = 32
    reach = math.sin(math.radians(lean)) * S.TORSO + 0.9 * (S.UPPER + S.FORE)
    xh = FACE + 10 - reach
    chest = gy - 44 * S.K - math.cos(math.radians(lean)) * S.TORSO + 16 * S.K
    pose = S.punch_pose(gy, xh, 0.08, (FACE + 10, chest), lean=lean)
    hx, hy = pose["neck"]
    rg = cairo.RadialGradient(hx, hy, 20, hx, hy, 520)
    rg.add_color_stop_rgba(0, 1.0, 0.35, 0.08, 0.45)
    rg.add_color_stop_rgba(1, 1.0, 0.35, 0.08, 0)
    ctx.set_source(rg)
    ctx.paint()
    S.draw_figure(ctx, pose, color=PURPLE, glow=(*PURPLE, 1.3), gctx=gctx)
    S.draw_figure(gctx, pose, color=tuple(c * 0.7 for c in PURPLE), width=9 * S.K, core=0)
    for c, wdt, rgba in ((gctx, 12 * S.K, (1.0, 0.45, 0.08, 1)), (ctx, 4.4 * S.K, (1.0, 0.62, 0.22, 1)),
                         (ctx, 1.9 * S.K, (1.0, 0.93, 0.68, 1))):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*rgba)
        c.set_line_width(wdt)
        for sd in ("L", "R"):
            c.move_to(*pose["neck"])
            c.line_to(*pose["elb" + sd])
            c.line_to(*pose["hand" + sd])
        c.stroke()
    for _ in range(120):                       # brasas das mãos
        hxx, hyy = pose["handR"] if r.random() < 0.5 else pose["handL"]
        x, y = hxx + r.gauss(-30, 70), hyy + r.gauss(-20, 70)
        s = r.uniform(1.5, 5)
        for c, k in ((ctx, 1), (gctx, 1.6)):
            c.set_source_rgba(1, 0.4 + r.uniform(0, 0.4), 0.15, r.uniform(0.4, 1))
            c.arc(x, y, s * k, 0, 6.29)
            c.fill()
    add_glow(surf, glow, scale=2, radius=7, gain=1.6)
    scratch = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    for gx, gy, gs, ga in gems:                # diamantes nítidos por cima do brilho
        draw_gem(ctx, scratch, gx, gy, gs, ga, 1.0, 0.0)

    # título
    outlined(ctx, "WHO REACHES", W / 2, 330, 150, (0.93, 0.93, 0.93))
    outlined(ctx, "THE", W / 2, 480, 120, (0.93, 0.93, 0.93))
    tg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    draw_text(cairo.Context(tg), "DIAMONDS?", W / 2, 680, 190, (*GOLD, 1), 5, "center")
    add_glow(surf, tg, scale=2, radius=14, gain=0.9)
    outlined(ctx, "DIAMONDS?", W / 2, 680, 190, GOLD, spacing=5)
    draw_text(ctx, "ONLY ONE NEVER STOPS", W / 2, 775, 54, (0.86, 0.55, 1.0, 1), 6, "center")
    draw_text(ctx, "@ThePsychArena", 40, 1880, 34, (0.9, 0.9, 0.92, 0.75), 2)

    png = OUT.replace(".jpg", "_tmp.png")
    surf.write_to_png(png)
    from PIL import Image
    Image.open(png).convert("RGB").save(OUT, quality=90, optimize=True)
    os.remove(png)
    print(OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
