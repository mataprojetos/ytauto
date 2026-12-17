"""Estilo 2 (natural): várias escadarias PARALELAS lado a lado (em profundidade) + escada rolante (#020 escadas).

Mesma geometria de `stage.py` (degrau n em x [n*RUN, (n+1)*RUN), cobertor a y = -lv(n)*RISE, profundidade z
para cima-esquerda com o vetor `stage.D`). Cada escadaria começa na profundidade `z0` e tem largura `wd`:
- `LitStairs`: escadaria limpa só de degraus, escura, que GANHA LUZ por degrau (`lit(n)` 0..1): cobertor e espelho
  passam de pedra escura a bege-dourado quente, com fio de luz no nariz e calor na face lateral.
  `lit_from_progress` faz a função a partir do máximo de degraus que o boneco já subiu (acende 1–2 à frente).
- `Escalator`: escada rolante escura com rebordos dourados (linhas amarelas nos degraus), balaustradas de vidro
  escuro com corrimão, placa de entrada iluminada (verde) em baixo; `off` = deslocamento dos degraus (em degraus);
  `level(q)` = altura contínua (achata em baixo e no topo). Desenhar `draw_back` antes do boneco e `draw_front`
  (vidro e corrimão da frente) depois.
- `curtain_tile` (cortinas escuras de teatro para o fundo), `beam` (luz dourada a cair de cima sobre um ponto),
  `pool` (mancha de luz no chão), `char_glow` (luz quente à volta do degrau do boneco).
Ordem de desenho: da escadaria mais funda (z maior) para a mais perto, cada uma seguida do seu boneco.
"""
import math
import random

import cairo
import numpy as np

from . import stage as st
from .stage import RUN, RISE, D


def zoff(z):
    """Deslocamento no ecrã (mundo) de um ponto à profundidade z."""
    return (D[0] * z, D[1] * z)


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def visible_range(cam, pad=10):
    x0, y0 = cam.to_world(-300, 2300)
    x1, y1 = cam.to_world(1400, -400)
    nmin = int(math.floor(min(x0 / RUN, -y0 / RISE))) - pad
    nmax = int(math.ceil(max(x1 / RUN, -y1 / RISE))) + pad + 8
    return nmin, nmax


def lit_from_progress(smax, ahead=1.2, soft=0.9):
    """lit(n) = 1 nos degraus até smax + ahead, a desvanecer em `soft` degraus."""
    def f(n):
        return max(0.0, min(1.0, (smax + ahead - n) / soft + 1.0))
    return f


# ---------------------------------------------------------------- escadaria que acende
DARK = dict(tread=(0.19, 0.185, 0.20), tread_b=(0.13, 0.125, 0.14), riser=(0.105, 0.10, 0.115),
            riser_b=(0.07, 0.068, 0.078), side=(0.075, 0.072, 0.082), edge=(0.42, 0.41, 0.44))
LIT = dict(tread=(0.97, 0.87, 0.68), tread_b=(0.78, 0.65, 0.47), riser=(0.74, 0.60, 0.42),
           riser_b=(0.50, 0.38, 0.25), side=(0.30, 0.22, 0.14), edge=(1.0, 0.95, 0.82))


