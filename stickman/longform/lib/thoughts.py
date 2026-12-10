"""Texto da cabeça da personagem por cima do frame final (em coordenadas de ecrã 1920x1080).

Tipos:
- "mind"    : o que ELE pensa — branco, letra manuscrita (Caveat), com sombra; aparece a escrever-se.
- "voice"   : a voz interior (o vilão) — laranja, itálico, minúsculas.
- "whisper" : sussurros pequenos e meio transparentes da voz interior, a flutuar (usar vários ao mesmo tempo).
Cada item: dict(t0, t1, text, x, y, kind, size=None, strike=None, align="left")
  strike = instante em que um traço branco risca a frase (a voz perde força).
"""
import math

import cairo

from . import gfx

ORANGE = (1.0, 0.6, 0.28)
STYLE = {
    "mind": dict(font="Caveat SemiBold", italic=False, size=58, rgb=(1, 1, 1), alpha=1.0),
    "voice": dict(font="Inter Light", italic=True, size=46, rgb=ORANGE, alpha=1.0),
    "whisper": dict(font="Inter Light", italic=True, size=30, rgb=ORANGE, alpha=0.5),
}


def _ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def _text_width(c, s, font, italic, size):
    c.select_font_face(font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    return c.text_extents(s).x_advance


def draw(surface, t, items):
    c = cairo.Context(surface)
    for it in items:
        t0, t1 = it["t0"], it["t1"]
        if not (t0 <= t <= t1 + 0.4):
            continue
        st = STYLE[it["kind"]]
        size = it.get("size") or st["size"]
        a_in = _ease((t - t0) / 0.18)
        a_out = 1 - _ease((t - t1) / 0.4)
        a = st["alpha"] * min(a_in, a_out)
        if a <= 0:
            continue
        txt = it["text"]
        if it["kind"] == "mind":  # escreve-se depressa (como um pensamento a formar-se)
            n = max(1, int((t - t0) * 38))
            txt = txt[:n]
        drift = -14 * _ease((t - t0) / max(0.1, t1 - t0)) if it["kind"] != "mind" else 0
        if it["kind"] == "whisper":
            drift += 6 * math.sin(t * 1.7 + it["x"] * 0.01)
        x, y = it["x"], it["y"] + drift
        w = _text_width(c, it["text"], st["font"], st["italic"], size)
        if it.get("align") == "center":
            x -= w / 2
        elif it.get("align") == "right":
            x -= w
        sc = 0.9 + 0.1 * _ease((t - t0) / 0.2)
        strike = it.get("strike")
        rgb = st["rgb"]
        if strike is not None and t > strike + 0.25:  # depois de riscada, a voz perde a cor
            k = _ease((t - strike - 0.25) / 0.5)
            rgb = tuple(v * (1 - k) + 0.55 * k for v in rgb)
            a *= 1 - 0.35 * k
        c.save()
        c.translate(x, y); c.scale(sc, sc); c.translate(-x, -y)
        # sombra suave para se ler sobre qualquer fundo
        for o in (3, 1.5):
            gfx.label(c, txt, x + o, y + o, size, (0, 0, 0, 0.45 * a), font=st["font"], italic=st["italic"])
        gfx.label(c, txt, x, y, size, (*rgb, a), font=st["font"], italic=st["italic"])
        if strike is not None and t > strike:
            k = _ease((t - strike) / 0.25)
            yy = y - size * 0.3
            gfx.line(c, [(x - 6, yy + 3), (x - 6 + (w + 12) * k, yy - 3)], max(4, size * 0.09), (1, 1, 1, a))
        c.restore()
    return surface


def M(t0, t1, text, x, y, **kw):
    return dict(t0=t0, t1=t1, text=text, x=x, y=y, kind="mind", **kw)


def V(t0, t1, text, x, y, **kw):
    return dict(t0=t0, t1=t1, text=text, x=x, y=y, kind="voice", **kw)


def Wh(t0, t1, text, x, y, **kw):
    return dict(t0=t0, t1=t1, text=text, x=x, y=y, kind="whisper", **kw)
