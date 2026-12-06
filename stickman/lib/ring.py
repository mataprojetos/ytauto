"""Ringue de boxe néon em 3D para cenas FPV (#010 getup), com `lib/cam3d.py`.

    arena = Arena(seed=3)
    arena.draw_back(ctx, gctx, cam, t, light, pulse, beat_i, targets)   # teto, bancadas, ringue, cordas, feixes
    glove(ctx, gctx, x, y, s, rot, side)                                 # luva própria (traço branco néon)
    forearm(ctx, gctx, base, cuff, w0, w1)                               # antebraço escuro com contorno
    count_hand(ctx, gctx, x, y, s, n, rot)                               # mão do árbitro a contar n dedos
    lean_figure(ctx, gctx, hip, head, k, col, ...)                        # boneco inclinado sobre ti (visto do chão)
    label(ctx, txt, x, y, size, col)                                     # texto com contorno escuro + halo
    shards / burst / shatter_text                                        # estilhaços e faíscas (função de t)

Mundo em metros: ringue centrado na origem, lona em y = 0, meio-lado R = 3 m.
"""
import math
import random

import cairo
import numpy as np

from .core import FONT, THIN, W, H, clamp
from . import neon
from . import stick as S

R = 3.0
APRON = 3.6
FLOOR_Y = -1.2
TRUSS_Y = 7.6
WHITE = (0.96, 0.97, 1.0)
CROWD_COLS = ((0.9, 0.2, 0.2), (0.2, 0.45, 0.95), (0.95, 0.85, 0.85), (0.15, 0.15, 0.18), (0.95, 0.6, 0.15),
              (0.4, 0.8, 0.4), (0.6, 0.3, 0.8), (0.85, 0.85, 0.2))
ROPE_COLS = ((1.0, 0.25, 0.65), (0.95, 0.95, 1.0), (0.2, 0.85, 1.0))   # de cima para baixo
CORNER_COLS = {(1, 1): (1.0, 0.15, 0.15), (-1, -1): (0.25, 0.55, 1.0), (1, -1): WHITE, (-1, 1): WHITE}


