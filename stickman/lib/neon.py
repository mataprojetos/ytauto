"""Estilo NÉON (vídeo #005 crowd): fundo preto profundo, chão subtil com reflexo dos bonecos,
títulos finos espaçados em maiúsculas com contador "DAY N" por baixo, nomes pequenos por cima
de cada personagem e pensamentos curtos em itálico ao lado.

Fluxo por frame (ver videos/005_crowd.py):
    ctx/gctx  -> cena (bonecos, objetos) e halos;  fx.add_glow(surf, glow)
    reflect(surf, FLOOR)                           -> reflexo no chão
    neon_title / day_counter / name_tag / thought  -> texto por cima (sem reflexo)
"""
import math

import cairo

from .core import THIN, W, clamp, draw_text, text_width
from . import stick as S

INK = (0.012, 0.012, 0.018)           # preto profundo (ligeiramente azulado)

# cores por personagem (decisão do dono, #005)
WHITE = (0.97, 0.97, 1.0)
FEAR = (1.0, 0.17, 0.15)
DOUBT = (0.66, 0.34, 1.0)
PINK = (1.0, 0.36, 0.72)
ORANGE = (1.0, 0.55, 0.12)
BLUE = (0.25, 0.62, 1.0)
DISC_GOLD = (1.0, 0.82, 0.28)
OBS_GOLD = (1.0, 0.66, 0.0)


def background(ctx, floor_y, tint=(1, 1, 1), lift=0.0):
    """Preto profundo + vinheta muito leve perto do chão (onde a luz bate)."""
    ctx.set_source_rgb(*INK)
    ctx.paint()
    rg = cairo.RadialGradient(W / 2, floor_y, 0, W / 2, floor_y, 900)
    a = 0.035 + lift
    rg.add_color_stop_rgba(0, *tint, a)
    rg.add_color_stop_rgba(1, *tint, 0)
    ctx.set_source(rg)
    ctx.paint()


def floor(ctx, gctx, y, alpha=1.0, x0=0, x1=W):
    """Linha do chão fina, a desvanecer nas pontas, com um halo ténue."""
    lg = cairo.LinearGradient(x0, 0, x1, 0)
    for u, a in ((0, 0), (0.15, 0.22), (0.5, 0.30), (0.85, 0.22), (1, 0)):
        lg.add_color_stop_rgba(u, 0.85, 0.85, 0.9, a * alpha)
    ctx.set_source(lg)
    ctx.set_line_width(2)
    ctx.move_to(x0, y)
    ctx.line_to(x1, y)
    ctx.stroke()
    if gctx is not None:
        gctx.set_source(lg)
        gctx.set_line_width(5)
        gctx.move_to(x0, y)
        gctx.line_to(x1, y)
        gctx.stroke()


def reflect(surf, floor_y, depth=420, alpha=0.32, squash=0.85):
    """Reflexo da cena no chão: cópia invertida (e ligeiramente achatada) a desvanecer."""
    snap = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, int(floor_y))
    sc = cairo.Context(snap)
    sc.set_source_surface(surf, 0, 0)
    sc.paint()
    ctx = cairo.Context(surf)
    ctx.rectangle(0, floor_y + 2, W, depth)
    ctx.clip()
    ctx.translate(0, floor_y + 2)
    ctx.scale(1, -squash)
    ctx.translate(0, -floor_y)
    ctx.set_source_surface(snap, 0, 0)
    mask = cairo.LinearGradient(0, floor_y, 0, floor_y - depth / squash)
    mask.add_color_stop_rgba(0, 0, 0, 0, alpha)
    mask.add_color_stop_rgba(0.55, 0, 0, 0, alpha * 0.25)
    mask.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.mask(mask)


def _glow_text(ctx, gctx, txt, x, y, size, col, alpha, spacing, align, glow, italic=False, font=THIN, jitter=None,
               lite=0.35):
    if gctx is not None and glow > 0:
        draw_text(gctx, txt, x, y, size, (*col, alpha * glow), spacing, align, font=font, italic=italic)
    core = tuple(c + (1 - c) * lite for c in col)
    return draw_text(ctx, txt, x, y, size, (*core, alpha), spacing, align, jitter=jitter, font=font, italic=italic)


