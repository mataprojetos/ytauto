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

WHITE = (0.97, 0.97, 1.0)
# paleta do #005 v2 (o dono pediu cores diferentes do vídeo de referência):
# multidão em tons frios/"doentes", aliados em tons quentes e elétricos
YOU_GREEN = (0.30, 1.0, 0.52)
FEAR = (0.30, 0.62, 1.0)          # azul gelo
DOUBT = (0.46, 0.38, 1.0)         # índigo
SILVER = (0.74, 0.76, 0.84)       # What Will They Think: cinzento prata
TEAL = (0.0, 0.86, 0.80)          # Not Good Enough: verde-água
MOT_ORANGE = (1.0, 0.52, 0.10)    # Motivation
DISC_RED = (1.0, 0.16, 0.30)      # Discipline: vermelho elétrico
OBS_MAGENTA = (1.0, 0.24, 0.80)   # Obsession: magenta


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
    """Nome pequeno por cima da personagem (x = centro, y = linha de base), com contorno escuro (lê-se sobre luz)."""
    sp = size * 0.18
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1.5, -1.5), (1.5, 1.5), (1.5, -1.5), (-1.5, 1.5)):
        draw_text(ctx, name, x + ox, y + oy, size, (0, 0, 0, 0.75 * alpha), sp, "center", font=THIN)
    _glow_text(ctx, gctx, name, x, y, size, col, alpha, sp, "center", 0.25, lite=0.25)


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


# ---------- efeitos de impacto (drop) ----------
def lightning(ctx, gctx, x, y0, y1, col, alpha, rnd, width=7):
    """Relâmpago aos ziguezagues de (x, y0) a (x, y1), com ramificações curtas."""
    if alpha <= 0:
        return
    pts = [(x + rnd.uniform(-30, 30), y0)]
    n = 14
    for i in range(1, n + 1):
        yy = y0 + (y1 - y0) * i / n
        pts.append((x + rnd.uniform(-38, 38) * (1 - i / n * 0.7), yy))
    pts[-1] = (x, y1)
    branches = []
    for i in range(2, n - 2, 4):
        bx, by = pts[i]
        d = rnd.choice((-1, 1))
        branches.append([(bx, by), (bx + d * rnd.uniform(40, 90), by + rnd.uniform(30, 80)),
                         (bx + d * rnd.uniform(90, 150), by + rnd.uniform(80, 140))])
    for c, wd, rgba in ((gctx, width * 4, (*col, alpha)), (ctx, width, (*col, alpha)),
                        (ctx, width * 0.4, (1, 1, 1, alpha))):
        c.set_source_rgba(*rgba)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for path, k in [(pts, 1.0)] + [(b, 0.5) for b in branches]:
            c.set_line_width(wd * k)
            c.move_to(*path[0])
            for q in path[1:]:
                c.line_to(*q)
            c.stroke()


def shockwave(ctx, gctx, x, y, u, col, strength=1.0):
    """Onda de choque no chão: elipse achatada a crescer e a desvanecer (u 0..1)."""
    if not 0 <= u < 1:
        return
    rx = 40 + 1100 * strength * u ** 0.6
    ry = rx * 0.085
    a = (1 - u) ** 1.5
    for c, wd, al in ((gctx, 22 * (1 - u) + 4, a), (ctx, 6 * (1 - u) + 1.5, a)):
        c.save()
        c.translate(x, y)
        c.scale(1, ry / rx)
        c.arc(0, 0, rx, 0, 2 * math.pi)
        c.restore()
        c.set_source_rgba(*col, al)
        c.set_line_width(wd)
        c.stroke()


