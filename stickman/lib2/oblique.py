"""Estilo 2 (natural): escadarias e escada rolante vistas como na referência das escadas (#020 v2).

Mundo 3D: x = largura (para a direita), y = altura (para cima), z = sentido da subida (para dentro).
Projeção oblíqua: ecrã = (x + A*z, -y - B*z). A subida vai para cima-direita (~48°), vêem-se os espelhos dos
degraus quase de frente, os cobertores por cima e a face lateral DIREITA de cada escadaria (a câmara está à
direita, em baixo, à frente). As escadarias ficam lado a lado na horizontal e assentam no CHÃO (y = 0):
o degrau n ocupa z em [n*ZRUN, (n+1)*ZRUN] e tem o cobertor a y = (n+1)*YRISE; depois de `top` é patamar.

Os bonecos (rig 2D de perfil, virados à direita) sobem com `motion.climb` num referencial próprio em que o degrau
tem RUN_R = A*ZRUN e RISE_R = YRISE + B*ZRUN; `setup(top)` acerta `stage`/`motion` para isso e `char_offset(xc)`
dá a translação do boneco que anda na posição de largura xc. O chão e o patamar sobem um pouco no ecrã à medida
que se afastam (nível fracionário em `lv`), por isso os pés assentam sempre no sítio certo.

Peças: `Flight` (escadaria limpa que acende por degrau, face lateral em blocos até ao chão), `Escalator`
(degraus a mover que saem do chão e achatam no topo, balaustradas de vidro escuro com corrimão e fio dourado,
rebordos amarelos, placa de entrada verde iluminada), `floor` (chão escuro até às cortinas), `beam`/`pool`/
`char_glow` (luz), `P` (projeção).
"""
import math
import random

import cairo

from . import stage as st
from . import motion

A, B = 0.80, 0.30
ZRUN, YRISE = 58.0, 34.0
RUN_R = A * ZRUN
RISE_R = YRISE + B * ZRUN
K = B * ZRUN / RISE_R            # subida aparente do chão/patamar por degrau (em níveis)
TOP = 27


def P(x, y, z):
    return (x + A * z, -y - B * z)


def lv(n):
    """Nível (em RISE_R) do cobertor n no referencial dos bonecos; chão (n<0) e patamar (n>TOP) fracionários."""
    if n < 0:
        return -1.0 + (n + 1) * K
    if n > TOP:
        return TOP + (n - TOP) * K
    return float(n)


def lvc(v, sm=0.35):
    """Versão contínua (bacia): linear por troços com cantos suaves."""
    def f(u):
        if u < -1:
            return -1.0 + (u + 1) * K
        if u > TOP:
            return TOP + (u - TOP) * K
        return u
    return (f(v - sm) + 2 * f(v) + f(v + sm)) / 4


def setup(top):
    """Acerta stage/motion para esta vista (chamar antes de animar)."""
    global TOP
    TOP = top
    st.RUN, st.RISE, st.TOP = RUN_R, RISE_R, top
    st.lv = lv
    motion.RUN, motion.RISE = RUN_R, RISE_R
    motion._level = lvc


def char_offset(xc):
    return (xc, -(YRISE + 0.5 * B * ZRUN))


def rig_point(pt, xc):
    """Ponto do ecrã-mundo -> referencial do boneco na largura xc."""
    ox, oy = char_offset(xc)
    return (pt[0] - ox, pt[1] - oy)


def _poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def _bright(c, b):
    if b <= 0:
        return c
    return tuple(min(1.0, x + (1.0 - x) * 0.55 * b + 0.10 * b) for x in c)


def n_range(cam, pad=4):
    """Degraus possivelmente visíveis."""
    lo, hi = 1e9, -1e9
    for sx, sy in ((-300, -300), (1400, -300), (-300, 2300), (1400, 2300)):
        x, y = cam.to_world(sx, sy)
        # a diagonal da escada: z ~ (x - x0)/A e também ~ -(y)/(YRISE/ZRUN + B)
        for z in ((x - 600) / A, x / A, -y / (YRISE / ZRUN + B)):
            lo, hi = min(lo, z / ZRUN), max(hi, z / ZRUN)
    return int(math.floor(lo)) - pad, int(math.ceil(hi)) + pad


# ---------------------------------------------------------------- escadaria que acende
DARK = dict(tread=(0.20, 0.195, 0.21), tread_b=(0.15, 0.145, 0.16), riser=(0.115, 0.11, 0.125),
            riser_b=(0.085, 0.082, 0.095), side=(0.07, 0.068, 0.078), edge=(0.40, 0.39, 0.42))