def neon_title(ctx, gctx, txt, y, size=46, col=WHITE, alpha=1.0, pulse=0.0, spacing=None, max_w=860):
    """Título de narração no topo: letra fina, maiúsculas, muito espaçada, centrado.
    pulse 0..1 (batida) dá um ligeiro crescimento e mais brilho."""
    spacing = size * 0.32 if spacing is None else spacing
    s = size * (1 + 0.035 * pulse)
    w = text_width(ctx, txt, s, spacing, THIN)
    if w > max_w:                       # títulos longos encolhem para caber (fora da coluna de botões)
        k = max_w / w
        s, spacing = s * k, spacing * k
    _glow_text(ctx, gctx, txt, W / 2 + spacing / 2, y, s, col, alpha, spacing, "center", 0.12 + 0.2 * pulse)


def day_counter(ctx, txt, y, alpha=1.0, size=22):
    draw_text(ctx, txt, W / 2 + 4, y, size, (0.62, 0.62, 0.66, 0.85 * alpha), size * 0.4, "center", font=THIN)


def name_tag(ctx, gctx, name, x, y, col, alpha=1.0, size=22):
    """Nome pequeno por cima da personagem (x = centro, y = linha de base)."""
    _glow_text(ctx, gctx, name, x, y, size, col, alpha, size * 0.18, "center", 0.25)


def thought(ctx, gctx, txt, x, y, col, alpha=1.0, size=34, scale=1.0, align="center", shake=0.0, rnd=None):
    """Pensamento curto em itálico (letra fina) na cor da personagem, com brilho."""
    if alpha <= 0:
        return
    jit = None
    if shake > 0 and rnd is not None:
        jit = lambda i: (rnd.uniform(-shake, shake), rnd.uniform(-shake, shake))
    for c in (ctx, gctx):
        if c is None:
            continue
        c.save()
        c.translate(x, y)
        c.scale(scale, scale)
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 3), (-2, 3)):     # contorno escuro (lê-se sobre luz)
        draw_text(ctx, txt, ox, oy, size, (0, 0, 0, 0.55 * alpha), 1.2, align, font=THIN, italic=True)
    _glow_text(ctx, gctx, txt, 0, 0, size, col, alpha, 1.2, align, 0.45, italic=True, jitter=jit, lite=0.1)
    for c in (ctx, gctx):
        if c is not None:
            c.restore()


def pop(age, dur=0.3):
    """Escala de entrada com ligeiro ressalto (0 -> 1)."""
    u = clamp(age / dur)
    k = 1.7
    return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2


# ---------- poses de empurrar, viradas para a esquerda ----------
def push_left(ground, xh, phase, target, lean=40, stride=15, lift=9, crouch=0.0):
    """push_pose espelhada: a empurrar algo à ESQUERDA (target = ponto das mãos)."""
    tx, ty = target
    p = S.push_pose(ground, xh, phase, (2 * xh - tx, ty), lean, stride, lift, crouch)
    return S.mirror(p, xh)


def kneel_push(gy, x, target, slide=0.0):
    """De joelhos, tronco inclinado, braços esticados a segurar algo à direita (a escorregar)."""
    K = S.K
    knee = (x + 4 * K, gy - 2 * K)
    foot = (x - 26 * K - 6 * K * slide, gy - 1 * K)
    hip = (x - 8 * K, gy - 27 * K)
    neck = (hip[0] + 30 * K, hip[1] - 22 * K)
    head = (neck[0] + 9 * K, neck[1] - 13 * K + 4 * K * slide)
    p = {"hip": hip, "neck": neck, "head": head, "kneeL": knee, "footL": foot,
         "kneeR": (knee[0] - 6 * K, knee[1]), "footR": (foot[0] - 8 * K, foot[1])}
    for name, dy in (("L", -6 * K), ("R", 5 * K)):
        elb, hand = S.ik2(neck, (target[0], target[1] + dy), S.UPPER, S.FORE, bend=1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def fall_back_right(gy, xh, u, flail=0.0):
    """Cair de costas para a DIREITA (u 0..1: de pé inclinado -> deitado)."""
    flat = lambda x: gy
    lying = S.mirror(S.fallen_pose(flat, xh, flail), xh)             # cabeça para a direita
    stand = S.stand_pose(flat, xh)
    stand["elbL"], stand["handL"] = (xh - 18 * S.K, stand["neck"][1] - 6 * S.K), (xh - 30 * S.K, stand["neck"][1] - 26 * S.K)
    stand["elbR"], stand["handR"] = (xh - 14 * S.K, stand["neck"][1] + 4 * S.K), (xh - 32 * S.K, stand["neck"][1] - 10 * S.K)
    return S.blend(stand, lying, clamp(u))