def speed_lines(ctx, gctx, x, y, u, col, rnd_seed, n=26):
    """Riscos radiais a partir do ponto de impacto (u 0..1)."""
    if not 0 <= u < 1:
        return
    import random as _r
    r = _r.Random(rnd_seed)
    a = (1 - u) ** 1.3
    for _ in range(n):
        ang = r.uniform(0, 2 * math.pi)
        r0 = 70 + 700 * u * r.uniform(0.6, 1.2)
        r1 = r0 + r.uniform(90, 260) * (1 - u * 0.5)
        ca, sa = math.cos(ang), math.sin(ang)
        for c, wd, al in ((gctx, 7, a * 0.8), (ctx, 2.2, a)):
            c.set_source_rgba(*col, al)
            c.set_line_width(wd)
            c.move_to(x + ca * r0, y + sa * r0)
            c.line_to(x + ca * r1, y + sa * r1)
            c.stroke()


def phrase_line(ctx, parts, cx, y, size, alpha=1.0, spacing=None):
    """Linha da frase final na letra do canal (Oswald Bold), centrada, para escrever SOBRE luz:
    parts = [(texto, cor)], letras escuras com halo claro suave por trás (lê-se sempre)."""
    from .core import FONT
    spacing = size * 0.04 if spacing is None else spacing
    total = sum(text_width(ctx, tx, size, spacing, FONT) for tx, _ in parts) + spacing * (len(parts) - 1)
    x = cx - total / 2
    for tx, col in parts:
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            draw_text(ctx, tx, x + ox, y + oy, size, (1, 0.97, 0.88, 0.35 * alpha), spacing, font=FONT)
        x += draw_text(ctx, tx, x, y, size, (*col, alpha), spacing, font=FONT) + spacing


# ---------- #006 worstday: vista de FRENTE, barra por cima da cabeça ----------
WD_STRESS = (1.0, 0.18, 0.22)       # vermelho
WD_BILLS = (1.0, 0.50, 0.08)        # laranja
WD_FAILURE = (0.62, 0.28, 1.0)      # roxo
WD_LONELY = (1.0, 0.36, 0.72)       # rosa
WD_DOUBT = (0.62, 0.58, 0.80)       # cinza-violeta
WD_MOT_BLUE = (0.25, 0.62, 1.0)     # Motivation azul
WD_GOLD = (1.0, 0.80, 0.30)         # Discipline dourado
WD_GOLD_HOT = (1.0, 0.64, 0.10)     # Obsession dourado intenso


def figure(ctx, gctx, p, col, glow=0.9, alpha=1.0, width=None, head="fill"):
    """Boneco néon com silhueta escura em degradê à volta e sem bloom por cima (lê-se sobre luz e
    sobre outros bonecos). Igual ao do #005, agora partilhado."""
    w = width or 3.8 * S.K
    gctx.save()
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)
    gctx.set_source_rgba(0, 0, 0, 0.97 * alpha)
    gctx.set_line_width(w * 7)
    gctx.set_line_cap(cairo.LINE_CAP_ROUND)
    gctx.set_line_join(cairo.LINE_JOIN_ROUND)
    S._path(gctx, p)
    gctx.stroke()
    gctx.arc(p["head"][0], p["head"][1], S.HEAD_R + w * 3, 0, 2 * math.pi)
    gctx.fill()
    gctx.restore()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, a in ((w * 7.5, 0.4), (w * 5.0, 0.7), (w * 3.2, 1.0)):
        ctx.set_source_rgba(0, 0, 0, a * alpha)
        ctx.set_line_width(wd)
        S._path(ctx, p)
        ctx.stroke()
        ctx.arc(p["head"][0], p["head"][1], S.HEAD_R + wd * 0.32, 0, 2 * math.pi)
        ctx.fill()
    if head != "ring":
        S.draw_figure(ctx, p, color=col, glow=(*col, glow), gctx=gctx, alpha=alpha, width=w)
        return
    # head="ring" (#015 v4, pedido do dono): cabeça como contorno nítido (aro na cor + interior escuro),
    # brilho fraco só no aro, em vez da bola cheia a estourar
    lite = tuple(c + (1 - c) * 0.55 for c in col)
    hx, hy = p["head"]
    R = S.HEAD_R
    gctx.set_line_cap(cairo.LINE_CAP_ROUND)
    gctx.set_line_join(cairo.LINE_JOIN_ROUND)
    gctx.set_source_rgba(*col, min(1.0, glow) * alpha)
    gctx.set_line_width(w * 2.6)
    S._path(gctx, p)
    gctx.stroke()
    gctx.set_source_rgba(*col, min(1.0, glow) * 0.55 * alpha)
    gctx.set_line_width(w * 1.6)
    gctx.arc(hx, hy, R, 0, 2 * math.pi)
    gctx.stroke()
    for wd, cc in ((w, col), (w * 0.42, lite)):
        ctx.set_source_rgba(*cc, alpha)
        ctx.set_line_width(wd)
        S._path(ctx, p)
        ctx.stroke()
    ctx.arc(hx, hy, R, 0, 2 * math.pi)
    ctx.set_source_rgba(0.02, 0.02, 0.03, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, alpha)
    ctx.set_line_width(w * 1.05)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*lite, alpha)
    ctx.set_line_width(w * 0.4)
    ctx.stroke()


