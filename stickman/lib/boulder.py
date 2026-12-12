"""#016 boulder: encosta néon (Hill), pedra redonda néon, bandeira "THE TOP" e poses de empurrar numa encosta
(para a direita a subir e para a esquerda a descer, em fila: cada um empurra as costas do da frente)."""
import math

import cairo

from . import stick as S
from .core import FONT, clamp, draw_text, text_width
from .scale import _neon_line


def _soft(v, c):
    """max(0, v) com o canto arredondado (largura c)."""
    if v <= -c:
        return 0.0
    if v >= c:
        return v
    return (v + c) ** 2 / (4 * c)


class Hill:
    """Encosta a subir da esquerda para a direita até um cume plano [x0, x1] em y = peak_y; do outro lado desce."""

    def __init__(self, x0=720, x1=800, peak_y=960, up=0.6, down=1.0, floor=1480, corner=46):
        self.x0, self.x1, self.py, self.up, self.down, self.floor, self.c = x0, x1, peak_y, up, down, floor, corner
        self.angle = math.atan(up)

    def ground(self, x):
        y = self.py + self.up * _soft(self.x0 - x, self.c) + self.down * _soft(x - self.x1, self.c)
        return min(y, self.floor)

    def draw(self, ctx, gctx, col=(0.78, 0.84, 1.0), pulse=0.0, alpha=1.0):
        from .core import W
        xs = [x for x in range(-40, W + 41, 6)]
        pts = [(x, self.ground(x)) for x in xs]
        # corpo escuro da encosta (tapa o brilho por trás)
        for c in (ctx, gctx):
            c.move_to(*pts[0])
            for q in pts[1:]:
                c.line_to(*q)
            c.line_to(W + 40, self.floor)
            c.line_to(-40, self.floor)
            c.close_path()
        gctx.save()
        gctx.set_operator(cairo.OPERATOR_DEST_OUT)
        gctx.set_source_rgba(0, 0, 0, 1)
        gctx.fill()
        gctx.restore()
        lg = cairo.LinearGradient(0, self.py, 0, self.floor)
        lg.add_color_stop_rgba(0, 0.055, 0.06, 0.08, alpha)
        lg.add_color_stop_rgba(1, 0.018, 0.018, 0.026, alpha)
        ctx.set_source(lg)
        ctx.fill()
        # estratos finos paralelos à encosta (textura)
        for k, (dy, a) in enumerate(((34, 0.10), (86, 0.07), (160, 0.05), (260, 0.035))):
            seg = [(x, min(self.floor - 4, y + dy + 6 * math.sin(x * 0.013 + k * 1.7))) for x, y in pts]
            ctx.set_source_rgba(*col, a * alpha)
            ctx.set_line_width(1.5)
            ctx.move_to(*seg[0])
            for q in seg[1:]:
                ctx.line_to(*q)
            ctx.stroke()
        # pedrinhas
        import random as _r
        r = _r.Random(5)
        for _ in range(60):
            x = r.uniform(0, W)
            y = self.ground(x) + r.uniform(10, 240)
            if y > self.floor - 6:
                continue
            ctx.set_source_rgba(*col, r.uniform(0.04, 0.12) * alpha)
            ctx.arc(x, y, r.uniform(1.2, 3.2), 0, 2 * math.pi)
            ctx.fill()
        _neon_line(ctx, gctx, pts, col, 3.0, alpha * (0.85 + 0.15 * pulse), 0.35 + 0.25 * pulse, dark=False)


STONE = (0.86, 0.84, 0.80)


def draw_boulder(ctx, gctx, c, r, ang, col=STONE, pulse=0.0, alpha=1.0, hot=0.0):
    """Pedra redonda néon: contorno irregular que roda com a pedra, interior escuro, fissuras e crateras."""
    x, y = c
    n = 72
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (1 + 0.035 * math.sin(3 * (a - ang) + 0.7) + 0.022 * math.sin(7 * (a - ang) + 2.1)
                  + 0.012 * math.sin(13 * (a - ang)))
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    gctx.save()
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)
    gctx.move_to(*pts[0])
    for q in pts[1:]:
        gctx.line_to(*q)
    gctx.close_path()
    gctx.set_source_rgba(0, 0, 0, alpha)
    gctx.fill()
    gctx.restore()
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r * 1.05)
    g.add_color_stop_rgba(0, 0.13 + 0.25 * hot, 0.12 + 0.2 * hot, 0.12 + 0.1 * hot, alpha)
    g.add_color_stop_rgba(1, 0.025, 0.025, 0.03, alpha)
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.close_path()
    ctx.set_source(g)
    ctx.fill()
    # fissuras e crateras a rodar
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (x + r * (u * ca - v * sa), y + r * (u * sa + v * ca))

    for line in (((-0.62, -0.25), (-0.15, -0.05), (0.12, -0.5), (0.28, -0.7)),
                 ((-0.15, -0.05), (0.02, 0.45), (-0.12, 0.72)),
                 ((0.32, 0.12), (0.7, 0.28), (0.86, 0.2)),
                 ((-0.55, 0.35), (-0.35, 0.55))):
        _neon_line(ctx, gctx, [P(*q) for q in line], col, 1.8, 0.45 * alpha, 0.15, dark=False)
    for (u, v, rr) in ((0.45, -0.35, 0.11), (-0.4, 0.62, 0.08), (0.5, 0.55, 0.06), (-0.62, -0.55, 0.07)):
        cx, cy = P(u, v)
        ctx.arc(cx, cy, r * rr, 0, 2 * math.pi)
        ctx.set_source_rgba(*col, 0.28 * alpha)
        ctx.set_line_width(1.6)
        ctx.stroke()
    _neon_line(ctx, gctx, pts + [pts[0]], col, 4.2, alpha, 0.45 + 0.3 * pulse, dark=True)
    # brilho de aresta em cima à esquerda (volume)
    ctx.arc(x, y, r * 0.86, math.radians(195), math.radians(250))
    ctx.set_source_rgba(1, 1, 1, 0.18 * alpha)
    ctx.set_line_width(3)
    ctx.stroke()


