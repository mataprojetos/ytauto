"""Correntes de néon (#017 chains): corrente com elos alternados, bloco de âncora, elos a voar e luz "FREEDOM".

Tudo em coordenadas do mundo; `ctx` = cena, `gctx` = camada de brilho (desfocada depois com add_glow_hq).
"""
import math
import random

import cairo

from lib.core import THIN, draw_text, text_width


def _chaikin(pts, it=2):
    for _ in range(it):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            out.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        out.append(pts[-1])
        pts = out
    return pts


def span(a, b, sag=0.0, tremble=0.0, t=0.0, n=14, floor=None):
    """Pontos de uma corrente de a a b com barriga `sag` (px, para baixo) e vibração perpendicular `tremble`."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    pts = []
    for i in range(n + 1):
        u = i / n
        s = 4 * u * (1 - u)
        x = a[0] + dx * u
        y = a[1] + dy * u + sag * s
        if tremble:
            w = tremble * s * math.sin(t * 71 + u * 9.0)
            x, y = x + nx * w, y + ny * w
        if floor is not None:
            y = min(y, floor - 3)
        pts.append((x, y))
    return pts


def along_floor(a, b, floor, rise=36):
    """De a (ponto alto) desce ao chão, segue pelo chão e sobe para b: corrente arrastada até ao bloco."""
    fy = floor - 3
    d = 1 if b[0] > a[0] else -1
    pts = [a, (a[0] + d * 6, min(fy, a[1] + rise * 0.6)), (a[0] + d * rise, fy),
           (b[0] - d * rise, fy), (b[0] - d * 6, min(fy, b[1] + rise * 0.6)), b]
    if abs(b[0] - a[0]) < 2.2 * rise:
        pts = [a, ((a[0] + b[0]) / 2, fy), b]
    return _chaikin(pts, 2)


def _resample(pts, step):
    out = []
    acc = 0.0
    carry = 0.0
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg < 1e-6:
            continue
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        d = carry
        while d <= seg:
            u = d / seg
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, ang))
            d += step
        carry = d - seg
        acc += seg
    return out


def draw_chain(ctx, gctx, pts, col, thick=3.0, alpha=1.0, glow=0.6, phase=0.0):
    """Corrente de elos alternados (de frente = elipse, de lado = traço) ao longo da polilinha `pts`."""
    if alpha <= 0 or len(pts) < 2:
        return
    link = 4.4 * thick + 7
    items = _resample(pts, link * 0.78)
    lite = tuple(c + (1 - c) * 0.5 for c in col)
    w = max(1.4, thick * 0.75)
    k0 = int(phase)
    for i, (x, y, ang) in enumerate(items):
        face = (i + k0) % 2 == 0
        for c, mode in ((ctx, "dark"), (gctx, "glow"), (ctx, "col"), (ctx, "lite")):
            if c is None:
                continue
            c.save()
            c.translate(x, y)
            c.rotate(ang)
            if face:
                c.scale(link * 0.55, thick * 1.15 + 3.2)
                c.arc(0, 0, 1, 0, 2 * math.pi)
                c.restore()
            else:
                c.move_to(-link * 0.55, 0)
                c.line_to(link * 0.55, 0)
                c.restore()
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            if mode == "dark":
                c.set_source_rgba(0, 0, 0, 0.8 * alpha)
                c.set_line_width(w + 4.5)
            elif mode == "glow":
                c.set_source_rgba(*col, glow * alpha)
                c.set_line_width(w * 2.6)
            elif mode == "col":
                c.set_source_rgba(*col, alpha)
                c.set_line_width(w)
            else:
                c.set_source_rgba(*lite, alpha)
                c.set_line_width(w * 0.4)
            c.stroke()


def draw_block(ctx, gctx, x, floor, w, h, col, pulse=0.0, rings=()):
    """Bloco de âncora (betão escuro com aro néon) assente no chão; argolas nos pontos `rings`."""
    x0, y0 = x - w / 2, floor - h
    g = cairo.LinearGradient(0, y0, 0, floor)
    g.add_color_stop_rgb(0, 0.09, 0.09, 0.11)
    g.add_color_stop_rgb(1, 0.03, 0.03, 0.04)
    ctx.rectangle(x0, y0, w, h)
    ctx.set_source(g)
    ctx.fill()
    for c, wd, a in ((gctx, 6, 0.35 + 0.3 * pulse), (ctx, 2.2, 0.9)):
        c.rectangle(x0, y0, w, h)
        c.set_source_rgba(*col, a)
        c.set_line_width(wd)
        c.stroke()
    ctx.set_source_rgba(*col, 0.25)
    ctx.set_line_width(1.2)
    for k in (0.33, 0.66):                                   # juntas
        ctx.move_to(x0 + 6, y0 + h * k)
        ctx.line_to(x0 + w - 6, y0 + h * k)
    ctx.stroke()
    for rx, ry in rings:
        for c, wd, a in ((gctx, 5, 0.5), (ctx, 2.4, 1.0)):
            c.arc(rx, ry, 7, 0, 2 * math.pi)
            c.set_source_rgba(*col, a)
            c.set_line_width(wd)
            c.stroke()


def freedom_light(ctx, gctx, x, floor, k, t, pulse=0.0, height=560, label_a=1.0, label_max_x=905):
    """Luz dourada vertical ("porta" de luz) com poça no chão e etiqueta FREEDOM por cima."""
    if k <= 0:
        return
    gold = (1.0, 0.80, 0.36)
    top = floor - height
    cy = floor - height * 0.45
    rg = cairo.RadialGradient(x, cy, 0, x, cy, 520 + 160 * k)
    rg.add_color_stop_rgba(0, 1, 0.86, 0.55, 0.13 * k)
    rg.add_color_stop_rgba(0.5, 1, 0.72, 0.30, 0.07 * k)
    rg.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
    ctx.set_source(rg)
    ctx.paint()
    hw = 34 + 10 * k + 4 * pulse
    lg = cairo.LinearGradient(x - hw * 2.2, 0, x + hw * 2.2, 0)
    lg.add_color_stop_rgba(0, *gold, 0)
    lg.add_color_stop_rgba(0.3, *gold, 0.20 * k)
    lg.add_color_stop_rgba(0.5, 1, 0.92, 0.72, min(0.7, 0.6 * k))
    lg.add_color_stop_rgba(0.7, *gold, 0.20 * k)
    lg.add_color_stop_rgba(1, *gold, 0)
    vg = cairo.LinearGradient(0, top - 60, 0, floor)
    ctx.save()
    ctx.rectangle(x - hw * 2.2, top - 80, hw * 4.4, floor - top + 80)
    ctx.clip()
    ctx.set_source(lg)
    ctx.mask(_vmask(vg))
    ctx.restore()
    # núcleo para a camada de brilho
    gctx.save()
    gctx.rectangle(x - hw * 0.5, top, hw, floor - top)
    gctx.set_source_rgba(*gold, 0.22 * k)
    gctx.fill()
    gctx.restore()
    # poça de luz no chão
    ctx.save()
    ctx.translate(x, floor)
    ctx.scale(1, 0.12)
    pg = cairo.RadialGradient(0, 0, 0, 0, 0, 420)
    pg.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.45 * k)
    pg.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
    ctx.set_source(pg)
    ctx.arc(0, 0, 420, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()
    # poeira de luz a subir
    r = random.Random(5)
    for i in range(26):
        sp = r.uniform(30, 90)
        y = floor - ((t * sp + r.uniform(0, height)) % height)
        xx = x + r.uniform(-hw * 1.6, hw * 1.6) + 6 * math.sin(t * 1.3 + i)
        a = 0.5 * k * r.uniform(0.4, 1) * (1 - (floor - y) / height)
        ctx.arc(xx, y, r.uniform(1, 2.4), 0, 2 * math.pi)
        ctx.set_source_rgba(1, 0.92, 0.7, a)
        ctx.fill()
    if label_a > 0:
        size, sp = 26, 9
        wdt = text_width(ctx, "FREEDOM", size, sp, THIN)
        lx = min(x, label_max_x - wdt / 2)
        for c, a in ((gctx, 0.5), (ctx, 1.0)):
            draw_text(c, "FREEDOM", lx + sp / 2, top - 26, size, (1, 0.88, 0.55, a * label_a * min(1, 0.4 + k)),
                      sp, "center", font=THIN)


def _vmask(vg):
    vg.add_color_stop_rgba(0, 0, 0, 0, 0)
    vg.add_color_stop_rgba(0.18, 0, 0, 0, 1)
    vg.add_color_stop_rgba(1, 0, 0, 0, 1)
    return vg


def snap_ring(ctx, gctx, x, y, u, col):
    """Estalo de uma corrente a rebentar: anel fino na cor da corrente, sem clarão branco."""
    if not 0 <= u < 1:
        return
    r = 14 + 70 * (1 - (1 - u) ** 2)
    a = (1 - u) ** 1.5
    for c, wd, k in ((gctx, 6, 0.35), (ctx, 2.0, 0.7)):
        c.arc(x, y, r, 0, 2 * math.pi)
        c.set_source_rgba(*col, k * a)
        c.set_line_width(wd * (1 - 0.5 * u))
        c.stroke()


class Links:
    """Elos soltos a voar (quando uma corrente rebenta): rodam, caem e saltam no chão."""

    def __init__(self, seed=0):
        self.rnd = random.Random(seed)
        self.items = []

    def emit(self, x, y, n, col, thick=3.0, vx=(-380, 380), vy=(-520, -80)):
        r = self.rnd
        for _ in range(n):
            self.items.append(dict(x=x, y=y, vx=r.uniform(*vx), vy=r.uniform(*vy), rot=r.uniform(0, 6.3),
                                   w=r.uniform(-14, 14), col=col, th=thick * r.uniform(0.8, 1.1),
                                   age=0.0, life=r.uniform(0.9, 1.6)))

    def step(self, dt, floor):
        keep = []
        for p in self.items:
            p["age"] += dt
            if p["age"] > p["life"]:
                continue
            p["vy"] += 1500 * dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["rot"] += p["w"] * dt
            if p["y"] > floor - 4:
                p["y"] = floor - 4
                p["vy"] *= -0.35
                p["vx"] *= 0.6
                p["w"] *= 0.5
            keep.append(p)
        self.items = keep

    def draw(self, ctx, gctx):
        for p in self.items:
            a = min(1.0, 3 * (1 - p["age"] / p["life"]))
            link = 4.4 * p["th"] + 7
            for c, mode in ((ctx, "dark"), (gctx, "glow"), (ctx, "col")):
                c.save()
                c.translate(p["x"], p["y"])
                c.rotate(p["rot"])
                c.scale(link * 0.55, p["th"] * 1.15 + 3.2)
                c.arc(0, 0, 1, 0, 2 * math.pi)
                c.restore()
                if mode == "dark":
                    c.set_source_rgba(0, 0, 0, 0.7 * a)
                    c.set_line_width(p["th"] + 4)
                elif mode == "glow":
                    c.set_source_rgba(*p["col"], 0.7 * a)
                    c.set_line_width(p["th"] * 2.4)
                else:
                    c.set_source_rgba(*p["col"], a)
                    c.set_line_width(max(1.4, p["th"] * 0.75))
                c.stroke()