LIT = dict(tread=(1.0, 0.93, 0.78), tread_b=(0.88, 0.77, 0.60), riser=(0.93, 0.81, 0.60),
           riser_b=(0.62, 0.49, 0.33), side=(0.36, 0.27, 0.17), edge=(1.0, 0.96, 0.85))


class Flight:
    def __init__(self, x0, x1, top, end):
        self.x0, self.x1, self.top, self.end = x0, x1, top, end

    def ytop(self, n):
        return (min(n, self.top) + 1) * YRISE

    def draw(self, ctx, cam, lit=lambda n: 0.0, boost=lambda n: 0.0):
        x0, x1 = self.x0, self.x1
        lo, hi = n_range(cam)
        lo, hi = max(lo, 0), min(hi, self.end)
        for n in range(hi, lo - 1, -1):
            k, b = lit(n), boost(n)
            za, zb = n * ZRUN, (n + 1) * ZRUN
            yt = self.ytop(n)
            # cobertor
            _poly(ctx, [P(x0, yt, za), P(x1, yt, za), P(x1, yt, zb), P(x0, yt, zb)])
            pa, pb = P(x0, yt, za), P(x0, yt, zb)
            g = cairo.LinearGradient(pa[0], pa[1], pb[0], pb[1])
            g.add_color_stop_rgb(0, *_bright(_mix(DARK["tread"], LIT["tread"], k), b))
            g.add_color_stop_rgb(1, *_bright(_mix(DARK["tread_b"], LIT["tread_b"], k), b))
            ctx.set_source(g)
            ctx.fill()
            # espelho (face da frente)
            if n <= self.top:
                yb = n * YRISE
                _poly(ctx, [P(x0, yb, za), P(x1, yb, za), P(x1, yt, za), P(x0, yt, za)])
                pa, pb = P(x0, yt, za), P(x0, yb, za)
                g = cairo.LinearGradient(pa[0], pa[1], pb[0], pb[1])
                g.add_color_stop_rgb(0, *_bright(_mix(DARK["riser"], LIT["riser"], k), b))
                g.add_color_stop_rgb(1, *_bright(_mix(DARK["riser_b"], LIT["riser_b"], k), b))
                ctx.set_source(g)
                ctx.fill()
                # sombra suave do degrau de cima no fundo do cobertor
            # aresta do nariz
            ctx.move_to(*P(x0, yt, za))
            ctx.line_to(*P(x1, yt, za))
            ctx.set_line_width(1.8)
            ctx.set_source_rgba(*_mix(DARK["edge"], LIT["edge"], k), 0.35 + 0.5 * k)
            ctx.stroke()
        # face lateral direita: perfil dos degraus até ao chão
        pts = [P(x1, 0, lo * ZRUN)]
        for n in range(lo, hi + 1):
            yt = self.ytop(n)
            pts += [P(x1, yt, n * ZRUN), P(x1, yt, (n + 1) * ZRUN)]
        pts.append(P(x1, 0, (hi + 1) * ZRUN))
        _poly(ctx, pts)
        ctx.set_source_rgb(*DARK["side"])
        ctx.fill()
        # sombra de contacto ao longo da base (assenta no chão)
        ctx.move_to(*P(x1, 0, lo * ZRUN))
        ctx.line_to(*P(x1, 0, (hi + 1) * ZRUN))
        ctx.set_line_width(3)
        ctx.set_source_rgba(0, 0, 0, 0.8)
        ctx.stroke()
        for n in range(lo, hi + 1):
            k, b = lit(n), boost(n)
            za, zb = n * ZRUN, (n + 1) * ZRUN
            yt = self.ytop(n)
            if k > 0.01:
                hgt = min(YRISE * 3.5, yt)
                q = [P(x1, yt, za), P(x1, yt, zb), P(x1, yt - hgt, zb), P(x1, yt - hgt, za)]
                _poly(ctx, q)
                g = cairo.LinearGradient(q[0][0], q[0][1], q[3][0], q[3][1])
                c = _bright(LIT["side"], b)
                g.add_color_stop_rgba(0, *c, 0.95 * k)
                g.add_color_stop_rgba(0.3, *c, 0.45 * k)
                g.add_color_stop_rgba(1, *c, 0.0)
                ctx.set_source(g)
                ctx.fill()
            # juntas dos blocos
            ctx.move_to(*P(x1, yt, za))
            ctx.line_to(*P(x1, max(0.0, yt - YRISE * 6), za))
            ctx.set_line_width(1.2)
            ctx.set_source_rgba(0, 0, 0, 0.5)
            ctx.stroke()
            ctx.move_to(*P(x1, yt, za))
            ctx.line_to(*P(x1, yt, zb))
            ctx.set_line_width(1.6)
            ctx.set_source_rgba(*_mix(DARK["edge"], LIT["edge"], k), 0.25 + 0.55 * k)
            ctx.stroke()