# ======================= texto =======================
def _text_path(ctx, txt, x, y, size, spacing, font=FONT, italic=False):
    ctx.select_font_face(font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_NORMAL if font == THIN else cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    w = sum(ctx.text_extents(ch).x_advance + spacing for ch in txt) - spacing
    cx = x - w / 2
    ctx.new_path()
    for ch in txt:
        ctx.move_to(cx, y)
        ctx.text_path(ch)
        cx += ctx.text_extents(ch).x_advance + spacing
    return w


def label(ctx, txt, x, y, size, col, alpha=1.0, glow=0.6, font=FONT, italic=False, spacing=None, scale=1.0,
          rot=0.0, lite=0.35, clip=None):
    """Texto centrado com contorno escuro, halo na cor e núcleo claro (lê-se sobre qualquer fundo)."""
    if alpha <= 0.01:
        return
    sp = size * 0.03 if spacing is None else spacing
    ctx.save()
    if clip is not None:
        clip(ctx)
    ctx.translate(x, y)
    if rot:
        ctx.translate(0, -size * 0.35)
        ctx.rotate(rot)
        ctx.translate(0, size * 0.35)
    ctx.scale(scale, scale)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, a in ((size * 0.42, 0.10 * glow), (size * 0.22, 0.22 * glow)):
        _text_path(ctx, txt, 0, 0, size, sp, font, italic)
        ctx.set_source_rgba(*col, a * alpha)
        ctx.set_line_width(wd)
        ctx.stroke()
    _text_path(ctx, txt, 0, 0, size, sp, font, italic)
    ctx.set_source_rgba(0, 0, 0, 0.85 * alpha)
    ctx.set_line_width(max(4, size * 0.11))
    ctx.stroke_preserve()
    lc = tuple(c + (1 - c) * lite for c in col)
    ctx.set_source_rgba(*lc, alpha)
    ctx.fill()
    ctx.restore()


# ======================= corpo próprio =======================
def _outline(ctx, gctx, alpha=1.0, glow=0.6, col=WHITE, fill=(0.035, 0.035, 0.05)):
    """Preenche o caminho atual a escuro com contorno néon fino (branco por omissão)."""
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill_preserve()
    path = ctx.copy_path()
    for wd, rgba in ((16, (*col, 0.16 * alpha)), (4.5, (*col, 0.98 * alpha))):
        ctx.set_source_rgba(*rgba)
        ctx.set_line_width(wd)
        ctx.stroke_preserve()
    ctx.new_path()
    gctx.new_path()
    gctx.append_path(path)
    gctx.set_source_rgba(*col, 0.5 * glow * alpha)
    gctx.set_line_width(10)
    gctx.stroke()


def forearm(ctx, gctx, base, cuff, w0=150, w1=104, alpha=1.0, glow=0.6, col=WHITE, fill=(0.035, 0.035, 0.05)):
    dx, dy = cuff[0] - base[0], cuff[1] - base[1]
    n = math.hypot(dx, dy) + 1e-6
    nx, ny = -dy / n, dx / n
    ctx.move_to(base[0] + nx * w0 / 2, base[1] + ny * w0 / 2)
    ctx.line_to(cuff[0] + nx * w1 / 2, cuff[1] + ny * w1 / 2)
    ctx.line_to(cuff[0] - nx * w1 / 2, cuff[1] - ny * w1 / 2)
    ctx.line_to(base[0] - nx * w0 / 2, base[1] - ny * w0 / 2)
    ctx.close_path()
    _outline(ctx, gctx, alpha, glow, col, fill)


def glove(ctx, gctx, x, y, s=1.0, rot=0.0, side=1, alpha=1.0, glow=0.6, col=WHITE, fill=(0.035, 0.035, 0.05)):
    """Luva de boxe vista por trás (nós dos dedos para cima). side=+1 luva direita (polegar à esquerda).
    (x, y) = centro da luva; s = escala (1 -> ~150 px de largura). Devolve o ponto do punho (cuff)."""
    if alpha <= 0.01:
        return (x, y)
    for c in (ctx, gctx):
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(s, s)
    # polegar (por trás, do lado de dentro)
    ctx.save()
    ctx.translate(-side * 66, 18)
    ctx.rotate(side * 0.35)
    ctx.scale(1.0, 1.55)
    ctx.arc(0, 0, 27, 0, 2 * math.pi)
    ctx.restore()
    _outline(ctx, gctx, alpha, glow / s, col, fill)
    # mitene: cúpula em cima + lados a estreitar até ao punho
    ctx.move_to(-56, 62)
    ctx.curve_to(-80, 20, -84, -40, -62, -72)
    ctx.curve_to(-38, -104, 38, -104, 62, -72)
    ctx.curve_to(84, -40, 80, 20, 56, 62)
    ctx.close_path()
    _outline(ctx, gctx, alpha, glow / s, col, fill)
    # punho (cuff) com atacadores
    ctx.rectangle(-54, 58, 108, 64)
    _outline(ctx, gctx, alpha, glow / s, col, fill)
    ctx.set_source_rgba(*col, 0.55 * alpha)
    ctx.set_line_width(3)
    ctx.move_to(-40, -40)
    ctx.curve_to(-20, -54, 20, -54, 40, -40)          # linha dos nós
    for k in range(3):
        yy = 72 + k * 16
        ctx.move_to(-14, yy)
        ctx.line_to(14, yy + 8)
        ctx.move_to(14, yy)
        ctx.line_to(-14, yy + 8)
    ctx.stroke()
    for c in (ctx, gctx):
        c.restore()
    ca, sa = math.cos(rot), math.sin(rot)
    return (x - 120 * s * sa, y + 120 * s * ca)


def open_hand(ctx, gctx, p, k=1.0, up=-math.pi / 2, alpha=1.0, glow=0.7, col=WHITE, fill=(0.035, 0.035, 0.05)):
    """Mão aberta estendida (palma para ti), dedos para `up`."""
    x, y = p
    for f in range(5):
        a = up + (-0.95 + 0.42 * f)
        ln = (78 if 0 < f < 4 else 58) * k
        bx, by = x + 40 * k * math.cos(a), y + 40 * k * math.sin(a)
        ex, ey = bx + ln * math.cos(a), by + ln * math.sin(a)
        _capsule(ctx, (bx, by), (ex, ey), 26 * k)
        _outline(ctx, gctx, alpha, glow, col, fill)
    ctx.arc(x, y, 54 * k, 0, 2 * math.pi)
    _outline(ctx, gctx, alpha, glow, col, fill)


def _capsule(ctx, a, b, w):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ang = math.atan2(dy, dx)
    ctx.new_sub_path()
    ctx.arc(b[0], b[1], w / 2, ang - math.pi / 2, ang + math.pi / 2)
    ctx.arc(a[0], a[1], w / 2, ang + math.pi / 2, ang + 3 * math.pi / 2)
    ctx.close_path()


def _neon_stroke(ctx, gctx, draw, col, w, alpha=1.0, glow=0.9):
    """Traço néon: sombra escura, cor, núcleo claro; halo no gctx. draw(c) cria o caminho."""
    for c, wd, rgba in ((gctx, w * 2.6, (*col, glow * alpha)), (ctx, w * 2.4, (0, 0, 0, 0.75 * alpha)),
                        (ctx, w, (*col, alpha)),
                        (ctx, w * 0.42, (*(v + (1 - v) * 0.6 for v in col), alpha))):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgba(*rgba)
        c.set_line_width(wd)
        draw(c)
        c.stroke()


def count_hand(ctx, gctx, x, y, s, n, rot=0.0, alpha=1.0, col=WHITE, glow=0.9, fill=(0.035, 0.035, 0.05)):
    """Mão (mesmo estilo das luvas: escura com contorno néon) com n dedos esticados (0..5), dedos para cima."""
    if alpha <= 0.01:
        return
    order = [1, 2, 3, 4, 0]          # indicador primeiro, polegar no fim
    ext = set(order[:n])
    ca, sa = math.cos(rot), math.sin(rot)

    def P(u, v):
        return x + s * (u * ca - v * sa), y + s * (u * sa + v * ca)
    for i in range(5):
        if i == 0:
            b, e = (-0.36, 0.3), ((-0.78, -0.05) if i in ext else (-0.5, 0.12))
        else:
            bx = -0.27 + 0.19 * (i - 1)
            L = (0.95, 1.05, 0.98, 0.8)[i - 1] * (0.62 if i in ext else 0.12)
            b, e = (bx, 0.0), (bx + 0.04 * (i - 2.5) * (i in ext), -L)
        _capsule(ctx, P(*b), P(*e), s * 0.17)
        _outline(ctx, gctx, alpha, glow, col, fill)
    pts = [(-0.4, -0.06), (0.4, -0.06), (0.36, 0.62), (-0.32, 0.62)]
    ctx.move_to(*P(*pts[0]))
    for q in pts[1:]:
        ctx.line_to(*P(*q))
    ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    _outline(ctx, gctx, alpha, glow, col, fill)


# ======================= boneco inclinado (visto do chão) =======================
def lean_pose(hands=None, arm=1.3):
    """Pose local: anca em (0,0), cabeça para cima (-y). Tronco encurtado (inclinado para ti).
    hands = (mão esq., mão dir.) em coordenadas locais (None = braços pendurados para ti)."""
    p = {"hip": (0, 0), "neck": (0, -30), "head": (0, -48),
         "kneeL": (-12, 40), "footL": (-14, 82), "kneeR": (12, 40), "footR": (14, 82)}
    hl, hr = hands or ((-22, -58), (22, -58))
    for s_, hd in (("L", hl), ("R", hr)):
        d = math.dist(p["neck"], hd)
        ln = max(21 * min(arm, 1.3), d / 2 * 1.04) if arm > 1.3 else 21 * arm   # braço quase esticado
        j, e = S.ik2(p["neck"], hd, ln, ln, 1 if s_ == "L" else -1)
        p["elb" + s_], p["hand" + s_] = j, e
    return p


def lean_xf(hip, head, k):
    """Transformação ecrã<->local para um boneco cuja anca está em `hip` e a cabeça aponta para `head`."""
    ang = math.atan2(head[0] - hip[0], -(head[1] - hip[1]))
    # a anca fica na direção de `hip`, a 48 unidades da cabeça (a cabeça cai exatamente em `head`)
    hx, hy = head[0] - 48 * k * math.sin(ang), head[1] + 48 * k * math.cos(ang)
    return (hx, hy), ang, k


def to_local(xf, q):
    (hx, hy), ang, k = xf
    dx, dy = q[0] - hx, q[1] - hy
    ca, sa = math.cos(-ang), math.sin(-ang)
    return ((dx * ca - dy * sa) / k, (dx * sa + dy * ca) / k)


def to_screen(xf, q):
    (hx, hy), ang, k = xf
    ca, sa = math.cos(ang), math.sin(ang)
    return (hx + k * (q[0] * ca - q[1] * sa), hy + k * (q[0] * sa + q[1] * ca))


def lean_figure(ctx, gctx, xf, pose, col, alpha=1.0, glow=0.9, width=3.4):
    if alpha <= 0.01:
        return
    (hx, hy), ang, k = xf
    for c in (ctx, gctx):
        c.save()
        c.translate(hx, hy)
        c.rotate(ang)
        c.scale(k, k)
    neon.figure(ctx, gctx, pose, col, glow=glow, alpha=alpha, width=width)
    for c in (ctx, gctx):
        c.restore()


# ======================= efeitos (função de t) =======================
def burst(ctx, gctx, x, y, age, seed, cols, n=28, speed=(500, 1200), life=0.6, grav=600, size=(2, 6), alpha=1.0):
    if not 0 <= age < life:
        return
    r = random.Random(seed)
    for _ in range(n):
        a = r.uniform(0, 2 * math.pi)
        v = r.uniform(*speed)
        lf = life * r.uniform(0.6, 1.0)
        if age > lf:
            continue
        d = v * age * (1 - 0.5 * age / lf)
        px, py = x + math.cos(a) * d, y + math.sin(a) * d + grav * age * age
        col = r.choice(cols)
        al = alpha * (1 - age / lf)
        s = r.uniform(*size)
        tx, ty = math.cos(a) * s * 3, math.sin(a) * s * 3
        for c, wd, k in ((gctx, s * 3, al), (ctx, s, al)):
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_source_rgba(*col, k)
            c.set_line_width(wd)
            c.move_to(px - tx, py - ty)
            c.line_to(px, py)
            c.stroke()


def shards(seed, x0, y0, w, h, nx=4, ny=5):
    """Triângulos que cobrem a caixa (x0,y0,w,h) para estilhaçar texto."""
    r = random.Random(seed)
    pts = [[(x0 + w * i / nx + (r.uniform(-0.35, 0.35) * w / nx if 0 < i < nx else 0),
             y0 + h * j / ny + (r.uniform(-0.35, 0.35) * h / ny if 0 < j < ny else 0))
            for j in range(ny + 1)] for i in range(nx + 1)]
    tris = []
    for i in range(nx):
        for j in range(ny):
            a, b, c, d = pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]
            tris += [(a, b, c), (a, c, d)] if r.random() < 0.5 else [(a, b, d), (b, c, d)]
    out = []
    cx, cy = x0 + w / 2, y0 + h / 2
    for tri in tris:
        mx, my = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3
        ang = math.atan2(my - cy, mx - cx) + r.uniform(-0.4, 0.4)
        v = r.uniform(700, 1500)
        out.append((tri, (mx, my), (math.cos(ang) * v, math.sin(ang) * v - 300), r.uniform(-9, 9)))
    return out


