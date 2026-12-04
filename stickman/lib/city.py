"""Cidade em parallax para corridas em faixas (do #004 run, agora em néon e a pulsar com a música).

    city = City(seed, gy, lh, col)
    city.sky(ctx, gctx, bg, pulse, beat_i)      # céu, prédios (2 camadas), janelas a piscar à batida, candeeiros
    city.road(ctx, gctx, scroll, pulse)          # estrada, tracejado, linha do chão com brilho
    city.speed_lines(ctx, gctx, scroll, alpha)   # riscos de velocidade (alpha já com a batida)

bg = deslocamento do fundo (px), scroll = deslocamento do chão (px). pulse 0..1 (pico na batida);
beat_i = índice da batida (as janelas alternam em dois grupos, um em cada batida).
"""
import math
import random

import cairo

from .core import W

SKY_TW = 1500


class City:
    def __init__(self, seed, gy, lh, col, n_lines=16):
        self.gy, self.lh, self.col = gy, lh, col
        self.far = self._layer(seed, False)
        self.near = self._layer(seed + 100, True)
        r = random.Random(seed + 7)
        self.lines = [dict(x0=r.uniform(0, W + 500), y=r.uniform(16, gy - 8), len=r.uniform(70, 230),
                           m=r.uniform(2.2, 3.6)) for _ in range(n_lines)]

    def _layer(self, seed, near):
        """Prédios + 2 grupos de janelas + aro néon dos telhados (superfícies separadas para piscar)."""
        r = random.Random(seed)
        gy, lh, col = self.gy, self.lh, self.col
        h = int(gy) + 2
        mk = lambda: cairo.ImageSurface(cairo.FORMAT_ARGB32, SKY_TW, h)
        body, winA, winB, rim = mk(), mk(), mk(), mk()
        cb, ca, cB, cr = (cairo.Context(s) for s in (body, winA, winB, rim))
        x = 0
        while x < SKY_TW:
            w = r.uniform(70, 150) if near else r.uniform(40, 110)
            bh = r.uniform(24, 0.34 * lh) if near else r.uniform(40, 0.56 * lh)
            if near and r.random() < 0.3:
                x += r.uniform(30, 90)
            cb.set_source_rgba(*((0.06, 0.065, 0.09) if near else (0.032, 0.035, 0.055)), 1)
            cb.rectangle(x, gy - bh, w - 4, bh)
            cb.fill()
            cr.set_source_rgba(*col, 0.9 if near else 0.6)
            cr.set_line_width(1.6)
            cr.move_to(x, gy)
            cr.line_to(x, gy - bh)
            cr.line_to(x + w - 4, gy - bh)
            cr.line_to(x + w - 4, gy)
            cr.stroke()
            for _ in range(int(w * bh / 800)):
                if r.random() < 0.55:
                    c = ca if r.random() < 0.5 else cB
                    warm = r.random() < 0.6
                    rgb = (1.0, 0.82, 0.52) if warm else tuple(v * 0.6 + 0.4 for v in col)
                    c.set_source_rgba(*rgb, r.uniform(0.35, 0.9) if near else r.uniform(0.25, 0.6))
                    ww = 5 if near else 3
                    c.rectangle(x + r.uniform(4, w - 10), gy - r.uniform(8, bh - 6), ww, ww + 1)
                    c.fill()
            x += w
        return dict(body=body, winA=winA, winB=winB, rim=rim)

    def _tile(self, c, surf, bg, fac, alpha=1.0):
        ox = -((bg * fac) % SKY_TW)
        for k in range(2):
            c.set_source_surface(surf, ox + k * SKY_TW, 0)
            c.paint_with_alpha(alpha) if alpha < 1 else c.paint()

    def sky(self, ctx, gctx, bg, pulse, beat_i, lamp_sp=330):
        gy, lh, col = self.gy, self.lh, self.col
        lg = cairo.LinearGradient(0, 0, 0, gy)
        lg.add_color_stop_rgba(0, 0.0, 0.0, 0.0, 1)
        lg.add_color_stop_rgba(1, col[0] * 0.11, col[1] * 0.11, col[2] * 0.11, 1)
        ctx.set_source(lg)
        ctx.rectangle(0, 0, W, gy)
        ctx.fill()
        on = beat_i % 2 == 0
        for L, fac, base in ((self.far, 0.10, 0.45), (self.near, 0.28, 0.7)):
            self._tile(ctx, L["body"], bg, fac)
            pa = (0.55 + 0.45 * pulse) if on else 0.55
            pb = 0.55 if on else (0.55 + 0.45 * pulse)
            self._tile(ctx, L["winA"], bg, fac, base * pa)
            self._tile(ctx, L["winB"], bg, fac, base * pb)
            self._tile(ctx, L["rim"], bg, fac, (0.10 + 0.25 * pulse) * base)
            self._tile(gctx, L["rim"], bg, fac, (0.05 + 0.40 * pulse) * base)
            self._tile(gctx, L["winA" if on else "winB"], bg, fac, 0.5 * pulse * base)
        # candeeiros (parallax 0,6): a luz bate com a música
        ox = -((bg * 0.6) % lamp_sp)
        for k in range(-1, int(W / lamp_sp) + 2):
            x = ox + k * lamp_sp
            top = gy - 0.55 * lh
            ctx.set_source_rgba(0.17, 0.17, 0.2, 1)
            ctx.set_line_width(3)
            ctx.move_to(x, gy)
            ctx.line_to(x, top)
            ctx.line_to(x + 18, top)
            ctx.stroke()
            a = 0.12 + 0.16 * pulse
            rg = cairo.RadialGradient(x + 18, top + 4, 0, x + 18, top + 4, 80)
            rg.add_color_stop_rgba(0, 1.0, 0.9, 0.7, a)
            rg.add_color_stop_rgba(1, 1.0, 0.9, 0.7, 0)
            ctx.set_source(rg)
            ctx.arc(x + 18, top + 4, 80, 0, 2 * math.pi)
            ctx.fill()
            gctx.set_source_rgba(1.0, 0.88, 0.65, 0.4 + 0.5 * pulse)
            gctx.arc(x + 18, top + 5, 5 + 2 * pulse, 0, 2 * math.pi)
            gctx.fill()
            ctx.set_source_rgba(1.0, 0.95, 0.85, 0.9)
            ctx.arc(x + 18, top + 5, 2.6, 0, 2 * math.pi)
            ctx.fill()

    def road(self, ctx, gctx, scroll, pulse):
        gy, lh, col = self.gy, self.lh, self.col
        lg = cairo.LinearGradient(0, gy, 0, lh)
        lg.add_color_stop_rgba(0, 0.06, 0.06, 0.075, 1)
        lg.add_color_stop_rgba(1, 0.015, 0.015, 0.02, 1)
        ctx.set_source(lg)
        ctx.rectangle(0, gy, W, lh - gy)
        ctx.fill()
        ox = -(scroll % 80)
        ctx.set_source_rgba(0.85, 0.85, 0.85, 0.18 + 0.12 * pulse)
        for k in range(-1, int(W / 80) + 2):
            ctx.rectangle(ox + k * 80, gy + 16, 30, 3)
        ctx.fill()
        ox = -((scroll * 1.35) % 140)
        ctx.set_source_rgba(0.6, 0.6, 0.65, 0.08)
        for k in range(-1, int(W / 140) + 2):
            ctx.rectangle(ox + k * 140, lh - 20, 60, 2)
        ctx.fill()
        ctx.set_source_rgba(0.85, 0.85, 0.88, 0.5 + 0.3 * pulse)
        ctx.set_line_width(2)
        ctx.move_to(0, gy)
        ctx.line_to(W, gy)
        ctx.stroke()
        gctx.set_source_rgba(*col, 0.25 + 0.55 * pulse)
        gctx.set_line_width(6)
        gctx.move_to(0, gy)
        gctx.line_to(W, gy)
        gctx.stroke()

    def speed_lines(self, ctx, gctx, scroll, alpha):
        if alpha <= 0.01:
            return
        col = self.col
        for s in self.lines:
            x = (s["x0"] - scroll * s["m"]) % (W + 500) - 250
            for c, a, wd in ((gctx, 0.4, 4), (ctx, 0.25, 1.6)):
                lgr = cairo.LinearGradient(x, 0, x + s["len"], 0)
                lgr.add_color_stop_rgba(0, *col, min(1, a * alpha))
                lgr.add_color_stop_rgba(1, *col, 0)
                c.set_source(lgr)
                c.set_line_width(wd)
                c.move_to(x, s["y"])
                c.line_to(x + s["len"], s["y"])
                c.stroke()
