"""Estilo 2 (natural): rótulos de nome a flutuar por cima da cabeça e falas curtas (#020 escadas).

Estilo da referência das escadas: MAIÚSCULAS, sans-serif muito negrito e largo (Inter Display Black), com
espaçamento entre letras, pequeno, sombra escura suave por baixo; uma cor por personagem. As falas usam a mesma
família, um pouco menores, por cima do nome, sem balões (aparecem com um pequeno 'pop' e desaparecem depressa).
Desenhar em coordenadas do ECRÃ (depois de `ctx.restore()` da câmara), com `cam.to_screen(*rig.head_top(J))`.
"""
import math

import cairo

FONT = "Inter Display Black"
TEAL = (0.36, 0.86, 0.70)
WHITE = (0.97, 0.97, 0.95)
ORANGE_RED = (1.0, 0.40, 0.22)
BLUE = (0.30, 0.55, 1.0)


def measure(ctx, s, size, spacing, font=FONT):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    return sum(ctx.text_extents(ch).x_advance + spacing for ch in s) - spacing


def _glyphs(ctx, s, x, y, size, spacing, font=FONT):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    w = measure(ctx, s, size, spacing, font)
    xx = x - w / 2
    ctx.new_path()
    for ch in s:
        ctx.move_to(xx, y)
        ctx.text_path(ch)
        xx += ctx.text_extents(ch).x_advance + spacing
    return w


def tag(ctx, s, x, y, rgb, size=34, a=1.0, spacing=None, scale=1.0, xmin=60, xmax=880):
    """Texto centrado em x com a base em y; sombra escura suave. Mantém-se dentro de [xmin, xmax]."""
    if a <= 0.01:
        return
    spacing = size * 0.12 if spacing is None else spacing
    w = measure(ctx, s, size, spacing) * scale
    x = min(max(x, xmin + w / 2), xmax - w / 2)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    # sombra suave (várias passagens desfocadas à mão)
    for (dx, dy, lw, al) in ((0, 4, 14, 0.10), (0, 3, 9, 0.16), (0, 2, 5, 0.30)):
        _glyphs(ctx, s, dx, dy, size, spacing)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(lw)
        ctx.set_source_rgba(0, 0, 0, al * a)
        ctx.stroke_preserve()
        ctx.fill()
    _glyphs(ctx, s, 0, 0, size, spacing)
    ctx.set_source_rgba(*rgb, a)
    ctx.fill()
    ctx.restore()


def pop(t, t0, t1, fade_in=0.12, fade_out=0.16):
    """(alfa, escala) de uma fala visível em [t0, t1]."""
    if t < t0 or t > t1:
        return 0.0, 1.0
    u = (t - t0) / fade_in
    if u < 1:
        k = 1 - (1 - u) ** 3
        s = 0.82 + 0.18 * k + 0.06 * math.sin(math.pi * u)
        return k, s
    v = (t1 - t) / fade_out
    if v < 1:
        return max(0.0, v), 1.0
    return 1.0, 1.0