def _outer_joint(a, target, l1, l2, x0):
    """Articulação do meio (ik2) escolhendo o lado mais afastado do eixo x0 (joelhos/cotovelos para fora)."""
    j1, e1 = S.ik2(a, target, l1, l2, 1)
    j2, e2 = S.ik2(a, target, l1, l2, -1)
    return (j1, e1) if abs(j1[0] - x0) >= abs(j2[0] - x0) else (j2, e2)


def front_hold_pose(gy, x, hand_l, hand_r, squat=0.0, arm=1.15, stance=30):
    """De FRENTE, pés afastados, a segurar algo nas mãos (barra por cima da cabeça).
    squat 0..1 dobra os joelhos para fora; arm alonga os braços (o boneco tem braços curtos)."""
    K = S.K
    foot_l, foot_r = (x - stance * K, gy), (x + stance * K, gy)
    hip = (x, gy - (50 - 16 * squat) * K)
    neck = (x, hip[1] - S.TORSO)
    head = (x, neck[1] - S.HEAD_R - 4 * K)
    p = {"hip": hip, "neck": neck, "head": head}
    for s, ft in (("L", foot_l), ("R", foot_r)):
        p["knee" + s], p["foot" + s] = _outer_joint(hip, ft, S.THIGH, S.SHIN, x)
    for s, hd in (("L", hand_l), ("R", hand_r)):
        p["elb" + s], p["hand" + s] = _outer_joint(neck, hd, S.UPPER * arm, S.FORE * arm, x)
    return p


def front_stand(gy, x, arms="down", t=0.0):
    """De FRENTE, de pé: braços em baixo ('down') ou em V de vitória ('up')."""
    K = S.K
    if arms == "up":
        s = 3 * math.sin(t * 5)
        hl, hr = (x - 34 * K, gy - 140 * K + s), (x + 34 * K, gy - 140 * K - s)
    else:
        hl, hr = (x - 16 * K, gy - 52 * K), (x + 16 * K, gy - 52 * K)
    return front_hold_pose(gy, x, hl, hr, 0.0, 1.3, 16)