class LitStairs:
    def __init__(self, z0, wd, seed=1):
        self.z0, self.wd = z0, wd
        self.seed = seed

    def corners(self, x, y):
        a = (x + D[0] * self.z0, y + D[1] * self.z0)
        b = (x + D[0] * (self.z0 + self.wd), y + D[1] * (self.z0 + self.wd))
        return a, b

    def draw(self, ctx, cam, lit=lambda n: 0.0, boost=lambda n: 0.0, bottom=-6, end=None):
        """end = último cobertor desenhado (o patamar do topo acaba aí); None = sem fim."""
        nmin, nmax = visible_range(cam)
        nmin = max(nmin, bottom)
        if end is not None:
            nmax = min(nmax, end + 1)
        z0, z1 = self.z0, self.z0 + self.wd
        dx0, dy0 = D[0] * z0, D[1] * z0
        dx1, dy1 = D[0] * z1, D[1] * z1
        for n in range(nmin, nmax):
            k = lit(n)
            b = boost(n)
            xa, xb = n * RUN, (n + 1) * RUN
            yt, yb = -st.lv(n) * RISE, -st.lv(n - 1) * RISE
            if n == bottom:
                yb = yt + RISE
            # espelho
            if yb - yt > 0.5:
                ctx.move_to(xa + dx0, yb + dy0)
                ctx.line_to(xa + dx0, yt + dy0)
                ctx.line_to(xa + dx1, yt + dy1)
                ctx.line_to(xa + dx1, yb + dy1)
                ctx.close_path()
                g = cairo.LinearGradient(xa, yt + dy0, xa, yb + dy0)
                g.add_color_stop_rgb(0, *_bright(_mix(DARK["riser"], LIT["riser"], k), b))
                g.add_color_stop_rgb(1, *_bright(_mix(DARK["riser_b"], LIT["riser_b"], k), b))
                ctx.set_source(g)
                ctx.fill()
            # cobertor: claro à frente (nariz) e mais escuro ao fundo e ao longe
            ctx.move_to(xa + dx0, yt + dy0)
            ctx.line_to(xb + dx0, yt + dy0)
            ctx.line_to(xb + dx1, yt + dy1)
            ctx.line_to(xa + dx1, yt + dy1)
            ctx.close_path()
            g = cairo.LinearGradient(xa + dx0, yt + dy0, xb + dx0, yt + dy0)
            g.add_color_stop_rgb(0, *_bright(_mix(DARK["tread"], LIT["tread"], k), b))
            g.add_color_stop_rgb(1, *_bright(_mix(DARK["tread_b"], LIT["tread_b"], k), b))
            ctx.set_source(g)
            ctx.fill_preserve()
            g = cairo.LinearGradient(xa + dx0, yt + dy0, xa + dx1, yt + dy1)
            g.add_color_stop_rgba(0, 0, 0, 0, 0.0)
            g.add_color_stop_rgba(1, 0, 0, 0, 0.28)
            ctx.set_source(g)
            ctx.fill()
            # fio do nariz
            ctx.move_to(xa + dx0, yt + dy0)
            ctx.line_to(xa + dx1, yt + dy1)
            ctx.set_line_width(1.8)
            ec = _mix(DARK["edge"], LIT["edge"], k)
            ctx.set_source_rgba(*ec, 0.35 + 0.5 * k)
            ctx.stroke()
        # face lateral (perto, z0): perfil dos degraus até bem abaixo
        ctx.move_to(nmin * RUN + dx0, -st.lv(nmin) * RISE + RISE + dy0)
        for n in range(nmin, nmax):
            ctx.line_to(n * RUN + dx0, -st.lv(n - 1) * RISE + dy0)
            ctx.line_to(n * RUN + dx0, -st.lv(n) * RISE + dy0)
        xe = nmax * RUN + dx0
        ye = -st.lv(nmax - 1) * RISE + dy0
        ctx.line_to(xe, ye)
        ctx.line_to(xe, ye + 4000)
        ctx.line_to(nmin * RUN + dx0, ye + 4000)
        ctx.close_path()
        ctx.set_source_rgb(*DARK["side"])
        ctx.fill()
        # blocos da face lateral: calor por baixo de cada degrau aceso + juntas
        for n in range(nmin, nmax):
            k = lit(n)
            b = boost(n)
            xa, xb = n * RUN + dx0, (n + 1) * RUN + dx0
            yt = -st.lv(n) * RISE + dy0
            hgt = RISE * 3.2
            if k > 0.01:
                g = cairo.LinearGradient(0, yt, 0, yt + hgt)
                c = _bright(LIT["side"], b)
                g.add_color_stop_rgba(0, *c, 0.95 * k)
                g.add_color_stop_rgba(0.35, *c, 0.45 * k)
                g.add_color_stop_rgba(1, *c, 0.0)
                ctx.rectangle(xa, yt, RUN, hgt)
                ctx.set_source(g)
                ctx.fill()
            ctx.move_to(xa, yt)
            ctx.line_to(xa, yt + RISE * 2.2)
            ctx.set_line_width(1.2)
            ctx.set_source_rgba(0, 0, 0, 0.45)
            ctx.stroke()
        # aresta da frente (perfil) com luz quente onde está aceso
        for n in range(nmin, nmax):
            k = lit(n)
            xa, xb = n * RUN + dx0, (n + 1) * RUN + dx0
            yt, yb = -st.lv(n) * RISE + dy0, -st.lv(n - 1) * RISE + dy0
            ctx.move_to(xa, yb)
            ctx.line_to(xa, yt)
            ctx.line_to(xb, yt)
            ctx.set_line_width(1.6)
            ec = _mix(DARK["edge"], LIT["edge"], k)
            ctx.set_source_rgba(*ec, 0.22 + 0.6 * k)
            ctx.stroke()


