"""Elementos de ecrã partilhados (vindos do #001): título com brilho, etiqueta da faixa e pensamentos
que nascem da cabeça, ficam por cima e caem para trás até ao chão."""
import math

import cairo

from .core import W, clamp, draw_text, lerp, text_width
from .fx import blur_surface
from . import stick as S

RED = (0.80, 0.14, 0.15)
GOLD = (0.86, 0.66, 0.30)


def make_title(parts, height, size=80, spacing=3.5, base=205, sx=0.94):
    """parts: [(texto, cor, brilho?)]. Devolve uma superfície W x height."""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, height)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, height)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    total = sum(text_width(ctx, p[0], size, spacing) for p in parts) * sx
    x = (W - total) / 2 / sx
    for c in (ctx, gctx):
        c.scale(sx, 1)
    for txt, col, glw in parts:
        draw_text(ctx, txt, x + 3, base + 4, size, (0, 0, 0, 0.6), spacing)
        if glw:
            draw_text(gctx, txt, x, base, size, (*col, 1.0), spacing)
        x += draw_text(ctx, txt, x, base, size, (*col, 1.0), spacing) + spacing
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, height)
    o = cairo.Context(out)
    o.set_source_surface(blur_surface(glow, 14), 0, 0)
    o.paint_with_alpha(0.9)
    o.set_source_surface(blur_surface(glow, 5), 0, 0)
    o.paint_with_alpha(0.5)
    o.set_source_surface(surf, 0, 0)
    o.paint()
    return out


def draw_label(ctx, name):
    """Triângulo + nome a vermelho no canto da faixa. Devolve a largura do nome."""
    ctx.move_to(14, 25)
    ctx.line_to(22, 30)
    ctx.line_to(14, 35)
    ctx.close_path()
    ctx.set_source_rgba(*RED, 0.9)
    ctx.fill()
    draw_text(ctx, name, 32, 40, 25, (0, 0, 0, 0.7), 2.4)
    return draw_text(ctx, name, 30, 38, 25, (*RED, 1.0), 2.4)


def ease_back(u):
    u = clamp(u)
    k = 1.9
    return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2


T_GROW, T_FALL, T_REST = 0.35, 0.55, 1.4


def t_hold(txt):
    return 1.45 + 0.03 * len(txt)


def draw_thoughts(ctx, gctx, thoughts, t, f, heads, g, rnd, fps, back=130, rise=44, col=None, pulse=0.0, drift=None):
    """thoughts: [(início, texto[, estilo])], estilo 'w' branco, 'r' vermelho, 'R' vermelho a tremer
    com brilho. heads: lista de posições da cabeça por frame. g(x): altura do chão.
    col: cor da personagem -> texto néon nessa cor (núcleo claro + halo em gctx); pulse (0..1, da
    batida) faz o texto vibrar e crescer ao BPM ('R' vibra mais).
    drift(t): deslocamento do chão (px) — o texto que cai acompanha o chão a deslizar (corrida)."""
    for item in thoughts:
        t0, txt = item[0], item[1]
        style = item[2] if len(item) > 2 else "w"
        hold = t_hold(txt)
        age = t - t0
        if age < 0 or age > T_GROW + hold + T_FALL + T_REST:
            continue
        size = 38 if style == "R" else 34
        alpha, ang = 1.0, 0.0
        head = heads[f]
        if age < T_GROW + hold:
            e = ease_back(age / T_GROW)
            sc = 0.12 + 0.88 * e
            x, y = head[0], head[1] - S.HEAD_R - 6 - rise * clamp(age / T_GROW)
        else:
            fs = min(f, int(round((t0 + T_GROW + hold) * fps)))
            hx, hy = heads[fs]
            p0 = (hx, hy - S.HEAD_R - 6 - rise)
            lx = hx - back
            ly = g(lx) - 3
            land_ang = math.atan2(g(lx + 6) - g(lx - 6), 12)
            u = (age - T_GROW - hold) / T_FALL
            if u < 1:
                x = lerp(p0[0], lx, u)
                y = lerp(p0[1], ly, u * u) - 14 * math.sin(math.pi * u) * (1 - u)
                ang = land_ang * u - 0.5 * math.sin(math.pi * u)
                sc = lerp(1.0, 0.85, u)
            else:
                r = age - T_GROW - hold - T_FALL
                x, y = lx, ly - 6 * abs(math.sin(r * 18)) * math.exp(-r * 9)
                ang, sc = land_ang, 0.85
                alpha = 1 - clamp((r - T_REST * 0.4) / (T_REST * 0.6))
            if drift is not None:
                x -= drift(t) - drift(t0 + T_GROW + hold)
        if col is not None:
            _neon_thought(ctx, gctx, txt, x, y, ang, sc, size, col, alpha, pulse, rnd, style == "R")
            continue
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(ang)
        ctx.scale(sc, sc)
        if style == "R":
            jit = lambda i: (rnd.uniform(-2.4, 2.4), rnd.uniform(-2.4, 2.4))
            draw_text(ctx, txt, 0, 0, size, (1, 0.22, 0.18, alpha), 3, "center", jitter=jit)
            gctx.save()
            gctx.translate(x, y)
            gctx.rotate(ang)
            gctx.scale(sc, sc)
            draw_text(gctx, txt, 0, 0, size, (1, 0.1, 0.06, 0.8 * alpha), 3, "center")
            gctx.restore()
        else:
            col = (0.95, 0.24, 0.20) if style == "r" else (0.95, 0.95, 0.95)
            draw_text(ctx, txt, 2, 3, size, (0, 0, 0, 0.7 * alpha), 2.4, "center")
            draw_text(ctx, txt, 0, 0, size, (*col, alpha), 2.4, "center")
        ctx.restore()