class Barbell:
    """Barra vista de frente: centro (cx, y), meia-largura L, flexão `bend` (px de descida nas pontas,
    zero entre as mãos), inclinação `tilt` (px por px) e discos [(d, raio, cor, alfa)] (d = distância
    ao centro, negativa à esquerda). Os discos são elipses (disco a 3/4) presas à curva da barra."""

    def __init__(self, cx, y, L, grip, bend=0.0, tilt=0.0):
        self.cx, self.y, self.L, self.grip, self.bend, self.tilt = cx, y, L, grip, bend, tilt

    def at(self, d):
        """Ponto da barra à distância d do centro."""
        s = clamp((abs(d) - self.grip) / max(1.0, self.L - self.grip)) ** 2
        return (self.cx + d, self.y + self.bend * s + self.tilt * d)

    def slope(self, d):
        a, b = self.at(d - 2), self.at(d + 2)
        return math.atan2(b[1] - a[1], b[0] - a[0])

    def draw_bar(self, ctx, gctx, col=(0.92, 0.92, 0.96), alpha=1.0, width=9, d0=None, d1=None):
        d0 = -self.L if d0 is None else d0
        d1 = self.L if d1 is None else d1
        n = 40
        pts = [self.at(d0 + (d1 - d0) * i / n) for i in range(n + 1)]
        for c, wd, rgba in ((ctx, width + 8, (0, 0, 0, 0.8 * alpha)), (gctx, width * 2.4, (*col, 0.55 * alpha)),
                            (ctx, width, (*col, alpha)), (ctx, width * 0.35, (1, 1, 1, 0.9 * alpha))):
            if c is None:
                continue
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_source_rgba(*rgba)
            c.set_line_width(wd)
            c.move_to(*pts[0])
            for q in pts[1:]:
                c.line_to(*q)
            c.stroke()


def plate(ctx, gctx, x, y, r, ang, col, alpha=1.0, glow=1.0, squash=0.36):
    """Disco de néon a 3/4 (elipse) centrado em (x, y), rodado `ang`: borda forte, aro interior e furo."""
    if alpha <= 0:
        return
    for c in (ctx, gctx):
        c.save()
        c.translate(x, y)
        c.rotate(ang)
        c.scale(squash, 1)
    ctx.arc(0, 0, r + 7, 0, 2 * math.pi)                # corpo escuro (tapa o que está atrás)
    ctx.set_source_rgba(0.02, 0.02, 0.03, 0.92 * alpha)
    ctx.fill()
    rg = cairo.RadialGradient(0, 0, r * 0.2, 0, 0, r)
    rg.add_color_stop_rgba(0, *col, 0.0)
    rg.add_color_stop_rgba(1, *col, 0.22 * alpha)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.set_source(rg)
    ctx.fill()
    gctx.arc(0, 0, r, 0, 2 * math.pi)
    gctx.set_source_rgba(*col, 0.8 * glow * alpha)
    gctx.set_line_width(26)
    gctx.stroke()
    lite = tuple(v + (1 - v) * 0.5 for v in col)
    for rr, wd, cc, a in ((r, 9, col, 1.0), (r, 3.2, lite, 1.0), (r * 0.62, 4, col, 0.7), (r * 0.16, 5, lite, 0.9)):
        ctx.arc(0, 0, rr, 0, 2 * math.pi)
        ctx.set_source_rgba(*cc, a * alpha)
        ctx.set_line_width(wd)
        ctx.stroke()
    for c in (ctx, gctx):
        c.restore()


def god_rays(ctx, gctx, x, y, k, t, col=(1.0, 0.82, 0.45), n=18, length=1400, seed=0):
    """Raios de luz em leque a partir de (x, y) (por trás dos bonecos), a rodar devagar."""
    if k <= 0:
        return
    import random as _r
    r = _r.Random(seed)
    for i in range(n):
        a0 = 2 * math.pi * i / n + 0.06 * t + r.uniform(-0.1, 0.1)
        wdt = r.uniform(0.04, 0.09)
        lg = cairo.RadialGradient(x, y, 0, x, y, length)
        lg.add_color_stop_rgba(0, *col, 0.20 * k)
        lg.add_color_stop_rgba(1, *col, 0)
        ctx.move_to(x, y)
        ctx.arc(x, y, length, a0, a0 + wdt)
        ctx.close_path()
        ctx.set_source(lg)
        ctx.fill()