def summit_flag(ctx, gctx, x, y, t, col, pulse=0.0, alpha=1.0, label="THE TOP", size=34):
    """Mastro com bandeira dourada a ondular no cume e o letreiro por cima."""
    if alpha <= 0:
        return
    top = y - 96
    _neon_line(ctx, gctx, [(x, y), (x, top)], (0.9, 0.9, 0.95), 2.4, alpha, 0.3, dark=True)
    pts = []
    for i in range(13):
        u = i / 12
        pts.append((x + 58 * u, top + 4 + 6 * u * math.sin(t * 6 - u * 5)))
    bot = [(px, py + 30 - 12 * (i / 12)) for i, (px, py) in enumerate(pts)]
    poly = pts + bot[::-1]
    for c, a in ((gctx, (0.5 + 0.4 * pulse) * alpha), (ctx, 0.9 * alpha)):
        c.move_to(*poly[0])
        for q in poly[1:]:
            c.line_to(*q)
        c.close_path()
        c.set_source_rgba(*col, a)
        c.fill()
    sp = size * 0.22
    w = text_width(ctx, label, size, sp, FONT)
    ty = top - 22
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        draw_text(ctx, label, x - w / 2 + ox, ty + oy, size, (0, 0, 0, 0.7 * alpha), sp, font=FONT)
    draw_text(gctx, label, x - w / 2, ty, size, (*col, (0.45 + 0.35 * pulse) * alpha), sp, font=FONT)
    lite = tuple(c + (1 - c) * 0.35 for c in col)
    draw_text(ctx, label, x - w / 2, ty, size, (*lite, alpha), sp, font=FONT)
    ctx.new_path()
    gctx.new_path()


# ---------- poses numa encosta ----------
def _solve_x(make, target, reach, x_guess, it=6):
    """Procura a abcissa x tal que o pescoço de make(x) fique a `reach` do alvo (as mãos chegam lá)."""
    x = x_guess
    for _ in range(it):
        p = make(x)
        nx, ny = p["neck"]
        dx, dy = target[0] - nx, target[1] - ny
        d = math.hypot(dx, dy)
        x += (d - reach) * dx / max(d, 1e-3)
    return x


def push_right(ground, target, phase, lean=40, crouch=0.0, stride=15):
    """A empurrar para a DIREITA (a subir) com as mãos em `target`. Devolve a pose."""
    L = (S.UPPER + S.FORE) * 0.86
    mk = lambda x: S.push_pose(ground, x, phase, target, lean, stride, 9, crouch)
    x = _solve_x(mk, target, L, target[0] - 70 * S.K)
    return mk(x)


def push_left(ground, target, phase, lean=40, crouch=0.0, stride=15):
    """A empurrar para a ESQUERDA com as mãos em `target` (espelho de push_right, terreno também espelhado)."""
    m = target[0]
    g2 = lambda x: ground(2 * m - x)
    return S.mirror(push_right(g2, target, phase, lean, crouch, stride), m)


def rot_pose(p, c, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return {k: (c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca)
            for k, (x, y) in p.items()}


def kneel_push_slope(ground, ang, target, slide=0.0):
    """De joelhos na encosta (ângulo `ang`, a subir para a direita) a segurar algo em `target` (braços esticados)."""
    from . import neon as N
    L = (S.UPPER + S.FORE) * 0.9

    def mk(x):
        gy = ground(x)
        loc = _rot(target, (x, gy), ang)
        return rot_pose(N.kneel_push(gy, x, loc, slide), (x, gy), -ang)

    x = _solve_x(mk, target, L, target[0] - 60 * S.K)
    return mk(x)


def _rot(pt, c, a):
    ca, sa = math.cos(a), math.sin(a)
    x, y = pt[0] - c[0], pt[1] - c[1]
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)


def back_point(p, facing=1):
    """Ponto das costas (meio do tronco, do lado de trás) onde o de trás põe as mãos."""
    hx, hy = p["hip"]
    nx, ny = p["neck"]
    return (hx + (nx - hx) * 0.55 - facing * 7 * S.K, hy + (ny - hy) * 0.55)


def contact(center, r, y, side):
    """Ponto da pedra (centro, raio) à altura y, do lado side (-1 esquerda, +1 direita)."""
    dy = clamp((y - center[1]) / r, -0.95, 0.95)
    return (center[0] + side * r * math.sqrt(1 - dy * dy), center[1] + dy * r)


def on_boulder(make, c, r, side, it=3):
    """Pose a empurrar a pedra (centro c, raio r) pelo lado `side`: as mãos vão para o ponto da pedra mais perto
    do pescoço (make(target) -> pose). Devolve (pose, ponto de contacto)."""
    a = math.radians(160 if side < 0 else 20)
    tgt = (c[0] + side * abs(math.cos(a)) * r, c[1] + math.sin(a) * r * 0.6)
    p = make(tgt)
    for _ in range(it):
        nx, ny = p["neck"]
        dx, dy = nx - c[0], ny - c[1] - 6 * S.K
        d = max(1e-3, math.hypot(dx, dy))
        tgt = (c[0] + dx / d * r, c[1] + dy / d * r)
        p = make(tgt)
    return p, tgt