# ---------------------------------------------------------------- escada rolante
def _sp(x, k):
    x *= k
    return (x + math.log1p(math.exp(-x)) if x > 0 else math.log1p(math.exp(x))) / k


class Escalator:
    HR = 96.0

    def __init__(self, x0, x1, top, k=2.4):
        self.x0, self.x1, self.top, self.k = x0, x1, top, k

    def level(self, q):
        """Nível do degrau q: -1 = chão (placas planas em baixo), q a meio, top no cimo."""
        return -1.0 + _sp(q + 1, self.k) - _sp(q - self.top, self.k)

    def y(self, q):
        return (self.level(q) + 1) * YRISE

    def ground(self, q):
        """y do cobertor q no referencial dos bonecos."""
        return -(self.level(q) * YRISE + B * q * ZRUN)

    def nose_y(self, z):
        return self.y(z / ZRUN)

    def _rail(self, x, za, zb, h, step=0.2):
        pts = []
        z = za
        while z <= zb + 1e-6:
            pts.append(P(x, self.nose_y(z) + h, z))
            z += step * ZRUN
        return pts

    ZA, ZB_PAD = -2.6, 2.8

    def _panel(self, ctx, x, alpha, light=1.0):
        za, zb = self.ZA * ZRUN, (self.top + self.ZB_PAD) * ZRUN
        top = self._rail(x, za, zb, self.HR)
        base = self._rail(x, za, zb, 0.0)
        _poly(ctx, base + [(p[0], p[1] + 6) for p in reversed(top)])
        ctx.set_source_rgba(0.04, 0.045, 0.06, alpha)
        ctx.fill()
        # reflexo do vidro
        mid = self._rail(x, za, zb, self.HR * 0.55)
        low = self._rail(x, za, zb, self.HR * 0.30)
        _poly(ctx, mid + list(reversed(low)))
        ctx.set_source_rgba(0.6, 0.66, 0.78, 0.03 + 0.05 * alpha)
        ctx.fill()
        # rodapé dourado
        ctx.move_to(*base[0])
        for p in base[1:]:
            ctx.line_to(*p)
        ctx.set_line_width(2.2)
        ctx.set_source_rgba(0.98, 0.76, 0.28, 0.8 * light)
        ctx.stroke()
        # corrimão com curvas nas pontas
        a, b = top[0], top[-1]
        ctx.move_to(a[0] - 10, a[1] + self.HR - 6)
        ctx.curve_to(a[0] - 52, a[1] + 30, a[0] - 34, a[1] - 4, a[0], a[1])
        for p in top[1:]:
            ctx.line_to(*p)
        ctx.curve_to(b[0] + 34, b[1] - 4, b[0] + 52, b[1] + 30, b[0] + 10, b[1] + self.HR - 6)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(11)
        ctx.set_source_rgb(0.015, 0.015, 0.02)
        ctx.stroke_preserve()
        ctx.set_line_width(2.0)
        ctx.set_source_rgba(0.95, 0.78, 0.40, 0.55)
        ctx.stroke()

    def draw_back(self, ctx, cam, off=0.0, plate_glow=1.0, t=0.0):
        x0, x1 = self.x0, self.x1
        # placas do chão (entrada) e do topo
        for (za, zb, yy, entry) in ((self.ZA * ZRUN - 30, 0.0, 0.0, True),
                                    ((self.top + 0.6) * ZRUN, (self.top + self.ZB_PAD + 0.6) * ZRUN,
                                     (self.top + 1) * YRISE, False)):
            _poly(ctx, [P(x0, yy, za), P(x1, yy, za), P(x1, yy, zb), P(x0, yy, zb)])
            ctx.set_source_rgb(0.15, 0.155, 0.17)
            ctx.fill()
        self._panel(ctx, x0, 0.92)
        # degraus (do fundo para a frente)
        lo, hi = n_range(cam)
        fo = off - math.floor(off)
        qmin, qmax = self.ZA, self.top + 1.2
        for kk in range(int(math.ceil(min(hi, qmax))) + 1, int(math.floor(max(lo, qmin))) - 2, -1):
            q = kk + fo - 1
            if q < qmin - 0.5 or q > qmax:
                continue
            za, zb = q * ZRUN, (q + 1) * ZRUN
            yt, yp = self.y(q), self.y(q - 1)
            _poly(ctx, [P(x0, yt, za), P(x1, yt, za), P(x1, yt, zb), P(x0, yt, zb)])
            pa, pb = P(x0, yt, za), P(x0, yt, zb)
            g = cairo.LinearGradient(pa[0], pa[1], pb[0], pb[1])
            g.add_color_stop_rgb(0, 0.22, 0.225, 0.245)
            g.add_color_stop_rgb(1, 0.13, 0.13, 0.145)
            ctx.set_source(g)
            ctx.fill()
            for i in range(1, 11):
                x = x0 + (x1 - x0) * i / 11
                ctx.move_to(*P(x, yt, za + 4))
                ctx.line_to(*P(x, yt, zb - 2))
            ctx.set_line_width(1.0)
            ctx.set_source_rgba(0.04, 0.04, 0.05, 0.7)
            ctx.stroke()
            if yt - yp > 0.8:
                _poly(ctx, [P(x0, yp, za), P(x1, yp, za), P(x1, yt, za), P(x0, yt, za)])
                ctx.set_source_rgb(0.08, 0.08, 0.09)
                ctx.fill()
                for i in range(1, 14):
                    x = x0 + (x1 - x0) * i / 14
                    ctx.move_to(*P(x, yp, za))
                    ctx.line_to(*P(x, yt, za))
                ctx.set_line_width(1.0)
                ctx.set_source_rgba(0.3, 0.3, 0.34, 0.35)
                ctx.stroke()
            # rebordos amarelos (nariz e laterais)
            ctx.move_to(*P(x0 + 5, yt, za + 2))
            ctx.line_to(*P(x1 - 5, yt, za + 2))
            for x in (x0 + 7, x1 - 7):
                ctx.move_to(*P(x, yt, za + 2))
                ctx.line_to(*P(x, yt, zb - 4))
            ctx.set_line_width(2.4)
            ctx.set_source_rgba(1.0, 0.80, 0.22, 0.88)
            ctx.stroke()
        # placa de entrada verde
        if plate_glow > 0:
            za, zb = (self.ZA + 0.25) * ZRUN, -0.25 * ZRUN
            q = [P(x0 + 12, 0, za), P(x1 - 12, 0, za), P(x1 - 12, 0, zb), P(x0 + 12, 0, zb)]
            _poly(ctx, q)
            ctx.set_source_rgba(0.40, 1.0, 0.66, 0.42 * plate_glow)
            ctx.fill()
            for i in range(1, 12):
                x = x0 + 12 + (x1 - x0 - 24) * i / 12
                ctx.move_to(*P(x, 0, za))
                ctx.line_to(*P(x, 0, zb))
            ctx.set_line_width(1.0)
            ctx.set_source_rgba(0.1, 0.35, 0.2, 0.5)
            ctx.stroke()
            cx, cy = P((x0 + x1) / 2, 0, (za + zb) / 2)
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_ADD)
            g = cairo.RadialGradient(cx, cy, 0, cx, cy, 200)
            g.add_color_stop_rgba(0, 0.3, 1.0, 0.55, 0.40 * plate_glow)
            g.add_color_stop_rgba(1, 0.3, 1.0, 0.55, 0.0)
            ctx.set_source(g)
            ctx.arc(cx, cy, 200, 0, 2 * math.pi)
            ctx.fill()
            # pequena luz verde no poste da entrada
            px, py = P(x1, 40, self.ZA * ZRUN + 6)
            g = cairo.RadialGradient(px, py, 0, px, py, 40)
            g.add_color_stop_rgba(0, 0.5, 1.0, 0.7, 0.9 * plate_glow)
            g.add_color_stop_rgba(1, 0.5, 1.0, 0.7, 0.0)
            ctx.set_source(g)
            ctx.arc(px, py, 40, 0, 2 * math.pi)
            ctx.fill()
            ctx.restore()

    def draw_front(self, ctx, cam):
        x1 = self.x1
        za, zb = self.ZA * ZRUN, (self.top + self.ZB_PAD) * ZRUN
        base = self._rail(x1, za, zb, 0.0)
        skirt = [(p[0], p[1]) for p in self._rail(x1, za, zb, -70.0)]
        skirt = [(p[0], min(p[1], P(x1, 0, (p[0] - x1) / A)[1])) for p in skirt]
        _poly(ctx, base + list(reversed(skirt)))
        ctx.set_source_rgb(0.05, 0.05, 0.06)
        ctx.fill()
        self._panel(ctx, x1, 0.22)

    def rail_point(self, z):
        return P(self.x1, self.nose_y(z) + self.HR, z)