def _bright(c, b):
    if b <= 0:
        return c
    return tuple(min(1.0, x + (1.0 - x) * 0.55 * b + 0.10 * b) for x in c)


def char_glow(ctx, x, y, r=190, inten=1.0, col=(1.0, 0.80, 0.52)):
    """Luz quente (ADD) à volta do ponto (pés do boneco)."""
    if inten <= 0.01:
        return
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.translate(x, y)
    ctx.scale(1.0, 0.75)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, r)
    g.add_color_stop_rgba(0, *col, 0.30 * inten)
    g.add_color_stop_rgba(0.45, *col, 0.10 * inten)
    g.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- escada rolante
def soft_level(q, top, k=2.2):
    """Altura contínua (em degraus) da escada rolante: plana antes de 0 e depois de `top`."""
    def sp(x):
        x *= k
        return (x + math.log1p(math.exp(-x)) if x > 0 else math.log1p(math.exp(x))) / k
    return sp(q) - sp(q - top)


class Escalator:
    HR = 92.0          # altura do corrimão acima da linha dos narizes

    def __init__(self, z0, wd, top):
        self.z0, self.wd, self.top = z0, wd, top

    def level(self, q):
        return soft_level(q, self.top)

    def _rail_pts(self, z, q0, q1, h, step=0.25):
        pts = []
        q = q0
        while q <= q1 + 1e-6:
            x = q * RUN
            y = -self.level(q) * RISE
            pts.append((x + D[0] * z, y + D[1] * z - h))
            q += step
        return pts

    def _balustrade(self, ctx, z, q0, q1, glass_a, light=1.0):
        h = self.HR
        top = self._rail_pts(z, q0, q1, h)
        base = self._rail_pts(z, q0, q1, 0.0)
        # vidro escuro
        ctx.move_to(*base[0])
        for p in base[1:]:
            ctx.line_to(*p)
        for p in reversed(top):
            ctx.line_to(p[0], p[1] + 8)
        ctx.close_path()
        ctx.set_source_rgba(0.05, 0.055, 0.07, glass_a)
        ctx.fill()
        # reflexo do vidro (faixa diagonal suave)
        ctx.move_to(*base[0])
        for p in base[1:]:
            ctx.line_to(p[0], p[1] - h * 0.35)
        for p in reversed(base):
            ctx.line_to(p[0], p[1] - h * 0.55)
        ctx.close_path()
        ctx.set_source_rgba(0.6, 0.65, 0.75, 0.035 + glass_a * 0.04)
        ctx.fill()
        # rodapé dourado (na base do vidro)
        ctx.move_to(*base[0])
        for p in base[1:]:
            ctx.line_to(*p)
        ctx.set_line_width(2.4)
        ctx.set_source_rgba(0.95, 0.72, 0.28, 0.75 * light)
        ctx.stroke()
        # corrimão: tubo preto com fio de luz dourada; curva de entrada/saída
        self._handrail(ctx, top)

    def _handrail(self, ctx, top):
        a, b = top[0], top[-1]
        ctx.move_to(a[0] - 46, a[1] + 64)
        ctx.curve_to(a[0] - 70, a[1] + 10, a[0] - 40, a[1] - 6, a[0], a[1])
        for p in top[1:]:
            ctx.line_to(*p)
        ctx.curve_to(b[0] + 46, b[1] - 2, b[0] + 74, b[1] + 14, b[0] + 54, b[1] + 66)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(12)
        ctx.set_source_rgb(0.02, 0.02, 0.025)
        ctx.stroke_preserve()
        ctx.set_line_width(2.2)
        ctx.set_source_rgba(0.95, 0.75, 0.35, 0.65)
        ctx.stroke()

    def draw_back(self, ctx, cam, off=0.0, t=0.0, plate_glow=1.0):
        nmin, nmax = visible_range(cam)
        z0, z1 = self.z0, self.z0 + self.wd
        dx0, dy0 = D[0] * z0, D[1] * z0
        dx1, dy1 = D[0] * z1, D[1] * z1
        q0, q1 = -3.5, self.top + 3.5
        # corpo (lado de baixo, escondido em grande parte pela escadaria da frente)
        base = self._rail_pts(z0, q0, q1, 0.0)
        ctx.move_to(*base[0])
        for p in base[1:]:
            ctx.line_to(*p)
        ctx.line_to(base[-1][0], base[-1][1] + 3000)
        ctx.line_to(base[0][0], base[0][1] + 3000)
        ctx.close_path()
        ctx.set_source_rgb(0.035, 0.035, 0.045)
        ctx.fill()
        # balaustrada de trás
        self._balustrade(ctx, z1, q0, q1, 0.88)
        # patamares (placas metálicas) em baixo e em cima
        for (qa, qb, yy, entry) in ((q0 - 1.0, 0.0, 0.0, True), (self.top, q1 + 1.0, -self.top * RISE, False)):
            xa, xb = qa * RUN, qb * RUN
            ctx.move_to(xa + dx0, yy + dy0)
            ctx.line_to(xb + dx0, yy + dy0)
            ctx.line_to(xb + dx1, yy + dy1)
            ctx.line_to(xa + dx1, yy + dy1)
            ctx.close_path()
            ctx.set_source_rgb(0.16, 0.165, 0.18)
            ctx.fill()
            for i in range(1, 9):
                z = z0 + self.wd * i / 9
                ctx.move_to(xa + D[0] * z, yy + D[1] * z)
                ctx.line_to(xb + D[0] * z, yy + D[1] * z)
            ctx.set_line_width(1.2)
            ctx.set_source_rgba(0.45, 0.46, 0.5, 0.35)
            ctx.stroke()
            if entry:
                # placa de entrada iluminada (verde)
                pa, pb = (q0 - 0.2) * RUN, (q0 + 1.6) * RUN
                ctx.move_to(pa + dx0 + D[0] * 14, yy + dy0 + D[1] * 14)
                ctx.line_to(pb + dx0 + D[0] * 14, yy + dy0 + D[1] * 14)
                ctx.line_to(pb + dx1 - D[0] * 14, yy + dy1 - D[1] * 14)
                ctx.line_to(pa + dx1 - D[0] * 14, yy + dy1 - D[1] * 14)
                ctx.close_path()
                ctx.set_source_rgba(0.35, 1.0, 0.62, 0.55 * plate_glow)
                ctx.fill()
                cx = (pa + pb) / 2 + (dx0 + dx1) / 2
                cy = yy + (dy0 + dy1) / 2
                ctx.save()
                ctx.set_operator(cairo.OPERATOR_ADD)
                g = cairo.RadialGradient(cx, cy, 0, cx, cy, 190)
                g.add_color_stop_rgba(0, 0.3, 1.0, 0.55, 0.45 * plate_glow)
                g.add_color_stop_rgba(1, 0.3, 1.0, 0.55, 0.0)
                ctx.set_source(g)
                ctx.arc(cx, cy, 190, 0, 2 * math.pi)
                ctx.fill()
                ctx.restore()
        # degraus (movem-se com off)
        fo = off - math.floor(off)
        kmin = int(math.floor(max(q0, nmin - 2) - 1))
        kmax = int(math.ceil(min(q1, nmax)))
        for kk in range(kmin, kmax + 1):
            q = kk + fo
            if q < q0 - 1 or q > q1:
                continue
            xa, xb = q * RUN, (q + 1) * RUN
            yt = -self.level(q) * RISE
            yp = -self.level(q - 1) * RISE
            # espelho (do topo do degrau anterior até este)
            if yp - yt > 0.8:
                ctx.move_to(xa + dx0, yp + dy0)
                ctx.line_to(xa + dx0, yt + dy0)
                ctx.line_to(xa + dx1, yt + dy1)
                ctx.line_to(xa + dx1, yp + dy1)
                ctx.close_path()
                ctx.set_source_rgb(0.075, 0.075, 0.085)
                ctx.fill()
                # ranhuras do espelho
                for i in range(1, 12):
                    z = z0 + self.wd * i / 12
                    ctx.move_to(xa + D[0] * z, yp + D[1] * z)
                    ctx.line_to(xa + D[0] * z, yt + D[1] * z)
                ctx.set_line_width(1)
                ctx.set_source_rgba(0.3, 0.3, 0.34, 0.35)
                ctx.stroke()
            # cobertor com ranhuras
            ctx.move_to(xa + dx0, yt + dy0)
            ctx.line_to(xb + dx0, yt + dy0)
            ctx.line_to(xb + dx1, yt + dy1)
            ctx.line_to(xa + dx1, yt + dy1)
            ctx.close_path()
            g = cairo.LinearGradient(xa + dx0, yt, xb + dx0, yt)
            g.add_color_stop_rgb(0, 0.21, 0.215, 0.235)
            g.add_color_stop_rgb(1, 0.12, 0.12, 0.135)
            ctx.set_source(g)
            ctx.fill()
            for i in range(1, 10):
                z = z0 + self.wd * i / 10
                ctx.move_to(xa + D[0] * z + 4, yt + D[1] * z)
                ctx.line_to(xb + D[0] * z - 2, yt + D[1] * z)
            ctx.set_line_width(1.1)
            ctx.set_source_rgba(0.05, 0.05, 0.06, 0.6)
            ctx.stroke()
            # rebordos amarelos (nariz + laterais)
            ctx.move_to(xa + dx0 + D[0] * 5, yt + dy0 + D[1] * 5)
            ctx.line_to(xa + dx1 - D[0] * 5, yt + dy1 - D[1] * 5)
            for z in (z0 + 7, z1 - 7):
                ctx.move_to(xa + D[0] * z, yt + D[1] * z)
                ctx.line_to(xb + D[0] * z - 3, yt + D[1] * z)
            ctx.set_line_width(2.4)
            ctx.set_source_rgba(1.0, 0.80, 0.22, 0.85)
            ctx.stroke()

    def draw_front(self, ctx, cam):
        z0 = self.z0
        q0, q1 = -3.5, self.top + 3.5
        self._balustrade(ctx, z0, q0, q1, 0.20)
        # saia (face lateral) por baixo da linha dos narizes
        base = self._rail_pts(z0, q0, q1, 0.0)
        ctx.move_to(*base[0])
        for p in base[1:]:
            ctx.line_to(*p)
        ctx.line_to(base[-1][0], base[-1][1] + 90)
        for p in reversed(base):
            ctx.line_to(p[0], p[1] + 90)
        ctx.close_path()
        ctx.set_source_rgb(0.05, 0.05, 0.06)
        ctx.fill()
        ctx.move_to(*base[0])
        for p in base[1:]:
            ctx.line_to(*p)
        ctx.set_line_width(2.4)
        ctx.set_source_rgba(0.95, 0.72, 0.28, 0.8)
        ctx.stroke()

    def rail_point(self, q, z=None):
        """Ponto do corrimão da frente (para pousar a mão)."""
        z = self.z0 if z is None else z
        return (q * RUN + D[0] * z, -self.level(q) * RISE + D[1] * z - self.HR)