def _crack_net(seed, n=13):
    """Rede de rachas (coordenadas normalizadas, raio 1): raios aos ziguezagues + anéis partidos."""
    import random as _r
    r = _r.Random(seed)
    rays = []
    for i in range(n):
        ang = 2 * math.pi * (i + r.uniform(-0.3, 0.3)) / n
        ln = r.uniform(0.55, 1.0)
        pts, a = [(0.0, 0.0)], ang
        for k in range(1, 7):
            a += r.uniform(-0.25, 0.25)
            d = ln * k / 6
            pts.append((math.cos(a) * d, math.sin(a) * d))
        rays.append(pts)
    rings = []
    for rad in (0.22, 0.42, 0.66):
        for i in range(n):
            if r.random() < 0.65:
                j = (i + 1) % n
                k = max(1, min(6, int(round(rad * 6 / 0.8))))
                if len(rays[i]) > k and len(rays[j]) > k:
                    p, q = rays[i][k], rays[j][k]
                    m = ((p[0] + q[0]) / 2 * r.uniform(0.9, 1.1), (p[1] + q[1]) / 2 * r.uniform(0.9, 1.1))
                    rings.append([p, m, q])
    return rays, rings


_NETS = {}


def glass_cracks(ctx, gctx, x, y, age, col, seed=0, size=520, strength=1.0):
    """Chão de VIDRO a estalar no ponto de impacto (x, y = chão): rachas que crescem em ~0,08 s,
    brilham e desaparecem até ~1,1 s. Perspetiva: elipse achatada, mais comprida para a frente (para baixo)."""
    if not 0 <= age < 1.1:
        return
    if seed not in _NETS:
        _NETS[seed] = _crack_net(seed)
    rays, rings = _NETS[seed]
    grow = clamp(age / 0.08)
    a = strength * (1.0 if age < 0.35 else 1 - (age - 0.35) / 0.75)
    sx, sy = size * strength, size * strength * 0.30

    def P(q):
        py = q[1] * sy
        return (x + q[0] * sx, y + (py if py > 0 else py * 0.45))     # para trás (cima) mais curto

    for c, wd, rgba in ((gctx, 5, (*col, 0.45 * a)), (ctx, 5, (0, 0, 0, 0.6 * a)), (ctx, 2.4, (*col, a)),
                         (ctx, 1.0, (1, 1, 1, a))):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgba(*rgba)
        for pts in rays:
            n = max(2, int(len(pts) * grow + 0.999))
            c.set_line_width(wd)
            c.move_to(*P(pts[0]))
            for q in pts[1:n]:
                c.line_to(*P(q))
            c.stroke()
        if grow >= 1:
            c.set_line_width(wd * 0.7)
            for seg in rings:
                c.move_to(*P(seg[0]))
                for q in seg[1:]:
                    c.line_to(*P(q))
                c.stroke()
    if age < 0.25:                                     # clarão branco no centro do impacto
        rg = cairo.RadialGradient(x, y, 0, x, y, 160 * strength)
        rg.add_color_stop_rgba(0, 1, 1, 1, 0.45 * (1 - age / 0.25))
        rg.add_color_stop_rgba(1, *col, 0)
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(1, 0.3)
        ctx.translate(-x, -y)
        ctx.set_source(rg)
        ctx.arc(x, y, 160 * strength, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()


def fall_streak(ctx, gctx, x, y_top, y_bot, col, alpha=1.0, width=46):
    """Rasto vertical de quem cai do céu a grande velocidade (degradê da cor para transparente)."""
    if alpha <= 0 or y_bot <= y_top:
        return
    for c, wd, k in ((gctx, width * 1.8, 0.8), (ctx, width * 0.5, 0.55), (ctx, width * 0.14, 0.9)):
        lg = cairo.LinearGradient(0, y_top, 0, y_bot)
        lg.add_color_stop_rgba(0, *col, 0)
        lg.add_color_stop_rgba(1, *col, k * alpha)
        c.set_source(lg)
        c.rectangle(x - wd / 2, y_top, wd, y_bot - y_top)
        c.fill()


# ---------- #008 dream: estrela dourada com asas ("DREAM") ----------
DREAM_GOLD = (1.0, 0.82, 0.32)


def _star_path(ctx, r, inner=0.46, n=5):
    for i in range(2 * n):
        rr = r if i % 2 == 0 else r * inner
        a = -math.pi / 2 + i * math.pi / n
        (ctx.move_to if i == 0 else ctx.line_to)(rr * math.cos(a), rr * math.sin(a))
    ctx.close_path()


def _wing(ctx, side, r, flap, col, alpha, gctx=None, glow=1.0):
    """Asa de 3 penas presa ao lado da estrela (side = -1 trás, +1 frente). flap -1..1 (para baixo..cima)."""
    ang = -0.35 - 0.75 * flap
    for c, lw, rgba in ((gctx, 7, (*col, 0.55 * alpha * glow)), (ctx, 6, (0, 0, 0, 0.6 * alpha)),
                        (ctx, 2.6, (*col, alpha)), (ctx, 1.0, (1, 1, 1, 0.8 * alpha))):
        if c is None:
            continue
        c.save()
        c.translate(side * r * 0.42, -r * 0.18)
        c.scale(side, 1)
        c.rotate(ang)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*rgba)
        c.set_line_width(lw)
        for k, ln in enumerate((1.25, 1.05, 0.82)):
            a = -0.25 - 0.32 * k
            ex, ey = r * ln * math.cos(a), r * ln * math.sin(a)
            c.move_to(0, 0)
            c.curve_to(ex * 0.35, ey * 0.35 - r * 0.25, ex * 0.8, ey * 0.8 - r * 0.12, ex, ey)
        c.stroke()
        c.restore()