def shatter_text(ctx, pieces, age, draw, life=0.9):
    """Desenha `draw(ctx)` recortado em cada estilhaço, a voar e a rodar."""
    if age >= life:
        return
    al = 1 - age / life
    for tri, (mx, my), (vx, vy), w in pieces:
        ctx.save()
        ctx.translate(mx + vx * age, my + vy * age + 1400 * age * age)
        ctx.rotate(w * age)
        ctx.translate(-mx, -my)
        ctx.move_to(*tri[0])
        ctx.line_to(*tri[1])
        ctx.line_to(*tri[2])
        ctx.close_path()
        ctx.clip()
        draw(ctx, al)
        ctx.restore()


def vignette(ctx, k, inner=380, outer=1150):
    rg = cairo.RadialGradient(W / 2, H / 2, inner, W / 2, H / 2, outer)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0, 0, 0, clamp(k))
    ctx.set_source(rg)
    ctx.paint()


def dizzy(surf, tmp, small, dv, blur, t):
    """Visão desfocada/dupla (pancada): cópia desfocada por cima + imagem fantasma deslocada."""
    if dv <= 0.01 and blur <= 0.01:
        return
    tc = cairo.Context(tmp)
    tc.set_operator(cairo.OPERATOR_SOURCE)
    tc.set_source_surface(surf, 0, 0)
    tc.paint()
    c = cairo.Context(surf)
    if blur > 0.01:
        f = 8
        sc = cairo.Context(small)
        sc.set_operator(cairo.OPERATOR_SOURCE)
        sc.scale(1 / f, 1 / f)
        sc.set_source_surface(tmp, 0, 0)
        sc.get_source().set_filter(cairo.FILTER_GOOD)
        sc.paint()
        c.save()
        c.scale(f, f)
        c.set_source_surface(small, 0, 0)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        c.paint_with_alpha(clamp(blur))
        c.restore()
    if dv > 0.01:
        dx = 34 * dv * math.sin(t * 2.1) + 12 * dv
        dy = 14 * dv * math.sin(t * 1.3 + 1)
        c.set_source_surface(tmp, dx, dy)
        c.paint_with_alpha(0.4 * clamp(dv))