# ---------------------------------------------------------------- chão, luz
def floor(ctx, cam, zwall=520.0, col=(0.095, 0.095, 0.11)):
    """Chão escuro (y = 0) do primeiro plano até às cortinas (z = zwall), com transição suave."""
    yl = -B * zwall
    x0, _ = cam.to_world(-400, 0)
    x1, _ = cam.to_world(1500, 0)
    g = cairo.LinearGradient(0, yl - 60, 0, yl + 500)
    g.add_color_stop_rgba(0, *col, 0.0)
    g.add_color_stop_rgba(0.12, *col, 0.95)
    g.add_color_stop_rgba(1, col[0] * 0.55, col[1] * 0.55, col[2] * 0.55, 1.0)
    ctx.rectangle(x0, yl - 60, x1 - x0, 6000)
    ctx.set_source(g)
    ctx.fill()
    # juntas do pavimento (linhas ao longo da largura e da profundidade) para se ler como chão
    ctx.save()
    ctx.rectangle(x0, yl, x1 - x0, 6000)
    ctx.clip()
    for i in range(-12, 13):
        z = zwall - i * 140.0
        ctx.move_to(*P(-3000, 0, z))
        ctx.line_to(*P(3000, 0, z))
    for i in range(-20, 21):
        x = i * 170.0
        ctx.move_to(*P(x, 0, zwall))
        ctx.line_to(*P(x, 0, zwall - 3000))
    ctx.set_line_width(1.2)
    ctx.set_source_rgba(1, 1, 1, 0.035)
    ctx.stroke()
    ctx.restore()