def dream_star(ctx, gctx, x, y, size=1.0, flap=0.0, alpha=1.0, glow=1.0, face=1, look=0.0, tired=0.0,
               label=True, col=DREAM_GOLD, rot=0.0, grey=0.0):
    """Estrela "DREAM": estrela de 5 pontas dourada com núcleo claro, duas asas a bater, olhos pequenos
    (face = +1 a olhar para a frente/+x, -1 para trás; look desloca os olhos) e a palavra DREAM por baixo.
    glow sobe com a batida; tired descai as asas; grey 0..1 apaga a cor (estrela largada)."""
    if alpha <= 0.01:
        return
    r = 30 * size
    col = tuple(c + (0.45 - c) * grey for c in col)
    glow *= 1 - 0.8 * grey
    flap = flap * (1 - 0.6 * tired) - 0.5 * tired
    if gctx is not None and glow > 0:
        rg = cairo.RadialGradient(x, y, 0, x, y, r * 2.6)
        rg.add_color_stop_rgba(0, *col, 0.65 * glow * alpha)
        rg.add_color_stop_rgba(1, *col, 0)
        gctx.set_source(rg)
        gctx.arc(x, y, r * 2.6, 0, 2 * math.pi)
        gctx.fill()
    for c in (ctx, gctx):
        if c is not None:
            c.save()
            c.translate(x, y)
            c.rotate(rot)
    _wing(ctx, -face, r, flap, col, alpha, gctx, glow)
    _wing(ctx, face, r, flap * 0.85, col, alpha, gctx, glow)
    # corpo: contorno escuro, recheio em degradê, aro claro
    ctx.save()
    _star_path(ctx, r * 1.12)
    ctx.set_source_rgba(0, 0, 0, 0.55 * alpha)
    ctx.fill()
    _star_path(ctx, r)
    rg = cairo.RadialGradient(0, -r * 0.1, 0, 0, 0, r)
    lite = tuple(v + (1 - v) * 0.75 for v in col)
    rg.add_color_stop_rgba(0, *lite, alpha)
    rg.add_color_stop_rgba(0.55, *col, alpha)
    rg.add_color_stop_rgba(1, col[0] * 0.75, col[1] * 0.6, col[2] * 0.4, alpha)
    ctx.set_source(rg)
    ctx.fill_preserve()
    ctx.set_source_rgba(*lite, 0.9 * alpha)
    ctx.set_line_width(max(1.2, 2.2 * size))
    ctx.stroke()
    # olhos
    ex = face * r * 0.12 + look * r * 0.08
    for dx in (-r * 0.16, r * 0.16):
        ctx.save()
        ctx.translate(ex + dx, -r * 0.02 + tired * r * 0.05)
        ctx.scale(1, 0.55 if tired > 0.5 else 1.0)
        ctx.arc(0, 0, max(1.6, r * 0.075), 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.12, 0.07, 0.02, 0.95 * alpha)
        ctx.fill()
    ctx.restore()
    for c in (ctx, gctx):
        if c is not None:
            c.restore()
    if label:
        s = 15 * size
        draw_text(ctx, "DREAM", x + 1.5, y + r * 1.05 + s + 2, s, (0, 0, 0, 0.7 * alpha), s * 0.22, "center")
        if gctx is not None:
            draw_text(gctx, "DREAM", x, y + r * 1.05 + s, s, (*col, 0.6 * glow * alpha), s * 0.22, "center")
        draw_text(ctx, "DREAM", x, y + r * 1.05 + s, s, (*lite, alpha), s * 0.22, "center")