# ======================= arena =======================
class Arena:
    def __init__(self, seed=3):
        r = random.Random(seed)
        heads, phone, tint = [], [], []
        for row in range(16):
            d = 5.2 + row * 0.8
            y = FLOOR_Y + 1.15 + row * 0.5
            per = 8 * d
            n = int(per / 0.6)
            for i in range(n):
                u = (i + r.uniform(-0.3, 0.3)) / n * 4
                side, f = int(u) % 4, u - int(u)
                s = -d + 2 * d * f
                x, z = ((s, -d), (d, s), (-s, d), (-d, -s))[side]
                heads.append((x, y + r.uniform(-0.08, 0.1), z))
                phone.append(r.random() < 0.07)
                tint.append(r.random())
        self.heads = np.array(heads)
        self.phone = np.array(phone)
        self.tint = np.array(tint)
        self.seed = np.array([r.random() * 100 for _ in heads])
        # latas de luz na treliça
        self.cans = []
        for i in range(12):
            a = i / 12 * 2 * math.pi + 0.26
            self.cans.append((4.3 * math.cos(a) * 1.05, TRUSS_Y - 0.25, 4.3 * math.sin(a) * 1.05))

    # ---------- partes ----------
    def haze(self, ctx, cam, light, pulse, col=(0.32, 0.18, 0.55)):
        hy = cam.horizon_y()
        if hy > 1e4 or hy < -1e4:
            hy = H * 1.5 if hy > 0 else -H * 0.5
        g = cairo.LinearGradient(0, hy - 1300, 0, hy + 500)
        a = (0.16 + 0.06 * pulse) * light
        g.add_color_stop_rgba(0, 0.02, 0.02, 0.05, 0)
        g.add_color_stop_rgba(0.55, *col, a * 0.6)
        g.add_color_stop_rgba(0.78, *col, a)
        g.add_color_stop_rgba(1, 0.02, 0.02, 0.04, 0)
        ctx.set_source(g)
        ctx.rectangle(-600, -600, W + 1200, H + 1200)
        ctx.fill()

    def truss(self, ctx, gctx, cam, t, light, pulse, beat_i):
        y = TRUSS_Y
        ctx.set_line_width(2)
        ctx.set_source_rgba(0.42, 0.45, 0.58, 0.75 * light)
        for hs in (4.3, 4.7):
            sq = [(-hs, y, -hs), (hs, y, -hs), (hs, y, hs), (-hs, y, hs)]
            if cam.polyline(ctx, sq, closed=True):
                ctx.stroke()
        # travessas em ziguezague
        for side in range(4):
            for i in range(14):
                f0, f1 = i / 14, (i + 1) / 14
                pa = _sq_pt(4.3, side, f0, y)
                pb = _sq_pt(4.7, side, f1, y)
                cam.line(ctx, pa, pb)
        ctx.stroke()
        # cubo pendurado com ecrãs
        c0, hs = 6.2, 0.8
        for sx, sz in ((-1, -1), (1, 1)):
            cam.line(ctx, (sx * hs, c0 + hs, sz * hs), (sx * 4.3, y, sz * 4.3))
        ctx.stroke()
        cube = [(-hs, c0 - hs, -hs), (hs, c0 - hs, -hs), (hs, c0 - hs, hs), (-hs, c0 - hs, hs)]
        if cam.poly(ctx, cube):
            ctx.set_source_rgba(0.03, 0.03, 0.05, 1)
            ctx.fill()
        k = 0.6 + 0.4 * pulse
        for col, yy in (((1.0, 0.25, 0.65), c0 - hs), ((0.2, 0.85, 1.0), c0 + hs)):
            sq = [(-hs, yy, -hs), (hs, yy, -hs), (hs, yy, hs), (-hs, yy, hs)]
            for c, wd, a in ((gctx, 9, 0.7 * k), (ctx, 3, 0.95)):
                c.set_source_rgba(*col, a * light)
                c.set_line_width(wd)
                if cam.polyline(c, sq, closed=True):
                    c.stroke()
        # latas de luz (2 grupos a piscar em batidas alternadas)
        for i, p in enumerate(self.cans):
            q = cam.pt(p)
            if q is None:
                continue
            x, yv, z = q
            on = 0.55 + 0.45 * (pulse if (i + beat_i) % 2 == 0 else 0.25 * pulse)
            rr = clamp(cam.f * 0.2 / z, 3, 60)
            gctx.set_source_rgba(1.0, 0.92, 0.8, 0.9 * on * light)
            gctx.arc(x, yv, rr * 2.2, 0, 2 * math.pi)
            gctx.fill()
            ctx.set_source_rgba(0.05, 0.05, 0.07, 1)
            ctx.arc(x, yv, rr * 1.25, 0, 2 * math.pi)
            ctx.fill()
            ctx.set_source_rgba(1.0, 0.97, 0.9, min(1, 0.6 + 0.5 * on) * light)
            ctx.arc(x, yv, rr * 0.8, 0, 2 * math.pi)
            ctx.fill()

    def crowd(self, ctx, gctx, cam, t, light, pulse, beat_i, flash=0.0, cheer=0.3):
        """Plateia: cabeça + ombros com camisolas de cores (luz da arena), braços no ar a festejar."""
        sx, sy, z, ok = cam.project(self.heads)
        m = ok & (sx > -80) & (sx < W + 80) & (sy > -80) & (sy < H + 120)
        if not m.any():
            return
        idx = np.nonzero(m)[0]
        idx = idx[np.argsort(-z[idx])]
        rr = np.clip(cam.f * 0.12 / np.maximum(z[idx], 0.1), 1.5, 40)
        pal = CROWD_COLS
        lk = 0.30 + 0.12 * pulse
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i, r_ in zip(idx, rr):
            x, y = sx[i], sy[i]
            tint = self.tint[i]
            col = pal[int(tint * len(pal)) % len(pal)]
            # braços no ar (parte da plateia; mais depois do drop), a abanar à batida
            if tint > 1 - 0.35 * cheer - 0.1 and r_ > 2.5:
                w = math.sin(t * 7 + self.seed[i]) * 0.35 + 0.25 * pulse
                ctx.set_source_rgba(*(c * lk * light for c in col), 1)
                ctx.set_line_width(max(1.0, r_ * 0.7))
                for sd in (-1, 1):
                    ctx.move_to(x + sd * 1.3 * r_, y + 1.9 * r_)
                    ctx.line_to(x + sd * (1.9 + w * sd) * r_, y - 1.4 * r_)
                ctx.stroke()
            # ombros (camisola de cor) e cabeça escura
            ctx.new_path()
            ctx.arc(x, y + 2.6 * r_, 1.9 * r_, math.pi, 2 * math.pi)
            ctx.close_path()
            ctx.set_source_rgba(*(0.02 + c * lk * light for c in col), 1)
            ctx.fill()
            ctx.arc(x, y, r_, 0, 2 * math.pi)
            ctx.set_source_rgba(0.03, 0.025, 0.03, 1)
            ctx.fill()
            if r_ > 3:          # contraluz no topo da cabeça
                ctx.arc(x, y, r_, math.pi * 1.15, math.pi * 1.85)
                ctx.set_source_rgba(0.6, 0.55, 0.8, 0.35 * light)
                ctx.set_line_width(max(1.0, r_ * 0.18))
                ctx.stroke()
        # telemóveis / flashes
        ph = idx[self.phone[idx]]
        for i in ph:
            tw = 0.5 + 0.5 * math.sin(t * 3 + self.seed[i])
            a = (0.35 + 0.4 * tw + 0.5 * pulse * (self.tint[i] > 0.5)) * light
            r_ = clamp(cam.f * 0.03 / max(z[i], 0.1), 1.2, 7)
            gctx.set_source_rgba(0.9, 0.95, 1.0, 0.8 * a)
            gctx.arc(sx[i], sy[i] + r_, r_ * 3, 0, 2 * math.pi)
            gctx.fill()
            ctx.set_source_rgba(0.95, 0.97, 1.0, a)
            ctx.arc(sx[i], sy[i] + r_, r_, 0, 2 * math.pi)
            ctx.fill()
        if flash > 0:      # flashes de máquinas fotográficas
            r = random.Random(beat_i * 7 + 1)
            for _ in range(int(14 * flash)):
                i = idx[r.randrange(len(idx))]
                age = (t * 30 + r.random() * 10) % 10 / 10
                a = flash * max(0, 1 - age * 4)
                if a <= 0:
                    continue
                gctx.set_source_rgba(1, 1, 1, a)
                gctx.arc(sx[i], sy[i], 16, 0, 2 * math.pi)
                gctx.fill()
                ctx.set_source_rgba(1, 1, 1, a)
                ctx.arc(sx[i], sy[i], 4, 0, 2 * math.pi)
                ctx.fill()

    def balcony(self, ctx, gctx, cam, light, pulse, col=(0.2, 0.85, 1.0)):
        for d, y in ((12.5, 5.4),):
            sq = [(-d, y, -d), (d, y, -d), (d, y, d), (-d, y, d)]
            for c, wd, a in ((gctx, 8, 0.6 * (0.6 + 0.4 * pulse)), (ctx, 2.5, 0.9)):
                c.set_source_rgba(*col, a * light)
                c.set_line_width(wd)
                if cam.polyline(c, sq, closed=True):
                    c.stroke()

    def ring(self, ctx, gctx, cam, t, light, pulse, beat_i):
        # chão da arena
        F = 30
        if cam.poly(ctx, [(-F, FLOOR_Y, -F), (F, FLOOR_Y, -F), (F, FLOOR_Y, F), (-F, FLOOR_Y, F)]):
            ctx.set_source_rgba(0.012, 0.012, 0.02, 1)
            ctx.fill()
        # saia do ringue (4 lados)
        A = APRON
        for side in range(4):
            a0, a1 = _sq_pt(A, side, 0, 0), _sq_pt(A, side, 1, 0)
            quad = [a0, a1, (a1[0], FLOOR_Y, a1[2]), (a0[0], FLOOR_Y, a0[2])]
            if cam.poly(ctx, quad):
                ctx.set_source_rgba(0.02, 0.02, 0.035, 1)
                ctx.fill()
            # painel com o nome da arena (faixa clara + texto)
            self._apron_panel(ctx, cam, side, light, pulse)
        # lona
        if cam.poly(ctx, [(-A, 0, -A), (A, 0, -A), (A, 0, A), (-A, 0, A)]):
            ctx.set_source_rgba(0.035, 0.035, 0.07, 1)
            ctx.fill()
        k = 0.55 + 0.45 * pulse
        # linhas néon: borda da lona e círculo central
        for col, pts, wd in (((1.0, 0.25, 0.65), [(-A, 0.01, -A), (A, 0.01, -A), (A, 0.01, A), (-A, 0.01, A)], 3),):
            for c, w_, a in ((gctx, 10, 0.6 * k), (ctx, wd, 0.9)):
                c.set_source_rgba(*col, a * light)
                c.set_line_width(w_)
                if cam.polyline(c, pts, closed=True):
                    c.stroke()
        circ = [(1.3 * math.cos(a), 0.01, 1.3 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)[:-1]]
        for c, w_, a in ((gctx, 8, 0.45 * k), (ctx, 2, 0.6)):
            c.set_source_rgba(0.2, 0.85, 1.0, a * light)
            c.set_line_width(w_)
            if cam.polyline(c, circ, closed=True):
                c.stroke()

    def _apron_panel(self, ctx, cam, side, light, pulse):
        A = APRON
        f0, f1, y0, y1 = 0.18, 0.82, -0.85, -0.25
        P = [_sq_pt(A + 0.01, side, f, 0) for f in (f0, f1)]
        quad = [(P[0][0], y1, P[0][2]), (P[1][0], y1, P[1][2]), (P[1][0], y0, P[1][2]), (P[0][0], y0, P[0][2])]
        if not cam.poly(ctx, quad):
            return
        ctx.set_source_rgba(0.08, 0.08, 0.11, 1)
        ctx.fill()
        # texto: afinidade a partir de 3 cantos projetados
        o, xa, ya = cam.pt(quad[3]), cam.pt(quad[2]), cam.pt(quad[0])
        if not (o and xa and ya) or min(o[2], xa[2], ya[2]) < 0.3:
            return
        Wl, Hl = 1000.0, 100.0
        mtx = cairo.Matrix((xa[0] - o[0]) / Wl, (xa[1] - o[1]) / Wl, (ya[0] - o[0]) / Hl, (ya[1] - o[1]) / Hl,
                           o[0], o[1])
        ctx.save()
        try:
            ctx.transform(mtx)
        except cairo.Error:
            ctx.restore()
            return
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(62)
        txt = "THE PSYCH ARENA"
        e = ctx.text_extents(txt)
        ctx.move_to(500 - e.x_advance / 2, 72)
        ctx.text_path(txt)
        ctx.set_source_rgba(0.92, 0.92, 0.96, (0.55 + 0.1 * pulse) * light)
        ctx.fill()
        ctx.set_source_rgba(1.0, 0.25, 0.65, 0.8 * light)
        ctx.rectangle(30, 8, 940, 5)
        ctx.rectangle(30, 88, 940, 5)
        ctx.fill()
        ctx.restore()

    def pools(self, ctx, cam, targets, light, pulse, col=(1.0, 0.95, 0.85)):
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        for (tx, tz), a in targets:
            for rad, al in ((1.25, 0.05), (0.85, 0.07), (0.5, 0.08)):
                pts = [(tx + rad * math.cos(u), 0.02, tz + rad * math.sin(u)) for u in np.linspace(0, 2 * math.pi, 28)[:-1]]
                if cam.poly(ctx, pts):
                    ctx.set_source_rgba(*col, al * a * light * (0.8 + 0.4 * pulse))
                    ctx.fill()
        ctx.restore()

    def ropes(self, ctx, gctx, cam, t, light, pulse, beat_i):
        k = 0.55 + 0.45 * pulse
        corners = [(-R, -R), (R, -R), (R, R), (-R, R)]
        # postes e almofadas
        for (cx, cz) in corners:
            col = CORNER_COLS[(int(math.copysign(1, cx)), int(math.copysign(1, cz)))]
            ctx.set_source_rgba(0.5, 0.52, 0.6, 0.9 * light)
            ctx.set_line_width(3)
            if cam.line(ctx, (cx, 0, cz), (cx, 1.45, cz)):
                ctx.stroke()
            for h in (0.5, 0.9, 1.3):
                for c, wd, a in ((gctx, 20, 0.5 * k), (ctx, 16, 1.0)):
                    c.set_source_rgba(*(col if c is gctx else tuple(0.1 + 0.75 * v for v in col)), a * light)
                    c.set_line_width(wd)
                    if cam.line(c, (cx, h - 0.13, cz), (cx, h + 0.13, cz)):
                        c.stroke()
        for j, h in enumerate((1.3, 0.9, 0.5)):
            col = ROPE_COLS[j]
            pts = [(cx, h, cz) for cx, cz in corners]
            for c, wd, a in ((gctx, 12, 0.65 * k), (ctx, 6, 0.9), (ctx, 2, 1.0)):
                cc = col if wd != 2 else tuple(v + (1 - v) * 0.6 for v in col)
                c.set_source_rgba(*cc, a * light)
                c.set_line_width(wd)
                if cam.polyline(c, pts, closed=True):
                    c.stroke()

    def beams(self, ctx, gctx, cam, targets, light, pulse, beat_i, col=(1.0, 0.95, 0.85), strength=1.0):
        """Feixes dos holofotes (fita virada para a câmara) até aos alvos na lona."""
        if strength <= 0.01:
            return
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        nt = len(targets)
        for i, p in enumerate(self.cans):
            (tx, tz), ta = targets[i % nt]
            T = np.array((tx, 0.0, tz))
            Pc = np.array(p)
            d = T - Pc
            v = (Pc + T) / 2 - cam.pos
            u = np.cross(d, v)
            n = np.linalg.norm(u)
            if n < 1e-6:
                continue
            u /= n
            on = 0.6 + 0.4 * (pulse if (i + beat_i) % 2 == 0 else 0.3 * pulse)
            for w0, w1, a in ((0.25, 1.1, 0.035), (0.12, 0.55, 0.05)):
                quad = [Pc - u * w0, Pc + u * w0, T + u * w1, T - u * w1]
                if cam.poly(ctx, quad):
                    ctx.set_source_rgba(*col, a * on * ta * light * strength)
                    ctx.fill()
        ctx.restore()