def char_glow(ctx, x, y, r=170, inten=1.0, col=(1.0, 0.80, 0.52)):
    if inten <= 0.01:
        return
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.translate(x, y)
    ctx.scale(1.0, 0.6)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, r)
    g.add_color_stop_rgba(0, *col, 0.28 * inten)
    g.add_color_stop_rgba(0.45, *col, 0.09 * inten)
    g.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def beam(ctx, x, y, inten, top_y=-2600, w_top=60, w_bot=150, col=(1.0, 0.82, 0.45), t=0.0, seed=5, lean=60):
    """Feixe de luz dourada a cair de cima sobre (x, y) (ADD), com poeira."""
    if inten <= 0.01:
        return
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    xt = x + lean
    for (wt, wb, a) in ((w_top * 1.8, w_bot * 1.7, 0.10), (w_top, w_bot, 0.22), (w_top * 0.45, w_bot * 0.5, 0.22)):
        g = cairo.LinearGradient(xt - wt, 0, xt + wt, 0)
        g.add_color_stop_rgba(0, *col, 0.0)
        g.add_color_stop_rgba(0.5, *col, a * inten)
        g.add_color_stop_rgba(1, *col, 0.0)
        ctx.move_to(xt - wt, top_y)
        ctx.line_to(xt + wt, top_y)
        ctx.line_to(x + wb, y)
        ctx.line_to(x - wb, y)
        ctx.close_path()
        ctx.set_source(g)
        ctx.fill()
    rnd = random.Random(seed)
    for i in range(60):
        v = rnd.random()
        yy = y + (top_y - y) * ((v + t * rnd.uniform(0.02, 0.06)) % 1.0)
        kk = (yy - top_y) / (y - top_y)
        cx = xt + (x - xt) * kk
        ww = (w_top + (w_bot - w_top) * kk) * 0.8
        xx = cx + ww * (rnd.random() * 2 - 1) + 8 * math.sin(t * 1.3 + i)
        ctx.set_source_rgba(1.0, 0.9, 0.65, 0.5 * inten * rnd.uniform(0.3, 1.0))
        ctx.arc(xx, yy, rnd.uniform(1.2, 3.0), 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


def pool(ctx, x, y, rx, ry, inten, col=(1.0, 0.85, 0.55)):
    if inten <= 0.01:
        return
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.translate(x, y)
    ctx.scale(rx, ry)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, *col, 0.55 * inten)
    g.add_color_stop_rgba(0.6, *col, 0.18 * inten)
    g.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()