# ---------- #015 scale: aliados a fazer força em cima do prato ----------
def stomp_pose(gy, x, u, side=1, jump=0.0):
    """De FRENTE a calcar o chão (prato) com força, ao ritmo: u 0..1 = fase da batida (0 = impacto).
    side ±1 = perna que levanta; jump 0..1 = salto com os dois pés (cai em agachamento). Punhos a bombear."""
    K = S.K
    h = 36 * K * math.sin(math.pi * u) ** 1.2                    # altura do pé (no ar a meio, bate no 0)
    impact = math.exp(-u * 9)
    squat = 0.18 + 0.5 * impact
    fist = 1 - math.sin(math.pi * u) ** 0.8                      # punhos em baixo no impacto
    hl = (x - 30 * K, gy - (58 + 42 * (1 - fist)) * K)
    hr = (x + 30 * K, gy - (58 + 42 * (1 - fist)) * K)
    p = front_hold_pose(gy, x, hl, hr, squat, 1.15, 24)
    if jump > 0:                                                 # os dois pés sobem: corpo inteiro no ar
        p = S.offset(p, 0, -h * jump)
        for s in ("L", "R"):                                     # joelhos encolhidos no ar
            fx, fy = p["foot" + s]
            p["foot" + s] = (fx, fy - h * 0.5 * jump)
            p["knee" + s], p["foot" + s] = _outer_joint(p["hip"], p["foot" + s], S.THIGH, S.SHIN, x)
    else:
        s = "L" if side < 0 else "R"
        fx, fy = p["foot" + s]
        foot = (fx + side * 4 * K, fy - h)
        p["knee" + s], p["foot" + s] = _outer_joint(p["hip"], foot, S.THIGH, S.SHIN, x)
    return p


def pound_pose(gy, x, u):
    """De FRENTE, de joelhos, a martelar o chão (prato) com os dois punhos: u 0..1 = fase (0 = impacto)."""
    K = S.K
    lift = smooth_step(clamp((u - 0.08) / 0.55)) * (1 - smooth_step(clamp((u - 0.82) / 0.18)))
    impact = math.exp(-u * 10)
    hip = (x, gy - (27 - 3 * impact) * K)
    neck = (x, hip[1] - S.TORSO * (0.78 + 0.2 * lift))           # dobra-se para a frente no impacto
    head = (x, neck[1] - S.HEAD_R - (3 + 2 * lift) * K)
    p = {"hip": hip, "neck": neck, "head": head}
    for s, sg in (("L", -1), ("R", 1)):
        p["knee" + s] = (x + sg * 16 * K, gy - 2 * K)
        p["foot" + s] = (x + sg * 25 * K, gy - 1 * K)
        hand = (x + sg * (12 + 4 * lift) * K, lerp(gy - 4 * K, neck[1] - 46 * K, lift))
        p["elb" + s], p["hand" + s] = _outer_joint(neck, hand, S.UPPER * 1.1, S.FORE * 1.1, x)
    return p


def smooth_step(u):
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u