def _sq_pt(hs, side, f, y):
    s = -hs + 2 * hs * f
    x, z = ((s, -hs), (hs, s), (-s, hs), (-hs, -s))[side]
    return (x, y, z)


def smear(surf, tmp, dx, dy, n=6, alpha=0.2):
    """Arrasto de movimento (viragens rápidas de câmara): cópias deslocadas ao longo do movimento."""
    if abs(dx) + abs(dy) < 6:
        return
    tc = cairo.Context(tmp)
    tc.set_operator(cairo.OPERATOR_SOURCE)
    tc.set_source_surface(surf, 0, 0)
    tc.paint()
    c = cairo.Context(surf)
    for i in range(1, n + 1):
        f = i / n
        c.set_source_surface(tmp, -dx * f, -dy * f)
        c.paint_with_alpha(alpha * (1 - 0.5 * f))


def glove_side(ctx, x, y, s, col, rot=0.0, alpha=1.0, line=(0.03, 0.03, 0.05)):
    """Luva de boxe de perfil (sem néon), a apontar para a ESQUERDA: nós dos dedos à esquerda, punho à direita.
    (x, y) = centro da luva; s = escala (1 -> ~260 px de comprimento)."""
    fill = tuple(0.06 + 0.62 * c for c in col)
    dark = tuple(0.03 + 0.4 * c for c in col)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s, s)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    def shape(c):
        c.move_to(60, -78)
        c.curve_to(10, -102, -110, -96, -128, -20)        # topo até aos nós
        c.curve_to(-140, 40, -96, 92, -20, 90)            # frente e baixo
        c.curve_to(30, 88, 62, 70, 70, 46)
        c.close_path()
    # punho (cuff)
    ctx.rectangle(48, -70, 92, 118)
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*line, alpha)
    ctx.set_line_width(7)
    ctx.stroke()
    ctx.set_source_rgba(0.95, 0.95, 0.95, 0.85 * alpha)       # faixa branca no punho
    ctx.rectangle(62, -70, 16, 118)
    ctx.fill()
    shape(ctx)
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*line, alpha)
    ctx.set_line_width(7)
    ctx.stroke()
    # polegar por cima
    ctx.move_to(-30, -62)
    ctx.curve_to(-10, -100, 50, -96, 58, -60)
    ctx.set_source_rgba(*dark, alpha)
    ctx.set_line_width(5)
    ctx.stroke()
    # brilho do couro e costura
    ctx.move_to(-96, -38)
    ctx.curve_to(-80, -74, -20, -84, 20, -76)
    ctx.set_source_rgba(1, 1, 1, 0.35 * alpha)
    ctx.set_line_width(10)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()
    ctx.move_to(-110, 10)
    ctx.curve_to(-100, 60, -50, 78, 20, 72)
    ctx.set_source_rgba(*dark, alpha)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.restore()