# ---------------------------------------------------------------- fundo e luz
def curtain_tile(w=600, h=400, seed=4, base=(0.075, 0.08, 0.10)):
    """Cortinas escuras de teatro (dobras verticais), repetível na horizontal."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0, 1, w, endpoint=False)
    lum = np.zeros(w)
    for fq in (5, 7, 9, 12, 17, 23):
        lum += rng.uniform(0.4, 1.0) / math.sqrt(fq) * np.sin(2 * np.pi * fq * x + rng.uniform(0, 6.28))
    lum = (lum - lum.min()) / (lum.max() - lum.min())
    lum = 0.45 + 0.9 * lum ** 1.4
    rgb = np.array(base)[None, None, :] * lum[None, :, None] * np.ones((h, 1, 1))
    return st._surf_from_rgb(np.clip(rgb * 255, 0, 255).astype(np.uint8))


def draw_curtains(ctx, tile, offx, W, H):
    pat = cairo.SurfacePattern(tile)
    pat.set_extend(cairo.EXTEND_REPEAT)
    pat.set_filter(cairo.FILTER_GOOD)
    m = cairo.Matrix(xx=1.0, yy=H / tile.get_height())
    m = cairo.Matrix(1, 0, 0, tile.get_height() / H, offx, 0)
    pat.set_matrix(m)
    ctx.set_source(pat)
    ctx.paint()
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.55)
    g.add_color_stop_rgba(0.35, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.5)
    ctx.set_source(g)
    ctx.paint()


def beam(ctx, x, y, inten, top_y=-2600, w_top=60, w_bot=170, col=(1.0, 0.82, 0.45), t=0.0, seed=5):
    """Feixe de luz dourada a cair de cima sobre (x, y) (ADD), com poeira."""
    if inten <= 0.01:
        return
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    xt = x + 140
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
        r = rnd.uniform(1.2, 3.0)
        ctx.set_source_rgba(1.0, 0.9, 0.65, 0.5 * inten * rnd.uniform(0.3, 1.0))
        ctx.arc(xx, yy, r, 0, 2 * math.pi)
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