def _neon_thought(ctx, gctx, txt, x, y, ang, sc, size, col, alpha, pulse, rnd, strong):
    """Pensamento em néon na cor da personagem, a vibrar e a pulsar com a batida."""
    sc = sc * (1 + (0.16 if strong else 0.10) * pulse)
    amp = (1.6 if strong else 0.4) + (5.0 if strong else 3.0) * pulse
    jit = lambda i: (rnd.uniform(-amp, amp), rnd.uniform(-amp, amp))
    core = tuple(c + (1 - c) * 0.55 for c in col)
    sp = 3 if strong else 2.4
    for c, layers in ((gctx, [(col, (0.75 + 0.25 * pulse) * alpha)]),
                      (ctx, [((0, 0, 0), 0.6 * alpha), (col, alpha), (core, alpha)])):
        c.save()
        c.translate(x, y)
        c.rotate(ang)
        c.scale(sc, sc)
        for k, (rgb, a) in enumerate(layers):
            if c is ctx and k == 0:
                draw_text(c, txt, 2, 3, size, (*rgb, a), sp, "center")
            elif c is ctx and k == 2:   # núcleo claro, mais fino (texto ligeiramente menor por cima)
                c.save()
                c.translate(0, -size * 0.02)
                c.scale(0.985, 0.985)
                draw_text(c, txt, 0, 0, size, (*rgb, a * 0.55), sp, "center", jitter=jit)
                c.restore()
            else:
                draw_text(c, txt, 0, 0, size, (*rgb, a), sp, "center", jitter=jit)
        c.restore()


def fit_title(parts, max_w=900, size=78, spacing=3.5, height=260, base=205, sx=0.94):
    """make_title que encolhe a letra até o título caber em max_w (centrado)."""
    probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
    total = sum(text_width(probe, p[0], size, spacing) for p in parts) * sx
    if total > max_w:
        k = max_w / total
        size, spacing = size * k, spacing * k
    return make_title(parts, height, size, spacing, base, sx)


def draw_tag(ctx, name, x, y, alpha=1.0, size=22, col=RED):
    """Nome no estilo do canal (Oswald, vermelho, triângulo à esquerda), centrado em x, y = linha de base."""
    w = text_width(ctx, name, size, 2.2)
    x0 = x - (w + 14) / 2
    ctx.move_to(x0, y - size * 0.62)
    ctx.line_to(x0 + 7, y - size * 0.40)
    ctx.line_to(x0, y - size * 0.18)
    ctx.close_path()
    ctx.set_source_rgba(*col, 0.9 * alpha)
    ctx.fill()
    draw_text(ctx, name, x0 + 16, y + 2, size, (0, 0, 0, 0.75 * alpha), 2.2)
    draw_text(ctx, name, x0 + 14, y, size, (*col, alpha), 2.2)
    return w + 14