def sweat(ctx, x, y, age, seed, n=14, life=0.8, alpha=1.0, dirx=-1.0):
    """Gotas de suor a voar (direção dirx), com gravidade."""
    if not 0 <= age < life:
        return
    r = random.Random(seed)
    for _ in range(n):
        a = math.pi + r.uniform(-0.9, 0.9) if dirx < 0 else r.uniform(-0.9, 0.9)
        v = r.uniform(400, 1000)
        px = x + math.cos(a) * v * age
        py = y + math.sin(a) * v * age + 900 * age * age
        sz = r.uniform(5, 13) * (1 - 0.4 * age / life)
        al = alpha * (1 - age / life)
        ctx.save()
        ctx.translate(px, py)
        ctx.rotate(math.atan2(math.sin(a) * v + 1800 * age, math.cos(a) * v) + math.pi / 2)
        ctx.scale(0.7, 1.25)
        ctx.arc(0, 0, sz, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.75, 0.9, 1.0, 0.85 * al)
        ctx.fill()


def banner(ctx, cam, t, light, pulse, cx, y0, y1, z, width, text="LIKE & FOLLOW!!", n=14,
           cloth=(0.95, 0.95, 0.92), ink=(0.85, 0.08, 0.12), alpha=1.0):
    """Tarja de pano na bancada (virada para o ringue, normal -z), a ondular ao vento, com texto pintado.
    Desenha-se em tiras verticais, cada uma com a sua transformação afim (o texto ondula com o pano)."""
    x0 = cx - width / 2
    Wl, Hl = 1000.0, 200.0

    def wave(f):
        return 0.07 * math.sin(f * 9 + t * 4) + 0.03 * math.sin(f * 23 - t * 6)
    # medir o texto uma vez (unidades locais)
    ctx.save()
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(150)
    e = ctx.text_extents(text)
    ctx.restore()
    tsz = 150 * min(1.0, (Wl * 0.9) / max(1.0, e.x_advance))
    for i in range(n):
        f0, f1 = i / n, (i + 1) / n
        xa, xb = x0 + width * f0, x0 + width * f1
        wa, wb = wave(f0), wave(f1)
        q = [(xa, y1 + wa, z + wa * 0.5), (xb, y1 + wb, z + wb * 0.5), (xb, y0 + wb, z + wb * 0.5), (xa, y0 + wa, z + wa * 0.5)]
        P = [cam.pt(v) for v in q]
        if any(v is None for v in P) or min(v[2] for v in P) < 0.5:
            continue
        shade = 0.82 + 0.18 * math.cos(f0 * 9 + t * 4)
        ctx.move_to(P[0][0], P[0][1])
        for v in P[1:]:
            ctx.line_to(v[0], v[1])
        ctx.close_path()
        col = tuple(c * shade * (0.75 + 0.25 * light) for c in cloth)
        ctx.set_source_rgba(*col, alpha)
        ctx.fill()
        # texto desta tira: afinidade (canto inferior esquerdo, direita, cima)
        o, xr, yu = P[3], P[2], P[0]
        sw = Wl / n
        try:
            m = cairo.Matrix((xr[0] - o[0]) / sw, (xr[1] - o[1]) / sw, (yu[0] - o[0]) / Hl, (yu[1] - o[1]) / Hl,
                             o[0], o[1])
            ctx.save()
            ctx.move_to(P[0][0], P[0][1])
            for v in P[1:]:
                ctx.line_to(v[0], v[1])
            ctx.close_path()
            ctx.clip()
            ctx.transform(m)
            ctx.translate(-i * sw, 0)
            # local: x 0..1000 da esquerda para a direita, y 0 em baixo, 200 em cima -> virar o y
            ctx.translate(0, Hl)
            ctx.scale(1, -1)
            ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(tsz)
            ee = ctx.text_extents(text)
            ctx.move_to(Wl / 2 - ee.x_advance / 2, Hl / 2 + tsz * 0.36)
            ctx.text_path(text)
            ctx.set_source_rgba(*(c * shade for c in ink), alpha)
            ctx.fill()
            ctx.set_source_rgba(0.1, 0.1, 0.12, 0.9 * alpha)      # orla
            ctx.rectangle(0, 6, Wl, 10)
            ctx.rectangle(0, Hl - 16, Wl, 10)
            ctx.fill()
            ctx.restore()
        except cairo.Error:
            ctx.restore()
    # paus nas pontas (os adeptos a segurar)
    ctx.set_source_rgba(0.15, 0.15, 0.18, alpha)
    ctx.set_line_width(max(1.5, cam.f * 0.05 / max(1.0, abs(z - cam.pos[2]))))
    for xx, f in ((x0, 0.0), (x0 + width, 1.0)):
        if cam.line(ctx, (xx, y0 - 0.5, z), (xx, y1 + wave(f) + 0.1, z)):
            ctx.stroke()
