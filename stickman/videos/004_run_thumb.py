"""Capa (thumbnail) do Stickman #004 "Who runs the most miles in a year?" — 1080x1920, tudo por código.

    python3 stickman/videos/004_run_thumb.py   # -> stickman/out/004_thumb.jpg
"""
import math
import os
import random
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import H, W, draw_text, ensure_font  # noqa: E402
from lib.fx import add_glow, twinkle  # noqa: E402
from lib import stick as S  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from importlib import import_module  # noqa: E402

outlined = import_module("001_climb_thumb").outlined

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out", "004_thumb.jpg")
GOLD = (0.95, 0.72, 0.28)
CYAN = (0.12, 0.80, 1.0)
GY = 1580                       # estrada


def skyline(ctx, r, base, hmax, wr, col, win_a):
    x = -20
    while x < W + 20:
        w = r.uniform(*wr)
        bh = r.uniform(hmax * 0.3, hmax)
        ctx.set_source_rgba(*col, 1)
        ctx.rectangle(x, base - bh, w - 6, bh)
        ctx.fill()
        for _ in range(int(w * bh / 1800)):
            if r.random() < 0.5:
                ctx.set_source_rgba(0.9, 0.8, 0.55, r.uniform(0.3, 1) * win_a)
                ctx.rectangle(x + r.uniform(6, w - 18), base - r.uniform(12, bh - 10), 8, 10)
                ctx.fill()
        x += w


def main():
    ensure_font()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    r = random.Random(4)

    lg = cairo.LinearGradient(0, 0, 0, GY)
    lg.add_color_stop_rgba(0, 0, 0, 0, 1)
    lg.add_color_stop_rgba(1, 0.02, 0.07, 0.10, 1)
    ctx.set_source(lg)
    ctx.paint()
    skyline(ctx, r, GY, 640, (90, 200), (0.05, 0.055, 0.08), 0.15)
    skyline(ctx, r, GY, 380, (150, 280), (0.095, 0.105, 0.14), 0.28)
    for k in range(4):                                    # candeeiros
        x = 80 + k * 310
        top = GY - 560
        ctx.set_source_rgba(0.2, 0.2, 0.24, 1)
        ctx.set_line_width(7)
        ctx.move_to(x, GY)
        ctx.line_to(x, top)
        ctx.line_to(x + 40, top)
        ctx.stroke()
        rg = cairo.RadialGradient(x + 40, top + 10, 0, x + 40, top + 10, 170)
        rg.add_color_stop_rgba(0, 1, 0.9, 0.7, 0.22)
        rg.add_color_stop_rgba(1, 1, 0.9, 0.7, 0)
        ctx.set_source(rg)
        ctx.arc(x + 40, top + 10, 170, 0, 6.29)
        ctx.fill()
        gctx.set_source_rgba(1, 0.88, 0.65, 0.8)
        gctx.arc(x + 40, top + 12, 12, 0, 6.29)
        gctx.fill()
    ctx.set_source_rgba(0.06, 0.06, 0.07, 1)               # estrada
    ctx.rectangle(0, GY, W, H - GY)
    ctx.fill()
    ctx.set_source_rgba(0.85, 0.85, 0.85, 0.25)
    for k in range(7):
        ctx.rectangle(k * 180 - 40, GY + 50, 80, 8)
    ctx.fill()

    # luz da meta atrás do corredor
    cx, cy = 600, 1250
    rad = cairo.RadialGradient(cx, cy, 0, cx, cy, 720)
    rad.add_color_stop_rgba(0, 0.95, 0.98, 1.0, 0.75)
    rad.add_color_stop_rgba(0.15, 0.72, 0.88, 1.0, 0.45)
    rad.add_color_stop_rgba(0.55, 0.35, 0.55, 0.95, 0.15)
    rad.add_color_stop_rgba(1, 0.2, 0.3, 0.7, 0)
    ctx.set_source(rad)
    ctx.paint()

    # linhas de velocidade
    for _ in range(40):
        y = r.uniform(950, GY - 10)
        x = r.uniform(-200, 700)
        ln = r.uniform(120, 420)
        for c, a, wd in ((gctx, 0.18, 5), (ctx, 0.5, 3)):
            g = cairo.LinearGradient(x, 0, x + ln, 0)
            g.add_color_stop_rgba(0, *CYAN, 0)
            g.add_color_stop_rgba(1, *CYAN, a)
            c.set_source(g)
            c.set_line_width(wd)
            c.move_to(x, y)
            c.line_to(x + ln, y)
            c.stroke()

    # Discipline grande a correr
    S.set_scale(4.6)
    pose = S.run_pose(GY, 560, 0.55 * 2 * math.pi, lean=16)
    S.draw_figure(ctx, pose, color=CYAN, glow=(*CYAN, 0.9), gctx=gctx, width=4.2 * S.K)
    for _ in range(140):
        px, py = S.limb_point(pose, r.random(), r.random())
        x, y = px - abs(r.gauss(60, 120)), py + r.gauss(0, 30)
        s = r.uniform(1.5, 5)
        for c, k in ((ctx, 1),):
            c.set_source_rgba(*CYAN, r.uniform(0.4, 1))
            c.arc(x, y, s * k, 0, 6.29)
            c.fill()
    for _ in range(26):
        a, d = r.uniform(0, 6.28), r.uniform(120, 620)
        twinkle(ctx, cx + math.cos(a) * d, cy + math.sin(a) * d * 0.7, r.uniform(6, 14),
                (0.85, 0.95, 1.0, r.uniform(0.5, 1)))
    add_glow(surf, glow, scale=2, radius=6, gain=1.1)

    # texto
    outlined(ctx, "WHO RUNS", W / 2, 300, 160, (0.93, 0.93, 0.93))
    outlined(ctx, "THE MOST", W / 2, 470, 150, (0.93, 0.93, 0.93))
    tg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    draw_text(cairo.Context(tg), "MILES?", W / 2, 690, 220, (*GOLD, 1), 5, "center")
    add_glow(surf, tg, scale=2, radius=14, gain=0.9)
    outlined(ctx, "MILES?", W / 2, 690, 220, GOLD, spacing=5)
    draw_text(ctx, "ONE YEAR. ONLY ONE FINISHES.", W / 2, 790, 50, (0.55, 0.9, 1.0, 1), 5, "center")
    draw_text(ctx, "@ThePsychArena", 40, 1880, 34, (0.9, 0.9, 0.92, 0.75), 2)

    png = OUT.replace(".jpg", "_tmp.png")
    surf.write_to_png(png)
    from PIL import Image
    Image.open(png).convert("RGB").save(OUT, quality=90, optimize=True)
    os.remove(png)
    print(OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
